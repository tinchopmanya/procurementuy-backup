from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select

from app.schemas.product import (
    ProductAlertPreviewRequest,
    ProductAlertPreviewResponse,
    ProductAlertProfileCreateRequest,
    ProductAlertProfileItem,
    ProductAlertProfileListResponse,
    ProductSavedSearchFilter,
    ProductTenderListQuery,
    ProductWatchCreateRequest,
    ProductWatchItem,
    ProductWatchListResponse,
)
from app.services.product import ProductTenderQueryService
from app.services.workspace import WorkspaceContext
from procurement_db.models import AlertProfile, SavedSearch, Tender, TenderWatch


class ProductAlertService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager
        self._tender_query_service = ProductTenderQueryService(session_manager)

    def list_alert_profiles(self, workspace_context: WorkspaceContext) -> ProductAlertProfileListResponse:
        with self._session_manager.session() as session:
            rows = session.execute(
                select(AlertProfile, SavedSearch)
                .join(SavedSearch, SavedSearch.id == AlertProfile.saved_search_id)
                .where(AlertProfile.workspace_id == uuid.UUID(workspace_context.workspace_id))
                .order_by(AlertProfile.created_at.desc())
            ).all()

        return ProductAlertProfileListResponse(
            items=[
                self._build_alert_profile_item(alert_profile, saved_search, workspace_context)
                for alert_profile, saved_search in rows
            ]
        )

    def create_alert_profile(
        self,
        request: ProductAlertProfileCreateRequest,
        workspace_context: WorkspaceContext,
    ) -> ProductAlertProfileItem:
        with self._session_manager.session() as session:
            saved_search = SavedSearch(
                workspace_id=uuid.UUID(workspace_context.workspace_id),
                workspace_member_id=self._maybe_uuid(workspace_context.workspace_member_id),
                name=request.name,
                filter_config_json=request.filter_config.model_dump(mode="json", exclude_none=True),
                active=request.active,
            )
            session.add(saved_search)
            session.flush()

            alert_profile = AlertProfile(
                workspace_id=uuid.UUID(workspace_context.workspace_id),
                workspace_member_id=self._maybe_uuid(workspace_context.workspace_member_id),
                saved_search_id=saved_search.id,
                notify_on_new=request.notify_on_new,
                frequency=request.frequency,
                channels_json=request.channels,
                active=request.active,
            )
            session.add(alert_profile)
            session.commit()
            session.refresh(saved_search)
            session.refresh(alert_profile)

        return self._build_alert_profile_item(alert_profile, saved_search, workspace_context)

    def delete_alert_profile(self, alert_profile_id: str, workspace_context: WorkspaceContext) -> None:
        with self._session_manager.session() as session:
            alert_profile = session.scalar(
                select(AlertProfile)
                .where(
                    AlertProfile.id == uuid.UUID(alert_profile_id),
                    AlertProfile.workspace_id == uuid.UUID(workspace_context.workspace_id),
                )
            )
            if alert_profile is None:
                raise LookupError("alert profile not found")
            session.execute(delete(AlertProfile).where(AlertProfile.id == alert_profile.id))
            session.execute(delete(SavedSearch).where(SavedSearch.id == alert_profile.saved_search_id))
            session.commit()

    def list_watches(self, workspace_context: WorkspaceContext) -> ProductWatchListResponse:
        with self._session_manager.session() as session:
            watches = session.scalars(
                select(TenderWatch)
                .where(TenderWatch.workspace_id == uuid.UUID(workspace_context.workspace_id))
                .order_by(TenderWatch.created_at.desc())
            ).all()
        return ProductWatchListResponse(
            items=[
                ProductWatchItem(
                    id=str(watch.id),
                    workspace_id=str(watch.workspace_id),
                    tender_id=watch.tender_external_id,
                    tender_title=watch.tender_title,
                    active=watch.active,
                    created_at=watch.created_at,
                )
                for watch in watches
            ]
        )

    def create_watch(self, request: ProductWatchCreateRequest, workspace_context: WorkspaceContext) -> ProductWatchItem:
        with self._session_manager.session() as session:
            tender = session.scalar(select(Tender).where(Tender.external_id == request.tender_id))
            if tender is None:
                raise LookupError("tender not found")
            existing = session.scalar(
                select(TenderWatch).where(
                    TenderWatch.workspace_id == uuid.UUID(workspace_context.workspace_id),
                    TenderWatch.tender_external_id == request.tender_id,
                )
            )
            if existing is not None:
                existing.active = request.active
                existing.tender_title = tender.title
                session.commit()
                session.refresh(existing)
                return ProductWatchItem(
                    id=str(existing.id),
                    workspace_id=str(existing.workspace_id),
                    tender_id=existing.tender_external_id,
                    tender_title=existing.tender_title,
                    active=existing.active,
                    created_at=existing.created_at,
                )

            watch = TenderWatch(
                workspace_id=uuid.UUID(workspace_context.workspace_id),
                workspace_member_id=self._maybe_uuid(workspace_context.workspace_member_id),
                tender_external_id=request.tender_id,
                tender_title=tender.title,
                active=request.active,
            )
            session.add(watch)
            session.commit()
            session.refresh(watch)

        return ProductWatchItem(
            id=str(watch.id),
            workspace_id=str(watch.workspace_id),
            tender_id=watch.tender_external_id,
            tender_title=watch.tender_title,
            active=watch.active,
            created_at=watch.created_at,
        )

    def delete_watch(self, watch_id: str, workspace_context: WorkspaceContext) -> None:
        with self._session_manager.session() as session:
            watch = session.scalar(
                select(TenderWatch).where(
                    TenderWatch.id == uuid.UUID(watch_id),
                    TenderWatch.workspace_id == uuid.UUID(workspace_context.workspace_id),
                )
            )
            if watch is None:
                raise LookupError("watch not found")
            session.execute(delete(TenderWatch).where(TenderWatch.id == watch.id))
            session.commit()

    def preview_alerts(
        self,
        request: ProductAlertPreviewRequest,
        workspace_context: WorkspaceContext,
    ) -> ProductAlertPreviewResponse:
        count = self._count_matches(request.filter_config, workspace_context)
        return ProductAlertPreviewResponse(match_count=count)

    def _build_alert_profile_item(
        self,
        alert_profile: AlertProfile,
        saved_search: SavedSearch,
        workspace_context: WorkspaceContext,
    ) -> ProductAlertProfileItem:
        filter_config = ProductSavedSearchFilter.model_validate(saved_search.filter_config_json or {})
        return ProductAlertProfileItem(
            id=str(alert_profile.id),
            saved_search_id=str(saved_search.id),
            workspace_id=str(alert_profile.workspace_id),
            name=saved_search.name,
            filter_config=filter_config,
            notify_on_new=alert_profile.notify_on_new,
            frequency=alert_profile.frequency,
            channels=list(alert_profile.channels_json or []),
            active=alert_profile.active,
            match_count=self._count_matches(filter_config, workspace_context),
            created_at=alert_profile.created_at,
            updated_at=alert_profile.updated_at,
        )

    def _count_matches(self, filter_config: ProductSavedSearchFilter, workspace_context: WorkspaceContext) -> int:
        query = ProductTenderListQuery(
            page=1,
            per_page=20,
            **filter_config.model_dump(exclude_none=True),
        )
        stmt, _, _ = self._tender_query_service.build_list_stmt(query, workspace_context)
        with self._session_manager.session() as session:
            return session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0

    def _maybe_uuid(self, value: str | None) -> uuid.UUID | None:
        if not value:
            return None
        return uuid.UUID(value)
