# GameSync - Professional Gaming Network Tool

A powerful, lightweight desktop application designed for gamers to easily set up port forwarding for online gaming, with advanced macro support and AI-powered grab detection. Optimized for fighting games like Tekken 8, Street Fighter 6, and other peer-to-peer games.

## 🌟 Key Features

### 🚀 Port Forwarding
- **Game Presets**: Pre-configured port forwarding for popular fighting games (Tekken 7/8, Street Fighter 6, MK1, DBFZ)
- **One-Click Setup**: Start/stop forwarding with a single click or keyboard shortcut (Ctrl+S)
- **Connection Testing**: Verify your port forwarding is working (Ctrl+T)
- **Real-time Status**: Monitor your connection status with visual indicators
- **Connection Stats**: View detailed ping statistics to Google DNS and Cloudflare DNS
- **Lightweight**: <50MB memory footprint, <1% CPU usage

### 🎯 Advanced Macro System
- **Keyboard Hotkeys**: Create custom button sequences (e.g., "forward forward forward+button2")
- **Controller Support**: Trigger macros with DS4/Xbox controller buttons (LT, RT, LB, RB, etc.)
- **Ultra-fast Execution**: Optimized for frame-perfect gaming inputs
- **Customizable Timing**: Configure repeat count, step delays, and hold duration
- **Key Aliasing**: Map game actions to keyboard keys (forward→right, button1→z)
- **Pre-configured Tekken 8 Grab Breakers**: F key or RT for rapid button1 spam, G key or RB for dual button spam

### 🤖 Intelligent Auto Grab Detection
**Two detection modes - Memory-based (recommended) and Screen-based (fallback)!**

#### Memory-Based Detection (Preferred)
- **Direct Memory Reading**: Reads Tekken 8 process memory for grab states
- **100% Accurate**: No false positives, instant detection
- **Zero Visual Dependency**: Works regardless of graphics settings
- **Requires**: `psutil` package and Administrator privileges
- **Best Performance**: Minimal CPU usage, fastest response time

#### Screen-Based Detection (Fallback)
- **Visual Analysis**: Monitors screen for grab indicators using computer vision
- **Smart Detection**: Analyzes damage flashes, screen effects, and character proximity
- **Adjustable Sensitivity**: Fine-tune detection accuracy (0.1-1.0)
- **Configurable Scan Rate**: Balance between responsiveness and performance (0.05-0.5s)
- **Requires**: `opencv-python`, `numpy`, `pillow` packages

### 🎨 Modern User Interface
- **Dark Gaming Theme**: Eye-friendly dark UI with neon accent colors
- **Responsive Design**: Scales beautifully from default size to fullscreen
- **Scrollable Layout**: Access all features with smooth mouse wheel scrolling
- **Keyboard Shortcuts**: Quick access to all major functions
  - `Ctrl+S`: Start/Stop forwarding
  - `Ctrl+T`: Test connection
  - `F7`: View connection stats
  - `Ctrl+L`: View logs
  - `Ctrl+G`: Open settings

## 🤖 Auto Grab Detection Setup

### Prerequisites

**Option 1: Memory-Based Detection (Recommended)**
```bash
pip install psutil
```
Then run GameSync as Administrator for memory access permissions.

**Option 2: Screen-Based Detection (Fallback)**
```bash
python install_dependencies.py
```
Or manually install:
```bash
pip install opencv-python numpy pillow
```

### How to Use
1. **Enable Auto Grab Detection**: Check the "Enable Auto Grab Break" checkbox in the GUI
2. **For Memory-Based Detection**:
   - Run GameSync as Administrator
   - That's it! Detection is automatic and 100% accurate
3. **For Screen-Based Detection**:
   - **Adjust Sensitivity**: Use the sensitivity slider (0.1-1.0)
     - Higher values = more sensitive detection
     - Lower values = fewer false positives
     - Recommended: 0.7
   - **Set Scan Rate**: Use the scan rate slider (0.05-0.5 seconds)
     - Lower values = faster response but higher CPU usage
     - Higher values = lower CPU usage but slower response
     - Recommended: 0.1s

### How It Works

