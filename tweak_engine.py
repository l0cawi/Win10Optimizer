"""
Core execution engine for Win10Optimizer.
Handles reading and writing Registry, managing Windows Services, and running system commands.
Supports atomic operations, backups, and error capturing.
"""

import winreg
import subprocess
import os
import ctypes
import sys

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def get_hive_constant(hive_str):
    if hive_str == "HKLM":
        return winreg.HKEY_LOCAL_MACHINE
    elif hive_str == "HKCU":
        return winreg.HKEY_CURRENT_USER
    elif hive_str == "HKCR":
        return winreg.HKEY_CLASSES_ROOT
    elif hive_str == "HKU":
        return winreg.HKEY_USERS
    return winreg.HKEY_LOCAL_MACHINE

def get_tweak_status(tweak):
    """
    Returns True if tweak is enabled (applied), False otherwise.
    """
    t_type = tweak.get("type")
    
    if t_type in ("reg_dword", "reg_string", "reg_binary"):
        hive = get_hive_constant(tweak["hive"])
        sub_key = tweak["key"]
        val_name = tweak["value_name"]
        expected_val = tweak["enable_val"]
        
        try:
            with winreg.OpenKey(hive, sub_key, 0, winreg.KEY_READ) as key:
                val, _ = winreg.QueryValueEx(key, val_name)
                return val == expected_val
        except (FileNotFoundError, OSError):
            return False
            
    elif t_type == "service":
        svc_name = tweak["service_name"]
        try:
            out = subprocess.check_output(f"sc qc \"{svc_name}\"", shell=True, text=True, stderr=subprocess.DEVNULL)
            # Check START_TYPE: 4 DISABLED, 2 AUTO_START, 3 DEMAND_START
            if "DISABLED" in out:
                return tweak["enable_val"] == "Disabled"
            elif "AUTO_START" in out:
                return tweak["enable_val"] == "Automatic"
            elif "DEMAND_START" in out:
                return tweak["enable_val"] == "Manual"
        except Exception:
            return False
            
    elif t_type == "cmd":
        # For cmd tweaks without deterministic state read, return False by default
        return False

    return False

def apply_tweak(tweak, enable=True):
    """
    Applies or restores a tweak. Returns (success: bool, message: str).
    """
    t_type = tweak.get("type")
    
    if t_type in ("reg_dword", "reg_string", "reg_binary"):
        hive = get_hive_constant(tweak["hive"])
        sub_key = tweak["key"]
        val_name = tweak["value_name"]
        target_val = tweak["enable_val"] if enable else tweak["disable_val"]
        
        # In case disabling means deleting an empty value or removing run key
        if not enable and target_val == "":
            try:
                with winreg.OpenKey(hive, sub_key, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, val_name)
                return True, "Значення видалено (відновлено за замовчуванням)"
            except FileNotFoundError:
                return True, "Вже скинуто"
            except Exception as e:
                return False, str(e)
                
        reg_type = winreg.REG_DWORD
        if t_type == "reg_string":
            reg_type = winreg.REG_SZ
        elif t_type == "reg_binary":
            reg_type = winreg.REG_BINARY
            
        try:
            key = winreg.CreateKeyEx(hive, sub_key, 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, val_name, 0, reg_type, target_val)
            winreg.CloseKey(key)
            return True, "Успішно застосовано в реєстрі"
        except PermissionError:
            return False, "Потрібні права Адміністратора (Access Denied)"
        except Exception as e:
            return False, str(e)

    elif t_type == "service":
        svc_name = tweak["service_name"]
        target_mode = tweak["enable_val"] if enable else tweak["disable_val"]
        
        # sc config start= disabled/auto/demand
        start_arg = "demand"
        if target_mode == "Disabled":
            start_arg = "disabled"
        elif target_mode == "Automatic":
            start_arg = "auto"
            
        cmd = f"sc config \"{svc_name}\" start= {start_arg}"
        try:
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if target_mode == "Disabled":
                # Also stop service
                subprocess.run(f"net stop \"{svc_name}\" /y", shell=True, capture_output=True)
            return True, f"Службу переведено в режим {start_arg}"
        except Exception as e:
            return False, str(e)

    elif t_type == "cmd":
        cmd_str = tweak["cmd_enable"] if enable else tweak["cmd_disable"]
        try:
            res = subprocess.run(cmd_str, shell=True, capture_output=True, text=True)
            return True, "Команду виконано"
        except Exception as e:
            return False, str(e)

    return False, "Невідомий тип твіку"

def create_system_restore_point(description="Win10Optimizer Restore Point"):
    """
    Creates a Windows System Restore point before applying aggressive tweaks.
    """
    ps_cmd = f'powershell.exe -ExecutionPolicy Bypass -Command "Checkpoint-Computer -Description \\"{description}\\" -RestorePointType \\"MODIFY_SETTINGS\\""'
    try:
        res = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True)
        if res.returncode == 0:
            return True, "Точку відновлення системи успішно створено!"
        else:
            return False, res.stderr or "Помилка створення точки відновлення (перевірте, чи увімкнено захист системи на диску C:)"
    except Exception as e:
        return False, str(e)

def restart_explorer():
    """
    Restarts Windows Explorer to apply visual UI and shell tweaks.
    """
    try:
        subprocess.run("taskkill /f /im explorer.exe", shell=True, capture_output=True)
        subprocess.Popen("explorer.exe", shell=True)
        return True, "Провідник успішно перезапущено!"
    except Exception as e:
        return False, str(e)
