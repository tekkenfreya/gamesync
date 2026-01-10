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
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        
        print("Controller listener started - gamepad and keyboard controls available")
        
        # Try pygame first since it detected your controller
        if HAVE_PYGAME:
            self._thread = threading.Thread(target=self._run_loop_pygame, daemon=True)
        else:
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run_loop_pygame(self):
        """Pygame-based controller loop with reconnection detection"""
        try:
            pygame.init()
            pygame.joystick.init()
            
            joystick = None
            last_controller_count = 0
            controller_name = None
            
            clock = pygame.time.Clock()
            
            while not self._stop.is_set():
                pygame.event.pump()
                
                # Check for controller reconnection/disconnection
                current_count = pygame.joystick.get_count()
                if current_count != last_controller_count or joystick is None:
                    last_controller_count = current_count
                    
                    if current_count == 0:
                        print("No gamepad detected, keyboard controls still available...")
                        joystick = None
                        time.sleep(0.5)
                        continue
                    
                    # Initialize or reinitialize controller
                    if joystick:
                        joystick.quit()
                    
                    joystick = pygame.joystick.Joystick(0)
                    joystick.init()
                    new_name = joystick.get_name()
                    
                    if new_name != controller_name:
                        print(f"Controller connected: {new_name}")
                        controller_name = new_name
                        # Clear state when controller changes
                        self._state.clear()
                        continue
                
                if not joystick:
                    time.sleep(0.1)
                    continue
                
                # Check LT (axis 4 on this DS4 controller)
                if joystick.get_numaxes() > 4:
                    lt_value = joystick.get_axis(4)
                    lt_255 = int((lt_value + 1) * 127.5)
                    
                    # Initialize LT state if first time reading
                    if 'pygame_LT' not in self._state:
                        self._state['pygame_LT'] = lt_255
                        print(f"LT initialized to: {lt_255}")
                        continue
                    
                    prev_lt = self._state['pygame_LT']
                    self._state['pygame_LT'] = lt_255
                    
                    # Debug print to see LT values
                    if prev_lt != lt_255:
                        print(f"LT: prev={prev_lt}, current={lt_255}")
                    
                    if prev_lt < 30 and lt_255 >= 30:  # Threshold for LT trigger
                        print(f"LT TRIGGERED! prev={prev_lt}, current={lt_255}")
                        for macro in self._controller_macros:
                            if macro.get("controller") == "LT":
                                self.on_trigger(macro)
                
                # Check RT (axis 5 on PS4 controller)
                if joystick.get_numaxes() > 5:
                    rt_value = joystick.get_axis(5)
                    rt_255 = int((rt_value + 1) * 127.5)
                    prev_rt = self._state.get('pygame_RT', 121)
                    self._state['pygame_RT'] = rt_255
                    
                    if prev_rt < 150 <= rt_255:
                        for macro in self._controller_macros:
                            if macro.get("controller") == "RT":
                                self.on_trigger(macro)
                
                # Check shoulder buttons (L1/LB = button 4, R1/RB = button 5 on most DS4s)
                for btn_num, btn_name in [(4, "LB"), (5, "RB")]:
                    if joystick.get_numbuttons() > btn_num:
                        pressed = joystick.get_button(btn_num)
                        prev_pressed = self._state.get(f'pygame_{btn_name}', False)
                        self._state[f'pygame_{btn_name}'] = pressed
                        
                        if not prev_pressed and pressed:  # Button just pressed
                            for macro in self._controller_macros:
                                if macro.get("controller") == btn_name:
                                    self.on_trigger(macro)
                
                # Check face buttons (X = button 0, O = button 1, Square = button 2, Triangle = button 3)
                for btn_num, btn_name in [(0, "X"), (1, "O"), (2, "Square"), (3, "Triangle")]:
                    if joystick.get_numbuttons() > btn_num:
                        pressed = joystick.get_button(btn_num)
                        prev_pressed = self._state.get(f'pygame_{btn_name}', False)
                        self._state[f'pygame_{btn_name}'] = pressed
                        
                        if not prev_pressed and pressed:  # Button just pressed
                            for macro in self._controller_macros:
                                if macro.get("controller") == btn_name:
                                    self.on_trigger(macro)
                
                clock.tick(30)  # Reduced to 30 FPS for better performance
                
        except Exception as e:
            print(f"Controller error: {e}")
        finally:
            if joystick:
                try:
                    joystick.quit()
                except:
                    pass

    # Internal
    def _run_loop(self):
        # Blocking event loop; get_gamepad() returns on new events
        while not self._stop.is_set():
            try:
                events = get_gamepad()
            except Exception:
                time.sleep(0.05)
                continue
            for ev in events:
                # Update state
                self._state[ev.code] = ev.state
                # Evaluate macros that reference this code
                self._evaluate_triggers(ev.code)

    def _evaluate_triggers(self, changed_code: str):
        now = time.time()
        for macro in self._controller_macros:
            name = str(macro.get("controller", "")).strip()
            if not name:
                continue
            mapping = self.BUTTON_MAP.get(name)
            if not mapping:
                continue
            code = mapping["code"]
            if code != changed_code:
                continue

            last = self._cooldowns.get(name, 0)
            if now - last < 0.2:  # debounce 200ms
                continue

            if mapping["type"] == "axis":
                val = int(self._state.get(code, 0))
                threshold = int(mapping.get("threshold", 10))
                # Fire on crossing threshold upwards
                prev = int(self._state.get(f"_{code}_prev", 0))
                self._state[f"_{code}_prev"] = val
                if prev < threshold <= val:
                    self._cooldowns[name] = now
                    self.on_trigger(macro)
            elif mapping["type"] == "button":
                pressed = int(self._state.get(code, 0)) == 1
                if pressed:
                    self._cooldowns[name] = now
                    self.on_trigger(macro)
            elif mapping["type"] == "hat":
                val = int(self._state.get(code, 0))
                if val == int(mapping.get("value", 0)):
                    self._cooldowns[name] = now
                    self.on_trigger(macro)



