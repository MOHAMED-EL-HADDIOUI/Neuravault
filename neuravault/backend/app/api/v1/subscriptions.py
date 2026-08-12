from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
import stripe
import logging
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.core.database import get_db
from app.core.config import settings
from app.core.redis_rate_limit import check_rate_limit
from app.models.user import User, PlanType
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])
logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_SECRET_KEY or ""

_WEBHOOK_RATE_LIMIT = 100  # requests per IP
_WEBHOOK_RATE_WINDOW = 60  # 1 minute
_WEBHOOK_MAX_PAYLOAD_SIZE = 1024 * 1024  # 1MB


def webhook_rate_limit(func):
    """Rate limit webhook endpoint by IP to prevent DoS."""
    async def wrapper(request: Request, *args, **kwargs):
        client_ip = request.client.host if request.client else "unknown"
        is_limited, retry_after, _ = check_rate_limit(
            identifier=client_ip,
            max_requests=_WEBHOOK_RATE_LIMIT,
            window_seconds=_WEBHOOK_RATE_WINDOW,
            key_prefix="rate_limit:stripe:webhook",
        )

        if is_limited:
            logger.warning(
                f"Webhook rate limit exceeded for IP: {client_ip}"
            )
            raise HTTPException(
                status_code=429,
                detail="Too many webhook requests. Please try again later.",
                headers={"Retry-After": str(retry_after or _WEBHOOK_RATE_WINDOW)},
            )

        return await func(request, *args, **kwargs)
    return wrapper

PRICES = {
    "free": None,
    "pro": settings.STRIPE_PRO_PRICE_ID or None,
    "team": settings.STRIPE_TEAM_PRICE_ID or None,
}

_ALLOWED_CHECKOUT_PLANS = {"pro", "team"}
_DEFAULT_BILLING_RETURN_PATH = "/settings"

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
    plan: str
    return_path: Optional[str] = _DEFAULT_BILLING_RETURN_PATH


class BillingPortalRequest(BaseModel):
    return_path: Optional[str] = _DEFAULT_BILLING_RETURN_PATH


def _normalize_plan(plan: str) -> str:
    normalized = (plan or "").strip().lower()
    if normalized not in _ALLOWED_CHECKOUT_PLANS:
        raise HTTPException(status_code=400, detail="Invalid subscription plan")

    if not PRICES.get(normalized):
        raise HTTPException(
            status_code=503,
            detail=f"{normalized.capitalize()} plan is not configured",
        )

    return normalized


def _build_frontend_url(path: Optional[str], *, checkout_status: Optional[str] = None) -> str:
    base_url = (settings.FRONTEND_URL or "").strip()
    parsed_base = urlparse(base_url)
    if parsed_base.scheme not in {"http", "https"} or not parsed_base.netloc:
        raise HTTPException(status_code=500, detail="Frontend URL is not configured safely")

    normalized_path = (path or _DEFAULT_BILLING_RETURN_PATH).strip() or _DEFAULT_BILLING_RETURN_PATH
    if "://" in normalized_path or normalized_path.startswith("//"):
        raise HTTPException(status_code=400, detail="Return path must be relative")
    if not normalized_path.startswith("/"):
        normalized_path = f"/{normalized_path}"

    query_items = dict(parse_qsl(parsed_base.query, keep_blank_values=True))
    if checkout_status:
        query_items["checkout"] = checkout_status

    return urlunparse(
        parsed_base._replace(
            path=normalized_path,
            params="",
            query=urlencode(query_items),
            fragment="",
        )
    )


def _raise_stripe_api_error(operation: str, exc: Exception) -> None:
    logger.warning(
        "stripe_api_error",
        extra={
            "operation": operation,
            "error_type": type(exc).__name__,
            "error": str(exc),
        },
    )
    raise HTTPException(
        status_code=502,
        detail=f"Unable to {operation}. Please try again later.",
    ) from exc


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
):
    """Create a Stripe checkout session for subscription."""
    if not stripe.api_key:
        raise HTTPException(status_code=503, detail="Payment system not configured")

    plan = _normalize_plan(checkout_data.plan)
    price_id = PRICES[plan]

    try:
        session = stripe.checkout.Session.create(
            customer_email=current_user.email,
            line_items=[
                {
                    "price": price_id,
                    "quantity": 1,
                }
            ],
            mode="subscription",
            success_url=_build_frontend_url(checkout_data.return_path, checkout_status="success"),
            cancel_url=_build_frontend_url(checkout_data.return_path, checkout_status="cancel"),
            metadata={
                "user_id": str(current_user.id),
                "plan": plan,
                "price_id": price_id,
            },
        )

        return {"checkout_url": session.url}

    except stripe.error.StripeError as exc:
        _raise_stripe_api_error("create checkout session", exc)


@router.post("/portal")
async def create_billing_portal_session(
    portal_request: BillingPortalRequest,
    current_user: User = Depends(get_current_user),
):
    """Create a Stripe billing portal session for existing subscribers."""
    if not stripe.api_key:
        raise HTTPException(status_code=503, detail="Payment system not configured")

    if not getattr(current_user, "stripe_customer_id", None):
        raise HTTPException(status_code=400, detail="No billing account is linked to this user")

    try:
        session = stripe.billing_portal.Session.create(
            customer=current_user.stripe_customer_id,
            return_url=_build_frontend_url(portal_request.return_path),
        )
        return {"portal_url": session.url}
    except stripe.error.StripeError as exc:
        _raise_stripe_api_error("open billing portal", exc)


@router.post("/webhook")
@webhook_rate_limit  # ✅ SECURITY: Add rate limiting
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    """
    Handle Stripe webhooks with security hardening.

    Security measures:
    - Rate limiting (100 req/min per IP)
    - Payload size validation (1MB max)
    - Signature verification
    - Failed attempt logging
    """
    if not stripe.api_key or not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Webhook not configured")

    # ✅ SECURITY: Read and validate payload size
    payload = await request.body()
    if len(payload) > _WEBHOOK_MAX_PAYLOAD_SIZE:
        logger.warning(
            f"Webhook payload too large from {request.client.host}: {len(payload)} bytes"
        )
        raise HTTPException(status_code=413, detail="Payload too large")

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=stripe_signature,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except ValueError as e:
        # ✅ SECURITY: Log invalid payloads
        logger.warning(
            f"Invalid webhook payload from {request.client.host}: {str(e)}"
        )
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError as e:
        # ✅ SECURITY: Log signature verification failures
        logger.warning(
            f"Invalid webhook signature from {request.client.host}: {str(e)}"
        )
        raise HTTPException(status_code=400, detail="Invalid signature")

    event_type = event.get("type")
    data = event.get("data", {}).get("object", {})

    if event_type == "checkout.session.completed":
        user_id = data.get("metadata", {}).get("user_id")
        if user_id:
            user = db.query(User).filter(User.id == UUID(user_id)).first()
            if user:
                plan = (data.get("metadata", {}).get("plan") or "").strip().lower()
                if plan not in _ALLOWED_CHECKOUT_PLANS:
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

    except stripe.error.StripeError as exc:
        _raise_stripe_api_error("cancel subscription", exc)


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
