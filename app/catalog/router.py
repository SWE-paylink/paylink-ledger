import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.catalog import schemas
from app.catalog.service import (
    AmountOutOfRangeError,
    BillerNotFoundError,
    CatalogService,
    DuplicateNameError,
    InvalidAmountRangeError,
    InvalidStateError,
    ServiceNotFoundError,
)
from app.deps import get_db

router = APIRouter(prefix="/api", tags=["biller-catalog"])


def _run(action):
    """Translate domain errors into HTTP errors."""
    try:
        return action()
    except BillerNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Biller not found") from None
    except ServiceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found") from None
    except (DuplicateNameError, InvalidStateError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    except (InvalidAmountRangeError, AmountOutOfRangeError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None


# ---------------------------------------------------------------- customers (FR-7)
@router.get("/billers", response_model=list[schemas.BillerResponse])
def list_billers(db: Session = Depends(get_db)):
    return CatalogService(db).list_billers()


@router.get("/billers/{biller_id}/services", response_model=list[schemas.ServiceResponse])
def list_services(biller_id: uuid.UUID, db: Session = Depends(get_db)):
    return _run(lambda: CatalogService(db).list_services(biller_id))


@router.get("/services/{service_id}/fields", response_model=list[schemas.FieldResponse])
def get_fields(service_id: uuid.UUID, db: Session = Depends(get_db)):
    return _run(lambda: CatalogService(db).get_fields(service_id))


# ------------------------------------------------------------------- admin (FR-6)
@router.post(
    "/admin/billers", response_model=schemas.BillerResponse, status_code=status.HTTP_201_CREATED
)
def create_biller(body: schemas.BillerCreate, db: Session = Depends(get_db)):
    return _run(lambda: CatalogService(db).create_biller(body.name, body.actor_id))


@router.put("/admin/billers/{biller_id}", response_model=schemas.BillerResponse)
def update_biller(biller_id: uuid.UUID, body: schemas.BillerUpdate, db: Session = Depends(get_db)):
    return _run(
        lambda: CatalogService(db).update_biller(
            biller_id, body.actor_id, name=body.name, status=body.status
        )
    )


@router.patch("/admin/billers/{biller_id}/disable", response_model=schemas.BillerResponse)
def disable_biller(biller_id: uuid.UUID, body: schemas.DisableRequest, db: Session = Depends(get_db)):
    return _run(lambda: CatalogService(db).disable_biller(biller_id, body.actor_id, body.reason))


@router.post(
    "/admin/services", response_model=schemas.ServiceResponse, status_code=status.HTTP_201_CREATED
)
def create_service(body: schemas.ServiceCreate, db: Session = Depends(get_db)):
    return _run(
        lambda: CatalogService(db).create_service(
            body.biller_id,
            body.name,
            body.min_amount,
            body.max_amount,
            [f.model_dump() for f in body.fields],
            body.actor_id,
        )
    )


@router.put("/admin/services/{service_id}", response_model=schemas.ServiceResponse)
def update_service(service_id: uuid.UUID, body: schemas.ServiceUpdate, db: Session = Depends(get_db)):
    return _run(
        lambda: CatalogService(db).update_service(
            service_id,
            body.actor_id,
            name=body.name,
            min_amount=body.min_amount,
            max_amount=body.max_amount,
        )
    )


@router.patch("/admin/services/{service_id}/disable", response_model=schemas.ServiceResponse)
def disable_service(service_id: uuid.UUID, body: schemas.DisableRequest, db: Session = Depends(get_db)):
    return _run(lambda: CatalogService(db).disable_service(service_id, body.actor_id, body.reason))
