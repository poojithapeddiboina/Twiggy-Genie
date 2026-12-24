from pydantic import BaseModel, EmailStr, Field
from typing import Literal

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

class ProfileIn(BaseModel):
    diet: Diet = "veg"
    allergens: list[str] = []
    city: str = Field(min_length=2, max_length=80)
    budget: int = Field(default=500, ge=1, le=100000)

class SignupIn(ProfileIn):
    email: EmailStr
    password: str = Field(min_length=8)
    address: str | None = None

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"

class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: int

    model_config = {"from_attributes": True}

class DishOut(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float

    model_config = {"from_attributes": True}

class AddCartIn(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)
