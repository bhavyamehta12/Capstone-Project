"""Explicit client commands."""

from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
OptionalName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
] | None
OptionalText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
] | None
Password = Annotated[SecretStr, Field(min_length=10, max_length=128)]
Role = Literal["ADMIN", "IT_SUPPORT", "EMPLOYEE"]


class Credentials(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)


class Register(Input):
    name: Name
    email: EmailStr
    password: Password


class CreateUser(Register):
    role: Role
    department: Name = "General"
    job_title: Name = "Staff"
    phone: OptionalName = None
    location: OptionalName = None
    joined_date: date | None = None


class Change(Input):
    version: int = Field(gt=0)


class EditUser(Change):
    role: Role
    name: Name
    active: bool


class AdminResetPassword(Change):
    password: Password | None = None
    reason: Text


class Profile(Change):
    name: Name
    phone: OptionalName = None
    location: OptionalName = None


class EmployeeUpdate(Input):
    department: Name
    job_title: Name
    phone: OptionalName = None
    location: OptionalName = None
    joined_date: date | None = None


class NewPassword(Input):
    current_password: SecretStr
    password: Password


class SettingsUpdate(Input):
    SLA_CRITICAL: int = Field(gt=0, le=8760)
    SLA_HIGH: int = Field(gt=0, le=8760)
    SLA_MEDIUM: int = Field(gt=0, le=8760)
    SLA_LOW: int = Field(gt=0, le=8760)


class Identity(BaseModel):
    id: int
    code: str
    name: str
    role: Role
    active: bool
    email: str
    version: int
    must_change_password: bool = False
    department: str | None = None
    job_title: str | None = None
    phone: str | None = None
    location: str | None = None
    joined_date: date | None = None

class ForgotPassword(Input):
    email: EmailStr


class VerifyRecoveryCode(ForgotPassword):
    code: str = Field(pattern=r"^[0-9]{6}$")


class ResetPassword(Input):
    token: SecretStr = Field(min_length=43, max_length=128)
    password: Password
    confirm_password: Password

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password.get_secret_value() != self.confirm_password.get_secret_value():
            raise ValueError("Passwords must match")
        return self
