# GameSync — Development Guidelines

> **Purpose:** Standard development rules and best practices
> **Stack:** Python 3.8+, tkinter, threading, psutil, OpenCV, keyboard, pydirectinput

---

## Critical Rules

### 1. No AI Attribution — Absolute
- Never mention AI, Claude, or any AI assistant in commit messages, code comments, or documentation
- No `Co-Authored-By` lines of any kind in commits

### 2. Always Read First
- Read the relevant module file before editing it
- Check `game_config.json` before adding new config keys — all game presets live there
- Check the existing class/function list in a module before creating new ones

### 3. Zero Hallucination
- Never call a method, import a module, or reference a constant without confirming it exists
- Never assume a library function signature — check the actual docs or source
- Verify `game_config.json` key names exactly before reading or writing them

### 4. Plan Before Executing
- State the full implementation plan before writing any code or modifying any file
- Get explicit approval before proceeding
- If scope changes mid-implementation, stop and re-plan

### 5. Production-Grade Clean Code
- No hacks, no shortcuts, no commented-out code, no dead code
- No bloating — do not add dependencies unless absolutely necessary; every package has a runtime cost
- No over-engineering — solve only what is asked, nothing more
- No bare `except:` — always catch specific exception types
- Type hints required on all function signatures (already enforced in most modules — keep it consistent)
- Every function does one thing
- No `print()` left in production code — use the logging pattern or suppress

### 6. AI Temperature — Precision First
- **Development approach:** Claude must be precision-first and deterministic — follow existing patterns exactly, no creative liberties, no unsolicited refactoring or improvements beyond what is asked
- **LLM calls in this codebase:** None currently. If ever added: structured output → `temperature: 0`, creative → `temperature: 0.7` max
- Never exceed `temperature: 0.7` in any LLM call

---

## Project Structure

```
portforwarding-app/
├── main.py                  # GUI app (GamePortForwardingApp class) — entry point
├── port_forwarder.py        # TCP socket relay logic
├── macro_manager.py         # Keyboard macro execution
├── controller_listener.py   # Game controller input handling
├── memory_grab_detector.py  # Direct memory reading (Tekken 8)
├── auto_grab_detector.py    # OpenCV screen-based fallback detection
├── install_dependencies.py  # pip installer script
├── test_macro.py            # Unit test for macro system
├── game_config.json         # All game presets and user settings
└── CLAUDE.md
```

---

## Naming Conventions (PEP 8)

| Context | Convention | Example |
|---------|------------|---------|
| Variables and functions | snake_case | `local_port`, `start_forwarding()` |
| Classes | PascalCase | `GamePortForwardingApp`, `PortForwarder` |
| Constants | UPPER_SNAKE_CASE | `DEFAULT_TIMEOUT`, `MAX_RETRIES` |
| Private methods/attrs | leading underscore | `_handle_connections()`, `_lock` |
| Module files | snake_case | `port_forwarder.py`, `macro_manager.py` |

---

## Module Responsibilities (Single Responsibility — Do Not Merge)

| Module | Sole Responsibility |
|--------|---------------------|
| `main.py` | tkinter GUI, app state, user interaction only |
| `port_forwarder.py` | Socket creation, TCP relay, connection stats |
| `macro_manager.py` | Keyboard/controller macro execution and timing |
| `controller_listener.py` | Gamepad input capture only |
| `memory_grab_detector.py` | Tekken 8 memory reading only |
| `auto_grab_detector.py` | OpenCV screen analysis only |

Never add logic to `main.py` that belongs in a service module. Never add GUI code to service modules.

---

## Threading Rules

- All GUI updates must happen on the main thread — use `root.after(0, callback)` to schedule from threads
- Every shared mutable state requires a `threading.Lock()` — never read/write shared data without acquiring the lock
- Always set `daemon=True` on background threads so they die when the main process exits
- Always join threads on shutdown — never leave orphaned threads

---

## Error Handling

```python
# CORRECT — catch specific exceptions
try:
    socket.connect((host, port))
except ConnectionRefusedError:
    self._update_status("Connection refused")
except OSError as e:
    self._update_status(f"Network error: {e}")

# WRONG — never do this
try:
    socket.connect((host, port))
except:
    pass
```

---

## Type Hint Standard

All function signatures must include type hints:

```python
# CORRECT
def start_forwarding(self, local_port: int, target_host: str, target_port: int) -> bool:

# WRONG
def start_forwarding(self, local_port, target_host, target_port):
```

Use `Optional[X]` for nullable returns. Import from `typing` for Python 3.8 compatibility:
```python
from typing import Dict, List, Optional, Tuple
```

---

## Config Rules

- All game presets and user settings live in `game_config.json` — never hardcode port numbers or game names in Python code
- Always validate config keys exist before reading — use `.get()` with a default, never direct key access on untrusted data
- Never write to `game_config.json` from a background thread — schedule via `root.after()`

---

## tkinter GUI Rules

- All widget creation and updates on the main thread only
- Use `root.after(interval_ms, callback)` for recurring UI updates (e.g., ping stats refresh)
- Never call `time.sleep()` on the main thread — it freezes the GUI
- Destroy widgets explicitly when removing dynamic content (e.g., `widget.destroy()`)

---

## Git Workflow

```
feat(macro): add controller trigger support
fix(forwarder): handle ConnectionRefusedError on startup
refactor(main): move grab detection init to GrabDetector class
```

- No mention of AI, Claude, or any AI tool in any commit message
- No `Co-Authored-By` lines of any kind

---

## Commands

```bash
python main.py                  # Run app
python test_macro.py            # Run macro unit test
python install_dependencies.py  # Install all requirements
pip install -r requirements.txt # Alternative install
```
