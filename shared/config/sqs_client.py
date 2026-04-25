import boto3
import os
from shared.config.broker_client import BrokerClient
from mypy_boto3_sqs import SQSClient
from typing import Self
import json
import logging

logger = logging.getLogger(__name__)

class SqsClient(BrokerClient):
    _instance: Self | None = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        
        try:
            self.connect()
        except Exception:
            logger.exception("Erro ao criar client SQS")
            raise

        self._initialized = True


    @classmethod
    def get_instance(cls) -> Self:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_client(self) -> SQSClient:
        return self._client
    
    def connect(self):
        self._client = boto3.client(
                "sqs",
                endpoint_url=os.getenv("SQS_ENDPOINT"),
                region_name=os.getenv("AWS_DEFAULT_REGION"),
                aws_access_key_id=os.getenv("AWS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_KEY")
            )
        
    
    def publish_message(self, queue_url: str, message: dict) -> dict:
        return self._client.send_message(
            QueueUrl=queue_url,
            MessageBody=message
        )

    def delete_message(self, queue_url: str, receipt_handle: str) -> dict:
        return self._client.delete_message(
            QueueUrl=queue_url,
            ReceiptHandle=receipt_handle
        )

    def receive_message(self, queue_url: str, max_number_of_messages: int = 1, wait_time_seconds: int = 20) -> dict:
        return self._client.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=max_number_of_messages,
            WaitTimeSeconds=wait_time_seconds
        )

    def change_message_visibility(self, queue_url: str, receipt_handle: str, visibility_timeout: int = 0) -> dict:
        return self._client.change_message_visibility(
            QueueUrl=queue_url,
            ReceiptHandle=receipt_handle,
            VisibilityTimeout=visibility_timeout
        )

