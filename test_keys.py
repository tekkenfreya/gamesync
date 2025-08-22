import pydirectinput as pdi
import time

# Test different numpad 8 key names
key_names = [
    'num8',
    'numpad8', 
    'kp_8',
    'kp8',
    'keypad8',
    'numlock8',
    'np8'
]

print("Testing numpad 8 key names...")
print("Open notepad and watch for the number 8 to appear")
time.sleep(3)

for key_name in key_names:
    try:
        print(f"Trying: {key_name}")
        pdi.press(key_name)
        time.sleep(1)
    except Exception as e:
        print(f"  Failed: {e}")

print("Done! Check which one worked in notepad.")