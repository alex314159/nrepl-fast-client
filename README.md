# nREPL Fast Client

A fast, persistent nREPL client for Clojure that maintains a connection to your REPL for instant code evaluation. **10x faster** than creating a new connection for each command.

## Features

- ⚡ **10x faster** than traditional nREPL clients (110ms vs 1.1s)
- 🔄 **Auto-reconnection** with exponential backoff on connection loss
- 🔌 **Flexible port configuration** (CLI arg or `.nrepl-port` file)
- 🛡️ **Single instance protection** with PID file
- 📝 **Comprehensive logging** for debugging
- 🚀 **Zero dependencies** (pure Python 3)

## Performance

```bash
# Traditional approach (creating new connection each time)
time lein repl :connect <<< '(+ 1 2 3)'
# ~1.1 seconds

# Fast client (persistent connection)
time ./nrepl-eval.sh '(+ 1 2 3)'
# ~0.11 seconds (10x faster!)
```

## Installation

### Quick Start

1. Copy files to your project:
   ```bash
   curl -O https://raw.githubusercontent.com/YOUR_USERNAME/nrepl-fast-client/main/nrepl-client.py
   curl -O https://raw.githubusercontent.com/YOUR_USERNAME/nrepl-fast-client/main/nrepl-eval.sh
   chmod +x nrepl-eval.sh
   ```

2. Start your Clojure REPL:
   ```bash
   lein repl
   # Note the port number: "nREPL server started on port 56735"
   ```

3. Start the fast client (in another terminal):
   ```bash
   # Option 1: Specify port explicitly
   python3 nrepl-client.py 56735

   # Option 2: Auto-detect from .nrepl-port file (created by lein/tools.deps)
   python3 nrepl-client.py
   ```

4. Evaluate code instantly:
   ```bash
   ./nrepl-eval.sh '(+ 1 2 3)'
   # => 6
   ```

### Installation in Existing Project

```bash
cd your-clojure-project/
curl -O https://raw.githubusercontent.com/YOUR_USERNAME/nrepl-fast-client/main/nrepl-client.py
curl -O https://raw.githubusercontent.com/YOUR_USERNAME/nrepl-fast-client/main/nrepl-eval.sh
chmod +x nrepl-eval.sh
echo "*.py" >> .gitignore  # Optional: ignore client if you prefer
echo "nrepl-*.sh" >> .gitignore
```

## Usage

### Starting the Client

```bash
# Method 1: Explicit port
python3 nrepl-client.py 7888

# Method 2: Auto-detect from .nrepl-port
python3 nrepl-client.py

# Run in background
python3 nrepl-client.py > /tmp/repl-client.log 2>&1 &

# Check if running
ps aux | grep nrepl-client
```

### Evaluating Code

```bash
# Simple evaluation
./nrepl-eval.sh '(+ 1 2 3)'

# Load a namespace
./nrepl-eval.sh '(require '\''[myapp.core :as core])'

# Call functions
./nrepl-eval.sh '(core/my-function 42)'

# Multi-line code (use heredoc to avoid shell escaping)
cat > /tmp/code.clj << 'EOF'
(let [x 10
      y 20]
  (+ x y))
EOF
./nrepl-eval.sh "$(cat /tmp/code.clj)"
```

### Stopping the Client

```bash
# Graceful shutdown
./nrepl-eval.sh 'QUIT'

# Or kill the process
kill $(cat /tmp/repl-client.pid)

# Force kill if needed
pkill -f nrepl-client.py
```

## Configuration

### Environment Variables

- `REPL_TIMEOUT`: Timeout in 100ms units (default: 50 = 5 seconds)
  ```bash
  export REPL_TIMEOUT=100  # 10 seconds
  ./nrepl-eval.sh '(Thread/sleep 8000)'
  ```

### File Locations

You can customize these by editing the scripts:

