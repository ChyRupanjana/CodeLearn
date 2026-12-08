"""
register_link_handler.py  (Windows only, run once)

Teaches Windows what to do with links that start with codelearn://
After this, clicking a link like codelearn://lesson/5 opens CodeLearn
(main.py) straight on that lesson.

    python register_link_handler.py            # register
    python register_link_handler.py --remove   # undo

Run it with the same Python that you use for the project (the PyCharm
interpreter), so the app finds mysql-connector and the other packages.
No administrator rights are needed: it only writes under HKEY_CURRENT_USER.
"""

import os
import sys

if sys.platform != "win32":
    sys.exit("This script is for Windows only.")

import winreg

KEY = r"Software\Classes\codelearn"


def python_for_gui():
    """pythonw.exe starts the app without a black console window."""
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return pyw if os.path.exists(pyw) else exe


def register():
    main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    if not os.path.exists(main_py):
        sys.exit("main.py not found next to this script.")
    command = f'"{python_for_gui()}" "{main_py}" "%1"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as k:
        winreg.SetValueEx(k, None, 0, winreg.REG_SZ, "URL:CodeLearn Protocol")
        winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY + r"\shell\open\command") as k:
        winreg.SetValueEx(k, None, 0, winreg.REG_SZ, command)
    print("Registered codelearn:// links.")
    print("Command:", command)


def remove():
    def delete_tree(path):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0,
                                winreg.KEY_ALL_ACCESS) as k:
                while True:
                    try:
                        sub = winreg.EnumKey(k, 0)
                    except OSError:
                        break
                    delete_tree(path + "\\" + sub)
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except FileNotFoundError:
            pass

    delete_tree(KEY)
    print("Removed codelearn:// links.")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else register()