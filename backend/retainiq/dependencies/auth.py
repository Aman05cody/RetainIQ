"""Supabase asymmetric access token verification and request-scoped tenant authorization."""

from collections.abc import Iterator
from dataclasses import dataclass
from urllib.parse import urlsplit
from uuid import UUID

import jwt
from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg import Error
from psycopg_pool import PoolTimeout

from retainiq.api.errors import ApiError
from retainiq.repositories.store import Store, set_subject

bearer = HTTPBearer(auto_error=False)
WRITERS = frozenset({"owner", "admin", "analyst"})


class SupabaseTokens:
    def __init__(self, settings):
        self.issuer = (
            f"{str(settings.supabase_url).rstrip('/')}/auth/v1"
            if settings.supabase_url
            else None
        )
        self.audience = settings.jwt_audience
        self.jwks = None
        if self.issuer:
            url = urlsplit(self.issuer)
            if (
                url.username
                or url.password
                or url.query
                or url.fragment
                or url.path != "/auth/v1"
            ):
                raise ValueError("Set SUPABASE_URL to the provider origin.")
            if not (
                url.scheme == "https"
                or (
                    settings.app_env in {"development", "test"}
                    and url.hostname in {"localhost", "127.0.0.1", "::1"}
                )
            ):
                raise ValueError("Supabase JWKS requires HTTPS outside local testing.")
            self.jwks = jwt.PyJWKClient(
                f"{self.issuer}/.well-known/jwks.json", lifespan=300, timeout=3
            )

    def verify(self, token):
        if self.jwks is None:
            raise ApiError(
                503, "auth_unavailable", "Token verification is unavailable."
            )
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") not in ("ES256", "RS256") or not isinstance(
                header.get("kid"), str
            ):
                raise jwt.InvalidTokenError("Unsupported signature")
            key = self.jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=[header["alg"]],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
            if claims.get("role") != "authenticated":
                raise jwt.InvalidTokenError("Expected user access token")
            return UUID(claims["sub"])
        except jwt.PyJWKClientConnectionError:
            raise ApiError(
                503,
                "auth_unavailable",
                "Access-token verification is temporarily unavailable.",
            ) from None
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise ApiError(
                401,
                "invalid_token",
                "A valid user access token is required.",
                {"WWW-Authenticate": "Bearer"},
            ) from None


@dataclass(frozen=True)
class Scope:
    actor: UUID
    org: UUID
    role: str
    demo: bool
    kind: str
    store: Store
    runtime: object

    def writable(self, *, admin=False):
        if (
            self.demo
            or self.kind != "private"
            or self.role not in ({"owner", "admin"} if admin else WRITERS)
        ):
            raise ApiError(
                403,
                "forbidden",
                "This operation requires an authorized private-workspace role.",
            )
        return self


def mark_demo(request: Request):
    request.state.public_demo = True


def get_scope(
    request: Request,
    token: HTTPAuthorizationCredentials | None = Depends(bearer),
    organization: UUID | None = Header(default=None, alias="X-Organization-ID"),
) -> Iterator[Scope]:
    runtime = request.app.state.runtime
    demo = getattr(request.state, "public_demo", False)
    if demo:
        settings = runtime.settings
        actor, org = settings.demo_actor_id, settings.demo_org_id
        if not (actor and org and settings.demo_run_id):
            raise ApiError(
                503,
                "demo_unavailable",
                "The public benchmark workspace is unavailable.",
            )
    else:
        if not token:
            raise ApiError(
                401,
                "unauthorized",
                "Authentication is required.",
                {"WWW-Authenticate": "Bearer"},
            )
        actor = request.app.state.tokens.verify(token.credentials)
        if not organization:
            raise ApiError(
                400,
                "workspace_required",
                "Set X-Organization-ID to an active organization.",
            )
        org = organization
    if not runtime.pool:
        raise ApiError(503, "database_unavailable", "The database is unavailable.")
    try:
        with runtime.pool.connection() as connection:
            set_subject(connection, actor)
            store = Store(connection, org, runtime.settings)
            membership = store.membership(actor)
            if (
                membership is None
                or membership["kind"] != ("demo" if demo else "private")
                or (demo and membership["role"] != "viewer")
            ):
                raise ApiError(
                    403,
                    "forbidden",
                    "This workspace is unavailable to the current identity.",
                )
            if demo and not store.cohort(demo=True, required=False):
                raise ApiError(
                    503, "demo_unavailable", "The public benchmark run is unavailable."
                )
            request.state.organization_ref = str(org)
            yield Scope(
                actor, org, membership["role"], demo, membership["kind"], store, runtime
            )
    except (Error, PoolTimeout) as error:
        from psycopg.errors import (
            CheckViolation,
            ForeignKeyViolation,
            InsufficientPrivilege,
            UniqueViolation,
        )

        runtime.stats.event("database_failure")
        if isinstance(error, InsufficientPrivilege):
            raise ApiError(
                403, "forbidden", "Permission denied for this operation."
            ) from None
        if isinstance(error, (CheckViolation, ForeignKeyViolation, UniqueViolation)):
            raise ApiError(
                409,
                "conflict",
                "The requested state conflicts with an existing record.",
            ) from None
        raise ApiError(
            503, "database_unavailable", "The database operation did not complete."
        ) from None