- **Command file**: `/tmp/repl-cmd.txt` (where commands are written)
- **Result file**: `/tmp/repl-result.txt` (where results are written)
- **Log file**: `/tmp/repl-client.log` (client logs)
- **PID file**: `/tmp/repl-client.pid` (process ID for single-instance check)

## Auto-Reconnection

The client automatically reconnects if the connection is lost:

```
[2025-01-04 14:30:15] [ERROR] Connection lost: Connection closed by server
[2025-01-04 14:30:15] [INFO] Attempting reconnection in 1s...
[2025-01-04 14:30:16] [INFO] Connected to nREPL on port 56735, session: abc123
```

Reconnection uses **exponential backoff**:
- 1st attempt: 1 second
- 2nd attempt: 2 seconds
- 3rd attempt: 4 seconds
- Max delay: 30 seconds

## Troubleshooting

### Client Not Starting

**Problem**: `ERROR: Another instance is already running`

**Solution**:
```bash
# Kill existing instance
kill $(cat /tmp/repl-client.pid)

# Or force remove PID file if process is dead
rm -f /tmp/repl-client.pid
python3 nrepl-client.py
```

---

**Problem**: `ERROR: No port specified and .nrepl-port file not found`

**Solution**:
```bash
# Option 1: Provide port explicitly
python3 nrepl-client.py 56735

# Option 2: Ensure .nrepl-port exists (lein creates this automatically)
ls -la .nrepl-port

# Option 3: Create .nrepl-port manually
echo "56735" > .nrepl-port
python3 nrepl-client.py
```

### Evaluation Errors

**Problem**: `ERROR: Timeout waiting for REPL response`

**Solution**:
```bash
# Increase timeout
export REPL_TIMEOUT=100  # 10 seconds
./nrepl-eval.sh '(your-slow-code)'

# Check if client is responsive
tail -f /tmp/repl-client.log

# Restart client if hung
kill $(cat /tmp/repl-client.pid)
python3 nrepl-client.py
```

---

**Problem**: `ERROR: REPL client not running`

**Solution**:
```bash
# Check if client process exists
ps aux | grep nrepl-client

# Start the client
python3 nrepl-client.py

# Or start in background
python3 nrepl-client.py > /tmp/repl-client.log 2>&1 &
```

---

**Problem**: Bash escaping issues with `!` in function names (e.g., `db/execute!`)

**Solution**:
```bash
# Method 1: Use heredoc to avoid shell escaping
cat > /tmp/code.clj << 'ENDCODE'
(db/execute! ["SELECT * FROM users"])
ENDCODE
./nrepl-eval.sh "$(cat /tmp/code.clj)"

# Method 2: Use single quotes (prevents history expansion)
./nrepl-eval.sh '(db/execute! ["SELECT * FROM users"])'

# Method 3: Disable history expansion temporarily
set +H
./nrepl-eval.sh '(db/execute! ["SELECT * FROM users"])'
set -H
```

### Connection Issues

**Problem**: Client keeps reconnecting

**Check**:
```bash
# View reconnection logs
tail -f /tmp/repl-client.log

# Verify REPL is running
lsof -i :56735  # Replace with your port

# Test connection manually
nc -zv localhost 56735
```

**Common causes**:
- REPL crashed or was stopped
- Firewall blocking localhost connections
- Port number mismatch

---

**Problem**: `Connection refused`

**Solution**:
```bash
# Ensure REPL is running
lein repl
# or
clj -M:repl

# Check the port number
cat .nrepl-port

# Verify port matches
ps aux | grep nrepl-client.py
```

### Performance Issues

**Problem**: Eval is slow even with persistent client

**Check**:
```bash
# Measure actual time
time ./nrepl-eval.sh '(+ 1 2 3)'

# Check if multiple clients are running
ps aux | grep nrepl-client.py | grep -v grep
# Should only show 1 process

# Check logs for reconnection spam
tail -f /tmp/repl-client.log
```

## How It Works

### Architecture

