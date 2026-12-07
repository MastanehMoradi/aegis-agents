"""Model router: selects models per task and falls back across providers."""

import time

from aegis.llm.config import TaskPolicy
from aegis.llm.errors import AllProvidersUnavailableError, ProviderUnavailableError
from aegis.llm.registry import ProviderRegistry, RegisteredModel
from aegis.llm.schemas import LLMCallContext, LLMResponse, TaskType
from aegis.observability.telemetry import LLMCallRecord, Telemetry
from aegis.reliability.budgets import TenantQuotaService


class ModelRouter:

    def __init__(
        self,
        registry: ProviderRegistry,
        tasks: dict[TaskType, TaskPolicy],
        *,
        telemetry: Telemetry,
        quota_service: TenantQuotaService | None = None,
    ):
        self.registry = registry
        self.tasks = tasks
        self.telemetry = telemetry
        self.quota_service = quota_service

    def candidates(self, task: TaskType) -> list[RegisteredModel]:
        policy = self._policy(task)
        suitable = [
            model
            for model in self.registry.list()
            if self._is_suitable(model, policy)
        ]

        def rank(model: RegisteredModel) -> tuple:
            cost = model.config.input_cost_per_million
            priority = model.config.priority
            return (cost, priority) if policy.prefer_low_cost else (priority, cost)

        return sorted(suitable, key=rank)

    async def generate(
        self,
        task: TaskType,
        messages: list,
        *,
        response_schema: type | None = None,
        tools: list | None = None,
        context: LLMCallContext | None = None,
    ) -> LLMResponse:
        context = context or LLMCallContext()
        policy = self._policy(task)
        candidates = self.candidates(task)

        if not candidates:
            raise AllProvidersUnavailableError(
                f"No registered model satisfies task '{task.value}'"
            )

        if context.budget is not None:
            context.budget.check()

        reservation = None
        if self.quota_service is not None and context.tenant_id:
            reservation = self.quota_service.reserve(
                context.tenant_id,
                policy.estimated_tokens,
            )

        tokens_used = 0
        errors: list[str] = []

        try:
            # Candidates are ranked; later ones act as fallbacks.
            for model in candidates:
                try:
                    response = await self._invoke(
                        model, task, messages, response_schema, tools, context
                    )
                except ProviderUnavailableError as exc:
                    errors.append(f"{model.profile}: {exc}")
                    continue

                tokens_used += response.usage.total_tokens

                if response_schema is not None and (
                    response.parsing_error or response.content is None
                ):
                    errors.append(
                        f"{model.profile}: invalid structured output "
                        f"({response.parsing_error})"
                    )
                    continue

                return response

            raise AllProvidersUnavailableError("; ".join(errors))

        finally:
            if reservation is not None:
                if tokens_used:
                    self.quota_service.commit(reservation, tokens_used)
                else:
                    self.quota_service.release(reservation)

    async def _invoke(
        self,
        model: RegisteredModel,
        task: TaskType,
        messages: list,
        response_schema: type | None,
        tools: list | None,
        context: LLMCallContext,
    ) -> LLMResponse:
        config = model.config
        started = time.perf_counter()

        with self.telemetry.span(
            "llm.generate",
            task=task.value,
            profile=model.profile,
            provider=config.provider,
            model=config.model_name,
            trace_id=context.trace_id,
        ) as span:
            try:
                response = await model.executor.run(
                    lambda: model.adapter.generate(
                        messages,
                        response_schema=response_schema,
                        tools=tools,
                    )
                )
            except Exception as exc:
                self.telemetry.record_llm_call(
                    LLMCallRecord(
                        trace_id=context.trace_id,
                        task=task.value,
                        profile=model.profile,
                        provider=config.provider,
                        model_name=config.model_name,
                        latency_ms=(time.perf_counter() - started) * 1000,
                        status="failure",
                        error_type=type(exc).__name__,
                    )
                )
                raise ProviderUnavailableError(
                    f"{config.provider}/{config.model_name}: {type(exc).__name__}: {exc}"
                ) from exc

            usage = response.usage
            cost = (
                usage.input_tokens / 1_000_000 * config.input_cost_per_million
                + usage.output_tokens / 1_000_000 * config.output_cost_per_million
            )
            response.profile = model.profile
            response.cost_usd = cost

            if context.budget is not None:
                context.budget.record(usage.total_tokens, cost)

            span.set_attribute("llm.input_tokens", usage.input_tokens)
            span.set_attribute("llm.output_tokens", usage.output_tokens)
            span.set_attribute("llm.cost_usd", cost)

            self.telemetry.record_llm_call(
                LLMCallRecord(
                    trace_id=context.trace_id,
                    task=task.value,
                    profile=model.profile,
                    provider=config.provider,
                    model_name=config.model_name,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    cost_usd=cost,
                    latency_ms=(time.perf_counter() - started) * 1000,
                    status="success",
                )
            )

            return response

    def _policy(self, task: TaskType) -> TaskPolicy:
        try:
            return self.tasks[task]
        except KeyError:
            raise ValueError(f"No routing policy configured for task '{task.value}'") from None

    @staticmethod
    def _is_suitable(model: RegisteredModel, policy: TaskPolicy) -> bool:
        config = model.config

        if not policy.required_capabilities <= config.capabilities:
            return False

        if (
            policy.max_input_tokens
            and config.max_context_tokens
            and config.max_context_tokens < policy.max_input_tokens
        ):
            return False

        if (
            policy.max_input_cost_per_million is not None
            and config.input_cost_per_million > policy.max_input_cost_per_million
        ):
            return False

        return True
