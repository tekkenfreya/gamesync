#!/usr/bin/env python3
"""
Installation script for GameSync dependencies
"""

import subprocess
import sys
import os

def install_package(package):
    """Install a package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✓ Successfully installed {package}")
        return True
    except subprocess.CalledProcessError:
        print(f"✗ Failed to install {package}")
        return False

def main():
    print("🎮 GameSync Dependency Installer")
    print("=" * 40)
    
    # Core dependencies
    print("\n📦 Installing core dependencies...")
    core_packages = [
        "keyboard>=0.13.5",
        "pydirectinput>=1.0.4"
    ]
    
    for package in core_packages:
        install_package(package)
    
    # Memory-based grab detection (preferred)
    print("\n🤖 Installing memory-based grab detection dependencies...")
    memory_grab_packages = [
        "psutil>=5.8.0"
    ]
    
    memory_grab_success = True
    for package in memory_grab_packages:
        if not install_package(package):
            memory_grab_success = False
    
    # Screen-based grab detection (fallback)
    print("\n📺 Installing screen-based grab detection dependencies (fallback)...")
    screen_grab_packages = [
        "opencv-python>=4.5.0",
        "numpy>=1.21.0", 
        "pillow>=8.0.0"
    ]
    
    screen_grab_success = True
    for package in screen_grab_packages:
        if not install_package(package):
            screen_grab_success = False
    
    # Controller support
    print("\n🎮 Installing controller support...")
    controller_packages = [
        "inputs>=0.5",
        "pygame>=2.0.0"
    ]
    
    for package in controller_packages:
        install_package(package)
    
    print("\n" + "=" * 40)
    if memory_grab_success:
        print("✅ Memory-based grab detection dependencies installed!")
        print("This is the preferred method - more accurate and faster.")
    elif screen_grab_success:
        print("⚠️  Memory-based detection failed, but screen-based detection is available.")
        print("This is a fallback method - less accurate but still functional.")
    else:
        print("❌ Grab detection dependencies failed to install.")
        print("Grab detection will not be available, but other features will work.")
    
    print("\n🚀 You can now run GameSync with: python main.py")

if __name__ == "__main__":
    main()

