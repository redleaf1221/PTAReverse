import os
import sys

APP = r"C:\UserData\projects\PTA_ADOFAI\PTA工具箱-vSu1.0"
SRC = r"C:\UserData\projects\PTA_ADOFAI\PTAReverse\reconstruct\src"
internal = os.path.join(APP, "_internal")

for sub in ("", "win32", "pywin32_system32"):
    p = os.path.join(internal, sub) if sub else internal
    if not os.path.isdir(p):
        continue
    try:
        os.add_dll_directory(p)
    except Exception:
        pass
    if p not in sys.path:
        if sub:
            sys.path.insert(0, p)
        else:
            sys.path.append(p)

os.environ["TCL_LIBRARY"] = os.path.join(internal, "_tcl_data")
os.environ["TK_LIBRARY"] = os.path.join(internal, "_tk_data")

sys.path.insert(0, SRC)

print("--- import Tools ---", flush=True)
import Tools
print("Tools.__all__ =", Tools.__all__, flush=True)
print("--- import Core ---", flush=True)
import Core
print("Core.__all__ =", Core.__all__, flush=True)
print("--- import Modules ---", flush=True)
import Modules
print("Modules.__all__ =", Modules.__all__[:3], "...", flush=True)
print("--- import UI ---", flush=True)
import UI
print("UI.MainWindow =", UI.MainWindow, flush=True)
print("UI.Verify     =", UI.Verify, flush=True)
print("UI.main       =", UI.main, flush=True)
print("OK", flush=True)
