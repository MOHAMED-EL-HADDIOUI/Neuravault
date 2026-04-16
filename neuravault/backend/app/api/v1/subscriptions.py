from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
import stripe

from ...core.database import get_db
from ...core.config import settings
from ...models.user import User, PlanType
from ...api.v1.auth import get_current_user

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

stripe.api_key = settings.STRIPE_SECRET_KEY or ""

PRICES = {
    "free": None,
    "pro": settings.STRIPE_PRO_PRICE_ID or "price_pro",
    "team": settings.STRIPE_TEAM_PRICE_ID or "price_team",
}

FEATURES = {
    "free": {
        "vaults": 2,
        "documents": 100,
        "storage_mb": 500,
        "api_requests_per_min": 60,
        "team_members": 1,
        "features": ["Semantic Search", "RAG Chat", "Knowledge Graph"],
    },
    "pro": {
        "vaults": 10,
        "documents": 10000,
        "storage_mb": 10000,
        "api_requests_per_min": 300,
        "team_members": 1,
        "features": [
            "Everything in Free",
            "YouTube Ingestion",
            "Auto-Tagging",
            "Contradiction Detection",
            "Priority Support",
        ],
    },
    "team": {
        "vaults": -1,  # Unlimited
        "documents": -1,
        "storage_mb": 100000,
        "api_requests_per_min": 1000,
        "team_members": 20,
        "features": [
            "Everything in Pro",
            "Unlimited Vaults",
            "Team Collaboration",
            "Role-Based Access",
            "Shared Knowledge Graphs",
            "Dedicated Support",
        ],
    },
}


class SubscriptionResponse(BaseModel):
    plan: str
    status: str
    features: dict
    limits: dict


class CheckoutSession(BaseModel):
    price_id: str
    success_url: str
    cancel_url: str


@router.get("/plans")
async def get_plans():
    """Get available subscription plans."""
    return {
        "plans": [
            {
                "id": "free",
                "name": "Free",
                "price": 0,
                "interval": "month",
                "features": FEATURES["free"]["features"],
                "limits": {
                    "vaults": FEATURES["free"]["vaults"],
                    "documents": FEATURES["free"]["documents"],
                    "storage_mb": FEATURES["free"]["storage_mb"],
                },
            },
            {
                "id": "pro",
                "name": "Pro",
                "price": 29,
                "interval": "month",
                "features": FEATURES["pro"]["features"],
                "limits": {
                    "vaults": FEATURES["pro"]["vaults"],
                    "documents": FEATURES["pro"]["documents"],
                    "storage_mb": FEATURES["pro"]["storage_mb"],
                },
            },
            {
                "id": "team",
                "name": "Team",
                "price": 99,
                "interval": "month",
                "features": FEATURES["team"]["features"],
                "limits": {
                    "vaults": FEATURES["team"]["vaults"],
                    "documents": FEATURES["team"]["documents"],
                    "storage_mb": FEATURES["team"]["storage_mb"],
                },
            },
        ]
    }


@router.get("/current")
async def get_current_subscription(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Get current user's subscription info."""
    plan = (
        current_user.plan.value
        if hasattr(current_user.plan, "value")
        else str(current_user.plan)
    )

    return SubscriptionResponse(
        plan=plan,
        status="active",
        features=FEATURES.get(plan, FEATURES["free"]),
        limits={
            "vaults": FEATURES.get(plan, FEATURES["free"])["vaults"],
            "documents": FEATURES.get(plan, FEATURES["free"])["documents"],
            "storage_mb": FEATURES.get(plan, FEATURES["free"])["storage_mb"],
        },
    )


@router.post("/checkout")
async def create_checkout_session(
    checkout_data: CheckoutSession,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a Stripe checkout session for subscription."""
    if not stripe.api_key:
        raise HTTPException(status_code=503, detail="Payment system not configured")

    try:
        session = stripe.checkout.Session.create(
            customer_email=current_user.email,
            line_items=[
                {
                    "price": checkout_data.price_id,
                    "quantity": 1,
                }
            ],
            mode="subscription",
            success_url=checkout_data.success_url,
            cancel_url=checkout_data.cancel_url,
            metadata={
                "user_id": str(current_user.id),
                "price_id": checkout_data.price_id,
            },
        )

        return {"checkout_url": session.url}

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    """Handle Stripe webhooks."""
    if not stripe.api_key or not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Webhook not configured")

    payload = await request.body()
    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=stripe_signature,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    event_type = event.get("type")
    data = event.get("data", {}).get("object", {})

    if event_type == "checkout.session.completed":
        user_id = data.get("metadata", {}).get("user_id")
        if user_id:
            user = db.query(User).filter(User.id == UUID(user_id)).first()
            if user:
                price_id = data.get("metadata", {}).get("price_id", "")
                plan = (
                    "pro"
                    if price_id == PRICES["pro"]
                    else "team" if price_id == PRICES["team"] else "free"
                )
                user.plan = PlanType[plan.upper()]
                user.stripe_customer_id = data.get("customer")
                user.stripe_subscription_id = data.get("subscription")
                db.commit()

    elif event_type == "customer.subscription.deleted":
        customer_id = data.get("customer")
        user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
        if user:
            user.plan = PlanType.FREE
            user.stripe_subscription_id = None
            db.commit()

    return {"received": True}


@router.post("/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Cancel the current subscription."""
    if not stripe.api_key:
        raise HTTPException(status_code=503, detail="Payment system not configured")

    if (
        not hasattr(current_user, "stripe_subscription_id")
        or not current_user.stripe_subscription_id
    ):
        raise HTTPException(status_code=400, detail="No active subscription")

    try:
        stripe.Subscription.cancel(current_user.stripe_subscription_id)
        current_user.plan = PlanType.FREE
        db.commit()
        return {"message": "Subscription cancelled successfully"}

    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))


def check_plan_limits(user: User, feature: str, current_count: int) -> bool:
    """
    Check if user is within their plan limits.
    Returns True if within limits, False if exceeded.
    """
    plan = user.plan.value if hasattr(user.plan, "value") else str(user.plan)
    limits = FEATURES.get(plan, FEATURES["free"])

    feature_map = {
        "vaults": "vaults",
        "documents": "documents",
        "storage": "storage_mb",
        "team_members": "team_members",
    }

    limit = limits.get(feature_map.get(feature, feature), -1)

    if limit == -1:  # Unlimited
        return True

    return current_count < limit
