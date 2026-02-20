"""
Pytest configuration for API tests.
"""

import os
import pytest

DEFAULT_HOST = os.getenv("TEST_HOST", "http://localhost")


def pytest_addoption(parser):
    """Add custom pytest options."""
    parser.addoption(
        "--host",
        action="store",
        default=DEFAULT_HOST,
        help="Target host URL for API tests"
    )


@pytest.fixture(scope="session")
def base_url(request):
    """Get base URL from command line or environment."""
    return request.config.getoption("--host")
