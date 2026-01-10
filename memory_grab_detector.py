import threading
import time
import ctypes
import ctypes.wintypes
from ctypes import wintypes
import psutil
import struct

class MemoryGrabDetector:
    """Memory-based grab detection for Tekken 8 using direct memory reading"""
    
    def __init__(self, on_grab_detected):
        self.on_grab_detected = on_grab_detected
        self._stop = threading.Event()
        self._thread = None
        self._enabled = False
        self._last_grab_time = 0
        self._grab_cooldown = 0.3  # Shorter cooldown for memory-based detection
        
        # Windows API for memory reading
        self.kernel32 = ctypes.windll.kernel32
        self.psapi = ctypes.windll.psapi
        
        # Process and memory handles
        self.process_handle = None
        self.process_id = None
        
        # Known memory patterns for Tekken 8 grab states
        self.grab_patterns = {
            "player_grabbed": 0x1,      # Player is being grabbed
            "grab_animation": 0x2,      # Grab animation is playing
            "grab_damage": 0x4,         # Grab damage is being dealt
            "grab_break_window": 0x8    # Grab break window is active
        }
        
        # Memory addresses (these need to be found dynamically)
        self.memory_addresses = {
            "game_state": None,
            "player_state": None,
            "animation_state": None,
            "damage_state": None
        }
        
        # Scan intervals
        self._scan_interval = 0.016  # 60 FPS scanning (16ms)
        
    def start(self):
        """Start memory-based grab detection"""
        if self._thread and self._thread.is_alive():
            return
            
        if not self._find_tekken_process():
            print("Tekken 8 process not found. Make sure the game is running.")
            return
            
        self._enabled = True
        self._stop.clear()
        self._thread = threading.Thread(target=self._detection_loop, daemon=True)
        self._thread.start()
        print("Memory-based grab detection started")
        
    def stop(self):
        """Stop memory-based grab detection"""
        self._enabled = False
        self._stop.set()
        
        if self.process_handle:
            self.kernel32.CloseHandle(self.process_handle)
            self.process_handle = None
            
        print("Memory-based grab detection stopped")
        
    def set_enabled(self, enabled: bool):
        """Enable or disable grab detection"""
        self._enabled = enabled
        if enabled and not (self._thread and self._thread.is_alive()):
            self.start()
        elif not enabled:
            self.stop()
            
    def _find_tekken_process(self):
        """Find Tekken 8 process and get memory access"""
        try:
            # Look for Tekken 8 process
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'].lower() in ['tekken8.exe', 'tekken8-win64-shipping.exe']:
                    self.process_id = proc.info['pid']
                    break
                    
            if not self.process_id:
                return False
                
            # Get process handle with memory reading permissions
            self.process_handle = self.kernel32.OpenProcess(
                0x0010 | 0x0020,  # PROCESS_VM_READ | PROCESS_VM_OPERATION
                False,
                self.process_id
            )
            
            if not self.process_handle:
                print(f"Failed to get process handle for Tekken 8 (PID: {self.process_id})")
                return False
                
            print(f"Successfully attached to Tekken 8 process (PID: {self.process_id})")
            
            # Find memory addresses dynamically
            self._find_memory_addresses()
            
            return True
            
        except Exception as e:
            print(f"Error finding Tekken 8 process: {e}")
            return False
            
    def _find_memory_addresses(self):
        """Dynamically find memory addresses for grab detection"""
        try:
            # This is a simplified approach - in practice, you'd need to:
            # 1. Scan for known patterns in memory
            # 2. Use pointer chains to find dynamic addresses
            # 3. Validate addresses are correct
            
            # For now, we'll use a basic memory scanning approach
            print("Scanning for grab-related memory patterns...")
            
            # Scan common memory regions for game state patterns
            self._scan_for_patterns()
            
        except Exception as e:
            print(f"Error finding memory addresses: {e}")
            
    def _scan_for_patterns(self):
        """Scan memory for known patterns to find addresses"""
        try:
            # Get process memory information
            mbi = wintypes.MEMORY_BASIC_INFORMATION()
            address = 0
            
            while self.kernel32.VirtualQueryEx(
                self.process_handle,
                address,
                ctypes.byref(mbi),
                ctypes.sizeof(mbi)
            ):
                if mbi.State == 0x1000:  # MEM_COMMIT
                    if mbi.Protect & 0x40:  # PAGE_EXECUTE_READWRITE
                        # Scan this memory region for patterns
                        self._scan_region(address, mbi.RegionSize)
                        
                address = mbi.BaseAddress + mbi.RegionSize
                
        except Exception as e:
            print(f"Error scanning memory patterns: {e}")
            
    def _scan_region(self, base_address, size):
        """Scan a memory region for grab-related patterns"""
        try:
            # Read memory chunk
            buffer = ctypes.create_string_buffer(size)
            bytes_read = ctypes.c_size_t()
            
            if self.kernel32.ReadProcessMemory(
                self.process_handle,
                base_address,
                buffer,
                size,
                ctypes.byref(bytes_read)
            ):
                # Look for known patterns
                data = buffer.raw[:bytes_read.value]
                
                # Pattern 1: Grab state flags
                grab_pattern = b'\x01\x00\x00\x00'  # Example pattern
                if grab_pattern in data:
                    offset = data.find(grab_pattern)
                    self.memory_addresses["game_state"] = base_address + offset
                    print(f"Found game state at: 0x{base_address + offset:X}")
                    
                # Pattern 2: Animation state
                anim_pattern = b'\x02\x00\x00\x00'  # Example pattern
                if anim_pattern in data:
                    offset = data.find(anim_pattern)
                    self.memory_addresses["animation_state"] = base_address + offset
                    print(f"Found animation state at: 0x{base_address + offset:X}")
                    
        except Exception as e:
            pass  # Skip regions that can't be read
            
    def _detection_loop(self):
        """Main detection loop that reads memory for grab states"""
        while not self._stop.is_set() and self._enabled:
            try:
                if self._detect_grab_memory():
                    self._trigger_grab_break()
                    
                time.sleep(self._scan_interval)
                
            except Exception as e:
                print(f"Memory detection error: {e}")
                time.sleep(0.1)
                
    def _detect_grab_memory(self) -> bool:
        """Detect grab state by reading memory directly"""
        try:
            if not self.process_handle or not self.memory_addresses["game_state"]:
                return False
                
            # Read game state from memory
            buffer = ctypes.create_string_buffer(4)
            bytes_read = ctypes.c_size_t()
            
            if self.kernel32.ReadProcessMemory(
                self.process_handle,
                self.memory_addresses["game_state"],
                buffer,
                4,
                ctypes.byref(bytes_read)
            ):
                # Parse the game state
                game_state = struct.unpack('<I', buffer.raw)[0]
                
                # Check for grab indicators
                grab_indicators = []
                
                if game_state & self.grab_patterns["player_grabbed"]:
                    grab_indicators.append("player_grabbed")
                    
                if game_state & self.grab_patterns["grab_animation"]:
                    grab_indicators.append("grab_animation")
                    
                if game_state & self.grab_patterns["grab_damage"]:
                    grab_indicators.append("grab_damage")
                    
                if game_state & self.grab_patterns["grab_break_window"]:
                    grab_indicators.append("grab_break_window")
                    
                # Determine if grab is active
                if len(grab_indicators) >= 2:
                    print(f"Memory grab detected: {grab_indicators}")
                    return True
                    
            return False
            
        except Exception as e:
            print(f"Error reading memory: {e}")
            return False
            
    def _trigger_grab_break(self):
        """Trigger the grab breaking macro"""
        now = time.time()
        if now - self._last_grab_time < self._grab_cooldown:
            return  # Still in cooldown
            
        self._last_grab_time = now
        print("MEMORY GRAB DETECTED! Triggering auto grab break...")
        
        # Call the callback to trigger grab breaking
        if self.on_grab_detected:
            self.on_grab_detected()
            
    def set_sensitivity(self, threshold: float):
        """Set detection sensitivity (not used in memory-based detection)"""
        pass  # Memory-based detection doesn't use sensitivity
        
    def set_scan_rate(self, interval: float):
        """Set how often to scan memory (in seconds)"""
        self._scan_interval = max(0.016, interval)  # Minimum 16ms (60 FPS)
        
    def get_process_info(self):
        """Get information about the attached process"""
        if self.process_id:
            return {
                "pid": self.process_id,
                "handle": self.process_handle,
                "addresses": self.memory_addresses
            }
        return None

