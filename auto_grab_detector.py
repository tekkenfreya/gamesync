import threading
import time
import cv2
import numpy as np
from PIL import ImageGrab
import os

class AutoGrabDetector:
    """Automatically detects grab states in Tekken 8 and triggers grab breaking macros"""
    
    def __init__(self, on_grab_detected):
        self.on_grab_detected = on_grab_detected  # callback function to trigger grab breaking
        self._stop = threading.Event()
        self._thread = None
        self._enabled = False
        self._last_grab_time = 0
        self._grab_cooldown = 1.0  # Increased cooldown (was 0.5 seconds)
        
        # Grab detection parameters
        self._grab_threshold = 0.85  # Increased confidence threshold (was 0.7)
        self._scan_interval = 0.1  # How often to scan for grabs (100ms)
        
        # Screen regions to monitor for grab indicators
        self._grab_regions = [
            # Health bar area (grab damage indicator)
            {"x": 0.1, "y": 0.05, "w": 0.8, "h": 0.1},
            # Character position area (grab animation)
            {"x": 0.3, "y": 0.4, "w": 0.4, "h": 0.3},
            # UI flash area (grab hit effect)
            {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
        ]
        
    def start(self):
        """Start automatic grab detection"""
        if self._thread and self._thread.is_alive():
            return
            
        self._enabled = True
        self._stop.clear()
        self._thread = threading.Thread(target=self._detection_loop, daemon=True)
        self._thread.start()
        print("Auto grab detection started")
        
    def stop(self):
        """Stop automatic grab detection"""
        self._enabled = False
        self._stop.set()
        print("Auto grab detection stopped")
        
    def set_enabled(self, enabled: bool):
        """Enable or disable grab detection"""
        self._enabled = enabled
        if enabled and not (self._thread and self._thread.is_alive()):
            self.start()
        elif not enabled:
            self.stop()
            
    def _detection_loop(self):
        """Main detection loop that continuously monitors for grabs"""
        while not self._stop.is_set() and self._enabled:
            try:
                if self._detect_grab():
                    self._trigger_grab_break()
                    
                time.sleep(self._scan_interval)
                
            except Exception as e:
                print(f"Grab detection error: {e}")
                time.sleep(0.5)
                
    def _detect_grab(self) -> bool:
        """Detect if player is currently being grabbed"""
        try:
            # Take screenshot
            screenshot = ImageGrab.grab()
            screen_np = np.array(screenshot)
            
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(screen_np, cv2.COLOR_RGB2HSV)
            
            # Look for grab indicators
            grab_indicators = []
            
            # 1. Check for grab damage flash (red/orange colors)
            red_lower = np.array([0, 100, 100])
            red_upper = np.array([10, 255, 255])
            red_mask = cv2.inRange(hsv, red_lower, red_upper)
            
            orange_lower = np.array([10, 100, 100])
            orange_upper = np.array([25, 255, 255])
            orange_mask = cv2.inRange(hsv, orange_lower, orange_upper)
            
            damage_mask = cv2.bitwise_or(red_mask, orange_mask)
            
            # Check if there's significant red/orange in health bar area
            health_region = self._get_screen_region(screen_np, self._grab_regions[0])
            health_damage = np.sum(damage_mask) / (health_region.shape[0] * health_region.shape[1])
            
            if health_damage > 0.1:  # 10% of health bar area is red/orange
                grab_indicators.append(("damage_flash", health_damage))
            
            # 2. Check for screen shake/flash effects
            # Convert to grayscale for motion detection
            gray = cv2.cvtColor(screen_np, cv2.COLOR_RGB2GRAY)
            
            # Simple edge detection for screen effects
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges) / (edges.shape[0] * edges.shape[1])
            
            if edge_density > 1000:  # High edge density indicates screen effects
                grab_indicators.append(("screen_effects", edge_density))
            
            # 3. Check for character proximity (grab range)
            char_region = self._get_screen_region(screen_np, self._grab_regions[1])
            char_hsv = cv2.cvtColor(char_region, cv2.COLOR_RGB2HSV)
            
            # Look for skin tones or character colors
            skin_lower = np.array([0, 20, 70])
            skin_upper = np.array([20, 255, 255])
            skin_mask = cv2.inRange(char_hsv, skin_lower, skin_upper)
            
            skin_density = np.sum(skin_mask) / (skin_mask.shape[0] * skin_mask.shape[1])
            
            if skin_density > 0.3:  # High skin tone density indicates close proximity
                grab_indicators.append(("character_proximity", skin_density))
            
            # Determine if grab is detected based on indicators
            if len(grab_indicators) >= 3:  # Need at least 3 indicators (was 2)
                total_confidence = sum(conf for _, conf in grab_indicators) / len(grab_indicators)
                
                # Debug output
                if total_confidence > 0.5:  # Only show high confidence detections
                    print(f"Debug: {len(grab_indicators)} indicators, confidence: {total_confidence:.2f}")
                    for indicator, conf in grab_indicators:
                        print(f"  - {indicator}: {conf:.2f}")
                
                return total_confidence > self._grab_threshold
                
            return False
            
        except Exception as e:
            print(f"Grab detection error: {e}")
            return False
            
    def _get_screen_region(self, screen, region):
        """Extract a region from the screen based on relative coordinates"""
        h, w = screen.shape[:2]
        x = int(region["x"] * w)
        y = int(region["y"] * h)
        width = int(region["w"] * w)
        height = int(region["h"] * h)
        
        return screen[y:y+height, x:x+width]
        
    def _trigger_grab_break(self):
        """Trigger the grab breaking macro"""
        now = time.time()
        if now - self._last_grab_time < self._grab_cooldown:
            return  # Still in cooldown
            
        self._last_grab_time = now
        print("GRAB DETECTED! Triggering auto grab break...")
        print(f"Cooldown: {self._grab_cooldown}s, Threshold: {self._grab_threshold}")
        
        # Call the callback to trigger grab breaking
        if self.on_grab_detected:
            self.on_grab_detected()
            
    def set_sensitivity(self, threshold: float):
        """Set grab detection sensitivity (0.0 to 1.0)"""
        self._grab_threshold = max(0.0, min(1.0, threshold))
        
    def set_scan_rate(self, interval: float):
        """Set how often to scan for grabs (in seconds)"""
        self._scan_interval = max(0.05, interval)  # Minimum 50ms
