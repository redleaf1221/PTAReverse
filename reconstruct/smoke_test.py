"""冒烟测试：走一遍 UI.main() 的启动门，把 MainWindow.mainloop 换成直接返回。"""
import os
import sys
import tempfile
import time
import types

APP = r"C:\UserData\projects\PTA_ADOFAI\PTA工具箱-vSu1.0"
SRC = r"C:\UserData\projects\PTA_ADOFAI\PTAReverse\reconstruct\src"
internal = os.path.join(APP, "_internal")

for sub in ("", "win32", "pywin32_system32"):
    p = os.path.join(internal, sub) if sub else internal
    if os.path.isdir(p):
        try:
            os.add_dll_directory(p)
        except Exception:
            pass
        if p not in sys.path:
            sys.path.insert(0, p) if sub else sys.path.append(p)
os.environ["TCL_LIBRARY"] = os.path.join(internal, "_tcl_data")
os.environ["TK_LIBRARY"] = os.path.join(internal, "_tk_data")
sys.path.insert(0, SRC)
sys.path.insert(0, r"C:\UserData\projects\PTA_ADOFAI\PTAReverse\revision")

m = types.ModuleType("ntplib")


class NTPClient:
    def request(self, host, *a, **k):
        return types.SimpleNamespace(tx_time=time.time())


m.NTPClient = NTPClient
sys.modules["ntplib"] = m

import keygen_su1 as g  # noqa: E402
import UI  # noqa: E402

work = tempfile.mkdtemp(prefix="smoke_")
os.chdir(work)
key, _ = g.make_key(__import__("datetime").date(2026, 12, 12), 36500, username="public")
with open("pta_key.txt", "w", encoding="utf-8") as fh:
    fh.write(key)

built = []


class StubWindow(UI.MainWindow):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        built.append(1)
        print(">>> MainWindow 构造完成,控件数:", len(self.winfo_children()), flush=True)

    def mainloop(self, *a, **k):
        print(">>> mainloop() 直接返回", flush=True)


UI.MainWindow = StubWindow
print("=== 调 UI.main() ===", flush=True)
try:
    UI.main()
    print("=== UI.main() 返回 ===", flush=True)
except BaseException as exc:
    print("!! UI.main() 抛出:", type(exc).__name__, exc, flush=True)
print("MainWindow 构造次数:", len(built), flush=True)
