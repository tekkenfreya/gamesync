import socket
import threading
import time
import os
from typing import Dict, List, Optional

class PortForwarder:
    def __init__(self):
        self.forwarding_threads: Dict[int, threading.Thread] = {}
        self.server_sockets: Dict[int, socket.socket] = {}
        self.active_ports: List[int] = []
        
    def start_forwarding(self, local_port: int, target_host: str = "localhost", target_port: int = None) -> bool:
        if target_port is None:
            target_port = local_port
            
        if local_port in self.active_ports:
            return False
            
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Set high priority for gaming traffic (Windows)
            if os.name == 'nt':
                try:
                    import ctypes
                    import ctypes.wintypes
                    handle = server_socket.fileno()
                    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)  # HIGH_PRIORITY_CLASS
                except:
                    pass
            
            server_socket.bind(("0.0.0.0", local_port))
            server_socket.listen(10)  # Increased for better gaming performance
            
            self.server_sockets[local_port] = server_socket
            
            thread = threading.Thread(
                target=self._handle_connections,
                args=(server_socket, target_host, target_port, local_port),
                daemon=True
            )
            thread.start()
            
            self.forwarding_threads[local_port] = thread
            self.active_ports.append(local_port)
            return True
            
        except Exception as e:
            print(f"Error starting forwarding on port {local_port}: {e}")
            return False
    
    def _handle_connections(self, server_socket: socket.socket, target_host: str, target_port: int, local_port: int):
        while local_port in self.active_ports:
            try:
                client_socket, addr = server_socket.accept()
                thread = threading.Thread(
                    target=self._forward_data,
                    args=(client_socket, target_host, target_port),
                    daemon=True
                )
                thread.start()
            except OSError:
                break
    
    def _forward_data(self, client_socket: socket.socket, target_host: str, target_port: int):
        try:
            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            # Gaming optimizations
            client_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            target_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            
            # Set optimal buffer sizes for gaming
            client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
            client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
            target_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
            target_socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
            
            target_socket.connect((target_host, target_port))
            
            def forward(src: socket.socket, dst: socket.socket):
                try:
                    while True:
                        data = src.recv(4096)
                        if not data:
                            break
                        dst.send(data)
                except:
                    pass
                finally:
                    src.close()
                    dst.close()
            
            thread1 = threading.Thread(target=forward, args=(client_socket, target_socket), daemon=True)
            thread2 = threading.Thread(target=forward, args=(target_socket, client_socket), daemon=True)
            
            thread1.start()
            thread2.start()
            
        except Exception as e:
            print(f"Error forwarding data: {e}")
            client_socket.close()
    
    def stop_forwarding(self, port: int) -> bool:
        if port not in self.active_ports:
            return False
            
        try:
            self.active_ports.remove(port)
            
            if port in self.server_sockets:
                self.server_sockets[port].close()
                del self.server_sockets[port]
                
            if port in self.forwarding_threads:
                del self.forwarding_threads[port]
                
            return True
        except Exception as e:
            print(f"Error stopping forwarding on port {port}: {e}")
            return False
    
    def stop_all_forwarding(self):
        ports_to_stop = self.active_ports.copy()
        for port in ports_to_stop:
            self.stop_forwarding(port)
    
    def test_port(self, port: int) -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex(("localhost", port))
            sock.close()
            return result == 0
        except:
            return False
    
    def ping_host(self, host: str = "8.8.8.8", timeout: int = 3) -> Optional[float]:
        """Measure ping to a host in milliseconds"""
        try:
            start_time = time.time()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            
            result = sock.connect_ex((host, 80))
            end_time = time.time()
            sock.close()
            
            if result == 0:
                return round((end_time - start_time) * 1000, 1)
            return None
        except:
            return None
    
    def get_connection_stats(self) -> Dict[str, any]:
        """Get connection statistics"""
        google_ping = self.ping_host("8.8.8.8")
        cloudflare_ping = self.ping_host("1.1.1.1")
        
        return {
            "active_ports": len(self.active_ports),
            "google_ping_ms": google_ping,
            "cloudflare_ping_ms": cloudflare_ping,
            "avg_ping_ms": round((google_ping + cloudflare_ping) / 2, 1) if google_ping and cloudflare_ping else None
        }