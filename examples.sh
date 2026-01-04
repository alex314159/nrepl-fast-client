#!/bin/bash
# Example usage of nREPL fast client
# Run this after starting nrepl-client.py

set -euo pipefail

echo "===== nREPL Fast Client Examples ====="
echo

# Basic arithmetic
echo "1. Basic arithmetic:"
echo "   ./nrepl-eval.sh '(+ 1 2 3)'"
./nrepl-eval.sh '(+ 1 2 3)'
echo

# Load a namespace
echo "2. Loading a namespace:"
echo "   ./nrepl-eval.sh '(require '\\''[clojure.string :as str])'"
./nrepl-eval.sh "(require '[clojure.string :as str])"
echo

# Use loaded namespace
echo "3. Using loaded namespace:"
echo "   ./nrepl-eval.sh '(str/upper-case \"hello\")'"
./nrepl-eval.sh '(str/upper-case "hello")'
echo

# Define a function
echo "4. Defining a function:"
echo "   ./nrepl-eval.sh '(defn greet [name] (str \"Hello, \" name \"!\"))'"
./nrepl-eval.sh '(defn greet [name] (str "Hello, " name "!"))'
echo

# Call the function
echo "5. Calling the function:"
echo "   ./nrepl-eval.sh '(greet \"World\")'"
./nrepl-eval.sh '(greet "World")'
echo

# Multi-line code with heredoc
echo "6. Multi-line code (using heredoc):"
cat > /tmp/example-code.clj << 'EOF'
(let [numbers [1 2 3 4 5]
      doubled (map #(* 2 %) numbers)]
  (reduce + doubled))
EOF
echo "   Code from heredoc:"
cat /tmp/example-code.clj | sed 's/^/   /'
echo "   Result:"
./nrepl-eval.sh "$(cat /tmp/example-code.clj)"
echo

# Working with maps
echo "7. Working with maps:"
echo "   ./nrepl-eval.sh '(get {:a 1 :b 2 :c 3} :b)'"
./nrepl-eval.sh '(get {:a 1 :b 2 :c 3} :b)'
echo

# Thread-first macro
echo "8. Thread-first macro:"
echo "   ./nrepl-eval.sh '(-> 5 (+ 3) (* 2) (- 1))'"
./nrepl-eval.sh '(-> 5 (+ 3) (* 2) (- 1))'
echo

# Check current namespace
echo "9. Checking current namespace:"
echo "   ./nrepl-eval.sh '(str *ns*)'"
./nrepl-eval.sh '(str *ns*)'
echo

# List available namespaces
echo "10. Listing some available namespaces:"
echo "    ./nrepl-eval.sh '(take 5 (map str (all-ns)))'"
./nrepl-eval.sh '(take 5 (map str (all-ns)))'
echo

echo "===== All examples completed successfully! ====="