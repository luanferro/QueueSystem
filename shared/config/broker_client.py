from abc import ABC, abstractmethod

class BrokerClient(ABC):
    
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def publish_message(self, queue_url: str, message: dict) -> dict:
        pass

    @abstractmethod
    def delete_message(self, queue_url:str, message_id: str) -> dict:
        pass