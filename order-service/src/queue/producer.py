import boto3
import os

class Producer:
    def __init__(self):
        self.connection = self._get_connection_broker()

    def _get_connection_broker(self):
        pass    

    def publish_message(self, message):
        pass