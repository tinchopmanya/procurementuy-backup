import uuid
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String, Text, Uuid, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from procurement_db.base import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    auth_boundary: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="external_provider",
        server_default="external_provider",
    )
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    members: Mapped[list["WorkspaceMember"]] = relationship(back_populates="workspace", cascade="all, delete-orphan")
    user_preferences: Mapped[list["UserPreference"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
    )
    saved_searches: Mapped[list["SavedSearch"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
    )
    alert_profiles: Mapped[list["AlertProfile"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
    )
    tender_watches: Mapped[list["TenderWatch"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
    )


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (
        UniqueConstraint("workspace_id", "auth_provider", "auth_subject", name="uq_workspace_member_subject"),
        CheckConstraint("role IN ('admin', 'member', 'viewer')", name="ck_workspace_member_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    auth_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    auth_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="viewer", server_default="viewer")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    workspace: Mapped["Workspace"] = relationship(back_populates="members")
    user_preferences: Mapped[list["UserPreference"]] = relationship(
        back_populates="workspace_member",
        cascade="all, delete-orphan",
    )
    saved_searches: Mapped[list["SavedSearch"]] = relationship(
        back_populates="workspace_member",
        cascade="all, delete-orphan",
    )
    alert_profiles: Mapped[list["AlertProfile"]] = relationship(
        back_populates="workspace_member",
        cascade="all, delete-orphan",
    )
    tender_watches: Mapped[list["TenderWatch"]] = relationship(
        back_populates="workspace_member",
        cascade="all, delete-orphan",
    )


class UserPreference(Base):
    __tablename__ = "user_preferences"
    __table_args__ = (UniqueConstraint("workspace_member_id", "preference_key", name="uq_user_preference_member_key"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_member_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspace_members.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    preference_key: Mapped[str] = mapped_column(String(64), nullable=False)
    preference_value_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="user_preferences")
    workspace_member: Mapped["WorkspaceMember"] = relationship(back_populates="user_preferences")


class SavedSearch(Base):
    __tablename__ = "saved_searches"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_member_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("workspace_members.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    filter_config_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="saved_searches")
    workspace_member: Mapped["WorkspaceMember | None"] = relationship(back_populates="saved_searches")
    alert_profile: Mapped["AlertProfile | None"] = relationship(
        back_populates="saved_search",
        cascade="all, delete-orphan",
        uselist=False,
    )


class AlertProfile(Base):
    __tablename__ = "alert_profiles"
    __table_args__ = (UniqueConstraint("saved_search_id", name="uq_alert_profile_saved_search"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_member_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("workspace_members.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    saved_search_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("saved_searches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notify_on_new: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    frequency: Mapped[str] = mapped_column(String(32), nullable=False, default="daily", server_default="daily")
    channels_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="alert_profiles")
    workspace_member: Mapped["WorkspaceMember | None"] = relationship(back_populates="alert_profiles")
    saved_search: Mapped["SavedSearch"] = relationship(back_populates="alert_profile")


class TenderWatch(Base):
    __tablename__ = "tender_watches"
    __table_args__ = (UniqueConstraint("workspace_id", "tender_external_id", name="uq_tender_watch_workspace_tender"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_member_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("workspace_members.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    tender_external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    tender_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    workspace: Mapped["Workspace"] = relationship(back_populates="tender_watches")
    workspace_member: Mapped["WorkspaceMember | None"] = relationship(back_populates="tender_watches")
