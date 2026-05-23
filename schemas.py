from pydantic import BaseModel


class ItemBase(BaseModel):
    name: str
    price: float
    category: str


class ItemCreate(ItemBase):
    pass


class ItemInDB(ItemBase):
    id: int

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    name: str
    email: str


class UserCreate(UserBase):
    password: str
    roles: list[str] = ["customer"]


class UserInDB(UserBase):
    id: int
    password: str
    roles: list[str]

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RatingRequest(BaseModel):
    score: int


class CartItem(BaseModel):
    item_id: int
    quantity: int


class CartItemOut(BaseModel):
    item_id: int
    quantity: int


class RatingResponse(BaseModel):
    item_id: int
    average: float
    count: int


class StatsResponse(BaseModel):
    total_items: int
    total_value: float


class MetricsResponse(BaseModel):
    endpoint: str
    count: int
    avg_latency_sec: float
