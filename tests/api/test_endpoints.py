"""
API endpoint tests for Hopkins GPT.

Run with:
    pytest tests/api/test_endpoints.py -v
    pytest tests/api/test_endpoints.py -v --host http://your-host
"""

import os
import pytest
import httpx

# Default test configuration
DEFAULT_HOST = os.getenv("TEST_HOST", "http://localhost")
TIMEOUT = 60.0  # RAG queries can be slow


def pytest_addoption(parser):
    """Add custom pytest options."""
    parser.addoption(
        "--host",
        action="store",
        default=DEFAULT_HOST,
        help="Target host URL"
    )


@pytest.fixture(scope="session")
def base_url(request):
    """Get base URL from command line or environment."""
    return request.config.getoption("--host")


@pytest.fixture(scope="session")
def client():
    """Create an HTTP client for the test session."""
    with httpx.Client(timeout=TIMEOUT) as client:
        yield client


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_orchestrator_health(self, client, base_url):
        """Test orchestrator health endpoint returns 200."""
        response = client.get(f"{base_url}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"

    def test_ingestion_health(self, client, base_url):
        """Test ingestion health endpoint returns 200."""
        response = client.get(f"{base_url}/api/ingest/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"


class TestDocumentsEndpoint:
    """Test documents listing endpoint."""

    def test_list_documents(self, client, base_url):
        """Test documents endpoint returns valid response."""
        response = client.get(f"{base_url}/api/documents")
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert isinstance(data["documents"], list)

    def test_documents_have_required_fields(self, client, base_url):
        """Test that documents have required fields if any exist."""
        response = client.get(f"{base_url}/api/documents")
        assert response.status_code == 200
        data = response.json()

        for doc in data.get("documents", []):
            assert "document_id" in doc or "filename" in doc


class TestQueryEndpoint:
    """Test the main RAG query endpoint."""

    def test_simple_query(self, client, base_url):
        """Test basic query returns valid response."""
        response = client.post(
            f"{base_url}/api/query",
            json={
                "question": "What is Hopkins?",
                "max_context_chunks": 3
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert "query" in data

    def test_query_with_context(self, client, base_url):
        """Test query returns source information."""
        response = client.post(
            f"{base_url}/api/query",
            json={
                "question": "What is the comprehensive plan?",
                "max_context_chunks": 5
            }
        )
        assert response.status_code == 200
        data = response.json()

        # Should have sources if documents are ingested
        if data.get("sources"):
            for source in data["sources"]:
                assert "filename" in source or "document_id" in source

    def test_query_empty_question_rejected(self, client, base_url):
        """Test that empty questions are rejected."""
        response = client.post(
            f"{base_url}/api/query",
            json={"question": ""}
        )
        # Should return 422 for validation error
        assert response.status_code == 422

    def test_query_missing_question_rejected(self, client, base_url):
        """Test that missing question field is rejected."""
        response = client.post(
            f"{base_url}/api/query",
            json={}
        )
        assert response.status_code == 422

    def test_query_max_chunks_respected(self, client, base_url):
        """Test that max_context_chunks parameter is respected."""
        # Request with minimal chunks
        response = client.post(
            f"{base_url}/api/query",
            json={
                "question": "What are the zoning regulations?",
                "max_context_chunks": 1
            }
        )
        assert response.status_code == 200
        data = response.json()

        # Sources should not exceed requested max
        if data.get("sources"):
            assert len(data["sources"]) <= 1


class TestConcurrentRequests:
    """Test behavior under concurrent load."""

    @pytest.mark.parametrize("num_requests", [2, 5])
    def test_concurrent_health_checks(self, base_url, num_requests):
        """Test concurrent health check requests."""
        import asyncio

        async def make_requests():
            async with httpx.AsyncClient() as client:
                tasks = [
                    client.get(f"{base_url}/api/health", timeout=10.0)
                    for _ in range(num_requests)
                ]
                responses = await asyncio.gather(*tasks, return_exceptions=True)
                return responses

        responses = asyncio.run(make_requests())

        # All should succeed
        successes = sum(
            1 for r in responses
            if isinstance(r, httpx.Response) and r.status_code == 200
        )
        assert successes == num_requests, f"Only {successes}/{num_requests} requests succeeded"

    def test_concurrent_queries(self, base_url):
        """Test a few concurrent query requests."""
        import asyncio

        questions = [
            "What is Hopkins?",
            "What is the comprehensive plan?",
            "What are housing policies?"
        ]

        async def make_queries():
            async with httpx.AsyncClient() as client:
                tasks = [
                    client.post(
                        f"{base_url}/api/query",
                        json={"question": q, "max_context_chunks": 3},
                        timeout=60.0
                    )
                    for q in questions
                ]
                responses = await asyncio.gather(*tasks, return_exceptions=True)
                return responses

        responses = asyncio.run(make_queries())

        # Check results
        errors = []
        for i, r in enumerate(responses):
            if isinstance(r, Exception):
                errors.append(f"Request {i}: {type(r).__name__}: {r}")
            elif r.status_code != 200:
                errors.append(f"Request {i}: Status {r.status_code}")

        assert not errors, f"Concurrent query errors: {errors}"


class TestErrorHandling:
    """Test error handling behavior."""

    def test_invalid_endpoint_returns_404(self, client, base_url):
        """Test that invalid endpoints return 404."""
        response = client.get(f"{base_url}/api/nonexistent")
        assert response.status_code == 404

    def test_invalid_json_returns_422(self, client, base_url):
        """Test that invalid JSON returns 422."""
        response = client.post(
            f"{base_url}/api/query",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_wrong_http_method(self, client, base_url):
        """Test that wrong HTTP method returns 405."""
        response = client.get(f"{base_url}/api/query")
        assert response.status_code == 405


class TestResponseTimes:
    """Test response time expectations."""

    def test_health_check_fast(self, client, base_url):
        """Health checks should be fast (< 1 second)."""
        import time
        start = time.perf_counter()
        response = client.get(f"{base_url}/api/health")
        elapsed = time.perf_counter() - start

        assert response.status_code == 200
        assert elapsed < 1.0, f"Health check took {elapsed:.2f}s (expected < 1s)"

    def test_query_reasonable_time(self, client, base_url):
        """Queries should complete within reasonable time (< 30 seconds)."""
        import time
        start = time.perf_counter()
        response = client.post(
            f"{base_url}/api/query",
            json={"question": "What is Hopkins?", "max_context_chunks": 3}
        )
        elapsed = time.perf_counter() - start

        assert response.status_code == 200
        assert elapsed < 30.0, f"Query took {elapsed:.2f}s (expected < 30s)"
