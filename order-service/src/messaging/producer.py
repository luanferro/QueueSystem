from shared.config.broker_client import BrokerClient
import uuid
import json

class Producer:
    def __init__(self, broker_client: BrokerClient, queue_url: str):
        self.broker = broker_client
        self.queue_url = queue_url

    def publish_order(self, job_name: str, data: dict) -> dict:
        message = {
            "id": str(uuid.uuid4()),
            "jobName": job_name,
            "metadata": data
        }

        response = self.broker.publish_message(self.queue_url, json.dumps(message))

        return response
        