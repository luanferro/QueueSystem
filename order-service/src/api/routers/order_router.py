from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.schemas.order_schema import OrderCreate, OrderResponse
from db.session import get_db
from api.services.order_service import OrderService
from api.dependencies.order_dependencies import get_order_service


router = APIRouter(
    prefix="/orders",
    tags=["orders"]
)

@router.post("/", response_model=OrderResponse, status_code=202)
def create_order(order: OrderCreate, db: Session = Depends(get_db), order_service: OrderService = Depends(get_order_service)):
    new_order = order_service.create_order(db, order)
    if not new_order:
        raise HTTPException(status_code=400, detail="Erro ao criar pedido. Verifique os dados inseridos")
    return new_order