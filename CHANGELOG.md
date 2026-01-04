# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2025-01-04

### Added
- Initial release of nREPL Fast Client
- Persistent nREPL connection for 10x faster code evaluation
- Auto-reconnection with exponential backoff
- Port configuration via CLI argument or `.nrepl-port` file
- Single instance protection with PID file
- Comprehensive error handling and logging
- Shell script for easy command evaluation
- Example scripts and test suite
- Full documentation with troubleshooting guide

### Features
- ~110ms evaluation time (vs ~1100ms for traditional clients)
- Zero dependencies (pure Python 3)
- Works with Leiningen, tools.deps, and other nREPL servers
- Configurable timeout for long-running operations
- Graceful shutdown handling