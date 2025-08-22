#!/usr/bin/env python3
"""Test controller detection"""

print("=== Controller Detection Test ===")

# Test 1: inputs library
print("\n1. Testing 'inputs' library:")
try:
    from inputs import DeviceManager, get_gamepad
    print("   - inputs library imported successfully")
    
    # List available devices
    devices = DeviceManager()
    print(f"   - Found {len(devices)} input devices:")
    for device in devices:
        print(f"     * {device}")
    
    # Try to get gamepad events
    try:
        events = get_gamepad()
        print("   - get_gamepad() works!")
    except Exception as e:
        print(f"   - get_gamepad() error: {e}")
        
except Exception as e:
    print(f"   - inputs library error: {e}")

# Test 2: pygame
print("\n2. Testing pygame:")
try:
    import pygame
    pygame.init()
    pygame.joystick.init()
    
    joystick_count = pygame.joystick.get_count()
    print(f"   - Found {joystick_count} joysticks")
    
    for i in range(joystick_count):
        joystick = pygame.joystick.Joystick(i)
        joystick.init()
        print(f"     * Joystick {i}: {joystick.get_name()}")
        print(f"       - Axes: {joystick.get_numaxes()}")
        print(f"       - Buttons: {joystick.get_numbuttons()}")
        
except Exception as e:
    print(f"   - pygame error: {e}")

# Test 3: Windows API
print("\n3. Testing Windows API:")
try:
    import ctypes
    from ctypes import wintypes
    
    # Basic test to see if we can access Windows gaming APIs
    user32 = ctypes.windll.user32
    print("   - Windows API accessible")
    
except Exception as e:
    print(f"   - Windows API error: {e}")

print("\n=== Test Complete ===")