**Memory-Based Detection:**
- Directly reads Tekken 8 process memory to detect grab animations
- Instant, 100% accurate detection with zero false positives
- Works in any graphics mode, fullscreen or windowed

**Screen-Based Detection:**
The system monitors your screen for:
- **Damage Flash**: Red/orange colors in health bar area during grab impact
- **Screen Effects**: Visual effects and particle systems during grab animations
- **Character Proximity**: Close-range indicators suggesting potential grabs

When a grab is detected (by either method), GameSync automatically executes your configured grab breaking macro (button1+button2 spam or button1 rapid spam).

## 🎮 Supported Games

| Game | Ports | Protocol |
|------|-------|----------|
| **Tekken 8** | 7777-7778 | TCP |
| **Tekken 7** | 7777 | TCP |
| **Street Fighter 6** | 7100-7200 | TCP |
| **Mortal Kombat 1** | 7777-7778 | TCP |
| **Dragon Ball FighterZ** | 7777 | TCP |
| **Custom** | User-defined | TCP |

## 📦 Installation

### Quick Start
1. **Clone or download** this repository
   ```bash
   git clone https://github.com/yourusername/portforwarding-app.git
   cd portforwarding-app
   ```

2. **Install core dependencies**:
   ```bash
   python install_dependencies.py
   ```
   This installs all required packages including psutil for memory-based grab detection.

3. **Run the application**:
   ```bash
   python main.py
   ```

### Optional Enhancements
- **For controller support**: Already included via `inputs` package
- **For screen-based grab detection**: Installed automatically via `install_dependencies.py`
- **For better game input simulation**:
  ```bash
  pip install pydirectinput
  ```

## 🚀 Usage Guide

### Basic Setup
1. **Launch GameSync**: Run `python main.py` (use Administrator mode for advanced features)
2. **Select your game** from the dropdown menu
3. **Click "START FORWARDING"** or press `Ctrl+S`
4. **Verify connection** by clicking "TEST CONNECTION" or pressing `Ctrl+T`
5. **Play your game** with optimized networking!

### Setting Up Macros
1. Click the **"Macros"** button or press the macro button in the GUI
2. **Add a new macro**:
   - **Trigger key**: Keyboard key or combination (e.g., `F9`, `ctrl+alt+m`)
   - **Controller trigger**: Optional controller button (LT, RT, LB, RB, A, B, X, Y, DPad)
   - **Sequence**: Button combination (e.g., `forward forward forward+button2`)
   - **Repeat**: Number of times to execute (default: 1)
   - **Step delay**: Milliseconds between each step (default: 0)
   - **Hold**: Milliseconds to hold each button (default: 1)
3. **Configure key aliases** to map game actions to your keyboard layout
4. **Click "Save"** to activate macros

### Pre-configured Tekken 8 Grab Breakers
GameSync comes with grab breaking macros out of the box:
- **Press `F`** or **RT (controller)**: Rapid button1 spam (8 repetitions)
- **Press `G`** or **RB (controller)**: Dual button1+button2 spam (6 repetitions)

### Using Auto Grab Detection
1. Ensure you have the required dependencies installed
2. Run GameSync **as Administrator** (for memory-based detection)
3. Check **"Enable Auto Grab Break"** in the Auto Grab Detection panel
4. Adjust sensitivity and scan rate if using screen-based detection
5. Launch Tekken 8 and play - grabs will be broken automatically!

## 💻 System Requirements

### Minimum Requirements
- **OS**: Windows 10/11 (64-bit)
- **Python**: 3.8 or higher
- **RAM**: 100MB available
- **CPU**: Any modern processor (<1% CPU usage)
- **Dependencies**: See `requirements.txt`

### Recommended
- **Python**: 3.10+
- **Administrator privileges** for advanced features (memory-based grab detection, global hotkeys)
- **Controller**: DS4 (DualShock 4) or Xbox controller for controller macro support

### Core Dependencies
```
keyboard==0.13.5
pynput==1.7.6
inputs==0.5
psutil==5.9.5  # For memory-based grab detection
```

