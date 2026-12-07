"""Security configuration."""

from pydantic import Field
from pydantic_settings import BaseSettings


class SecurityConfig(BaseSettings):
    """Security and authentication settings."""

    # API Key Authentication
    api_key: str | None = Field(default=None, repr=False)
    auth_enabled: bool = Field(default=True)

    # Container Isolation
    enable_network_isolation: bool = Field(default=True)
    enable_filesystem_isolation: bool = Field(default=True)

    # Logging
    enable_security_logs: bool = Field(default=True)

    class Config:
        env_prefix = ""
        extra = "ignore"
