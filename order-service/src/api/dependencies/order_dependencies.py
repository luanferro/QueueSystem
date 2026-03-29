from api.services.order_service import OrderService
from shared.config.sqs_client import SqsClient

def get_order_service() -> OrderService:
    sqs_client = SqsClient.get_instance()
    return OrderService(sqs_client)