import threading
import time
import os
from concurrent.futures import ThreadPoolExecutor

try:
    import keyboard as kb
except Exception:
    kb = None

try:
    import pydirectinput as pdi
except Exception:
    pdi = None

# Windows API for ultra-fast key presses
if os.name == 'nt':
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        
        # Virtual key codes for common keys
        VK_CODES = {
            'right': 0x27, 'left': 0x25, 'up': 0x26, 'down': 0x28,
            'z': 0x5A, 'x': 0x58, 'c': 0x43, 'v': 0x56,
            'a': 0x41, 'd': 0x44, 'w': 0x57, 's': 0x53,
            'i': 0x49, '8': 0x38,
        }
        HAVE_WINAPI = True
    except (OSError, AttributeError):
        HAVE_WINAPI = False
else:
    HAVE_WINAPI = False


class MacroManager:
    def __init__(self):
        self.key_aliases = {
            "forward": "right",
            "back": "left",
            "left": "a",
            "right": "d",
            "up": "up",
            "down": "down",
            "button1": "z",
            "button2": "x",
            "button3": "c",
            "button4": "v",
        }
        self.macros = []  # list of {trigger, sequence, repeat, step_delay_ms}
        self._hotkey_ids = []
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="MacroExec")

    def set_aliases(self, aliases: dict):
        if isinstance(aliases, dict):
            self.key_aliases.update(aliases)

    def set_macros(self, macros: list):
        if isinstance(macros, list):
            self.macros = macros
            self._register_hotkeys()

    def clear(self):
        self._unregister_hotkeys()

    def stop(self):
        self._unregister_hotkeys()
        self._executor.shutdown(wait=False)

    # Internal
    def _unregister_hotkeys(self):
        if kb is None:
            return
        with self._lock:
            try:
                for hk in self._hotkey_ids:
                    try:
                        kb.remove_hotkey(hk)
                    except Exception:
                        pass
            finally:
                self._hotkey_ids = []

    def _register_hotkeys(self):
        if kb is None:
            return
        self._unregister_hotkeys()
        with self._lock:
            for macro in self.macros:
                trigger = str(macro.get("trigger", "")).strip()
                if not trigger:
                    continue
                # capture macro by value in lambda default
                hk_id = kb.add_hotkey(trigger, lambda m=macro: self._run_macro_async(m))
                self._hotkey_ids.append(hk_id)

    def _run_macro_async(self, macro: dict):
        self._executor.submit(self._run_macro_safe, macro)

    # Public entrypoint to trigger a macro programmatically
    def run_macro_async(self, macro: dict):
        self._run_macro_async(macro)

    def _run_macro_safe(self, macro: dict):
        try:
            # Set higher thread priority for macro execution
            if os.name == 'nt':
                try:
                    import ctypes
                    ctypes.windll.kernel32.SetThreadPriority(
                        ctypes.windll.kernel32.GetCurrentThread(), 2  # THREAD_PRIORITY_HIGHEST
                    )
                except (OSError, AttributeError):
                    pass
            self._run_macro(macro)
        except Exception:
            pass

    def _resolve_key(self, token: str) -> str:
        token_lower = token.lower()
        return self.key_aliases.get(token_lower, token_lower)

    def _press_key_winapi(self, vk_code: int, hold_ms: int = 1):
        """Ultra-fast Windows API key press"""
        if not HAVE_WINAPI:
            return False
        try:
            # Key down
            user32.keybd_event(vk_code, 0, 0, 0)
            if hold_ms > 1:  # Only sleep if hold time is significant
                time.sleep(hold_ms / 1000.0)
            elif hold_ms == 1:  # Micro-sleep for 1ms
                time.sleep(0.001)
            # Key up
            user32.keybd_event(vk_code, 0, 2, 0)  # 2 = KEYEVENTF_KEYUP
            return True
        except (OSError, ValueError):
            return False

    def _press_chord_winapi(self, keys: list, hold_ms: int = 1):
        """Ultra-fast Windows API chord press"""
        if not HAVE_WINAPI:
            return False
        try:
            vk_codes = []
            for key in keys:
                vk = VK_CODES.get(key.lower())
                if vk:
                    vk_codes.append(vk)
            
            if not vk_codes:
                return False
                
            # Press all keys down
            for vk in vk_codes:
                user32.keybd_event(vk, 0, 0, 0)
            
            if hold_ms > 0:
                time.sleep(hold_ms / 1000.0)
                
            # Release all keys
            for vk in reversed(vk_codes):
                user32.keybd_event(vk, 0, 2, 0)
            return True
        except (OSError, ValueError):
            return False

    def _press_chord(self, keys: list, hold_ms: int = 12):
        # Use pydirectinput first for better game compatibility
        if pdi is not None:
            old_pause = getattr(pdi, 'PAUSE', 0.1)
            pdi.PAUSE = 0.0  # Disable built-in delays
            for k in keys:
                pdi.keyDown(k)
            if hold_ms > 0:
                time.sleep(hold_ms / 1000.0)
            for k in reversed(keys):
                pdi.keyUp(k)
            pdi.PAUSE = old_pause  # Restore original pause
            return
        # Try Windows API as fallback
        if HAVE_WINAPI and self._press_chord_winapi(keys, hold_ms):
            return
        # Fallback to keyboard module
        if kb is not None:
            for k in keys:
                kb.press(k)
            time.sleep(max(hold_ms, 1) / 1000.0)
            for k in reversed(keys):
                kb.release(k)

    def _press_single(self, key: str, hold_ms: int = 12):
        # Use pydirectinput first for better game compatibility
        if pdi is not None:
            old_pause = getattr(pdi, 'PAUSE', 0.1)
            pdi.PAUSE = 0.0  # Disable built-in delays
            pdi.keyDown(key)
            if hold_ms > 0:
                time.sleep(hold_ms / 1000.0)
            pdi.keyUp(key)
            pdi.PAUSE = old_pause  # Restore original pause
            return
        # Try Windows API as fallback
        if HAVE_WINAPI:
            vk = VK_CODES.get(key.lower())
            if vk and self._press_key_winapi(vk, hold_ms):
                return
        # Fallback to keyboard module
        if kb is not None:
            kb.press(key)
            time.sleep(max(hold_ms, 1) / 1000.0)
            kb.release(key)

    def _run_macro(self, macro: dict):
        sequence = str(macro.get("sequence", "")).strip()
        if not sequence:
            return
        step_delay_ms = int(macro.get("step_delay_ms", 8))
        hold_ms = int(macro.get("hold_ms", 12))
        repeat = int(macro.get("repeat", 1))

        # Parse: tokens separated by spaces; '+' denotes chord
        # Example: "forward forward forward+button2"
        tokens = [t for t in sequence.split() if t]
        if not tokens:
            return

        for _ in range(max(repeat, 1)):
            for token in tokens:
                if "+" in token:
                    chord = [self._resolve_key(x) for x in token.split("+") if x]
                    if chord:
                        self._press_chord(chord, hold_ms=hold_ms)
                else:
                    key = self._resolve_key(token)
                    self._press_single(key, hold_ms=hold_ms)
                if step_delay_ms > 0:
                    time.sleep(step_delay_ms / 1000.0)