"""Configuration validation utilities."""

import logging
import shutil
from typing import List, Dict, Any

from ..config import settings

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when configuration validation fails."""

    pass


class ConfigValidator:
    """Validates application configuration and external service connectivity."""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate_all(self) -> bool:
        """Validate all configuration settings and external services."""
        self.errors.clear()
        self.warnings.clear()

        # Validate basic configuration
        self._validate_api_config()
        self._validate_security_config()
        self._validate_resource_limits()
        self._validate_file_config()

        # Validate external services
        self._validate_nsjail()

        # Log results
        if self.warnings:
            for warning in self.warnings:
                logger.warning(f"Configuration warning: {warning}")

        if self.errors:
            for error in self.errors:
                logger.error(f"Configuration error: {error}")
            return False

        return True

    def _validate_api_config(self):
        """Validate API configuration."""
        if not settings.auth_enabled:
            return
        if not settings.api_key and not settings.jwt_public_key:
            self.errors.append(
                "API_KEY or JWT_PUBLIC_KEY is required (or set AUTH_ENABLED=false)"
            )
        if settings.api_key and len(settings.api_key) < 32:
            self.errors.append("API_KEY must be at least 32 characters long")
        if settings.jwt_public_key:
            from ..services.auth import load_jwt_public_key

            try:
                load_jwt_public_key(settings.jwt_public_key)
            except ValueError as e:
                self.errors.append(f"JWT_PUBLIC_KEY: {e}")

    def _validate_security_config(self):
        """Validate security configuration."""
        # Check file extensions
        if not settings.allowed_file_extensions:
            self.warnings.append("No allowed file extensions configured")

        # Validate sandbox security settings
        if not settings.enable_network_isolation:
            self.warnings.append("Network isolation is disabled - security risk")

        if not settings.enable_filesystem_isolation:
            self.warnings.append("Filesystem isolation is disabled - security risk")

    def _validate_resource_limits(self):
        """Validate resource limit configuration."""
        pass

    def _validate_file_config(self):
        """Validate file handling configuration."""
        # Validate file extensions format
        for ext in settings.allowed_file_extensions:
            if not ext.startswith("."):
                self.errors.append(f"File extension must start with dot: {ext}")

    def _validate_nsjail(self):
        """Validate nsjail sandbox availability."""
        nsjail_path = shutil.which("nsjail")
        if not nsjail_path:
            self.warnings.append(
                "nsjail binary not found in PATH - sandboxed execution will not work"
            )
        else:
            logger.info(f"nsjail found at: {nsjail_path}")


def validate_configuration() -> bool:
    """Validate application configuration."""
    validator = ConfigValidator()
    return validator.validate_all()


def get_configuration_summary() -> Dict[str, Any]:
    """Get a summary of current configuration for debugging."""
    return {
        "debug": settings.api_debug,
        "languages": len(settings.supported_languages),
        "max_execution_time": settings.max_execution_time,
        "max_memory_mb": settings.max_memory_mb,
    }
