#!/usr/bin/env python3
"""Test macro functionality with current config"""

import json
import time
from macro_manager import MacroManager

# Load current config
with open("game_config.json", "r") as f:
    config = json.load(f)

macros = config.get("macros", [])
key_aliases = config.get("key_aliases", {})

print("Current macros:")
for i, macro in enumerate(macros):
    print(f"  {i+1}. Trigger: {macro.get('trigger', 'N/A')}")
    print(f"      Controller: {macro.get('controller', 'N/A')}")  
    print(f"      Sequence: {macro.get('sequence', 'N/A')}")
    print(f"      Repeat: {macro.get('repeat', 1)}")
    print()

print("Key aliases:")
for k, v in key_aliases.items():
    print(f"  {k} -> {v}")

# Test macro manager
print("\nTesting macro manager...")
macro_manager = MacroManager()
macro_manager.set_aliases(key_aliases)
macro_manager.set_macros(macros)

print("Macro manager configured successfully!")
print(f"Press '{macros[0].get('trigger', 'e')}' key to test macro (you have 10 seconds)")
print("Make sure notepad or a text editor is open to see the macro output")

time.sleep(10)

print("Test completed.")
macro_manager.stop()