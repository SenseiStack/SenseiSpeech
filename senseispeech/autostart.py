"""Windows autostart management."""

import sys
import os

def set_autostart(enabled: bool) -> bool:
    """Set the app to start on login (Windows only).
    
    Addresses:
    - #8 Autostart Module
    """
    if sys.platform != "win32":
        print("Autostart not supported on this platform.")
        return False
        
    try:
        import winreg
        
        app_name = "SenseiSpeech"
        # Get the current executable path
        if getattr(sys, 'frozen', False):
            # Running as bundled exe
            app_path = f'"{sys.executable}"'
        else:
            # Running as python script
            app_path = f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
            
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        if enabled:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, app_path)
            print(f"Autostart enabled: {app_path}")
        else:
            try:
                winreg.DeleteValue(key, app_name)
                print("Autostart disabled.")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Error setting autostart: {e}")
        return False

def is_autostart_enabled() -> bool:
    """Check if autostart is enabled."""
    if sys.platform != "win32":
        return False
        
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
        try:
            winreg.QueryValueEx(key, "SenseiSpeech")
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except Exception:
        return False
