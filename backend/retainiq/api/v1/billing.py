"""Workspace-scoped checkout and one verified, test-only webhook endpoint."""

import re
import time
from typing import Annotated
from uuid import UUID, uuid4

import psycopg
from fastapi import APIRouter, Depends, Header, Request
from starlette.concurrency import run_in_threadpool

from retainiq.api.errors import ApiError
from retainiq.dependencies.auth import Scope, get_scope
from retainiq.services.stripe_test import provider_session, test_configuration, verify_event

router = APIRouter(tags=["Test Billing"])
Workspace = Annotated[Scope, Depends(get_scope, scope="function")]


def owner(scope):
    scope.writable(admin=True)
    if scope.role != "owner":
        raise ApiError(403, "forbidden", "Only workspace owners manage test subscriptions.")
    return scope.runtime.settings


def configured(settings):
    return bool(test_configuration(settings) and settings.billing_database_url and settings.stripe_test_webhook_secret)


def subscription(scope):
    return scope.store.connection.execute(
        """
        select status, customer_id from retainiq.billing_test_subscriptions
        where organization_id=%s
        order by (status in ('active','trialing')) desc, event_created desc, subscription_id
        limit 1
        """,
        (scope.org,),
    ).fetchone()


@router.get("/billing/test")
def status(scope: Workspace):
    settings = owner(scope)
    try:
        enabled = configured(settings)
    except ApiError:
        enabled = False
    # An unavailable Stripe configuration never blocks a normal workspace.
    state = subscription(scope) if enabled else None
    active = bool(state and state["status"] in ("active", "trialing"))
    return {
        "test_mode": True, "configured": enabled, "status": state["status"] if state else "unsubscribed",
        "subscription_entitlement": active, "portal_available": bool(state),
    }


@router.post("/billing/test/checkout")
def checkout(scope: Workspace):
    settings = owner(scope)
    key, price, origin = test_configuration(settings)
    if not configured(settings):
        raise ApiError(503, "test_billing_unavailable", "Test webhook storage is unavailable.")
    state = subscription(scope)
    if state and state["status"] in ("active", "trialing", "past_due", "unpaid", "paused"):
        raise ApiError(409, "subscription_exists", "Manage the existing test subscription in the portal.")
    return {
        "url": provider_session(
            "checkout/sessions", key, {
                "mode": "subscription", "line_items[0][price]": price,
                "line_items[0][quantity]": "1",
                "subscription_data[metadata][retainiq_workspace]": str(scope.org),
                "subscription_data[metadata][retainiq_mode]": "test",
                "success_url": origin + "/workspace/settings?billing=returned",
                "cancel_url": origin + "/workspace/settings?billing=canceled",
            },
            "checkout.stripe.com",
            f"retainiq-test-checkout-{scope.org}-{price}-{int(time.time()) // 900}",
        )
    }


@router.post("/billing/test/portal")
def portal(scope: Workspace):
    settings = owner(scope)
    key, _, origin = test_configuration(settings)
    state = subscription(scope)
    if not state:
        raise ApiError(404, "test_customer_unavailable", "No synchronized test customer exists.")
    return {
        "url": provider_session("billing_portal/sessions", key, {
            "customer": state["customer_id"], "return_url": origin + "/workspace/settings",
        }, "billing.stripe.com", str(uuid4()))
    }


def sync_subscription(dsn, parameters):
    try:
        with psycopg.connect(dsn, connect_timeout=3) as connection:
            connection.execute("set local role retainiq_billing_worker")
            connection.execute("set local statement_timeout = '5s'")
            row = connection.execute(
                "select retainiq_private.sync_stripe_test_subscription(%s,%s,%s,%s,%s,%s)",
                parameters,
            ).fetchone()
        return bool(row and row[0])
    except psycopg.Error:
        raise ApiError(503, "billing_storage_unavailable", "The test webhook could not be recorded.") from None


@router.post("/billing/test/webhook")
async def webhook(
    request: Request,
    signature: Annotated[str | None, Header(alias="Stripe-Signature")] = None,
):
    settings = request.app.state.runtime.settings
    if not settings.stripe_test_webhook_secret or not settings.billing_database_url:
        raise ApiError(503, "test_billing_unavailable", "Stripe test mode is not configured.")
    body = await request.body()
    event = verify_event(body, signature, settings.stripe_test_webhook_secret.get_secret_value())
    if event.get("type") not in {
        "customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted",
    }:
        return {"received": True, "handled": False}
    try:
        sub = event["data"]["object"]
        metadata = sub["metadata"]
        if metadata.get("retainiq_mode") != "test":
            return {"received": True, "handled": False}
        workspace = UUID(metadata["retainiq_workspace"])
        if type(event["created"]) is not int or event["created"] <= 0:
            raise ValueError
        for val, prefix in ((event["id"], "evt"), (sub["id"], "sub"), (sub["customer"], "cus")):
            if not re.fullmatch(prefix + r"_[A-Za-z0-9]{1,100}", val):
                raise ValueError
        state = "canceled" if event["type"].endswith(".deleted") else sub["status"]
        if state not in {"incomplete", "incomplete_expired", "trialing", "active", "past_due", "canceled", "unpaid", "paused"}:
            raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError):
        raise ApiError(422, "invalid_webhook", "The test subscription event is malformed.") from None
    applied = await run_in_threadpool(
        sync_subscription, settings.billing_database_url.get_secret_value(),
        (event["id"], event["created"], sub["id"], workspace, sub["customer"], state),
    )
    return {"received": True, "handled": True, "new_event": applied}