### Optional Dependencies
```
opencv-python==4.8.0  # For screen-based grab detection
numpy==1.24.3         # For screen-based grab detection
pillow==10.0.0        # For screen-based grab detection
pydirectinput==1.0.4  # For better game input simulation
```

## 🛠️ Troubleshooting

### Auto Grab Detection Issues

**Memory-Based Detection Not Working?**
- ✅ Run GameSync **as Administrator**
- ✅ Ensure `psutil` is installed: `pip install psutil`
- ✅ Verify Tekken 8 process is running
- ✅ Check Windows Defender/antivirus isn't blocking memory access

**Screen-Based Detection Not Working?**
- ✅ Install required dependencies: `pip install opencv-python numpy pillow`
- ✅ Ensure game window is visible (not minimized)
- ✅ Try adjusting sensitivity (start at 0.7)
- ✅ Ensure Tekken 8 is in fullscreen or windowed mode
- ✅ Check that detection region matches your screen resolution

**False Positives/Missed Detections?**
- 📊 For screen-based: Adjust sensitivity slider
  - Too many false positives → Lower sensitivity (0.5-0.6)
  - Missing grabs → Increase sensitivity (0.8-0.9)
- ⚡ Adjust scan rate for performance balance
- 🎯 For memory-based: Should be 100% accurate, check Administrator mode

### Port Forwarding Issues

**Ports Won't Start?**
- ✅ Check if ports are already in use by another application
- ✅ Run GameSync as Administrator
- ✅ Verify Windows Firewall allows the ports
- ✅ Try different port numbers in Custom configuration

**Connection Test Fails?**
- ✅ Ensure port forwarding is active (green status)
- ✅ Check router port forwarding settings
- ✅ Verify game is using the correct ports
- ✅ Temporarily disable antivirus/firewall to test

### Macro Issues

**Macros Not Triggering?**
- ✅ Run GameSync as Administrator (required for global hotkeys)
- ✅ Ensure game window is focused
- ✅ Check macro configuration is saved
- ✅ Verify key aliases match your game controls
- ✅ Install `pydirectinput` for better game compatibility: `pip install pydirectinput`

**Controller Macros Not Working?**
- ✅ Install `inputs` package: `pip install inputs`
- ✅ Ensure controller is connected before launching GameSync
- ✅ Verify controller is recognized by Windows
- ✅ Try unplugging and replugging the controller

### GUI Issues

**Window Too Small?**
- ✅ Use mouse wheel to scroll through all options
- ✅ Resize window or maximize for better view
- ✅ All elements scale responsively with window size

**Elements Not Expanding When Maximized?**
- ✅ Restart the application
- ✅ Check you're running the latest version

## 📝 Configuration Files

GameSync saves your settings in `game_config.json`:
- Game presets and custom ports
- Macro configurations
- Key aliases
- Auto grab detection settings

To reset to defaults, delete `game_config.json` or use "Reset to Defaults" in Settings.

## ⚠️ Important Notes

- **Administrator Privileges**: Required for memory-based grab detection and global keyboard hotkeys
- **Anti-Cheat Compatibility**: This tool does NOT modify game files or memory in a way that triggers anti-cheat. However, use at your own discretion in online competitive play.
- **Performance**: Memory-based detection is significantly more efficient and accurate than screen-based detection
- **Controller Support**: Works with DS4, Xbox, and most standard game controllers

## 📜 License

This project is for **educational and personal use only**. The developers are not responsible for any misuse of this software. Use responsibly and in accordance with game terms of service.

## 🤝 Contributing

Contributions are welcome! Feel free to:
- Report bugs via [GitHub Issues](https://github.com/yourusername/portforwarding-app/issues)
- Submit feature requests
- Create pull requests with improvements
- Share your custom macro configurations

## 🙏 Credits

- Built with Python and tkinter
- Uses `psutil` for memory access
- Uses `opencv-python` for computer vision
- Controller support via `inputs` package
- Macro system powered by `keyboard` and `pynput`

## 📞 Support

Having issues? Check the Troubleshooting section above or create an issue on GitHub with:
- Your Windows version
- Python version (`python --version`)
- Error messages or screenshots
- Steps to reproduce the issue

---

**Made with ❤️ for the fighting game community**


