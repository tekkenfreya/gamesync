import threading
import time

try:
    from inputs import get_gamepad, DeviceManager
    HAVE_INPUTS = True
except Exception:
    HAVE_INPUTS = False

# Try pygame as fallback for controller detection
try:
    import pygame
    HAVE_PYGAME = True
except Exception:
    HAVE_PYGAME = False


class ControllerListener:
    """Listen to controller inputs and invoke a callback for matching macros.

    Supports minimal Xbox-style mappings with the 'inputs' library on Windows.
    Left Trigger (LT) is treated as analog and fires on threshold crossing.
    """

    # Mapping of friendly names to inputs codes and activation predicates
    BUTTON_MAP = {
        # Analog triggers
        "LT": {"code": "ABS_Z", "type": "axis", "threshold": 10},      # 0-255
        "RT": {"code": "ABS_RZ", "type": "axis", "threshold": 10},     # 0-255
        # Shoulder buttons
        "LB": {"code": "BTN_TL", "type": "button"},
        "RB": {"code": "BTN_TR", "type": "button"},
        # Face buttons
        "A": {"code": "BTN_SOUTH", "type": "button"},
        "B": {"code": "BTN_EAST", "type": "button"},
        "X": {"code": "BTN_NORTH", "type": "button"},
        "Y": {"code": "BTN_WEST", "type": "button"},
        # D-Pad via HAT (axis style)
        "DPadUp": {"code": "ABS_HAT0Y", "type": "hat", "value": -1},
        "DPadDown": {"code": "ABS_HAT0Y", "type": "hat", "value": 1},
        "DPadLeft": {"code": "ABS_HAT0X", "type": "hat", "value": -1},
        "DPadRight": {"code": "ABS_HAT0X", "type": "hat", "value": 1},
    }

    def __init__(self, on_trigger):
        self.on_trigger = on_trigger  # callback(macro_dict)
        self._stop = threading.Event()
        self._thread = None
        self._controller_macros = []  # subset of macros having 'controller'
        self._state = {}
        self._cooldowns = {}  # key: friendly name -> last_fire_ts

    def set_macros(self, macros: list):
        self._controller_macros = [m for m in (macros or []) if m.get("controller")]

    def start(self):
        if not HAVE_INPUTS and not HAVE_PYGAME:
            print("Debug Controller: No controller libraries available")
            return
        if self._thread and self._thread.is_alive():
            print("Debug Controller: already running")
            return
        print(f"Debug Controller: Starting listener with {len(self._controller_macros)} macros")
        self._stop.clear()
        
        # Try pygame first since it detected your controller
        if HAVE_PYGAME:
            self._thread = threading.Thread(target=self._run_loop_pygame, daemon=True)
        else:
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run_loop_pygame(self):
        """Pygame-based controller loop for better compatibility"""
        print("Debug Controller: Starting pygame loop")
        try:
            pygame.init()
            pygame.joystick.init()
            
            if pygame.joystick.get_count() == 0:
                print("Debug Controller: No joysticks found in pygame")
                return
                
            joystick = pygame.joystick.Joystick(0)
            joystick.init()
            print(f"Debug Controller: Using {joystick.get_name()}")
            
            clock = pygame.time.Clock()
            
            while not self._stop.is_set():
                pygame.event.pump()
                
                # Check LT (axis 2 on PS4 controller, range -1 to 1)
                lt_value = joystick.get_axis(2)  # Left trigger
                # Convert from -1 to 1 range to 0 to 255 range
                lt_255 = int((lt_value + 1) * 127.5)
                
                # Check if LT crossed threshold
                prev_lt = self._state.get('pygame_LT', 0)
                self._state['pygame_LT'] = lt_255
                
                if prev_lt < 10 <= lt_255:  # Threshold crossing
                    print(f"Debug Controller: LT triggered! ({prev_lt} -> {lt_255})")
                    # Find and trigger LT macros
                    for macro in self._controller_macros:
                        if macro.get("controller") == "LT":
                            print("Debug Controller: Triggering LT macro")
                            self.on_trigger(macro)
                
                clock.tick(60)  # 60 FPS
                
        except Exception as e:
            print(f"Debug Controller: Pygame error: {e}")

    # Internal
    def _run_loop(self):
        # Blocking event loop; get_gamepad() returns on new events
        print("Debug Controller: Starting event loop")
        while not self._stop.is_set():
            try:
                events = get_gamepad()
                if events:
                    print(f"Debug Controller: Got {len(events)} events")
            except Exception as e:
                print(f"Debug Controller: Error getting gamepad events: {e}")
                time.sleep(0.05)
                continue
            for ev in events:
                print(f"Debug Controller: Event - code: {ev.code}, state: {ev.state}")
                # Update state
                self._state[ev.code] = ev.state
                # Evaluate macros that reference this code
                self._evaluate_triggers(ev.code)

    def _evaluate_triggers(self, changed_code: str):
        now = time.time()
        print(f"Debug Controller: Code changed: {changed_code}")
        for macro in self._controller_macros:
            name = str(macro.get("controller", "")).strip()
            if not name:
                continue
            mapping = self.BUTTON_MAP.get(name)
            if not mapping:
                print(f"Debug Controller: No mapping for {name}")
                continue
            code = mapping["code"]
            print(f"Debug Controller: Checking {name} (code {code}) against {changed_code}")
            if code != changed_code:
                continue

            last = self._cooldowns.get(name, 0)
            if now - last < 0.2:  # debounce 200ms
                print(f"Debug Controller: {name} in cooldown")
                continue

            if mapping["type"] == "axis":
                val = int(self._state.get(code, 0))
                threshold = int(mapping.get("threshold", 10))
                # Fire on crossing threshold upwards
                prev = int(self._state.get(f"_{code}_prev", 0))
                self._state[f"_{code}_prev"] = val
                if prev < threshold <= val:
                    print(f"Debug Controller: {name} triggered! (val {prev}->{val}, threshold {threshold})")
                    self._cooldowns[name] = now
                    self.on_trigger(macro)
            elif mapping["type"] == "button":
                pressed = int(self._state.get(code, 0)) == 1
                if pressed:
                    print(f"Debug Controller: {name} button pressed!")
                    self._cooldowns[name] = now
                    self.on_trigger(macro)
            elif mapping["type"] == "hat":
                val = int(self._state.get(code, 0))
                if val == int(mapping.get("value", 0)):
                    self._cooldowns[name] = now
                    self.on_trigger(macro)



