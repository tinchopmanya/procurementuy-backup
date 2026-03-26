from __future__ import annotations

import logging
import time

from procurement_db.session import db_session_manager
from procurement_utils.neo4j import neo4j_client
from procurement_utils.settings import get_settings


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

    try:
        neo4j_client.verify_connectivity()
        logger.info("Neo4j health check succeeded")
    except Exception as exc:
        logger.exception("Neo4j health check failed: %s", exc)

    logger.info("Worker is idle and ready for future jobs")
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()

