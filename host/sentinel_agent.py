"""
Sentinel Core - Windows Host Agent
===================================
This agent monitors the host machine and reports events to the admin dashboard.

Installation:
1. Install dependencies: pip install requests psutil pywin32
2. Configure config.json with your server URL and registration key
3. Package with PyInstaller: pyinstaller --onefile --noconsole sentinel_agent.py
4. Run the generated .exe

Configuration (config.json):
{
    "server_url": "https://exlgjqqvdsxfpgvpvrts.supabase.co/functions/v1",
    "registration_key": "your-registration-key",
    "heartbeat_interval": 30,
    "event_check_interval": 10
}
"""

import os
import sys
import json
import time
import socket
import platform
import threading
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

try:
    import requests
    import psutil
except ImportError:
    print("Installing required packages...")
    os.system("pip install requests psutil")
    import requests
    import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sentinel_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_CONFIG = {
    "server_url": "https://exlgjqqvdsxfpgvpvrts.supabase.co/functions/v1",
    "registration_key": "CHANGE_ME",
    "heartbeat_interval": 30,
    "event_check_interval": 10
}

# Suspicious process list
SUSPICIOUS_PROCESSES = [
    'teamviewer', 'anydesk', 'rustdesk', 'rdpwrap', 'vnc',
    'openvpn', 'nordvpn', 'expressvpn', 'protonvpn', 'wireguard',
    'tor', 'i2p', 'freenet',
    'wireshark', 'nmap', 'metasploit', 'burpsuite',
    'mimikatz', 'lazagne', 'hashcat'
]

# Blacklisted website patterns
BLACKLISTED_PATTERNS = [
    'torrent', 'pirate', 'porn', 'adult', 'xxx',
    'dark', 'onion', 'proxy', 'vpn',
    'hack', 'crack', 'keygen', 'warez'
]


