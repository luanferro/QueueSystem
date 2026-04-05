from abc import ABC, abstractmethod

class BrokerClient(ABC):
    
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def publish_message(self, queue_url: str, message: dict) -> dict:
        pass

    @abstractmethod
    def delete_message(self, queue_url: str, receipt_handle: str) -> dict:
        pass

    @abstractmethod
    def receive_message(self, queue_url: str, max_number_of_messages: int = 1, wait_time_seconds: int = 20) -> dict:
        pass

    @abstractmethod
    def change_message_visibility(self, queue_url: str, receipt_handle: str, visibility_timeout: int = 0) -> dict:
        pass