"""Fail closed on missing secrets or ambiguous deployment profiles."""

import os
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import URL


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    APP_ENV: Literal["dev", "qa", "prod"]
    DB_HOST: str
    DB_PORT: int = Field(5432, gt=0, lt=65536)
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: SecretStr = Field(min_length=16)
    SECRET_KEY: SecretStr = Field(min_length=32)
    SMTP_HOST: str = ''
    SMTP_PORT: int = Field(465, gt=0, lt=65536)
    SMTP_FROM: str = ''
    SMTP_USER: str = ''
    SMTP_PASSWORD: SecretStr = SecretStr('')
    ORIGIN: str
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    SESSION_MINUTES: int = Field(480, gt=0, le=1440)
    SLA_CRITICAL: int = 2
    SLA_HIGH: int = 4
    SLA_MEDIUM: int = 8
    SLA_LOW: int = 24

    @property
    def url(self):
        return URL.create(
            "postgresql+psycopg",
            self.DB_USER,
            self.DB_PASSWORD.get_secret_value(),
            self.DB_HOST,
            self.DB_PORT,
            self.DB_NAME,
        )

    @property
    def secure(self):
        return self.ORIGIN.startswith("https://")


@lru_cache(maxsize=1)
def settings():
    profile = os.getenv("APP_ENV", "dev")
    if profile not in ("dev", "qa", "prod"):
        raise ValueError("Unknown APP_ENV")
    data = {**dotenv_values(".env"), **dotenv_values(".env." + profile), **os.environ}
    conf = Settings.model_validate(data)
    if (
        conf.APP_ENV != profile
        or conf.DB_NAME != "assetdesk_" + profile
        or not conf.DB_HOST
        or not conf.DB_USER
    ):
        raise ValueError("Invalid database profile")
    origin = urlsplit(conf.ORIGIN)
    if (
        origin.scheme not in ("https", "http")
        or not origin.hostname
        or origin.path
        or origin.query
        or origin.fragment
        or origin.username
    ):
        raise ValueError("Expected an exact browser origin")
    if not conf.secure and (
        profile == "prod" or origin.hostname not in ("localhost", "127.0.0.1")
    ):
        raise ValueError("HTTPS required outside local development")
    return conf
