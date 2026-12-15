"""
Entry point for Win10Optimizer.
Automatically elevates privileges to Administrator via UAC if not already elevated,
then launches the PyQt6 GUI.
"""

import sys
import os
import ctypes

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def run_as_admin():
    if is_admin():
        return True
    else:
        # Re-run the program with admin rights
        script_or_exe = sys.executable
        params = " ".join([f'"{arg}"' for arg in sys.argv])
        try:
            ret = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", script_or_exe, params, None, 1
            )
            # ShellExecuteW returns > 32 on success
            return ret > 32
        except Exception as e:
            print("Failed to elevate:", e)
            return False

if __name__ == "__main__":
    if not is_admin() and "--no-elevate" not in sys.argv:
        if run_as_admin():
            sys.exit(0)
        # If user cancelled UAC prompt, run anyway in restricted mode
    
    import gui
    gui.main()
