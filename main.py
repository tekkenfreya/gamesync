import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from port_forwarder import PortForwarder
from macro_manager import MacroManager
from controller_listener import ControllerListener

# Try to import memory-based grab detector (preferred)
try:
    from memory_grab_detector import MemoryGrabDetector
    HAVE_MEMORY_GRAB = True
    HAVE_AUTO_GRAB = False
except ImportError:
    HAVE_MEMORY_GRAB = False
    # Fallback to screen-based detection
    try:
        from auto_grab_detector import AutoGrabDetector
        HAVE_AUTO_GRAB = True
    except ImportError:
        HAVE_AUTO_GRAB = False
        print("Grab detection not available (missing dependencies)")

class GamePortForwardingApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("GameSync")
        self.root.geometry("650x900")
        self.root.resizable(True, True)
        self.root.minsize(600, 600)
        
        # Modern dark gaming theme
        self.root.configure(bg='#1a1a1a')
        self.setup_styles()
        
        self.forwarder = PortForwarder()
        self.config_file = "game_config.json"
        self.macros = []
        self.key_aliases = {
            "forward": "right",
            "back": "left",
            "button1": "z",
            "button2": "x",
            "button3": "c",
            "button4": "v",
        }
        self.macro_manager = MacroManager()
        self.controller_listener = ControllerListener(on_trigger=self._on_controller_trigger)
        
        # Initialize grab detector (memory-based preferred, screen-based fallback)
        self.grab_detector = None
        if HAVE_MEMORY_GRAB:
            self.grab_detector = MemoryGrabDetector(on_grab_detected=self._on_auto_grab_detected)
            print("Using memory-based grab detection")
        elif HAVE_AUTO_GRAB:
            self.grab_detector = AutoGrabDetector(on_grab_detected=self._on_auto_grab_detected)
            print("Using screen-based grab detection (fallback)")
        
        self.game_presets = {
            "Tekken 7": {"ports": [7777], "protocol": "TCP"},
            "Tekken 8": {"ports": [7777, 7778], "protocol": "TCP"},
            "Street Fighter 6": {"ports": list(range(7100, 7201)), "protocol": "TCP"},
            "Mortal Kombat 1": {"ports": [7777, 7778], "protocol": "TCP"},
            "Dragon Ball FighterZ": {"ports": [7777], "protocol": "TCP"},
            "Custom": {"ports": [], "protocol": "TCP"}
        }
        
        self.current_game = tk.StringVar(value="Tekken 8")
        self.forwarding_active = False
        self.status_text = tk.StringVar(value="🎮 READY - Select a game and start forwarding")
        
        self.setup_ui()
        self.load_config()
        self.bind_hotkeys()
        # Register macros after config load
        self.macro_manager.set_aliases(self.key_aliases)
        self.macro_manager.set_macros(self.macros)
        self.controller_listener.set_macros(self.macros)
        self.controller_listener.start()
    
    def setup_styles(self):
        """Setup modern dark gaming theme"""
        self.colors = {
            'bg': '#1a1a1a',
            'fg': '#ffffff',
            'accent': '#00ff88',
            'secondary': '#2d2d2d',
            'button_bg': '#333333',
            'button_hover': '#404040',
            'frame_bg': '#252525',
            'text_bg': '#1e1e1e',
            'warning': '#ffaa00',
            'error': '#ff4444',
            'success': '#00aa44'
        }
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure frames
        style.configure('Dark.TFrame', background=self.colors['bg'])
        style.configure('Panel.TFrame', background=self.colors['frame_bg'], 
                       relief='raised', borderwidth=1)
        
        # Configure labels
        style.configure('Dark.TLabel', background=self.colors['bg'], 
                       foreground=self.colors['fg'], font=('Segoe UI', 10))
        style.configure('Title.TLabel', background=self.colors['bg'], 
                       foreground=self.colors['accent'], font=('Segoe UI', 16, 'bold'))
        style.configure('Subtitle.TLabel', background=self.colors['bg'], 
                       foreground=self.colors['fg'], font=('Segoe UI', 11, 'bold'))
        
        # Configure buttons
        style.configure('Gaming.TButton', 
                       font=('Segoe UI', 10, 'bold'),
                       foreground=self.colors['fg'],
                       background=self.colors['button_bg'],
                       borderwidth=0,
                       focuscolor='none',
                       padding=(10, 8))
        style.map('Gaming.TButton',
                 background=[('active', self.colors['button_hover']),
                           ('pressed', self.colors['accent'])])
        
        style.configure('Primary.TButton',
                       font=('Segoe UI', 11, 'bold'),
                       foreground='#000000',
                       background=self.colors['accent'],
                       borderwidth=0,
                       focuscolor='none',
                       padding=(15, 10))
        style.map('Primary.TButton',
                 background=[('active', '#00cc66'),
                           ('pressed', '#008844')])
        
        # Configure combobox
        style.configure('Gaming.TCombobox',
                       font=('Segoe UI', 10),
                       foreground=self.colors['fg'],
                       fieldbackground=self.colors['text_bg'],
                       borderwidth=0,
                       arrowcolor=self.colors['accent'])
        
        # Configure labelframes
        style.configure('Gaming.TLabelframe',
                       background=self.colors['bg'],
                       foreground=self.colors['fg'],
                       borderwidth=2,
                       relief='solid',
                       bordercolor=self.colors['secondary'])
        style.configure('Gaming.TLabelframe.Label',
                       background=self.colors['bg'],
                       foreground=self.colors['accent'],
                       font=('Segoe UI', 10, 'bold'))
        
        # Configure checkbutton
        style.configure('Dark.TCheckbutton',
                       background=self.colors['bg'],
                       foreground=self.colors['fg'],
                       font=('Segoe UI', 10))
        
    def setup_ui(self):
        # Configure root window grid weights for proper expansion
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Create canvas with scrollbar for scrollable content
        canvas = tk.Canvas(self.root, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)

        # Create main frame inside canvas
        main_frame = ttk.Frame(canvas, style='Dark.TFrame', padding="25")

        # Configure canvas scrolling
        canvas.configure(yscrollcommand=scrollbar.set)

        # Place scrollbar and canvas
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Create window in canvas
        canvas_frame = canvas.create_window((0, 0), window=main_frame, anchor="nw")

        # Update scroll region when frame changes size
        def on_frame_configure(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            # Also update canvas window width to match canvas width
            canvas_width = canvas.winfo_width()
            if canvas_width > 1:  # Wait until canvas is properly sized
                canvas.itemconfig(canvas_frame, width=canvas_width)

        main_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_frame_configure)

        # Bind mouse wheel scrolling
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        # Bind to canvas and all its children
        canvas.bind_all("<MouseWheel>", on_mousewheel)

        # Configure main_frame grid weights for responsive expansion
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        # Header
        header_frame = ttk.Frame(main_frame, style='Dark.TFrame')
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 25))
        
        title_label = ttk.Label(header_frame, text="🎮 GAMESYNC", style='Title.TLabel')
        title_label.pack()
        
        subtitle_label = ttk.Label(header_frame, text="Professional Gaming Network Tool", style='Dark.TLabel')
        subtitle_label.pack(pady=(5, 0))
        
        # Game Selection Panel
        game_panel = ttk.LabelFrame(main_frame, text="Game Selection", style='Gaming.TLabelframe', padding="15")
        game_panel.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 20))
        game_panel.grid_columnconfigure(0, weight=1)

        ttk.Label(game_panel, text="Select Game:", style='Subtitle.TLabel').grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        game_combo = ttk.Combobox(game_panel, textvariable=self.current_game, values=list(self.game_presets.keys()),
                                 state="readonly", width=35, style='Gaming.TCombobox', font=('Segoe UI', 11))
        game_combo.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        game_combo.bind("<<ComboboxSelected>>", self.on_game_changed)
        
        # Control Panel
        control_panel = ttk.LabelFrame(main_frame, text="Network Control", style='Gaming.TLabelframe', padding="15")
        control_panel.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 20))
        control_panel.grid_columnconfigure(0, weight=1)
        control_panel.grid_columnconfigure(1, weight=1)

        button_frame = ttk.Frame(control_panel, style='Dark.TFrame')
        button_frame.grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky=(tk.W, tk.E))

        self.start_button = ttk.Button(button_frame, text="🚀 START FORWARDING", command=self.toggle_forwarding, style='Primary.TButton')
        self.start_button.pack(side=tk.LEFT, padx=(0, 15), expand=True, fill=tk.X)

        self.test_button = ttk.Button(button_frame, text="🔍 TEST CONNECTION", command=self.test_connection, style='Gaming.TButton')
        self.test_button.pack(side=tk.LEFT, expand=True, fill=tk.X)
        
        # Shortcuts info
        shortcuts_frame = ttk.Frame(control_panel, style='Dark.TFrame')
        shortcuts_frame.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky=(tk.W, tk.E))

        ttk.Label(shortcuts_frame, text="⌨️ Shortcuts:", style='Subtitle.TLabel').pack(anchor=tk.W)
        shortcuts_label = ttk.Label(shortcuts_frame,
                                   text="Ctrl+S Start/Stop • Ctrl+T Test • F7 Stats • Ctrl+L Logs • Ctrl+G Settings",
                                   style='Dark.TLabel')
        shortcuts_label.pack(anchor=tk.W, pady=(5, 0), fill=tk.X)
        
        # Status Panel
        status_frame = ttk.LabelFrame(main_frame, text="Connection Status", style='Gaming.TLabelframe', padding="15")
        status_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 20))
        status_frame.grid_columnconfigure(0, weight=1)
        
        self.status_label = ttk.Label(status_frame, textvariable=self.status_text, wraplength=500,
                                    style='Dark.TLabel', font=('Segoe UI', 11))
        self.status_label.pack(fill=tk.X, expand=True)
        
        # Port Information Panel
        ports_frame = ttk.LabelFrame(main_frame, text="Port Configuration", style='Gaming.TLabelframe', padding="15")
        ports_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 20))
        ports_frame.grid_columnconfigure(0, weight=1)
        
        self.ports_text = tk.Text(ports_frame, height=5, width=60, state=tk.DISABLED,
                                 bg=self.colors['text_bg'], fg=self.colors['fg'], 
                                 font=('Consolas', 10), insertbackground=self.colors['accent'],
                                 relief='flat', borderwidth=0)
        scrollbar = ttk.Scrollbar(ports_frame, orient=tk.VERTICAL, command=self.ports_text.yview)
        self.ports_text.configure(yscrollcommand=scrollbar.set)
        
        self.ports_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Tools Panel
        tools_frame = ttk.LabelFrame(main_frame, text="Gaming Tools", style='Gaming.TLabelframe', padding="15")
        tools_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 10))
        tools_frame.grid_columnconfigure(0, weight=1)
        
        tools_buttons = ttk.Frame(tools_frame, style='Dark.TFrame')
        tools_buttons.pack(fill=tk.X, expand=True)

        ttk.Button(tools_buttons, text="⚙️ Settings", command=self.open_settings, style='Gaming.TButton').pack(side=tk.LEFT, padx=(0, 10), expand=True, fill=tk.X)
        ttk.Button(tools_buttons, text="📊 Stats", command=self.show_connection_stats, style='Gaming.TButton').pack(side=tk.LEFT, padx=(0, 10), expand=True, fill=tk.X)
        ttk.Button(tools_buttons, text="🎯 Macros", command=self.open_macros, style='Gaming.TButton').pack(side=tk.LEFT, padx=(0, 10), expand=True, fill=tk.X)
        ttk.Button(tools_buttons, text="📋 Logs", command=self.view_logs, style='Gaming.TButton').pack(side=tk.LEFT, expand=True, fill=tk.X)
        
        # Grab Detection Panel (memory-based preferred, screen-based fallback)
        if HAVE_MEMORY_GRAB or HAVE_AUTO_GRAB:
            auto_grab_frame = ttk.LabelFrame(main_frame, text="🤖 Auto Grab Detection", style='Gaming.TLabelframe', padding="15")
            auto_grab_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 10))
            auto_grab_frame.grid_columnconfigure(0, weight=1)
            
            auto_grab_controls = ttk.Frame(auto_grab_frame, style='Dark.TFrame')
            auto_grab_controls.pack(fill=tk.X, expand=True)

            self.auto_grab_var = tk.BooleanVar(value=False)
            auto_grab_check = ttk.Checkbutton(auto_grab_controls, text="Enable Auto Grab Break",
                                            variable=self.auto_grab_var,
                                            command=self._toggle_auto_grab,
                                            style='Dark.TCheckbutton')
            auto_grab_check.pack(side=tk.LEFT, padx=(0, 15))
            
            ttk.Label(auto_grab_controls, text="Sensitivity:", style='Dark.TLabel').pack(side=tk.LEFT, padx=(0, 5))
            self.sensitivity_var = tk.DoubleVar(value=0.7)
            sensitivity_scale = ttk.Scale(auto_grab_controls, from_=0.1, to=1.0, 
                                        variable=self.sensitivity_var, orient=tk.HORIZONTAL,
                                        length=150, command=self._update_sensitivity)
            sensitivity_scale.pack(side=tk.LEFT, padx=(0, 10))
            
            ttk.Label(auto_grab_controls, text="Scan Rate:", style='Dark.TLabel').pack(side=tk.LEFT, padx=(0, 5))
            self.scan_rate_var = tk.DoubleVar(value=0.1)
            scan_rate_scale = ttk.Scale(auto_grab_controls, from_=0.05, to=0.5, 
                                      variable=self.scan_rate_var, orient=tk.HORIZONTAL,
                                      length=100, command=self._update_scan_rate)
            scan_rate_scale.pack(side=tk.LEFT)
            
            # Info text
            if HAVE_MEMORY_GRAB:
                info_text = ttk.Label(auto_grab_frame,
                                    text="🔍 Memory-based grab detection - reads Tekken 8 memory directly\n"
                                         "Requires: psutil (pip install psutil) • Run as Administrator",
                                    style='Dark.TLabel', foreground='gray')
            else:
                info_text = ttk.Label(auto_grab_frame,
                                    text="🔍 Screen-based grab detection - monitors visual indicators\n"
                                         "Requires: opencv-python, numpy, pillow (pip install opencv-python numpy pillow)",
                                    style='Dark.TLabel', foreground='gray')
            info_text.pack(anchor=tk.W, pady=(10, 0), fill=tk.X)
        
        self.update_port_info()

    def bind_hotkeys(self):
        # App-focused keyboard shortcuts
        self.root.bind_all("<Control-s>", lambda e: self.toggle_forwarding())
        self.root.bind_all("<Control-t>", lambda e: self.test_connection())
        self.root.bind_all("<Control-l>", lambda e: self.view_logs())
        self.root.bind_all("<Control-g>", lambda e: self.open_settings())
        self.root.bind_all("<F7>", lambda e: self.show_connection_stats())
        
    def on_game_changed(self, event=None):
        self.update_port_info()
        
    def update_port_info(self):
        game = self.current_game.get()
        preset = self.game_presets.get(game, {})
        ports = preset.get("ports", [])
        
        self.ports_text.config(state=tk.NORMAL)
        self.ports_text.delete(1.0, tk.END)
        
        if game == "Custom":
            self.ports_text.insert(tk.END, "Custom port configuration\nClick Settings to configure ports")
        else:
            port_info = f"Game: {game}\n"
            port_info += f"Protocol: {preset.get('protocol', 'TCP')}\n"
            port_info += f"Ports: {', '.join(map(str, ports[:10]))}"
            if len(ports) > 10:
                port_info += f" ... (+{len(ports)-10} more)"
            
            self.ports_text.insert(tk.END, port_info)
            
        self.ports_text.config(state=tk.DISABLED)
        
    def toggle_forwarding(self):
        if self.forwarding_active:
            self.stop_forwarding()
        else:
            self.start_forwarding()
            
    def start_forwarding(self):
        game = self.current_game.get()
        preset = self.game_presets.get(game, {})
        ports = preset.get("ports", [])
        
        if not ports:
            messagebox.showerror("Error", "No ports configured for this game. Please select a different game or configure custom ports.")
            return
            
        success_count = 0
        failed_ports = []
        
        for port in ports:
            if self.forwarder.start_forwarding(port):
                success_count += 1
            else:
                failed_ports.append(port)
                
        if success_count > 0:
            self.forwarding_active = True
            self.start_button.config(text="🛑 STOP FORWARDING")
            
            if failed_ports:
                self.status_text.set(f"⚠️ PARTIALLY ACTIVE - {success_count} ports forwarded, {len(failed_ports)} failed")
                messagebox.showwarning("Partial Success", f"Some ports could not be forwarded: {', '.join(map(str, failed_ports))}")
            else:
                self.status_text.set(f"✅ ACTIVE - Forwarding {success_count} ports for {game}")
        else:
            messagebox.showerror("Error", f"Failed to start port forwarding. Ports may already be in use: {', '.join(map(str, failed_ports))}")
            
    def stop_forwarding(self):
        self.forwarder.stop_all_forwarding()
        self.forwarding_active = False
        self.start_button.config(text="🚀 START FORWARDING")
        self.status_text.set("⏸️ STOPPED - Port forwarding disabled")
        
    def test_connection(self):
        if not self.forwarding_active:
            messagebox.showwarning("Warning", "Port forwarding is not active. Start forwarding first.")
            return
            
        game = self.current_game.get()
        preset = self.game_presets.get(game, {})
        ports = preset.get("ports", [])
        
        test_results = []
        for port in ports[:5]:
            is_open = self.forwarder.test_port(port)
            status = "Open" if is_open else "Closed/Filtered"
            test_results.append(f"Port {port}: {status}")
            
        result_text = "\n".join(test_results)
        messagebox.showinfo("Connection Test Results", result_text)
        
    def open_settings(self):
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("400x300")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        ttk.Label(settings_window, text="Custom Port Configuration", font=("Arial", 12, "bold")).pack(pady=10)
        
        ttk.Label(settings_window, text="Enter custom ports (comma-separated):").pack(pady=5)
        port_entry = tk.Entry(settings_window, width=40)
        port_entry.pack(pady=5)
        
        def save_custom_ports():
            try:
                port_text = port_entry.get().strip()
                if port_text:
                    ports = [int(p.strip()) for p in port_text.split(",")]
                    self.game_presets["Custom"]["ports"] = ports
                    self.save_config()
                    messagebox.showinfo("Success", "Custom ports saved!")
                    settings_window.destroy()
                    if self.current_game.get() == "Custom":
                        self.update_port_info()
            except ValueError:
                messagebox.showerror("Error", "Invalid port format. Use comma-separated numbers (e.g., 7777, 7778)")
                
        ttk.Button(settings_window, text="Save Custom Ports", command=save_custom_ports).pack(pady=10)
        
        ttk.Separator(settings_window, orient="horizontal").pack(fill="x", pady=10)
        
        ttk.Label(settings_window, text="Application Settings", font=("Arial", 12, "bold")).pack(pady=10)
        ttk.Button(settings_window, text="Reset to Defaults", command=self.reset_defaults).pack(pady=5)
        
    def view_logs(self):
        log_window = tk.Toplevel(self.root)
        log_window.title("Logs")
        log_window.geometry("500x300")
        
        log_text = tk.Text(log_window, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_window, orient=tk.VERTICAL, command=log_text.yview)
        log_text.configure(yscrollcommand=log_scrollbar.set)
        
        log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        if self.forwarding_active:
            log_text.insert(tk.END, f"Port forwarding active for {self.current_game.get()}\n")
            log_text.insert(tk.END, f"Active ports: {', '.join(map(str, self.forwarder.active_ports))}\n")
        else:
            log_text.insert(tk.END, "Port forwarding inactive\n")
            
        log_text.config(state=tk.DISABLED)
        
    def save_config(self):
        config = {
            "game_presets": self.game_presets,
            "last_game": self.current_game.get(),
            "macros": self.macros,
            "key_aliases": self.key_aliases
        }
        
        # Save auto grab settings
        if self.grab_detector:
            config["auto_grab_settings"] = {
                "enabled": self.auto_grab_var.get() if hasattr(self, 'auto_grab_var') else False,
                "sensitivity": self.sensitivity_var.get() if hasattr(self, 'sensitivity_var') else 0.7,
                "scan_rate": self.scan_rate_var.get() if hasattr(self, 'scan_rate_var') else 0.1
            }
        try:
            with open(self.config_file, "w") as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
            
    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r") as f:
                    config = json.load(f)
                    
                if "game_presets" in config:
                    custom_ports = config["game_presets"].get("Custom", {}).get("ports", [])
                    if custom_ports:
                        self.game_presets["Custom"]["ports"] = custom_ports
                        
                if "last_game" in config:
                    self.current_game.set(config["last_game"])
                if "macros" in config and isinstance(config["macros"], list):
                    self.macros = config["macros"]
                if "key_aliases" in config and isinstance(config["key_aliases"], dict):
                    self.key_aliases.update(config["key_aliases"])
                    
                # Load auto grab settings
                if "auto_grab_settings" in config and isinstance(config["auto_grab_settings"], dict):
                    auto_settings = config["auto_grab_settings"]
                    if self.grab_detector:
                        if auto_settings.get("enabled", False):
                            self.auto_grab_var.set(True)
                            self.grab_detector.set_enabled(True)
                        self.grab_detector.set_sensitivity(auto_settings.get("sensitivity", 0.7))
                        self.grab_detector.set_scan_rate(auto_settings.get("scan_rate", 0.1))
                        self.sensitivity_var.set(auto_settings.get("sensitivity", 0.7))
                        self.scan_rate_var.set(auto_settings.get("scan_rate", 0.1))
                        
            # After loading, re-apply macros
            self.macro_manager.set_aliases(self.key_aliases)
            self.macro_manager.set_macros(self.macros)
            self.controller_listener.set_macros(self.macros)
                    
        except Exception as e:
            print(f"Error loading config: {e}")
            
    def reset_defaults(self):
        self.game_presets["Custom"]["ports"] = []
        self.save_config()
        messagebox.showinfo("Reset", "Settings reset to defaults!")
        
    def show_connection_stats(self):
        stats_window = tk.Toplevel(self.root)
        stats_window.title("Connection Statistics")
        stats_window.geometry("400x300")
        stats_window.transient(self.root)
        
        ttk.Label(stats_window, text="Connection Statistics", font=("Arial", 14, "bold")).pack(pady=10)
        
        stats_text = tk.Text(stats_window, height=10, width=45, state=tk.DISABLED)
        stats_scrollbar = ttk.Scrollbar(stats_window, orient=tk.VERTICAL, command=stats_text.yview)
        stats_text.configure(yscrollcommand=stats_scrollbar.set)
        
        stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        stats_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10))
        
        def refresh_stats():
            stats = self.forwarder.get_connection_stats()
            
            stats_text.config(state=tk.NORMAL)
            stats_text.delete(1.0, tk.END)
            
            stats_content = f"""GAMING CONNECTION STATUS
{'='*30}

Active Port Forwards: {stats['active_ports']}
Current Game: {self.current_game.get()}

PING MEASUREMENTS
{'='*30}
Google DNS (8.8.8.8): {stats['google_ping_ms']}ms
Cloudflare DNS (1.1.1.1): {stats['cloudflare_ping_ms']}ms
Average Ping: {stats['avg_ping_ms']}ms

CONNECTION OPTIMIZATIONS
{'='*30}
✓ TCP_NODELAY enabled (low latency)
✓ Optimized buffer sizes (65KB)
✓ High priority process (Windows)
✓ Increased connection queue (10)

STATUS: {'OPTIMAL FOR GAMING' if stats['avg_ping_ms'] and stats['avg_ping_ms'] < 100 else 'CHECK CONNECTION' if stats['avg_ping_ms'] else 'NO CONNECTION'}
"""
            
            stats_text.insert(tk.END, stats_content)
            stats_text.config(state=tk.DISABLED)
            
        refresh_stats()
        
        refresh_button = ttk.Button(stats_window, text="Refresh", command=refresh_stats)
        refresh_button.pack(pady=10)
    
    def on_closing(self):
        self.forwarder.stop_all_forwarding()
        self.macro_manager.stop()
        self.controller_listener.stop()
        
        # Stop grab detector if available
        if self.grab_detector:
            self.grab_detector.stop()
            
        self.save_config()
        self.root.destroy()
        
    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def open_macros(self):
        win = tk.Toplevel(self.root)
        win.title("Macros")
        win.geometry("520x480")
        win.transient(self.root)
        win.grab_set()

        container = ttk.Frame(win, padding="10")
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text="Defined Macros", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        list_frame = ttk.Frame(container)
        list_frame.pack(fill=tk.BOTH, expand=False, pady=(5, 10))

        macros_list = tk.Listbox(list_frame, height=6, width=70)
        macros_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=macros_list.yview)
        macros_list.configure(yscrollcommand=macros_scroll.set)
        macros_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        macros_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def refresh_list():
            macros_list.delete(0, tk.END)
            for m in self.macros:
                trigger = m.get("trigger", "")
                ctrl = m.get("controller", "")
                seq = m.get("sequence", "")
                left = trigger if trigger else ""
                if ctrl:
                    left = f"{left} | {ctrl}" if left else ctrl
                macros_list.insert(tk.END, f"{left}: {seq}")

        refresh_list()


        form = ttk.LabelFrame(container, text="Edit Macro", padding="10")
        form.pack(fill=tk.X, expand=False)

        frm1 = ttk.Frame(form)
        frm1.pack(fill=tk.X, pady=5)
        ttk.Label(frm1, text="Trigger key (e.g. F9, ctrl+alt+m):", width=28).pack(side=tk.LEFT)
        trigger_var = tk.StringVar()
        trigger_entry = ttk.Entry(frm1, textvariable=trigger_var, width=30)
        trigger_entry.pack(side=tk.LEFT, padx=5)

        frm2 = ttk.Frame(form)
        frm2.pack(fill=tk.X, pady=5)
        ttk.Label(frm2, text="Sequence (e.g. forward forward forward+button2):", width=28).pack(side=tk.LEFT)
        seq_var = tk.StringVar()
        seq_entry = ttk.Entry(frm2, textvariable=seq_var, width=30)
        seq_entry.pack(side=tk.LEFT, padx=5)

        frmCt = ttk.Frame(form)
        frmCt.pack(fill=tk.X, pady=5)
        ttk.Label(frmCt, text="Controller trigger (optional):", width=28).pack(side=tk.LEFT)
        controller_var = tk.StringVar()
        controller_combo = ttk.Combobox(frmCt, textvariable=controller_var, width=27, state="readonly")
        controller_combo["values"] = ("", "LT", "RT", "LB", "RB", "A", "B", "X", "Y", "DPadUp", "DPadDown", "DPadLeft", "DPadRight")
        controller_combo.current(0)
        controller_combo.pack(side=tk.LEFT, padx=5)

        frm3 = ttk.Frame(form)
        frm3.pack(fill=tk.X, pady=5)
        ttk.Label(frm3, text="Repeat:").pack(side=tk.LEFT)
        repeat_var = tk.IntVar(value=1)
        ttk.Entry(frm3, textvariable=repeat_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(frm3, text="Step delay (ms):").pack(side=tk.LEFT, padx=(15, 0))
        delay_var = tk.IntVar(value=0)
        ttk.Entry(frm3, textvariable=delay_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(frm3, text="Hold (ms):").pack(side=tk.LEFT, padx=(15, 0))
        hold_var = tk.IntVar(value=1)
        ttk.Entry(frm3, textvariable=hold_var, width=8).pack(side=tk.LEFT, padx=5)

        def on_macro_select(event):
            sel = macros_list.curselection()
            if sel:
                macro = self.macros[sel[0]]
                trigger_var.set(macro.get("trigger", ""))
                seq_var.set(macro.get("sequence", ""))
                controller_var.set(macro.get("controller", ""))
                repeat_var.set(macro.get("repeat", 1))
                delay_var.set(macro.get("step_delay_ms", 0))
                hold_var.set(macro.get("hold_ms", 1))

        macros_list.bind("<<ListboxSelect>>", on_macro_select)

        btns = ttk.Frame(form)
        btns.pack(fill=tk.X, pady=5)

        def on_add_or_update():
            trig = trigger_var.get().strip()
            seq = seq_var.get().strip()
            ctl = controller_var.get().strip()
            if not seq:
                messagebox.showerror("Error", "Sequence is required")
                return
            if not trig and not ctl:
                messagebox.showerror("Error", "Provide a keyboard trigger or a controller trigger")
                return
            delay_val = int(delay_var.get() or 0)
            hold_val = int(hold_var.get() or 1)
            print(f"Debug: delay_var={delay_var.get()}, hold_var={hold_var.get()}")
            print(f"Debug: final delay={delay_val}, hold={hold_val}")
            
            macro_obj = {
                "sequence": seq,
                "repeat": max(1, int(repeat_var.get() or 1)),
                "step_delay_ms": delay_val,
                "hold_ms": hold_val,
            }
            if trig:
                macro_obj["trigger"] = trig
            if ctl:
                macro_obj["controller"] = ctl
            sel = macros_list.curselection()
            if sel:
                self.macros[sel[0]] = macro_obj
            else:
                self.macros.append(macro_obj)
            refresh_list()

        def on_delete():
            sel = macros_list.curselection()
            if sel:
                del self.macros[sel[0]]
                refresh_list()

        ttk.Button(btns, text="Add / Update", command=on_add_or_update).pack(side=tk.LEFT)
        ttk.Button(btns, text="Delete Selected", command=on_delete).pack(side=tk.LEFT, padx=(10, 0))

        aliases = ttk.LabelFrame(container, text="Key Aliases (word -> key)", padding="10")
        aliases.pack(fill=tk.X, expand=False, pady=(10, 0))

        def alias_row(parent, label, key):
            row = ttk.Frame(parent)
            row.pack(fill=tk.X, pady=3)
            ttk.Label(row, text=label + ":", width=12).pack(side=tk.LEFT)
            var = tk.StringVar(value=self.key_aliases.get(key, ""))
            entry = ttk.Entry(row, textvariable=var, width=15)
            entry.pack(side=tk.LEFT)
            return key, var

        alias_vars = [
            alias_row(aliases, "forward", "forward"),
            alias_row(aliases, "back", "back"),
            alias_row(aliases, "up", "up"),
            alias_row(aliases, "down", "down"),
            alias_row(aliases, "button1", "button1"),
            alias_row(aliases, "button2", "button2"),
        ]

        info = ttk.Label(container, text=(
            "Tips: Use spaces for sequence steps and '+' for simultaneous keys.\n"
            "Example: 'forward forward forward+button2'. The window/game must be focused.\n"
            "Requires admin for global hotkeys. For best game compatibility install 'pydirectinput'.\n"
            "Controller triggers require 'inputs' package (pip install inputs).\n\n"
            "TEKKEN 8 AUTO CANCEL GRAB:\n"
            "• Press 'F' or RT (controller) for rapid button1 spam (8x)\n"
            "• Press 'G' or RB (controller) for button1+button2 spam (6x)\n"
            "• Use these to break out of grab animations quickly"
        ), foreground="gray")
        info.pack(fill=tk.X, pady=(10, 0))

        def on_save():
            # Update aliases
            for k, v in alias_vars:
                val = v.get().strip()
                if val:
                    self.key_aliases[k] = val
            # Register macros and persist
            self.macro_manager.set_aliases(self.key_aliases)
            self.macro_manager.set_macros(self.macros)
            self.controller_listener.set_macros(self.macros)
            self.controller_listener.start()
            self.save_config()
            messagebox.showinfo("Saved", "Macros saved and hotkeys registered.")
            win.destroy()

        ttk.Button(container, text="Save", command=on_save).pack(pady=10)

    def _on_controller_trigger(self, macro: dict):
        # Run the same macro sequence as keyboard trigger would
        try:
            self.macro_manager.run_macro_async(macro)
        except Exception:
            pass
            
    def _on_auto_grab_detected(self):
        """Callback when auto grab detector finds a grab"""
        # Find and execute the most aggressive grab breaking macro
        grab_break_macro = None
        
        for macro in self.macros:
            if macro.get("trigger") == "g" or macro.get("controller") == "RB":
                # This is the dual button spam macro (most aggressive)
                grab_break_macro = macro
                break
                
        if not grab_break_macro:
            # Fallback to single button spam
            for macro in self.macros:
                if macro.get("trigger") == "f" or macro.get("controller") == "RT":
                    grab_break_macro = macro
                    break
                    
        if grab_break_macro:
            print(f"Auto executing grab break macro: {grab_break_macro.get('sequence', '')}")
            self.macro_manager.run_macro_async(grab_break_macro)
        else:
            print("No grab break macro found!")
            
    def _toggle_auto_grab(self):
        """Toggle auto grab detection on/off"""
        if not self.grab_detector:
            return
            
        enabled = self.auto_grab_var.get()
        self.grab_detector.set_enabled(enabled)
        
        if enabled:
            print("Grab detection enabled")
        else:
            print("Grab detection disabled")
            
    def _update_sensitivity(self, value):
        """Update grab detection sensitivity"""
        if self.grab_detector:
            sensitivity = float(value)
            self.grab_detector.set_sensitivity(sensitivity)
            print(f"Grab detection sensitivity set to: {sensitivity:.2f}")
            
    def _update_scan_rate(self, value):
        """Update grab detection scan rate"""
        if self.grab_detector:
            scan_rate = float(value)
            self.grab_detector.set_scan_rate(scan_rate)
            print(f"Grab detection scan rate set to: {scan_rate:.2f}s")

if __name__ == "__main__":
    app = GamePortForwardingApp()
    app.run()