from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from procurement_utils.settings import get_settings


class DatabaseSessionManager:
    def __init__(self) -> None:
        self._engine = None
        self._session_factory = None

    def _ensure_engine(self):
        if self._engine is None:
            settings = get_settings()
            self._engine = create_engine(settings.database_url, pool_pre_ping=True)
            self._session_factory = sessionmaker(bind=self._engine, autoflush=False, autocommit=False, expire_on_commit=False)
        return self._engine

    @property
    def engine(self):
        return self._ensure_engine()

    @contextmanager
    def session(self):
        if self._session_factory is None:
            self._ensure_engine()
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()

    def execute_healthcheck(self) -> None:
        with self.session() as session:
            session.execute(text("SELECT 1"))


db_session_manager = DatabaseSessionManager()


