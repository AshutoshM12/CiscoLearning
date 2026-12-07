import structlog

from app.logging_config import configure_logging, safe_device_id


def main() -> None:
    configure_logging()
    logger = structlog.get_logger("app.examples.redaction_demo")
    logger.info(
        "redaction_demo",
        token="DEMO-DO-NOT-USE",
        device_id=safe_device_id("RTR-TEST"),
    )


if __name__ == "__main__":
    main()