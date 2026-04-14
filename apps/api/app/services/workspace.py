from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from procurement_db.models import Workspace, WorkspaceMember
from procurement_utils.settings import get_settings


@dataclass(slots=True)
class WorkspaceContext:
    workspace_id: str
    workspace_slug: str
    workspace_name: str
    auth_provider: str
    auth_subject: str | None
    workspace_member_id: str | None
    member_role: str | None
    bootstrapped: bool = False


class WorkspaceBoundaryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def resolve_product_context(
        self,
        workspace_slug: str | None = None,
        auth_provider: str | None = None,
        auth_subject: str | None = None,
        auth_email: str | None = None,
        auth_display_name: str | None = None,
    ) -> WorkspaceContext:
        settings = get_settings()
        effective_workspace_slug = workspace_slug or settings.default_workspace_slug
        effective_auth_provider = auth_provider or settings.default_auth_provider
        effective_auth_subject = auth_subject or (
            settings.default_auth_subject if settings.enable_dev_workspace_bootstrap else None
        )

        if settings.enable_dev_workspace_bootstrap or settings.environment.lower() in {"local", "test"}:
            return self._resolve_or_bootstrap_dev_context(
                workspace_slug=effective_workspace_slug,
                workspace_name=settings.default_workspace_name,
                auth_provider=effective_auth_provider,
                auth_subject=effective_auth_subject,
                auth_email=auth_email,
                auth_display_name=auth_display_name,
            )

        return self._resolve_existing_context(
            workspace_slug=effective_workspace_slug,
            auth_provider=effective_auth_provider,
            auth_subject=effective_auth_subject,
        )

    def _resolve_existing_context(
        self,
        workspace_slug: str,
        auth_provider: str,
        auth_subject: str | None,
    ) -> WorkspaceContext:
        with self._session_manager.session() as session:
            workspace = session.scalar(select(Workspace).where(Workspace.slug == workspace_slug, Workspace.active.is_(True)))
            if workspace is None:
                raise LookupError(f"workspace '{workspace_slug}' not found")

            member = None
            if auth_subject:
                member = session.scalar(
                    select(WorkspaceMember).where(
                        WorkspaceMember.workspace_id == workspace.id,
                        WorkspaceMember.auth_provider == auth_provider,
                        WorkspaceMember.auth_subject == auth_subject,
                    )
                )

            return WorkspaceContext(
                workspace_id=str(workspace.id),
                workspace_slug=workspace.slug,
                workspace_name=workspace.name,
                auth_provider=auth_provider,
                auth_subject=auth_subject,
                workspace_member_id=str(member.id) if member else None,
                member_role=member.role if member else None,
                bootstrapped=False,
            )

    def _resolve_or_bootstrap_dev_context(
        self,
        workspace_slug: str,
        workspace_name: str,
        auth_provider: str,
        auth_subject: str | None,
        auth_email: str | None = None,
        auth_display_name: str | None = None,
    ) -> WorkspaceContext:
        with self._session_manager.session() as session:
            workspace = session.scalar(select(Workspace).where(Workspace.slug == workspace_slug))
            bootstrapped = False

            if workspace is None:
                workspace = Workspace(
                    slug=workspace_slug,
                    name=workspace_name,
                    auth_boundary="external_provider",
                    metadata_json={"bootstrapped_for": "local_dev"},
                )
                session.add(workspace)
                session.flush()
                bootstrapped = True

            member = None
            if auth_subject:
                member = session.scalar(
                    select(WorkspaceMember).where(
                        WorkspaceMember.workspace_id == workspace.id,
                        WorkspaceMember.auth_provider == auth_provider,
                        WorkspaceMember.auth_subject == auth_subject,
                    )
                )
                if member is None:
                    member = WorkspaceMember(
                        workspace_id=workspace.id,
                        auth_provider=auth_provider,
                        auth_subject=auth_subject,
                        email=auth_email,
                        display_name=auth_display_name or auth_subject,
                        role="admin",
                        metadata_json={"bootstrapped_for": "local_dev"},
                        last_seen_at=datetime.now(UTC),
                    )
                    session.add(member)
                    bootstrapped = True
                else:
                    member.last_seen_at = datetime.now(UTC)

            session.commit()

            return WorkspaceContext(
                workspace_id=str(workspace.id),
                workspace_slug=workspace.slug,
                workspace_name=workspace.name,
                auth_provider=auth_provider,
                auth_subject=auth_subject,
                workspace_member_id=str(member.id) if member else None,
                member_role=member.role if member else None,
                bootstrapped=bootstrapped,
            )
