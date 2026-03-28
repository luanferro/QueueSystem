from pydantic import BaseModel, ConfigDict, EmailStr

class Orderbase(BaseModel):
    nome_produto: str
    nome_cliente: str
    email: EmailStr
    valor_total: float

class OrderCreate(Orderbase):
    pass

class OrderResponse(OrderCreate):
    id: str

    model_config = ConfigDict(from_attributes=True)



