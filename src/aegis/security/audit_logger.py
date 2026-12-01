import logging


logger = logging.getLogger(
    "aegis.security"
)


class SecurityAuditLogger:

    async def log(
        self,
        *,
        event: str,
        tool_name: str,
        execution_context: dict | None = None,
    ):

        logger.info(
            "Security event",
            extra={
                "event": event,
                "tool_name": tool_name,
                "execution_context": (
                    execution_context or {}
                ),
            },
        )