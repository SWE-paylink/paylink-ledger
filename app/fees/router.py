"""Admin API for changing fee, promotion and payment-limit configuration at runtime."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.deps import get_db
from app.fees.models import FeeRule
from app.fees.schemas import (
    FeeRuleInput,
    FeeRuleResponse,
    LimitPolicyInput,
    LimitPolicyResponse,
    PromotionInput,
    PromotionResponse,
    PromotionUpdateInput,
)
from app.fees.service import (
    ConfigurationNotFoundError,
    FeeConfigurationService,
)

router = APIRouter(prefix="/api/admin", tags=["fees and limits administration"])


def _translate_error(exc: Exception) -> None:
    if isinstance(exc, ConfigurationNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from None
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from None


@router.get("/fees/rules", response_model=list[FeeRuleResponse])
def list_fee_rules(db: Session = Depends(get_db)):
    return FeeConfigurationService(db).list_fee_rules()


@router.post(
    "/fees/rules",
    response_model=FeeRuleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_fee_rule(body: FeeRuleInput, db: Session = Depends(get_db)):
    try:
        values = body.model_dump(exclude={"actor_id", "reason"})
        return FeeConfigurationService(db).create_fee_rule(
            **values,
            actor_id=body.actor_id,
            reason=body.reason,
        )
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)


@router.put("/fees/rules/{fee_rule_id}", response_model=FeeRuleResponse)
def update_fee_rule(
    fee_rule_id: uuid.UUID,
    body: FeeRuleInput,
    db: Session = Depends(get_db),
):
    try:
        values = body.model_dump(exclude={"service_id", "actor_id", "reason"})
        rule = db.get(FeeRule, fee_rule_id)
        if rule is None:
            raise ConfigurationNotFoundError(f"Fee rule not found: {fee_rule_id}")
        return FeeConfigurationService(db).update_fee_rule(
            fee_rule_id,
            **values,
            actor_id=body.actor_id,
            reason=body.reason,
        )
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)


@router.get("/fees/promotions", response_model=list[PromotionResponse])
def list_promotions(db: Session = Depends(get_db)):
    return FeeConfigurationService(db).list_promotions()


@router.post(
    "/fees/promotions",
    response_model=PromotionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_promotion(body: PromotionInput, db: Session = Depends(get_db)):
    try:
        return FeeConfigurationService(db).create_promotion(**body.model_dump())
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)


@router.put("/fees/promotions/{promotion_id}", response_model=PromotionResponse)
def update_promotion(
    promotion_id: uuid.UUID,
    body: PromotionUpdateInput,
    db: Session = Depends(get_db),
):
    try:
        return FeeConfigurationService(db).update_promotion(
            **body.model_dump(), promotion_id=promotion_id
        )
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)


@router.get("/limits/policies", response_model=list[LimitPolicyResponse])
def list_limit_policies(db: Session = Depends(get_db)):
    return FeeConfigurationService(db).list_limit_policies()


@router.post(
    "/limits/policies",
    response_model=LimitPolicyResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_limit_policy(body: LimitPolicyInput, db: Session = Depends(get_db)):
    try:
        return FeeConfigurationService(db).create_limit_policy(**body.model_dump())
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)


@router.put("/limits/policies/{policy_id}", response_model=LimitPolicyResponse)
def update_limit_policy(
    policy_id: uuid.UUID,
    body: LimitPolicyInput,
    db: Session = Depends(get_db),
):
    try:
        values = body.model_dump(exclude={"actor_id", "reason"})
        return FeeConfigurationService(db).update_limit_policy(
            policy_id,
            **values,
            actor_id=body.actor_id,
            reason=body.reason,
        )
    except (ValueError, TypeError, ConfigurationNotFoundError) as exc:
        _translate_error(exc)
