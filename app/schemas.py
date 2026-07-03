import re
from datetime import date

from pydantic import BaseModel, field_validator

from app.models import Gender

PHONE_RE = re.compile(r"^\+?\d[\d\s\-()]{6,19}$")


class EmployeeFormData(BaseModel):
    last_name: str
    first_name: str
    middle_name: str | None = None
    phone: str | None = None
    birth_date: date
    gender: Gender

    @field_validator("last_name", "first_name")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Поле обязательно для заполнения")
        return v

    @field_validator("middle_name")
    @classmethod
    def strip_middle_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if not v:
            return None
        if not PHONE_RE.match(v):
            raise ValueError("Некорректный формат телефона")
        return v

    @field_validator("birth_date")
    @classmethod
    def birth_date_not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Дата рождения не может быть в будущем")
        return v
