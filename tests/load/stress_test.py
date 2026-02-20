"""
Targeted stress test for diagnosing 500 errors in Hopkins GPT.

This test progressively increases load to find the breaking point
and collect diagnostic information about failures.

Run with:
    python stress_test.py --host http://localhost --max-concurrent 50
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import httpx


@dataclass
class RequestResult:
    """Result of a single request."""
    endpoint: str
    status_code: int
    response_time_ms: float
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class StressTestResults:
    """Aggregated results from stress test."""
    concurrent_users: int
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    error_counts: dict = field(default_factory=lambda: defaultdict(int))
    response_times: list = field(default_factory=list)
    requests: list = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100

    @property
    def avg_response_time(self) -> float:
        if not self.response_times:
            return 0.0
        return statistics.mean(self.response_times)

    @property
    def p95_response_time(self) -> float:
        if not self.response_times:
            return 0.0
        sorted_times = sorted(self.response_times)
        idx = int(len(sorted_times) * 0.95)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def p99_response_time(self) -> float:
        if not self.response_times:
            return 0.0
        sorted_times = sorted(self.response_times)
        idx = int(len(sorted_times) * 0.99)
        return sorted_times[min(idx, len(sorted_times) - 1)]


SAMPLE_QUESTIONS = [
    "What is the comprehensive plan for Hopkins?",
    "What are the zoning regulations?",
    "Tell me about housing policies",
    "What is downtown development?",
    "What are the parks plans?",
]


async def make_health_request(client: httpx.AsyncClient, base_url: str) -> RequestResult:
    """Make a health check request."""
    start = time.perf_counter()
    try:
        response = await client.get(f"{base_url}/api/health", timeout=10.0)
        elapsed = (time.perf_counter() - start) * 1000
        return RequestResult(
            endpoint="/api/health",
            status_code=response.status_code,
            response_time_ms=elapsed,
            error_message=None if response.status_code == 200 else response.text[:200]
        )
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return RequestResult(
            endpoint="/api/health",
            status_code=0,
            response_time_ms=elapsed,
            error_message=str(e)
        )


async def make_query_request(
    client: httpx.AsyncClient,
    base_url: str,
    question: str
) -> RequestResult:
    """Make a query request."""
    start = time.perf_counter()
    try:
        response = await client.post(
            f"{base_url}/api/query",
            json={"question": question, "max_context_chunks": 5},
            timeout=60.0
        )
        elapsed = (time.perf_counter() - start) * 1000

        error_msg = None
        if response.status_code != 200:
            try:
                error_data = response.json()
                error_msg = error_data.get("detail", response.text[:200])
            except Exception:
                error_msg = response.text[:200]

        return RequestResult(
            endpoint="/api/query",
            status_code=response.status_code,
            response_time_ms=elapsed,
            error_message=error_msg
        )
    except httpx.TimeoutException:
        elapsed = (time.perf_counter() - start) * 1000
        return RequestResult(
            endpoint="/api/query",
            status_code=0,
            response_time_ms=elapsed,
            error_message="Request timeout"
        )
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return RequestResult(
            endpoint="/api/query",
            status_code=0,
            response_time_ms=elapsed,
            error_message=str(e)
        )


async def run_concurrent_requests(
    base_url: str,
    num_concurrent: int,
    requests_per_user: int = 3,
    include_queries: bool = True
) -> StressTestResults:
    """Run concurrent requests and collect results."""
    results = StressTestResults(concurrent_users=num_concurrent)

    async with httpx.AsyncClient() as client:
        tasks = []

        for i in range(num_concurrent):
            # Each "user" makes a health check first
            tasks.append(make_health_request(client, base_url))

            if include_queries:
                # Then makes query requests
                for j in range(requests_per_user):
                    question = SAMPLE_QUESTIONS[(i + j) % len(SAMPLE_QUESTIONS)]
                    tasks.append(make_query_request(client, base_url, question))

        # Execute all requests concurrently
        request_results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in request_results:
            if isinstance(result, Exception):
                results.total_requests += 1
                results.failed_requests += 1
                results.error_counts[f"Exception: {type(result).__name__}"] += 1
            elif isinstance(result, RequestResult):
                results.total_requests += 1
                results.requests.append(result)
                results.response_times.append(result.response_time_ms)

                if result.status_code == 200:
                    results.successful_requests += 1
                else:
                    results.failed_requests += 1
                    error_key = f"{result.status_code}: {result.error_message or 'Unknown'}"
                    results.error_counts[error_key[:100]] += 1

    return results


async def progressive_stress_test(
    base_url: str,
    max_concurrent: int = 50,
    step_size: int = 5,
    requests_per_user: int = 2
):
    """
    Progressively increase load to find the breaking point.

    Starts with a small number of concurrent users and increases
    until the success rate drops significantly or max is reached.
    """
    print("\n" + "=" * 70)
    print("PROGRESSIVE STRESS TEST")
    print("=" * 70)
    print(f"Target: {base_url}")
    print(f"Max concurrent users: {max_concurrent}")
    print(f"Step size: {step_size}")
    print(f"Requests per user: {requests_per_user}")
    print("=" * 70)

    all_results = []
    breaking_point = None

    # First, verify the service is healthy
    print("\nVerifying service health...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{base_url}/api/health", timeout=10.0)
            if response.status_code != 200:
                print(f"WARNING: Health check returned {response.status_code}")
            else:
                print("Service is healthy")
        except Exception as e:
            print(f"ERROR: Cannot reach service: {e}")
            return

    print("\nStarting progressive load test...\n")

    for num_users in range(step_size, max_concurrent + 1, step_size):
        print(f"\n--- Testing with {num_users} concurrent users ---")

        results = await run_concurrent_requests(
            base_url,
            num_users,
            requests_per_user,
            include_queries=True
        )
        all_results.append(results)

        # Print summary for this level
        print(f"  Total requests:    {results.total_requests}")
        print(f"  Successful:        {results.successful_requests}")
        print(f"  Failed:            {results.failed_requests}")
        print(f"  Success rate:      {results.success_rate:.1f}%")
        print(f"  Avg response time: {results.avg_response_time:.0f}ms")
        print(f"  P95 response time: {results.p95_response_time:.0f}ms")

        if results.error_counts:
            print("  Errors:")
            for error, count in sorted(results.error_counts.items(), key=lambda x: -x[1]):
                print(f"    - {error}: {count}")

        # Check for breaking point
        if results.success_rate < 95 and breaking_point is None:
            breaking_point = num_users
            print(f"\n  *** DEGRADATION DETECTED at {num_users} users ***")

        # Stop if things are really bad
        if results.success_rate < 50:
            print(f"\n  *** SEVERE DEGRADATION - Stopping test ***")
            break

        # Small delay between test levels
        await asyncio.sleep(2)

    # Final report
    print("\n" + "=" * 70)
    print("STRESS TEST SUMMARY")
    print("=" * 70)

    if breaking_point:
        print(f"\nDegradation began at: {breaking_point} concurrent users")
        print("Recommendation: Keep concurrent users below this level")
    else:
        print(f"\nNo significant degradation detected up to {max_concurrent} users")

    # Aggregate error analysis
    print("\nError Analysis (all test levels combined):")
    all_errors = defaultdict(int)
    for result in all_results:
        for error, count in result.error_counts.items():
            all_errors[error] += count

    if all_errors:
        for error, count in sorted(all_errors.items(), key=lambda x: -x[1]):
            print(f"  {count:4d}x  {error}")
    else:
        print("  No errors recorded")

    # Response time analysis
    print("\nResponse Time Analysis:")
    all_times = []
    for result in all_results:
        all_times.extend(result.response_times)

    if all_times:
        print(f"  Min:    {min(all_times):.0f}ms")
        print(f"  Avg:    {statistics.mean(all_times):.0f}ms")
        print(f"  Median: {statistics.median(all_times):.0f}ms")
        print(f"  P95:    {sorted(all_times)[int(len(all_times) * 0.95)]:.0f}ms")
        print(f"  P99:    {sorted(all_times)[int(len(all_times) * 0.99)]:.0f}ms")
        print(f"  Max:    {max(all_times):.0f}ms")

    print("\n" + "=" * 70)


async def quick_health_test(base_url: str, num_requests: int = 100):
    """Quick test to verify basic health endpoint performance."""
    print("\n" + "=" * 70)
    print("QUICK HEALTH CHECK TEST")
    print("=" * 70)
    print(f"Making {num_requests} concurrent health check requests...")

    results = await run_concurrent_requests(
        base_url,
        num_requests,
        requests_per_user=0,  # Only health checks
        include_queries=False
    )

    print(f"\nResults:")
    print(f"  Success rate: {results.success_rate:.1f}%")
    print(f"  Avg response time: {results.avg_response_time:.0f}ms")

    if results.success_rate < 100:
        print("\n  Errors:")
        for error, count in results.error_counts.items():
            print(f"    - {error}: {count}")

    return results.success_rate == 100


async def diagnose_500_errors(base_url: str):
    """
    Diagnostic test specifically for 500 errors.
    Makes sequential requests with detailed error capture.
    """
    print("\n" + "=" * 70)
    print("500 ERROR DIAGNOSTIC TEST")
    print("=" * 70)

    async with httpx.AsyncClient() as client:
        # Test 1: Single request baseline
        print("\nTest 1: Single request baseline")
        result = await make_query_request(
            client, base_url, "What is the comprehensive plan?"
        )
        print(f"  Status: {result.status_code}")
        print(f"  Time: {result.response_time_ms:.0f}ms")
        if result.error_message:
            print(f"  Error: {result.error_message}")

        await asyncio.sleep(1)

        # Test 2: Rapid sequential requests
        print("\nTest 2: Rapid sequential requests (10 requests)")
        errors = []
        for i in range(10):
            result = await make_query_request(
                client, base_url, SAMPLE_QUESTIONS[i % len(SAMPLE_QUESTIONS)]
            )
            if result.status_code != 200:
                errors.append((i, result.status_code, result.error_message))
            print(f"  Request {i+1}: {result.status_code} ({result.response_time_ms:.0f}ms)")

        if errors:
            print(f"\n  Errors detected: {len(errors)}")
            for idx, code, msg in errors:
                print(f"    Request {idx+1}: {code} - {msg}")

        await asyncio.sleep(2)

        # Test 3: Concurrent batch
        print("\nTest 3: Concurrent batch (5 simultaneous requests)")
        tasks = [
            make_query_request(client, base_url, q)
            for q in SAMPLE_QUESTIONS
        ]
        results = await asyncio.gather(*tasks)

        for i, result in enumerate(results):
            print(f"  Request {i+1}: {result.status_code} ({result.response_time_ms:.0f}ms)")
            if result.error_message:
                print(f"    Error: {result.error_message}")

    print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Stress test for Hopkins GPT to diagnose 500 errors"
    )
    parser.add_argument(
        "--host",
        default="http://localhost",
        help="Target host URL (default: http://localhost)"
    )
    parser.add_argument(
        "--max-concurrent",
        type=int,
        default=30,
        help="Maximum concurrent users for progressive test (default: 30)"
    )
    parser.add_argument(
        "--step-size",
        type=int,
        default=5,
        help="Step size for progressive test (default: 5)"
    )
    parser.add_argument(
        "--mode",
        choices=["progressive", "diagnose", "health", "all"],
        default="all",
        help="Test mode (default: all)"
    )

    args = parser.parse_args()

    print(f"\nHopkins GPT Stress Test")
    print(f"Target: {args.host}")
    print(f"Time: {datetime.now().isoformat()}")

    async def run_tests():
        if args.mode in ["all", "health"]:
            healthy = await quick_health_test(args.host)
            if not healthy and args.mode == "all":
                print("\nHealth check failed - stopping further tests")
                return

        if args.mode in ["all", "diagnose"]:
            await diagnose_500_errors(args.host)

        if args.mode in ["all", "progressive"]:
            await progressive_stress_test(
                args.host,
                max_concurrent=args.max_concurrent,
                step_size=args.step_size
            )

    asyncio.run(run_tests())


if __name__ == "__main__":
    main()
