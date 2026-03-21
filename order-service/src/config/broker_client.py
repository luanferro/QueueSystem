from abc import ABC, abstractmethod

class BrokerClient(ABC):
    
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def publish_message(self, queue_url, message):
        pass

    @abstractmethod
    def delete_message(self, queue_url, message_id):
        pass