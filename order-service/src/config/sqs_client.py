import boto3
import os
from config.broker_client import BrokerClient

class SqsClient(BrokerClient):
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        self.connect()
        self._initialized = True


    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_client(self):
        return self._client
    
    def connect(self):
        self._client = boto3.client(
                "sqs",
                endpoint_url=os.getenv("SQS_ENDPOINT"),
                region_name=os.getenv("SQS_REGION"),
                aws_access_key_id=os.getenv("AWS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_KEY")
            )
    
    def publish_message(self, queue_url, message):
        return self._client.send_message(
            QueueUrl=queue_url,
            MessageBody=message
        )

    def delete_message(self, queue_url, message_id):
        return self._client.delete_message(
            QueueUrl=queue_url,
            ReceiptHandle=message_id
        )
    
    
    
    
    
