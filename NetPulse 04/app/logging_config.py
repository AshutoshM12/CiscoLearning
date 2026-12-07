import logging
import re
from functools import lru_cache
from typing import Any

import structlog


_DEVICE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def safe_device_id(value: object) -> str:
    candidate = str(value)
    return candidate if _DEVICE_ID_PATTERN.fullmatch(candidate) else "invalid"


def redact_sensitive_fields(
    logger: Any,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    def redact(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                key: "***" if str(key).casefold() in _SENSITIVE_FIELDS else redact(item)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [redact(item) for item in value]
        return value

    return redact(event_dict)


@lru_cache(maxsize=1)
def configure_logging() -> None:
    timestamp = structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp")
    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            timestamp,
            redact_sensitive_fields,
        ],
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            timestamp,
            redact_sensitive_fields,
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    application_logger = logging.getLogger("app")
    application_logger.setLevel(logging.INFO)
    application_logger.propagate = False
    if not any(getattr(handler, "_netpulse_json_handler", False)
               for handler in application_logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        handler._netpulse_json_handler = True
        application_logger.addHandler(handler)