class SentinelAgent:
    def __init__(self):
        self.config = self.load_config()
        self.host_id: Optional[str] = None
        self.host_token: Optional[str] = None
        self.is_blocked = False
        self.pending_events: List[Dict] = []
        self.last_restart_check = datetime.now()
        self.restart_count = 0
        self.last_network_bytes = 0
        self.running = True
        
        # Track connected USB devices
        self.known_drives = set()
        self.update_known_drives()
        
    def load_config(self) -> Dict:
        """Load configuration from file or create default."""
        config_path = Path('config.json')
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = json.load(f)
                logger.info("Loaded configuration from config.json")
                return {**DEFAULT_CONFIG, **config}
        else:
            # Create default config file
            with open(config_path, 'w') as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
            logger.warning("Created default config.json - please update with your settings")
            return DEFAULT_CONFIG
    
    def update_known_drives(self):
        """Update the set of known drives."""
        try:
            partitions = psutil.disk_partitions()
            self.known_drives = {p.device for p in partitions}
        except Exception as e:
            logger.error(f"Error updating known drives: {e}")
    
    def get_hostname(self) -> str:
        """Get the hostname of the machine."""
        return socket.gethostname()
    
    def get_os_version(self) -> str:
        """Get the OS version."""
        return f"{platform.system()} {platform.release()} ({platform.version()})"
    
    def get_username(self) -> str:
        """Get the current username."""
        return os.getenv('USERNAME') or os.getenv('USER') or 'unknown'
    
    def get_ip_address(self) -> str:
        """Get the local IP address."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "unknown"
    
    def register(self) -> bool:
        """Register the agent with the server."""
        try:
            url = f"{self.config['server_url']}/agent-register"
            payload = {
                "hostname": self.get_hostname(),
                "os_version": self.get_os_version(),
                "assigned_user": self.get_username(),
                "ip_address": self.get_ip_address(),
                "registration_key": self.config['registration_key']
            }
            
            logger.info(f"Registering with server: {url}")
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                self.host_id = data['host_id']
                self.host_token = data['host_token']
                self.is_blocked = data.get('status') == 'BLOCKED'
                
                # Save credentials for persistence
                with open('.sentinel_auth', 'w') as f:
                    json.dump({
                        'host_id': self.host_id,
                        'host_token': self.host_token
                    }, f)
                
                logger.info(f"Registered successfully. Host ID: {self.host_id}")
                return True
            else:
                logger.error(f"Registration failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Registration error: {e}")
            return False
    
    def load_auth(self) -> bool:
        """Load saved authentication credentials."""
        try:
            auth_path = Path('.sentinel_auth')
            if auth_path.exists():
                with open(auth_path, 'r') as f:
                    auth = json.load(f)
                    self.host_id = auth['host_id']
                    self.host_token = auth['host_token']
                    logger.info(f"Loaded saved auth. Host ID: {self.host_id}")
                    return True
        except Exception as e:
            logger.error(f"Error loading auth: {e}")
        return False
    
    def heartbeat(self) -> Dict:
        """Send heartbeat to server and get status."""
        try:
            url = f"{self.config['server_url']}/agent-heartbeat"
            payload = {
                "host_id": self.host_id,
                "host_token": self.host_token
            }
            
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                self.is_blocked = data.get('lock_status') == 'BLOCKED'
                return data
            else:
                logger.error(f"Heartbeat failed: {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"Heartbeat error: {e}")
            return {}
    
    def send_events(self) -> bool:
        """Send collected events to server."""
        if not self.pending_events:
            return True
            
        try:
            url = f"{self.config['server_url']}/agent-events"
            payload = {
                "host_id": self.host_id,
                "host_token": self.host_token,
                "events": self.pending_events
            }
            
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                self.is_blocked = data.get('lock_status') == 'BLOCKED'
                events_sent = len(self.pending_events)
                self.pending_events = []
                logger.info(f"Sent {events_sent} events. Risk: {data.get('risk_level')}")
                return True
            else:
                logger.error(f"Failed to send events: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Send events error: {e}")
            return False
    
    def add_event(self, event_type: str, details: Dict = None):
        """Add an event to the pending queue."""
        event = {
            "event_type": event_type,
            "details": details or {}
        }
        self.pending_events.append(event)
        logger.info(f"Event detected: {event_type} - {details}")
    
    def check_vpn_processes(self):
        """Check for VPN processes."""
        vpn_keywords = ['openvpn', 'nordvpn', 'expressvpn', 'protonvpn', 'wireguard', 'windscribe']
        
        for proc in psutil.process_iter(['name', 'exe']):
            try:
                name = proc.info['name'].lower() if proc.info['name'] else ''
                for vpn in vpn_keywords:
                    if vpn in name:
                        self.add_event('VPN', {
                            'process': proc.info['name'],
                            'exe': proc.info.get('exe', 'unknown')
                        })
                        return
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    
    def check_remote_desktop(self):
        """Check for remote desktop tools."""
        remote_keywords = ['teamviewer', 'anydesk', 'rustdesk', 'vnc', 'rdp']
        
        for proc in psutil.process_iter(['name', 'exe']):
            try:
                name = proc.info['name'].lower() if proc.info['name'] else ''
                for remote in remote_keywords:
                    if remote in name:
                        self.add_event('REMOTE_DESKTOP', {
                            'process': proc.info['name'],
                            'exe': proc.info.get('exe', 'unknown')
                        })
                        return
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    
    def check_suspicious_processes(self):
        """Check for suspicious processes."""
        for proc in psutil.process_iter(['name', 'exe']):
            try:
                name = proc.info['name'].lower() if proc.info['name'] else ''
                for suspicious in SUSPICIOUS_PROCESSES:
                    if suspicious in name and suspicious not in ['openvpn', 'nordvpn', 'teamviewer', 'anydesk', 'rustdesk']:
                        self.add_event('SUSPICIOUS_PROCESS', {
                            'process': proc.info['name'],
                            'exe': proc.info.get('exe', 'unknown')
                        })
                        return
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    
    def check_usb_devices(self):
        """Check for new USB/external devices."""
        try:
            current_drives = set()
            for partition in psutil.disk_partitions():
                current_drives.add(partition.device)
            
            new_drives = current_drives - self.known_drives
            if new_drives:
                for drive in new_drives:
                    self.add_event('USB', {
                        'device': drive,
                        'action': 'connected'
                    })
            
            self.known_drives = current_drives
        except Exception as e:
            logger.error(f"USB check error: {e}")
    
    def check_network_activity(self):
        """Check for unusual network activity."""
        try:
            net_io = psutil.net_io_counters()
            current_bytes = net_io.bytes_sent
            
            if self.last_network_bytes > 0:
                bytes_diff = current_bytes - self.last_network_bytes
                mb_diff = bytes_diff / (1024 * 1024)
                
                # Alert if more than 100MB sent in check interval
                if mb_diff > 100:
                    self.add_event('NETWORK_BURST', {
                        'mb_sent': round(mb_diff, 2),
                        'interval_seconds': self.config['event_check_interval']
                    })
                
                # Alert if more than 500MB (large file transfer)
                if mb_diff > 500:
                    self.add_event('LARGE_TRANSFER', {
                        'mb_sent': round(mb_diff, 2)
                    })
            
            self.last_network_bytes = current_bytes
        except Exception as e:
            logger.error(f"Network check error: {e}")
    
    def check_cloud_uploads(self):
        """Check for cloud upload processes."""
        cloud_apps = ['googledrivesync', 'dropbox', 'onedrive', 'megasync', 'gdrive']
        
        for proc in psutil.process_iter(['name']):
            try:
                name = proc.info['name'].lower() if proc.info['name'] else ''
                for cloud in cloud_apps:
                    if cloud in name:
                        # Check if high CPU/network usage (active sync)
                        try:
                            cpu = proc.cpu_percent(interval=0.1)
                            if cpu > 10:  # Active sync
                                self.add_event('CLOUD_UPLOAD', {
                                    'app': proc.info['name'],
                                    'cpu_percent': cpu
                                })
                                return
                        except:
                            pass
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    
    def run_checks(self):
        """Run all security checks."""
        self.check_vpn_processes()
        self.check_remote_desktop()
        self.check_suspicious_processes()
        self.check_usb_devices()
        self.check_network_activity()
        self.check_cloud_uploads()
    
    def show_lock_screen(self):
        """Show lock screen when blocked."""
        try:
            # Try to use tkinter for cross-platform lock screen
            import tkinter as tk
            from tkinter import ttk
            
            root = tk.Tk()
            root.title("SYSTEM LOCKED - Sentinel Core")
            root.attributes('-fullscreen', True)
            root.attributes('-topmost', True)
            root.configure(bg='#1a1a2e')
            
            # Disable close button
            root.protocol("WM_DELETE_WINDOW", lambda: None)
            
            # Create lock screen UI
            frame = tk.Frame(root, bg='#1a1a2e')
            frame.place(relx=0.5, rely=0.5, anchor='center')
            
            # Lock icon (using unicode)
            lock_label = tk.Label(
                frame, 
                text="🔒", 
                font=('Segoe UI Emoji', 72),
                bg='#1a1a2e',
                fg='#e94560'
            )
            lock_label.pack(pady=20)
            
            title_label = tk.Label(
                frame,
                text="SYSTEM LOCKED",
                font=('Arial', 36, 'bold'),
                bg='#1a1a2e',
                fg='#e94560'
            )
            title_label.pack(pady=10)
            
            msg_label = tk.Label(
                frame,
                text="This system has been locked by the security administrator.\nHigh-risk activity has been detected.",
                font=('Arial', 14),
                bg='#1a1a2e',
                fg='#ffffff',
                justify='center'
            )
            msg_label.pack(pady=20)
            
            contact_label = tk.Label(
                frame,
                text="Please contact your IT department for assistance.",
                font=('Arial', 12),
                bg='#1a1a2e',
                fg='#888888'
            )
            contact_label.pack(pady=10)
            
            def check_unlock():
                if not self.is_blocked:
                    root.destroy()
                    return
                root.after(5000, check_unlock)
            
            root.after(5000, check_unlock)
            root.mainloop()
            
        except Exception as e:
            logger.error(f"Lock screen error: {e}")
            # Fallback: Keep checking until unblocked
            while self.is_blocked:
                time.sleep(5)
                self.heartbeat()
    
    def heartbeat_loop(self):
        """Continuous heartbeat loop."""
        while self.running:
            try:
                result = self.heartbeat()
                if self.is_blocked:
                    logger.warning("Host is BLOCKED!")
                    self.show_lock_screen()
            except Exception as e:
                logger.error(f"Heartbeat loop error: {e}")
            
            time.sleep(self.config['heartbeat_interval'])
    
    def event_loop(self):
        """Continuous event checking loop."""
        while self.running:
            try:
                self.run_checks()
                if self.pending_events:
                    self.send_events()
            except Exception as e:
                logger.error(f"Event loop error: {e}")
            
            time.sleep(self.config['event_check_interval'])
    
    def start(self):
        """Start the agent."""
        logger.info("=" * 50)
        logger.info("Sentinel Core Agent Starting")
        logger.info("=" * 50)
        
        # Try to load saved auth first
        if not self.load_auth():
            # Register with server
            if not self.register():
                logger.error("Failed to register. Retrying in 30 seconds...")
                time.sleep(30)
                if not self.register():
                    logger.error("Registration failed. Please check your configuration.")
                    return
        
        # Verify auth with heartbeat
        result = self.heartbeat()
        if not result:
            # Re-register if heartbeat fails
            if not self.register():
                logger.error("Failed to re-register. Exiting.")
                return
        
        logger.info("Agent started successfully")
        
        # Start heartbeat thread
        heartbeat_thread = threading.Thread(target=self.heartbeat_loop, daemon=True)
        heartbeat_thread.start()
        
        # Run event loop in main thread
        self.event_loop()


def main():
    agent = SentinelAgent()
    
    try:
        agent.start()
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
        agent.running = False
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    main()