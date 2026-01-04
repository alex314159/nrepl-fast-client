#!/usr/bin/env python3
"""
Fast persistent nREPL client with auto-reconnection.

Usage:
  python3 nrepl-client.py [PORT]

If PORT is not provided, attempts to read from .nrepl-port file.
"""
import socket
import sys
import os
import time
import signal
from pathlib import Path

# Configuration
CMD_FILE = "/tmp/repl-cmd.txt"
RESULT_FILE = "/tmp/repl-result.txt"
LOG_FILE = "/tmp/repl-client.log"
PID_FILE = "/tmp/repl-client.pid"
POLL_INTERVAL = 0.01  # 10ms
MAX_RECONNECT_DELAY = 30  # seconds
INITIAL_RECONNECT_DELAY = 1  # seconds

class NReplClient:
    def __init__(self, port):
        self.port = port
        self.sock = None
        self.session_id = None
        self.running = True
        self.reconnect_delay = INITIAL_RECONNECT_DELAY

    def log(self, message, level="INFO"):
        """Write to log file with timestamp."""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] [{level}] {message}\n"
        with open(LOG_FILE, 'a') as f:
            f.write(log_msg)
        print(log_msg.strip(), file=sys.stderr)

    def encode(self, obj):
        """Bencode encoder."""
        if isinstance(obj, int):
            return f"i{obj}e".encode()
        elif isinstance(obj, str):
            return f"{len(obj.encode())}:{obj}".encode()
        elif isinstance(obj, bytes):
            return f"{len(obj)}:".encode() + obj
        elif isinstance(obj, list):
            return b"l" + b"".join(self.encode(x) for x in obj) + b"e"
        elif isinstance(obj, dict):
            items = b"".join(self.encode(k) + self.encode(v) for k, v in sorted(obj.items()))
            return b"d" + items + b"e"

    def decode(self, data):
        """Bencode decoder."""
        def parse(data, pos):
            if data[pos:pos+1] == b'i':
                end = data.index(b'e', pos)
                return int(data[pos+1:end]), end + 1
            elif data[pos:pos+1] == b'l':
                items, pos = [], pos + 1
                while data[pos:pos+1] != b'e':
                    item, pos = parse(data, pos)
                    items.append(item)
                return items, pos + 1
            elif data[pos:pos+1] == b'd':
                items, pos = {}, pos + 1
                while data[pos:pos+1] != b'e':
                    key, pos = parse(data, pos)
                    val, pos = parse(data, pos)
                    items[key.decode() if isinstance(key, bytes) else key] = val
                return items, pos + 1
            elif data[pos:pos+1].isdigit():
                colon = data.index(b':', pos)
                length = int(data[pos:colon])
                start = colon + 1
                return data[start:start+length], start + length
            raise ValueError(f"Invalid bencode at position {pos}")

        return parse(data, 0)[0]

    def connect(self):
        """Connect to nREPL server and establish session."""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)  # 5 second timeout for connection
            self.sock.connect(("127.0.0.1", self.port))

            # Send clone message to get session
            msg = self.encode({"op": "clone"})
            self.sock.sendall(msg)

            # Read response
            response = self.sock.recv(8192)
            self.session_id = self.decode(response).get("new-session")

            self.log(f"Connected to nREPL on port {self.port}, session: {self.session_id}")
            self.reconnect_delay = INITIAL_RECONNECT_DELAY  # Reset on successful connection
            return True

        except Exception as e:
            self.log(f"Connection failed: {e}", "ERROR")
            if self.sock:
                self.sock.close()
                self.sock = None
            return False

    def reconnect(self):
        """Attempt to reconnect with exponential backoff."""
        self.log(f"Attempting reconnection in {self.reconnect_delay}s...")
        time.sleep(self.reconnect_delay)

        if self.connect():
            return True

        # Exponential backoff
        self.reconnect_delay = min(self.reconnect_delay * 2, MAX_RECONNECT_DELAY)
        return False

    def eval_code(self, code):
        """Evaluate Clojure code and return result."""
        try:
            msg = self.encode({
                "op": "eval",
                "code": code,
                "session": self.session_id
            })
            self.sock.sendall(msg)

            # Collect all responses
            results = []
            while True:
                chunk = self.sock.recv(8192)
                if not chunk:
                    raise ConnectionError("Connection closed by server")

                resp = self.decode(chunk)

                if "value" in resp:
                    results.append(resp["value"].decode() if isinstance(resp["value"], bytes) else str(resp["value"]))
                if "out" in resp:
                    results.append(resp["out"].decode() if isinstance(resp["out"], bytes) else str(resp["out"]))
                if "err" in resp:
                    results.append("ERROR: " + (resp["err"].decode() if isinstance(resp["err"], bytes) else str(resp["err"])))

                if "status" in resp and ("done" in resp["status"] or b"done" in resp["status"]):
                    break

            return '\n'.join(results) if results else "nil"

        except Exception as e:
            self.log(f"Eval error: {e}", "ERROR")
            raise

    def process_command(self, code):
        """Process a command from the command file."""
        try:
            if code.strip() == "QUIT":
                self.log("Received QUIT command")
                self.running = False
                return "Shutting down"

            result = self.eval_code(code)
            return result

        except Exception as e:
            self.log(f"Command processing error: {e}", "ERROR")
            return f"ERROR: {e}"

    def run(self):
        """Main event loop."""
        # Clean up any existing files
        for f in [CMD_FILE, RESULT_FILE]:
            if os.path.exists(f):
                os.remove(f)

        last_mtime = 0
        self.log("Ready for commands...")

        while self.running:
            try:
                # Check if we're connected
                if not self.sock:
                    if not self.reconnect():
                        continue

                # Check for new commands
                if os.path.exists(CMD_FILE):
                    mtime = os.path.getmtime(CMD_FILE)
                    if mtime > last_mtime:
                        last_mtime = mtime

                        # Read command
                        with open(CMD_FILE, 'r') as f:
                            code = f.read().strip()

                        self.log(f"Processing: {code[:50]}..." if len(code) > 50 else f"Processing: {code}")

                        # Process command
                        try:
                            result = self.process_command(code)

                            # Write result
                            with open(RESULT_FILE, 'w') as f:
                                f.write(result)

                            # Delete command file
                            os.remove(CMD_FILE)

                        except ConnectionError as e:
                            # Connection lost, will reconnect on next iteration
                            self.log(f"Connection lost: {e}", "ERROR")
                            self.sock.close()
                            self.sock = None
                            with open(RESULT_FILE, 'w') as f:
                                f.write(f"ERROR: Connection lost - {e}")
                            if os.path.exists(CMD_FILE):
                                os.remove(CMD_FILE)

                time.sleep(POLL_INTERVAL)

            except KeyboardInterrupt:
                self.log("Interrupted by user")
                self.running = False
            except Exception as e:
                self.log(f"Unexpected error: {e}", "ERROR")
                with open(RESULT_FILE, 'w') as f:
                    f.write(f"ERROR: {e}")
                if os.path.exists(CMD_FILE):
                    os.remove(CMD_FILE)

        # Cleanup
        if self.sock:
            self.sock.close()
        self.log("Disconnected")

