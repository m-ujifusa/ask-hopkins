#!/bin/bash
# Load test runner script for Hopkins GPT

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Default values
HOST="${HOST:-http://localhost}"
USERS="${USERS:-10}"
SPAWN_RATE="${SPAWN_RATE:-2}"
DURATION="${DURATION:-60s}"
HEADLESS="${HEADLESS:-false}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

print_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --host URL        Target host (default: http://localhost)"
    echo "  --users N         Number of concurrent users (default: 10)"
    echo "  --spawn-rate N    Users to spawn per second (default: 2)"
    echo "  --duration TIME   Test duration, e.g., 60s, 5m (default: 60s)"
    echo "  --headless        Run without web UI"
    echo "  --web             Run with web UI (default)"
    echo "  --quick           Quick smoke test (5 users, 30s)"
    echo "  --stress          Stress test (50 users, 5m)"
    echo "  --soak            Soak test (20 users, 30m)"
    echo "  -h, --help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --quick                    # Quick smoke test"
    echo "  $0 --host http://localhost    # Test local environment"
    echo "  $0 --stress --headless        # Stress test without UI"
    echo "  $0 --users 25 --duration 2m   # Custom test"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --host)
            HOST="$2"
            shift 2
            ;;
        --users)
            USERS="$2"
            shift 2
            ;;
        --spawn-rate)
            SPAWN_RATE="$2"
            shift 2
            ;;
        --duration)
            DURATION="$2"
            shift 2
            ;;
        --headless)
            HEADLESS="true"
            shift
            ;;
        --web)
            HEADLESS="false"
            shift
            ;;
        --quick)
            USERS=5
            SPAWN_RATE=1
            DURATION="30s"
            HEADLESS="true"
            shift
            ;;
        --stress)
            USERS=50
            SPAWN_RATE=5
            DURATION="5m"
            shift
            ;;
        --soak)
            USERS=20
            SPAWN_RATE=2
            DURATION="30m"
            shift
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            print_usage
            exit 1
            ;;
    esac
done

echo -e "${GREEN}================================================${NC}"
echo -e "${GREEN}Hopkins GPT Load Test Runner${NC}"
echo -e "${GREEN}================================================${NC}"
echo ""
echo -e "Target:       ${YELLOW}$HOST${NC}"
echo -e "Users:        ${YELLOW}$USERS${NC}"
echo -e "Spawn rate:   ${YELLOW}$SPAWN_RATE users/sec${NC}"
echo -e "Duration:     ${YELLOW}$DURATION${NC}"
echo -e "Mode:         ${YELLOW}$([ "$HEADLESS" = "true" ] && echo "Headless" || echo "Web UI")${NC}"
echo ""

# Check if locust is installed
if ! command -v locust &> /dev/null; then
    echo -e "${YELLOW}Locust not found. Installing...${NC}"
    pip install -r requirements.txt
fi

# Verify target is reachable
echo -e "${YELLOW}Checking target availability...${NC}"
if curl -s --connect-timeout 5 "$HOST/api/health" > /dev/null 2>&1; then
    echo -e "${GREEN}Target is reachable${NC}"
else
    echo -e "${RED}Warning: Target may not be reachable at $HOST${NC}"
    echo -e "${YELLOW}Continuing anyway...${NC}"
fi

echo ""
echo -e "${GREEN}Starting load test...${NC}"
echo ""

# Build locust command
LOCUST_CMD="locust -f locustfile.py --host=$HOST"

if [ "$HEADLESS" = "true" ]; then
    LOCUST_CMD="$LOCUST_CMD --headless -u $USERS -r $SPAWN_RATE -t $DURATION"
    LOCUST_CMD="$LOCUST_CMD --csv=results/load_test_$(date +%Y%m%d_%H%M%S)"
    LOCUST_CMD="$LOCUST_CMD --html=results/load_test_$(date +%Y%m%d_%H%M%S).html"

    # Create results directory
    mkdir -p results
fi

# Run locust
eval $LOCUST_CMD

echo ""
echo -e "${GREEN}Load test complete!${NC}"
