from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.workspace import WorkspaceBoundaryService
from procurement_db.base import Base
from procurement_db.models import UserPreference, Workspace, WorkspaceMember


class StubSessionManager:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    @contextmanager
    def session(self):
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def test_workspace_boundary_bootstraps_minimum_dev_context() -> None:
    session_manager = build_session_manager()
    service = WorkspaceBoundaryService(session_manager)

    context = service.resolve_product_context(
        workspace_slug="dev-team",
        auth_provider="dev_local",
        auth_subject="alice",
        auth_email="alice@example.test",
        auth_display_name="Alice",
    )

    assert context.workspace_slug == "dev-team"
    assert context.auth_provider == "dev_local"
    assert context.auth_subject == "alice"
    assert context.member_role == "admin"

    with session_manager.session() as session:
        workspace = session.scalar(select(Workspace).where(Workspace.slug == "dev-team"))
        member = session.scalar(select(WorkspaceMember).where(WorkspaceMember.auth_subject == "alice"))

    assert workspace is not None
    assert member is not None
    assert member.workspace_id == workspace.id


def test_user_preference_table_is_ready_for_workspace_scoped_user_data() -> None:
    session_manager = build_session_manager()
    service = WorkspaceBoundaryService(session_manager)
    service.resolve_product_context(workspace_slug="prefs-space", auth_subject="bob")

    with session_manager.session() as session:
        member = session.scalar(select(WorkspaceMember).where(WorkspaceMember.auth_subject == "bob"))
        workspace = session.scalar(select(Workspace).where(Workspace.slug == "prefs-space"))
        assert member is not None
        assert workspace is not None
        session.add(
            UserPreference(
                workspace_id=workspace.id,
                workspace_member_id=member.id,
                preference_key="product.table.columns",
                preference_value_json={"visible": ["title", "deadline", "score_bucket"]},
            )
        )
        session.commit()

    with session_manager.session() as session:
        preference = session.scalar(select(UserPreference).where(UserPreference.preference_key == "product.table.columns"))

    assert preference is not None
    assert preference.preference_value_json["visible"] == ["title", "deadline", "score_bucket"]
    assert preference.workspace_member_id is not None
