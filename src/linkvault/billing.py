"""Stripe subscription billing: create a Checkout session and handle webhooks.

The webhook is the source of truth for a user's plan — Stripe tells us when a
subscription starts or ends, and we update the ``User.plan`` accordingly.
"""

from __future__ import annotations

import stripe
from fastapi import APIRouter, HTTPException, Request, status
from sqlmodel import Session, select

from .config import settings
from .deps import CurrentUser, SessionDep
from .models import User

try:  # exception location moved across stripe versions
    from stripe import SignatureVerificationError
except ImportError:  # pragma: no cover
    from stripe.error import SignatureVerificationError

router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/checkout")
def create_checkout_session(user: CurrentUser) -> dict:
    if not settings.stripe_api_key or not settings.stripe_price_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="billing is not configured"
        )
    stripe.api_key = settings.stripe_api_key
    checkout = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": settings.stripe_price_id, "quantity": 1}],
        success_url=settings.checkout_success_url,
        cancel_url=settings.checkout_cancel_url,
        client_reference_id=str(user.id),
        customer_email=user.email,
    )
    return {"checkout_url": checkout.url}


@router.post("/webhook")
async def stripe_webhook(request: Request, session: SessionDep) -> dict:
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.stripe_webhook_secret
        )
    except (ValueError, SignatureVerificationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="invalid webhook signature"
        ) from exc

    _apply_event(event, session)
    return {"received": True}


def _apply_event(event, session: Session) -> None:
    event_type = event["type"]
    obj = event["data"]["object"]

    if event_type == "checkout.session.completed":
        user_id = obj.get("client_reference_id")
        if user_id:
            user = session.get(User, int(user_id))
            if user:
                user.plan = "pro"
                user.stripe_customer_id = obj.get("customer")
                user.stripe_subscription_id = obj.get("subscription")
                session.add(user)
                session.commit()

    elif event_type == "customer.subscription.deleted":
        subscription_id = obj.get("id")
        user = session.exec(
            select(User).where(User.stripe_subscription_id == subscription_id)
        ).first()
        if user:
            user.plan = "free"
            user.stripe_subscription_id = None
            session.add(user)
            session.commit()
