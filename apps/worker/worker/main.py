from __future__ import annotations

import logging
import time

from procurement_db.session import db_session_manager
from procurement_utils.neo4j import neo4j_client
from procurement_utils.settings import get_settings


def verify_neo4j_with_retry(logger: logging.Logger, attempts: int = 5, delay_seconds: int = 3) -> bool:
    for attempt in range(1, attempts + 1):
        try:
            neo4j_client.verify_connectivity()
            return True
        except Exception as exc:
            if attempt == attempts:
                logger.exception("Neo4j health check failed after %s attempts: %s", attempts, exc)
                return False

            logger.warning(
                "Neo4j health check attempt %s/%s failed: %s. Retrying in %ss",
                attempt,
                attempts,
                exc,
                delay_seconds,
            )
            time.sleep(delay_seconds)


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [worker] %(message)s",
    )
    logger = logging.getLogger("worker")

    logger.info("Starting simple worker bootstrap")

    try:
        db_session_manager.execute_healthcheck()
        logger.info("PostgreSQL health check succeeded")
    except Exception as exc:
        logger.exception("PostgreSQL health check failed: %s", exc)

    if verify_neo4j_with_retry(logger):
        logger.info("Neo4j health check succeeded")

    logger.info("Worker is idle and ready for future jobs")
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()
