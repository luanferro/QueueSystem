from fastapi import Depends
from api.services.order_service import OrderService
from config.sqs_client import SqsClient

class OrderDependencies():

    def __init__(self, sqs_client: SqsClient):
        self.sqs_client = sqs_client

    def get_order_service() -> OrderService:
        return OrderService()