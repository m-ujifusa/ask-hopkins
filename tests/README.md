# Hopkins GPT Tests

## Directory Structure

```
tests/
├── api/              # API endpoint tests (pytest)
│   ├── conftest.py
│   ├── requirements.txt
│   └── test_endpoints.py
├── load/             # Load and stress tests (locust)
│   ├── locustfile.py
│   ├── requirements.txt
│   ├── run_load_tests.sh
│   └── stress_test.py
└── README.md
```

## Quick Start

### Install Dependencies

```bash
# For API tests
pip install -r tests/api/requirements.txt

# For load tests
pip install -r tests/load/requirements.txt
```

### Run API Tests

```bash
# Test local environment
pytest tests/api/ -v

# Test specific host
pytest tests/api/ -v --host http://ujifusa.org

# Run specific test class
pytest tests/api/test_endpoints.py::TestQueryEndpoint -v
```

### Run Load Tests

#### Using the Shell Script

```bash
cd tests/load

# Quick smoke test (5 users, 30 seconds)
./run_load_tests.sh --quick

# Custom test
./run_load_tests.sh --users 20 --duration 2m --headless

# Stress test (50 users, 5 minutes)
./run_load_tests.sh --stress

# With web UI
./run_load_tests.sh --host http://localhost
```

#### Using Locust Directly

```bash
cd tests/load

# With web UI (opens at http://localhost:8089)
locust -f locustfile.py --host=http://localhost

# Headless mode
locust -f locustfile.py --host=http://localhost --headless -u 10 -r 2 -t 60s
```

#### Stress Test for Diagnosing 500 Errors

```bash
cd tests/load

# Run all diagnostic tests
python stress_test.py --host http://localhost

# Just diagnose 500 errors
python stress_test.py --host http://localhost --mode diagnose

# Progressive load test to find breaking point
python stress_test.py --host http://localhost --mode progressive --max-concurrent 50
```

## Test Descriptions

### API Tests (`tests/api/`)

| Test Class | Description |
|------------|-------------|
| `TestHealthEndpoints` | Verify health check endpoints return 200 |
| `TestDocumentsEndpoint` | Test document listing functionality |
| `TestQueryEndpoint` | Test RAG query endpoint with various inputs |
| `TestConcurrentRequests` | Test behavior under concurrent load |
| `TestErrorHandling` | Verify proper error responses |
| `TestResponseTimes` | Check response time expectations |

### Load Tests (`tests/load/`)

#### Locust User Types

| User Type | Weight | Description |
|-----------|--------|-------------|
| `HealthCheckUser` | 1 | Baseline health checks only |
| `QueryUser` | 10 | Realistic user queries with think time |
| `BurstQueryUser` | 3 | Rapid-fire queries simulating burst traffic |
| `MixedWorkloadUser` | 5 | Mix of simple/complex queries and browsing |

#### Stress Test Modes

| Mode | Description |
|------|-------------|
| `health` | Quick health check test (100 concurrent requests) |
| `diagnose` | Sequential and concurrent tests to identify 500 error patterns |
| `progressive` | Gradually increases load to find the breaking point |
| `all` | Runs all tests in sequence |

## Interpreting Results

### Success Rate Targets

| Metric | Target | Warning | Critical |
|--------|--------|---------|----------|
| Success Rate | > 99% | < 95% | < 90% |
| P95 Response Time | < 10s | > 15s | > 30s |
| Health Check Time | < 100ms | > 500ms | > 1s |

### Common 500 Error Causes

1. **Container resource exhaustion** - Memory or CPU limits reached
2. **Connection pool exhaustion** - Too many concurrent database connections
3. **External API rate limits** - Claude/OpenAI API rate limiting
4. **Timeout cascade** - Slow responses causing upstream timeouts

### Recommendations After Testing

Based on test results:

- **If degradation starts at low concurrency (< 10 users)**:
  - Check container resource limits in `docker-compose.yml`
  - Review Uvicorn worker configuration
  - Check Qdrant connection pool settings

- **If 500 errors mention API limits**:
  - Implement request queuing/throttling
  - Consider caching for repeated queries
  - Check API tier limits

- **If response times are high but success rate is good**:
  - Scale horizontally (more container replicas)
  - Optimize embedding/search operations
  - Consider adding a cache layer
