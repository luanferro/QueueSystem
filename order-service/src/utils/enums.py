from enum import Enum

class OrderEnum(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"