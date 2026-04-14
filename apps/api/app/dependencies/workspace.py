from fastapi import Depends, Header, HTTPException, status

from app.services.workspace import WorkspaceBoundaryService, WorkspaceContext
from procurement_db.session import db_session_manager


def get_workspace_boundary_service() -> WorkspaceBoundaryService:
    return WorkspaceBoundaryService(db_session_manager)


def get_product_workspace_context(
    workspace_slug: str | None = Header(default=None, alias="X-Workspace-Slug"),
    auth_provider: str | None = Header(default=None, alias="X-Auth-Provider"),
    auth_subject: str | None = Header(default=None, alias="X-Auth-Subject"),
    auth_email: str | None = Header(default=None, alias="X-Auth-Email"),
    auth_display_name: str | None = Header(default=None, alias="X-Auth-Display-Name"),
    service: WorkspaceBoundaryService = Depends(get_workspace_boundary_service),
) -> WorkspaceContext:
    try:
        return service.resolve_product_context(
            workspace_slug=workspace_slug,
            auth_provider=auth_provider,
            auth_subject=auth_subject,
            auth_email=auth_email,
            auth_display_name=auth_display_name,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "workspace", "detail": str(exc)},
        ) from exc
