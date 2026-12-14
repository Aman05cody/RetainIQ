"""Verified account operations that can run before a workspace is selected."""

from collections.abc import Iterator
from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from psycopg import Connection, Error
from psycopg.errors import CheckViolation, InsufficientPrivilege
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, Field, StringConstraints

from retainiq.api.errors import ApiError, ErrorResponse
from retainiq.dependencies.auth import bearer
from retainiq.repositories.store import set_subject
from retainiq.schemas.platform import Input

router = APIRouter(tags=["Accounts"], responses={
    code: {"model": ErrorResponse} for code in (401, 403, 409, 422, 503)
})

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


class WorkspaceName(Input):
    name: Name


class ProfileName(Input):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class MemberUpdate(Input):
    role: Literal["admin", "analyst", "viewer"]
    active: Annotated[bool, Field(strict=True)]


class WorkspaceSummary(BaseModel):
    organization_id: UUID
    name: str
    role: Literal["owner", "admin", "analyst", "viewer"]


class WorkspaceCreated(BaseModel):
    organization_id: UUID


class Profile(BaseModel):
    display_name: str | None


class Member(BaseModel):
    user_id: UUID
    role: Literal["owner", "admin", "analyst", "viewer"]
    active: bool


def account_connection(
    request: Request, token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Iterator[tuple[Connection, UUID]]:
    if token is None:
        raise ApiError(401, "unauthorized", "Authentication is required.", {"WWW-Authenticate": "Bearer"})
    actor = request.app.state.tokens.verify(token.credentials)
    pool = request.app.state.runtime.pool
    if pool is None:
        raise ApiError(503, "database_unavailable", "The database is unavailable.")
    try:
        with pool.connection() as connection:
            set_subject(connection, actor)
            yield connection, actor
    except InsufficientPrivilege:
        raise ApiError(403, "forbidden", "Workspace permissions do not permit this operation.") from None
    except CheckViolation:
        raise ApiError(409, "conflict", "The requested account change could not be applied.") from None
    except (Error, PoolTimeout):
        raise ApiError(503, "database_unavailable", "The account operation did not complete.") from None


Account = Annotated[tuple[Connection, UUID], Depends(account_connection, scope="function")]


@router.get("/account/workspaces", response_model=list[WorkspaceSummary])
def workspaces(account: Account):
    connection, actor = account
    return connection.execute(
        """
        select o.id as organization_id, o.name, m.role
        from retainiq.organization_memberships m
        join retainiq.organizations o on o.id=m.organization_id
        where m.user_id=%s and m.active and o.kind='private'
        order by o.name, o.id
        """,
        (actor,),
    ).fetchall()


@router.post("/account/workspaces", status_code=201, response_model=WorkspaceCreated)
def create_workspace(body: WorkspaceName, account: Account):
    connection, _ = account
    return connection.execute(
        "select retainiq_private.create_workspace(%s) as organization_id", (body.name,)
    ).fetchone()


@router.get("/account/profile", response_model=Profile)
def profile(account: Account):
    connection, actor = account
    return connection.execute(
        "select display_name from retainiq.user_profiles where user_id=%s", (actor,)
    ).fetchone() or {"display_name": None}


@router.patch("/account/profile", response_model=Profile)
def update_profile(body: ProfileName, account: Account):
    connection, _ = account
    return connection.execute(
        "select retainiq_private.update_profile(%s) as display_name", (body.name,)
    ).fetchone()


@router.patch("/account/workspaces/{workspace}", status_code=204)
def rename_workspace(workspace: UUID, body: WorkspaceName, account: Account):
    connection, _ = account
    connection.execute("select retainiq_private.rename_workspace(%s,%s)", (workspace, body.name))


@router.get("/account/workspaces/{workspace}/members", response_model=list[Member])
def members(workspace: UUID, account: Account):
    connection, _ = account
    allowed = connection.execute(
        """
        select true from retainiq.organizations
        where id=%s and kind='private'
          and retainiq_private.member_of(id, array['owner','admin'])
        """,
        (workspace,),
    ).fetchone()
    if not allowed:
        raise ApiError(403, "forbidden", "Workspace permissions do not permit this operation.")
    return connection.execute(
        """
        select user_id, role, active from retainiq.organization_memberships
        where organization_id=%s order by role, user_id
        """,
        (workspace,),
    ).fetchall()


@router.patch("/account/workspaces/{workspace}/members/{member}", status_code=204)
def update_member(workspace: UUID, member: UUID, body: MemberUpdate, account: Account):
    connection, _ = account
    connection.execute(
        "select retainiq_private.change_workspace_member(%s,%s,%s,%s)",
        (workspace, member, body.role, body.active),
    )


class InviteInput(Input):
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+$")]
    role: Literal["admin", "analyst", "viewer"]


class InviteAccept(Input):
    token: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{43}$")]


class InviteCreated(BaseModel):
    token: str
    expires_at: datetime


@router.post("/account/workspaces/{workspace}/invitations", status_code=201, response_model=InviteCreated)
def issue_invitation(workspace: UUID, body: InviteInput, account: Account):
    connection, _ = account
    token = token_urlsafe(32)
    result = connection.execute(
        "select retainiq_private.issue_invite(%s,%s,%s,%s) as expires_at",
        (workspace, body.email, body.role, sha256(token.encode()).hexdigest()),
    ).fetchone()
    return {**result, "token": token}


@router.post("/account/invitations/accept", response_model=WorkspaceCreated)
def accept_invitation(body: InviteAccept, account: Account):
    connection, _ = account
    return connection.execute(
        "select retainiq_private.accept_invite(%s) as organization_id",
        (sha256(body.token.encode()).hexdigest(),),
    ).fetchone()


class RetentionDefaults(Input):
    budget: float = Field(default=500, ge=0, le=1e12, allow_inf_nan=False)
    capacity: int = Field(default=40, strict=True, ge=0, le=1000)
    cost: float = Field(default=12, ge=0, le=1e12, allow_inf_nan=False)
    effect: int = Field(default=15, strict=True, ge=0, le=100)
    months: int = Field(default=6, strict=True, ge=1, le=120)
    min_risk: int = Field(default=30, strict=True, ge=0, le=100)


@router.get("/account/workspaces/{workspace}/retention-defaults", response_model=RetentionDefaults)
def retention_defaults(workspace: UUID, account: Account):
    connection, _ = account
    if not connection.execute(
        "select true from retainiq.organizations where id=%s and kind='private'", (workspace,),
    ).fetchone():
        raise ApiError(403, "forbidden", "Workspace permissions do not permit this operation.")
    return connection.execute(
        "select budget,capacity,cost,effect,months,min_risk from retainiq.workspace_retention_defaults where organization_id=%s",
        (workspace,),
    ).fetchone() or RetentionDefaults()


@router.patch("/account/workspaces/{workspace}/retention-defaults", status_code=204)
def save_retention_defaults(workspace: UUID, body: RetentionDefaults, account: Account):
    connection, _ = account
    connection.execute(
        "select retainiq_private.save_retention_defaults(%s,%s::numeric,%s,%s::numeric,%s,%s,%s)",
        (workspace, body.budget, body.capacity, body.cost, body.effect, body.months, body.min_risk),
    )


class Privacy(Input):
    allow_copilot_history: Annotated[bool, Field(strict=True)]


@router.patch("/account/privacy", status_code=204)
def update_privacy(body: Privacy, account: Account):
    connection, actor = account
    changed = connection.execute(
        "update retainiq.user_profiles set allow_copilot_history=%s where user_id=%s",
        (body.allow_copilot_history, actor),
    )
    if not changed.rowcount:
        raise ApiError(409, "profile_required", "Save your profile before changing privacy settings.")


class DatasetPreference(Input):
    preferred_import_id: UUID | None


@router.get("/account/workspaces/{workspace}/dataset-preference", response_model=DatasetPreference)
def dataset_preference(workspace: UUID, account: Account):
    connection, _ = account
    if not connection.execute(
        "select true from retainiq.organizations where id=%s and kind='private'", (workspace,),
    ).fetchone():
        raise ApiError(403, "forbidden", "Workspace permissions do not permit this operation.")
    return connection.execute(
        "select preferred_import_id from retainiq.workspace_dataset_preferences where organization_id=%s",
        (workspace,),
    ).fetchone() or {"preferred_import_id": None}


@router.patch("/account/workspaces/{workspace}/dataset-preference", status_code=204)
def save_dataset_preference(workspace: UUID, body: DatasetPreference, account: Account):
    connection, _ = account
    connection.execute("select retainiq_private.set_preferred_import(%s,%s)", (workspace, body.preferred_import_id))
