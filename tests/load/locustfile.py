"""
Load tests for Hopkins GPT RAG application.

Run with:
    locust -f locustfile.py --host=http://localhost

For headless mode:
    locust -f locustfile.py --host=http://localhost --headless -u 10 -r 2 -t 60s

Options:
    -u: Number of users
    -r: Spawn rate (users per second)
    -t: Test duration
"""

import os
import random
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner


# Sample questions for realistic load testing
SAMPLE_QUESTIONS = [
    "What is the comprehensive plan for Hopkins?",
    "What are the zoning regulations in Hopkins?",
    "Tell me about recent council meeting decisions",
    "What is the city's vision for downtown development?",
    "What are the housing goals for Hopkins?",
    "How does Hopkins plan to improve transportation?",
    "What environmental initiatives does Hopkins have?",
    "What are the parks and recreation plans?",
    "How is Hopkins addressing affordable housing?",
    "What economic development strategies does the city have?",
    "What is the population growth forecast?",
    "How does the city plan to manage stormwater?",
    "What are the land use designations in Hopkins?",
    "Tell me about the city's sustainability goals",
    "What infrastructure improvements are planned?",
]


class HealthCheckUser(HttpUser):
    """
    User that only performs health checks.
    Use this to establish baseline performance.
    """

    weight = 1  # Lower weight - fewer of these users
    wait_time = between(0.5, 1)

    @task
    def health_check_orchestrator(self):
        """Check orchestrator health endpoint."""
        with self.client.get(
            "/api/health",
            name="/api/health (orchestrator)",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")

    @task
    def health_check_ingestion(self):
        """Check ingestion health endpoint."""
        with self.client.get(
            "/api/ingest/health",
            name="/api/ingest/health (ingestion)",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")


class QueryUser(HttpUser):
    """
    User that performs RAG queries.
    This is the primary user type for load testing.
    """

    weight = 10  # Higher weight - more of these users
    wait_time = between(2, 5)  # Realistic user think time

    @task(10)
    def query_random_question(self):
        """Submit a random question to the RAG endpoint."""
        question = random.choice(SAMPLE_QUESTIONS)

        with self.client.post(
            "/api/query",
            json={
                "question": question,
                "max_context_chunks": 5
            },
            name="/api/query",
            catch_response=True,
            timeout=60  # RAG queries can take time
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if "answer" in data and "sources" in data:
                    response.success()
                else:
                    response.failure("Invalid response structure")
            elif response.status_code == 500:
                response.failure(f"Server error: {response.text[:200]}")
            elif response.status_code == 503:
                response.failure("Service unavailable")
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)
    def list_documents(self):
        """List available documents."""
        with self.client.get(
            "/api/documents",
            name="/api/documents",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed to list documents: {response.status_code}")

    @task(1)
    def health_check(self):
        """Occasional health check."""
        self.client.get("/api/health", name="/api/health")


class BurstQueryUser(HttpUser):
    """
    User that simulates burst traffic patterns.
    Sends queries rapidly with minimal wait time.
    """

    weight = 3
    wait_time = between(0.1, 0.5)  # Very short wait times

    @task
    def rapid_query(self):
        """Send queries rapidly to simulate burst traffic."""
        question = random.choice(SAMPLE_QUESTIONS[:5])  # Use subset for consistency

        with self.client.post(
            "/api/query",
            json={
                "question": question,
                "max_context_chunks": 3  # Smaller context for faster responses
            },
            name="/api/query (burst)",
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code in [429, 503]:
                # Expected under load - mark as failure but don't crash
                response.failure(f"Rate limited or unavailable: {response.status_code}")
            else:
                response.failure(f"Error: {response.status_code}")


class MixedWorkloadUser(HttpUser):
    """
    User that performs a realistic mix of operations.
    Simulates typical user behavior patterns.
    """

    weight = 5
    wait_time = between(3, 10)  # More realistic user behavior

    def on_start(self):
        """Called when user starts - verify service is healthy."""
        response = self.client.get("/api/health")
        if response.status_code != 200:
            raise Exception("Service unhealthy at start")

    @task(5)
    def simple_query(self):
        """Ask a simple, common question."""
        simple_questions = [
            "What is Hopkins?",
            "Where is Hopkins located?",
            "What is the city council?",
        ]
        question = random.choice(simple_questions)

        self.client.post(
            "/api/query",
            json={"question": question, "max_context_chunks": 3},
            name="/api/query (simple)",
            timeout=45
        )

    @task(3)
    def detailed_query(self):
        """Ask a more complex question requiring more context."""
        complex_questions = [
            "What are all the goals and policies for housing in the comprehensive plan?",
            "Summarize the key decisions from the most recent council meetings",
            "What is the city's complete vision for downtown redevelopment?",
        ]
        question = random.choice(complex_questions)

        self.client.post(
            "/api/query",
            json={"question": question, "max_context_chunks": 10},
            name="/api/query (complex)",
            timeout=90
        )

    @task(2)
    def browse_documents(self):
        """Browse available documents."""
        self.client.get("/api/documents", name="/api/documents")


# Custom event handlers for better reporting
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    print("\n" + "="*60)
    print("Hopkins GPT Load Test Starting")
    print("="*60)
    if isinstance(environment.runner, MasterRunner):
        print("Running in distributed mode (master)")
    print(f"Target host: {environment.host}")
    print("="*60 + "\n")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops."""
    print("\n" + "="*60)
    print("Hopkins GPT Load Test Complete")
    print("="*60)

    # Print summary statistics
    stats = environment.stats
    print(f"\nTotal requests: {stats.total.num_requests}")
    print(f"Failed requests: {stats.total.num_failures}")
    if stats.total.num_requests > 0:
        failure_rate = (stats.total.num_failures / stats.total.num_requests) * 100
        print(f"Failure rate: {failure_rate:.2f}%")
    print(f"Average response time: {stats.total.avg_response_time:.2f}ms")
    print(f"95th percentile: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print("="*60 + "\n")
