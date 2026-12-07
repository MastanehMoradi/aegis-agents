"""Token and cost budgets: per workflow run and per tenant."""

import logging
import threading
import time
import uuid
from collections import defaultdict
from collections.abc import Callable
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)


class BudgetExceededError(Exception):
    pass


class TokenBudget:
    """Caps tokens and estimated USD cost for one workflow run."""

    def __init__(
        self,
        max_tokens: int,
        max_cost_usd: float | None = None,
        *,
        used_tokens: int = 0,
        used_cost_usd: float = 0.0,
    ):
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self.used_tokens = used_tokens
        self.used_cost_usd = used_cost_usd

    @property
    def remaining_tokens(self) -> int:
        return max(0, self.max_tokens - self.used_tokens)

    def check(self) -> None:
        if self.used_tokens >= self.max_tokens:
            raise BudgetExceededError(
                f"Token budget exhausted ({self.used_tokens}/{self.max_tokens})"
            )

        if self.max_cost_usd is not None and self.used_cost_usd >= self.max_cost_usd:
            raise BudgetExceededError(
                f"Cost budget exhausted (${self.used_cost_usd:.4f}/${self.max_cost_usd:.4f})"
            )

    def record(self, tokens: int, cost_usd: float = 0.0) -> None:
        self.used_tokens += tokens
        self.used_cost_usd += cost_usd


class TenantQuotaExceeded(BudgetExceededError):
    pass


class TenantQuota(BaseModel):
    model_config = ConfigDict(frozen=True)

    max_tokens_per_window: int = Field(gt=0)
    window_seconds: int = Field(default=86_400, gt=0)
    max_concurrent_runs: int = Field(default=10, gt=0)
    max_tokens_per_request: int = Field(default=8_000, gt=0)


class QuotaReservation(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    tenant_id: str
    reserved_tokens: int = Field(ge=0)
    window_start: int
    expires_at: float


class QuotaStore(Protocol):
    """Must check-and-reserve atomically (e.g. Redis Lua script, SQL row lock)."""

    def try_reserve(
        self, reservation: QuotaReservation, quota: TenantQuota, now: float
    ) -> str | None: ...

    def commit(self, reservation: QuotaReservation, actual_tokens: int) -> None: ...

    def release(self, reservation: QuotaReservation) -> None: ...

    def used_tokens(self, tenant_id: str, window_start: int, now: float) -> int: ...


class InMemoryQuotaStore:
    """Single-process store; use a shared store when running multiple replicas."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._committed: dict[tuple[str, int], int] = defaultdict(int)
        self._active: dict[str, QuotaReservation] = {}
        self._finalized: dict[str, float] = {}

    def try_reserve(
        self, reservation: QuotaReservation, quota: TenantQuota, now: float
    ) -> str | None:
        with self._lock:
            self._purge(now)
            active = [
                r for r in self._active.values()
                if r.tenant_id == reservation.tenant_id
            ]
            if len(active) >= quota.max_concurrent_runs:
                return "concurrent run limit reached"

            in_flight = sum(
                r.reserved_tokens for r in active
                if r.window_start == reservation.window_start
            )
            committed = self._committed[(reservation.tenant_id, reservation.window_start)]
            if committed + in_flight + reservation.reserved_tokens > quota.max_tokens_per_window:
                return "token quota exhausted for current window"

            self._active[reservation.id] = reservation
            return None

    def commit(self, reservation: QuotaReservation, actual_tokens: int) -> None:
        with self._lock:
            if reservation.id in self._finalized:
                return
            self._active.pop(reservation.id, None)
            # Charge even if the reservation expired: the tokens were really spent.
            self._committed[(reservation.tenant_id, reservation.window_start)] += actual_tokens
            self._finalized[reservation.id] = reservation.expires_at

    def release(self, reservation: QuotaReservation) -> None:
        with self._lock:
            if reservation.id in self._finalized:
                return
            self._active.pop(reservation.id, None)
            self._finalized[reservation.id] = reservation.expires_at

    def used_tokens(self, tenant_id: str, window_start: int, now: float) -> int:
        with self._lock:
            self._purge(now)
            in_flight = sum(
                r.reserved_tokens for r in self._active.values()
                if r.tenant_id == tenant_id and r.window_start == window_start
            )
            return self._committed[(tenant_id, window_start)] + in_flight

    def _purge(self, now: float) -> None:
        for rid in [rid for rid, r in self._active.items() if r.expires_at <= now]:
            logger.warning("Quota reservation %s expired without commit/release", rid)
            self._active.pop(rid)
        for rid in [rid for rid, exp in self._finalized.items() if exp <= now]:
            self._finalized.pop(rid)


class TenantQuotaService:
    """Reserve -> call LLM -> commit(actual) or release(on failure)."""

    def __init__(
        self,
        store: QuotaStore | None = None,
        *,
        default_quota: TenantQuota | None = None,
        quota_resolver: Callable[[str], TenantQuota | None] | None = None,
        reservation_ttl_seconds: float = 300.0,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._store = store or InMemoryQuotaStore()
        self._default_quota = default_quota or TenantQuota(max_tokens_per_window=200_000)
        self._quota_resolver = quota_resolver
        self._ttl = reservation_ttl_seconds
        self._clock = clock

    def quota_for(self, tenant_id: str) -> TenantQuota:
        if self._quota_resolver is not None:
            quota = self._quota_resolver(tenant_id)
            if quota is not None:
                return quota
        return self._default_quota

    def reserve(self, tenant_id: str, estimated_tokens: int) -> QuotaReservation:
        if not tenant_id:
            raise ValueError("tenant_id is required")
        if estimated_tokens <= 0:
            raise ValueError("estimated_tokens must be positive")

        quota = self.quota_for(tenant_id)
        estimated_tokens = min(estimated_tokens, quota.max_tokens_per_request)

        now = self._clock()
        reservation = QuotaReservation(
            id=uuid.uuid4().hex,
            tenant_id=tenant_id,
            reserved_tokens=estimated_tokens,
            window_start=self._window_start(now, quota),
            expires_at=now + self._ttl,
        )

        reason = self._store.try_reserve(reservation, quota, now)
        if reason is not None:
            logger.info("Quota denied for tenant %s: %s", tenant_id, reason)
            raise TenantQuotaExceeded(f"Tenant quota exceeded: {reason}")

        return reservation

    def commit(self, reservation: QuotaReservation, actual_tokens: int) -> None:
        if actual_tokens < 0:
            raise ValueError("actual_tokens must be non-negative")
        if actual_tokens > reservation.reserved_tokens:
            logger.warning(
                "Tenant %s used %d tokens, reserved %d",
                reservation.tenant_id, actual_tokens, reservation.reserved_tokens,
            )
        self._store.commit(reservation, actual_tokens)

    def release(self, reservation: QuotaReservation) -> None:
        self._store.release(reservation)

    def remaining_tokens(self, tenant_id: str) -> int:
        quota = self.quota_for(tenant_id)
        now = self._clock()
        used = self._store.used_tokens(tenant_id, self._window_start(now, quota), now)
        return max(0, quota.max_tokens_per_window - used)

    @staticmethod
    def _window_start(now: float, quota: TenantQuota) -> int:
        return int(now // quota.window_seconds) * quota.window_seconds
