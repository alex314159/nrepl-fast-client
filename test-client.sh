#!/bin/bash
# Test suite for nREPL fast client
# Verifies client is working correctly

set -euo pipefail

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0

pass() {
    echo -e "${GREEN}✓ PASS${NC}: $1"
    TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail() {
    echo -e "${RED}✗ FAIL${NC}: $1"
    echo "   Expected: $2"
    echo "   Got: $3"
    TESTS_FAILED=$((TESTS_FAILED + 1))
}

info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

run_test() {
    local description=$1
    local code=$2
    local expected=$3

    info "Testing: $description"
    local result
    result=$(./nrepl-eval.sh "$code" 2>&1)

    if [ "$result" = "$expected" ]; then
        pass "$description"
    else
        fail "$description" "$expected" "$result"
    fi
    echo
}

echo "===== nREPL Fast Client Test Suite ====="
echo

# Test 1: Basic arithmetic
run_test "Basic arithmetic" "(+ 1 2 3)" "6"

# Test 2: String operation
run_test "String concatenation" '(str "Hello" " " "World")' "Hello World"

# Test 3: Simple function
run_test "Anonymous function" '((fn [x] (* x 2)) 5)' "10"

# Test 4: Let binding
run_test "Let binding" '(let [x 10 y 20] (+ x y))' "30"

# Test 5: Vector creation
run_test "Vector creation" '[1 2 3 4 5]' "[1 2 3 4 5]"

# Test 6: Map access
run_test "Map access" '(get {:a 1 :b 2} :b)' "2"

# Test 7: Thread-first
run_test "Thread-first macro" '(-> 10 (/ 2) (+ 3))' "8"

# Test 8: Conditional
run_test "If expression" '(if true "yes" "no")' "yes"

# Test 9: Type checking
run_test "Type check" '(type 42)' "java.lang.Long"

# Test 10: Require namespace
info "Testing: Namespace require"
result=$(./nrepl-eval.sh "(require '[clojure.string :as str])" 2>&1)
if [ "$result" = "nil" ]; then
    pass "Namespace require"
else
    fail "Namespace require" "nil" "$result"
fi
echo

# Test 11: Use required namespace
run_test "Use required namespace" '(clojure.string/upper-case "test")' "TEST"

# Test 12: Define and use function
info "Testing: Define function"
result=$(./nrepl-eval.sh '(defn test-fn [x] (* x x))' 2>&1)
if [[ "$result" == *"test-fn"* ]]; then
    pass "Define function"
else
    fail "Define function" "function definition result" "$result"
fi
echo

run_test "Call defined function" '(test-fn 5)' "25"

# Test 13: Performance test
info "Testing: Performance (10 sequential calls)"
start=$(date +%s%N)
for i in {1..10}; do
    ./nrepl-eval.sh "(+ $i $i)" > /dev/null 2>&1
done
end=$(date +%s%N)
elapsed=$(( (end - start) / 1000000 ))  # Convert to milliseconds

if [ $elapsed -lt 2000 ]; then  # Less than 2 seconds for 10 calls
    pass "Performance: 10 calls in ${elapsed}ms (avg: $((elapsed/10))ms per call)"
else
    fail "Performance" "< 2000ms" "${elapsed}ms"
fi
echo

# Summary
echo "===== Test Summary ====="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"
echo

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}Some tests failed!${NC}"
    exit 1
fi