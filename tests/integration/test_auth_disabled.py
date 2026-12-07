"""Integration tests for AUTH_ENABLED=false (operator-controlled bypass).

When AUTH_ENABLED=false, requests to user endpoints (/exec, /upload, etc.)
no longer require x-api-key. This is for deployments behind a trusted
network boundary where auth is enforced at a layer above us. Admin
endpoints (/api/v1/admin/*) MUST still require the master key.
"""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_services():
    from src.dependencies.services import (
        get_session_service,
        get_execution_service,
        get_file_service,
        get_state_service,
    )

    mocks = {
        get_session_service: AsyncMock(),
        get_execution_service: AsyncMock(),
        get_file_service: AsyncMock(),
        get_state_service: AsyncMock(),
    }
    for dep, mock in mocks.items():
        app.dependency_overrides[dep] = lambda m=mock: m

    yield mocks
    app.dependency_overrides.clear()


@pytest.fixture
def auth_disabled(monkeypatch):
    """Flip AUTH_ENABLED off for the duration of the test."""
    monkeypatch.setattr("src.middleware.security.settings.auth_enabled", False)
    monkeypatch.setattr("src.dependencies.auth.settings.auth_enabled", False)
    yield


class TestUserEndpointsWithAuthDisabled:
    def test_no_x_api_key_succeeds(self, client, mock_services, auth_disabled):
        """No header at all => still gets past auth."""
        response = client.get("/files/some-session-id")
        assert response.status_code != 401, response.text

    def test_invalid_x_api_key_succeeds(self, client, mock_services, auth_disabled):
        """Invalid key is still accepted because the check is bypassed."""
        response = client.get(
            "/files/some-session-id",
            headers={"x-api-key": "literally-not-a-real-key"},
        )
        assert response.status_code != 401, response.text

    def test_health_endpoint_without_header(self, client, auth_disabled):
        """Health endpoints with verify_api_key dep work without a header."""
        # /health/redis uses Depends(verify_api_key); should now pass without header
        response = client.get("/health/redis")
        # Endpoint returns 200 or 503 depending on Redis state, but never 401
        assert response.status_code != 401, response.text


class TestAdminRoutesGone:
    def test_admin_api_not_served(self, client, auth_disabled):
        assert client.get("/api/v1/admin/keys").status_code == 404

    def test_dashboard_not_served(self, client, auth_disabled):
        assert client.get("/admin-dashboard/").status_code == 404


class TestAuthEnabledDefaultUnchanged:
    def test_default_settings_keep_auth_required(self, client, mock_services):
        """Sanity: with AUTH_ENABLED untouched, requests without a key still 401."""
        response = client.get("/files/some-session-id")
        assert response.status_code == 401, response.text
