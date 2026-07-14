from datetime import datetime
import re
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator, model_validator


SEOUL = ZoneInfo("Asia/Seoul")


def korea_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=SEOUL)
    return value.astimezone(SEOUL)


def normalized_phone(value: str) -> str:
    return re.sub(r"\D", "", value)


class SessionDraft(BaseModel):
    title: str = Field(default="Jiu Jitsu Training", min_length=2, max_length=100)
    starts_at: datetime
    ends_at: datetime
    notes: str = Field(default="", max_length=500)

    @field_validator("title", "notes")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("starts_at", "ends_at")
    @classmethod
    def set_korea_timezone(cls, value: datetime) -> datetime:
        return korea_time(value)

    @model_validator(mode="after")
    def end_must_follow_start(self) -> "SessionDraft":
        if self.ends_at <= self.starts_at:
            raise ValueError("Training must end after it starts.")
        return self


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=7, max_length=30)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = normalized_phone(value)
        if not 8 <= len(cleaned) <= 15:
            raise ValueError("Enter a valid phone number.")
        return value.strip()


class SessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=100)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("title", "notes")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else value

    @field_validator("starts_at", "ends_at")
    @classmethod
    def set_optional_korea_timezone(cls, value: datetime | None) -> datetime | None:
        return korea_time(value) if value is not None else value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class AttendanceUpdate(BaseModel):
    attended: bool
