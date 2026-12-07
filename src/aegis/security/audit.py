import logging
from typing import Any

logger = logging.getLogger("aegis.security.audit")


class SecurityAuditLogger:

    def log(self, event: str, **fields: Any) -> None:
        logger.info(event, extra={"audit_event": event, **fields})
