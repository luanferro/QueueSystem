from api.models.order import Order
from messaging.producer import Producer
from sqlalchemy import select
from sqlalchemy.orm import Session
from api.schemas.order_schema import OrderCreate
from shared.config.sqs_client import SqsClient
import os
import logging

logger = logging.getLogger(__name__)

class OrderService():

    def __init__(self, sqs_client: SqsClient):

        BASE_URL = os.getenv("BASE_URL", "http://localhost:4566")
        ACCOUNT_ID = os.getenv("ACCOUNT_ID")
        PROFILE = os.getenv("PROFILE")
        QUEUE_NAME = os.getenv("QUEUE_NAME")
        SQS_QUEUE_URL = f"{BASE_URL}/{ACCOUNT_ID}/{PROFILE}-{QUEUE_NAME}"

        self.producer = Producer(
            sqs_client, 
            SQS_QUEUE_URL
        )

    
    def create_order(self, db: Session, order_data: OrderCreate):

        new_order = Order(**order_data.model_dump())
        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        try:   

            payload_email = {
                "to": new_order.email,
                "subject": "Confirmação de Pedido",
                "body": f"Olá {new_order.nome_cliente}, seu pedido de {new_order.nome_produto} no valor de R${new_order.valor_total} foi recebido e está sendo processado."
            }

            payload_nfe = {
                "order_id": new_order.id,
                "items": [new_order.nome_produto],
                "total": new_order.valor_total
            }

            payload_stock = {
                "product_id": new_order.product_id,
                "action": "decrease",
                "quantity": 1
            }

            response_job_email = self.producer.publish_order("enviarEmail", payload_email)
            response_job_nfe = self.producer.publish_order("EmitirNfe", payload_nfe)
            response_job_stock = self.producer.publish_order("AtualizarEstoque", payload_stock)

            responses = [response_job_email, response_job_nfe, response_job_stock]
            if any(r.get("ResponseMetadata", {}).get("HTTPStatusCode") != 200 for r in responses):
                raise Exception("Falha ao publicar uma ou mais mensagens na fila")
            
        except Exception as e:
            logger.exception("Erro ao publicar: %s", e)
            raise
            
        return new_order