```
┌─────────────────┐
│  Your Terminal  │
│                 │
│  nrepl-eval.sh  │
└────────┬────────┘
         │ writes to
         ▼
┌─────────────────┐
│ /tmp/repl-cmd.txt│
└────────┬────────┘
         │ reads from
         ▼
┌─────────────────┐      ┌──────────────┐
│ nrepl-client.py │◄────►│ Clojure REPL │
│  (persistent)   │ TCP  │   (nREPL)    │
└────────┬────────┘      └──────────────┘
         │ writes to
         ▼
┌─────────────────┐
│/tmp/repl-result.txt│
└────────┬────────┘
         │ reads from
         ▼
┌─────────────────┐
│  Your Terminal  │
│                 │
│  (shows result) │
└─────────────────┘
```

### Why It's Fast

1. **Persistent Connection**: TCP socket stays open, avoiding connection overhead
2. **Session Reuse**: nREPL session is maintained across evaluations
3. **File-Based IPC**: Simple, fast communication via temp files
4. **No JVM Startup**: Clojure REPL is already running

### Comparison

| Method | Time | Overhead |
|--------|------|----------|
| `lein repl :connect` | ~1100ms | New connection + JVM overhead |
| `python-nrepl-client` | ~500ms | New connection per call |
| **nrepl-fast-client** | **~110ms** | **File I/O only** |

## Integration Examples

### With Claude Code

```bash
# In your AI-assisted coding session
./nrepl-eval.sh '(require '\''[myapp.db :as db] :reload)'
./nrepl-eval.sh '(db/query "SELECT COUNT(*) FROM users")'
```

### With Git Hooks

```bash
# .git/hooks/pre-commit
#!/bin/bash
# Run tests before commit using fast REPL client

./nrepl-eval.sh '(require '\''[clojure.test])'
./nrepl-eval.sh '(clojure.test/run-tests '\''myapp.core-test)'
```

### With CI/CD

```bash
# Start REPL in background
lein repl &
sleep 5  # Wait for REPL to start

# Start fast client
python3 nrepl-client.py &
sleep 2

# Run tests
./nrepl-eval.sh '(require '\''[clojure.test])'
./nrepl-eval.sh '(clojure.test/run-all-tests)'
```

## Advanced Usage

### Custom Port Discovery

```python
# Modify find_port() in nrepl-client.py
def find_port():
    # Try environment variable
    if "NREPL_PORT" in os.environ:
        return int(os.environ["NREPL_PORT"])

    # Try config file
    config_file = Path("~/.clojure/nrepl-port").expanduser()
    if config_file.exists():
        return int(config_file.read_text().strip())

    # Default port
    return 7888
```

### Multiple Projects

```bash
# Project 1 (port 7888)
cd ~/project1
python3 ~/nrepl-fast-client/nrepl-client.py 7888 &

# Project 2 (port 7889)
cd ~/project2
python3 ~/nrepl-fast-client/nrepl-client.py 7889 &

# Note: Each needs different temp file locations
# Edit CMD_FILE, RESULT_FILE in scripts to use project-specific paths
```

### Debugging

```bash
# Enable verbose logging (modify Python script)
# Change POLL_INTERVAL to see every iteration
POLL_INTERVAL = 1.0  # 1 second

# Watch logs in real-time
tail -f /tmp/repl-client.log

# See all communication
# Add this after line "self.sock.sendall(msg)":
self.log(f"SENT: {msg[:100]}")
# Add this after "chunk = self.sock.recv(8192)":
self.log(f"RECV: {chunk[:100]}")
```

## Contributing

Contributions welcome! Please:
- Test on macOS, Linux, and Windows (WSL)
- Maintain Python 3.6+ compatibility
- Update README with new features
- Add examples for common use cases

## License

MIT License - see LICENSE file

## Credits

Developed for fast REPL-driven development with AI coding assistants like Claude Code.

Based on the nREPL protocol: https://nrepl.org/