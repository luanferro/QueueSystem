from api.models.order import Order
from messaging.producer import Producer
from sqlalchemy import select
from sqlalchemy.orm import Session
from api.schemas.order_schema import OrderCreate
from config.sqs_client import SqsClient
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
            sqs_client.get_instance(), 
            SQS_QUEUE_URL
        )

    
    def create_order(self, db: Session, order_data: OrderCreate):

        new_order = Order(**order_data.model_dump())
        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        try:
            response = self.producer.publish_order("confirmed_order", order_data.model_dump())

            if response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 200:
                raise Exception("Falha ao publicar na fila")
            
        except Exception as e:
            logger.exception("Erro ao publicar: %s", e)
            raise
            
        return new_order

