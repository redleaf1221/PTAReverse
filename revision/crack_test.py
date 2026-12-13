"""Reproduce boot_crack.py for both builds and observe what actually flips the result.

Usage: python tools/crack_test.py <app_dir> <flavor: v1|v3>
"""
import os
import sys
import tkinter as tk

app_dir = os.path.abspath(sys.argv[1])
flavor = sys.argv[2]

sys.path.insert(0, app_dir)
for sub in ("win32", "pywin32_system32", "win32com", "Pythonwin"):
    p = os.path.join(app_dir, sub)
    if os.path.isdir(p):
        sys.path.append(p)
os.environ["TCL_LIBRARY"] = os.path.join(app_dir, "_tcl_data")
os.environ["TK_LIBRARY"] = os.path.join(app_dir, "_tk_data")
os.add_dll_directory(app_dir)
for sub in ("win32", "pywin32_system32"):
    p = os.path.join(app_dir, sub)
    if os.path.isdir(p):
        os.add_dll_directory(p)
os.environ["PATH"] = app_dir + os.pathsep + os.environ.get("PATH", "")

from tkinter import messagebox  # noqa: E402

# never let a modal dialog block a batch run
for fn in ("showinfo", "showerror", "showwarning"):
    setattr(messagebox, fn, lambda *a, **k: "ok")
messagebox.askyesno = lambda *a, **k: True
messagebox.askquestion = lambda *a, **k: "no"

BAD = "PTA-0000-0000-0000-0000"


def hr(t):
    print("\n" + "=" * 66)
    print("== " + t)
    print("=" * 66)


root = tk.Tk()
root.withdraw()

if flavor == "v1":
    import Demo
    import UI

    hr("module globals")
    print(f"VERSION          = {Demo.VERSION!r}")
    print(f"AUTHOR           = {Demo.AUTHOR!r}")
    print(f"DEVELOPER_SID    = {Demo.DEVELOPER_SID}")
    print(f"NTP_SERVERS      = {Demo.NTP_SERVERS}")
    print(f"qwerasdfzxcv     = {Demo.qwerasdfzxcv!r}")

    hr("1. pristine Demo.Validate.validate(bad key)")
    v = Demo.Validate(root)
    print("result =", v.validate(BAD))

    hr("2. only set the module global  Demo.qwerasdfzxcv = True")
    Demo.qwerasdfzxcv = True
    print("result =", v.validate(BAD))
    Demo.qwerasdfzxcv = False

    hr("3. patch Demo.Validate.validate / validate_key  (boot_crack.py)")
    Demo.Validate.validate = lambda *a, **k: True
    Demo.Validate.validate_key = lambda *a, **k: True
    Demo.qwerasdfzxcv = True
    print("result =", v.validate(BAD))

    hr("4. UI.Verify (the other gate, from Tools.KeyValidator)")
    print("Verify.verify doc:", UI.Verify.verify.__doc__)
    try:
        ver = UI.Verify(root, save_key=False)
        print("pristine verify() =", ver.verify())
        UI.Verify.verify = lambda *a, **k: True
        print("patched  verify() =", ver.verify())
    except Exception as e:
        print("Verify construction failed:", type(e).__name__, e)

else:
    import util

    hr("module globals")
    print(f"VERSION          = {util.VERSION!r}")
    print(f"AUTHOR           = {util.AUTHOR!r}")
    print(f"DEVELOPER_SID    = {util.DEVELOPER_SID}")
    print(f"NTP_SERVERS      = {util.NTP_SERVERS}")
    print(f"qwerasdfzxcv     = {util.qwerasdfzxcv!r}")

    hr("1. pristine util.Validate.validate(bad key)")
    v = util.Validate(root)
    print("result =", v.validate(BAD))

    hr("2. only set the module global  util.qwerasdfzxcv = True")
    util.qwerasdfzxcv = True
    print("result =", v.validate(BAD))
    util.qwerasdfzxcv = False

    hr("3. patch util.Validate.validate  (boot_crack.py)")
    util.Validate.validate = lambda *a, **k: True
    print("result =", v.validate(BAD))

print()
