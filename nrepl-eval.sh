#!/bin/bash
# Fast REPL eval using persistent connection
# Usage: ./nrepl-eval.sh '(+ 1 2 3)'

set -euo pipefail

# Configuration
CMD_FILE="/tmp/repl-cmd.txt"
RESULT_FILE="/tmp/repl-result.txt"
PID_FILE="/tmp/repl-client.pid"
TIMEOUT=${REPL_TIMEOUT:-50}  # Default 5 seconds (50 * 100ms)

# Colors for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

error() {
    echo -e "${RED}ERROR: $1${NC}" >&2
}

warning() {
    echo -e "${YELLOW}WARNING: $1${NC}" >&2
}

check_client_running() {
    if [ ! -f "$PID_FILE" ]; then
        error "REPL client not running (PID file not found)"
        echo "Start it with: python3 nrepl-client.py [PORT]" >&2
        return 1
    fi

    local pid
    pid=$(cat "$PID_FILE")

    if ! kill -0 "$pid" 2>/dev/null; then
        error "REPL client not running (PID $pid not found)"
        echo "Start it with: python3 nrepl-client.py [PORT]" >&2
        rm -f "$PID_FILE"
        return 1
    fi

    return 0
}

wait_for_result() {
    local waited=0

    while [ ! -f "$RESULT_FILE" ] && [ $waited -lt "$TIMEOUT" ]; do
        sleep 0.1
        waited=$((waited + 1))
    done

    if [ -f "$RESULT_FILE" ]; then
        cat "$RESULT_FILE"
        rm -f "$RESULT_FILE"
        return 0
    else
        error "Timeout waiting for REPL response (${TIMEOUT}00ms)"
        # Clean up command file
        rm -f "$CMD_FILE"
        return 1
    fi
}

main() {
    if [ $# -eq 0 ]; then
        error "No code provided"
        echo "Usage: $0 '(clojure-code)'" >&2
        exit 1
    fi

    # Check if client is running
    if ! check_client_running; then
        exit 1
    fi

    # Write command
    echo "$1" > "$CMD_FILE"

    # Wait for and display result
    if ! wait_for_result; then
        exit 1
    fi
}

main "$@"