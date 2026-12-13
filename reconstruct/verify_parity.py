"""用真 keygen 生成的钥匙，跑「反编译重建的源码」里的 Verify.verify()，
和真 .pyd 的结果对照。"""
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

# 假 NTP，别真发请求
m = types.ModuleType("ntplib")


class NTPClient:
    def request(self, host, *a, **k):
        return types.SimpleNamespace(tx_time=time.time())


m.NTPClient = NTPClient
sys.modules["ntplib"] = m

import keygen_su1 as g  # noqa: E402
import Tools  # noqa: E402

good, _ = g.make_key(__import__("datetime").date(2026, 12, 12), 36500, username="public")
expired, _ = g.make_key(__import__("datetime").date(2020, 1, 1), 1, username="public")

work = tempfile.mkdtemp(prefix="recon_")
os.chdir(work)

print(f"{'钥匙':18s} {'重建源码':28s} {'真 .pyd':28s} 一致")
for name, key in (("正常 public", good), ("过期", expired), ("垃圾 '123'", "123")):
    with open("pta_key.txt", "w", encoding="utf-8") as fh:
        fh.write(key)
    v = Tools.Verify(root=None, save_key=False)
    ok = v.verify()
    src_res = (ok, v.error_message)

    pyd_ok, pyd_err, _ = g.verify_with_pyd(key, os.path.join(internal, "Tools", "KeyValidator.pyd"), internal=internal)
    same = src_res == (pyd_ok, pyd_err)
    print(f"{name:18s} {str(src_res):28s} {str((pyd_ok, pyd_err)):28s} {'✓' if same else '✗'}")

print()
print("重建源码的 Tools.Verify 就是:", Tools.Verify)
print("cwd:", work)
