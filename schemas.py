from pydantic import BaseModel, EmailStr, Field
from datetime import date

class RegisterForm(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^\w+$")
    email: EmailStr = Field(max_length=100)
    password: str = Field(min_length=8, max_length=128)
    confirm: str = Field(max_length=128)

class LoginForm(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)

class BookingForm(BaseModel):
    computer_id: int = Field(gt=0, le=2147483647)
    day: date
    hour: int = Field(ge=10, le=23)
    hours: int = Field(ge=1, le=14)
    shown_price: int | None = Field(default=None, gt=0)

class ComputerForm(BaseModel):
    model_config = {"str_strip_whitespace": True}

    number: int = Field(gt=0, le=9999)
    cpu: str = Field(min_length=1, max_length=100)
    gpu: str = Field(min_length=1, max_length=100)
    ram: int = Field(gt=0, le=4096)
    monitor_hz: int = Field(gt=0, le=2000)
    tariff_id: int = Field(gt=0, le=2147483647)
    is_active: bool