def find_port():
    """Find nREPL port from .nrepl-port file or command line."""
    # Check command line argument first
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
            print(f"Using port from command line: {port}", file=sys.stderr)
            return port
        except ValueError:
            print(f"ERROR: Invalid port '{sys.argv[1]}', not a number", file=sys.stderr)
            sys.exit(1)

    # Try to read .nrepl-port file
    nrepl_port_file = Path(".nrepl-port")
    if nrepl_port_file.exists():
        try:
            port = int(nrepl_port_file.read_text().strip())
            print(f"Using port from .nrepl-port: {port}", file=sys.stderr)
            return port
        except (ValueError, IOError) as e:
            print(f"ERROR: Could not read .nrepl-port: {e}", file=sys.stderr)
            sys.exit(1)

    print("ERROR: No port specified and .nrepl-port file not found", file=sys.stderr)
    print("Usage: python3 nrepl-client.py [PORT]", file=sys.stderr)
    sys.exit(1)

def check_existing_instance():
    """Check if another instance is already running."""
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, 'r') as f:
                old_pid = int(f.read().strip())
            # Check if process is still running
            os.kill(old_pid, 0)  # Signal 0 doesn't kill, just checks existence
            print(f"ERROR: Another instance is already running (PID {old_pid})", file=sys.stderr)
            print(f"Kill it with: kill {old_pid}", file=sys.stderr)
            sys.exit(1)
        except (OSError, ValueError):
            # Process not running or invalid PID, remove stale file
            os.remove(PID_FILE)

def cleanup_pid_file(signum=None, frame=None):
    """Remove PID file on exit."""
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)
    sys.exit(0)

def main():
    """Main entry point."""
    # Check for existing instance
    check_existing_instance()

    # Write our PID
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))

    # Setup signal handlers for cleanup
    signal.signal(signal.SIGTERM, cleanup_pid_file)
    signal.signal(signal.SIGINT, cleanup_pid_file)

    try:
        port = find_port()
        client = NReplClient(port)

        if not client.connect():
            print("ERROR: Initial connection failed", file=sys.stderr)
            cleanup_pid_file()
            sys.exit(1)

        client.run()
    finally:
        cleanup_pid_file()

if __name__ == "__main__":
    main()