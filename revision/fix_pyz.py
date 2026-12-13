"""删掉 pyinstxtractor 写出的"假 .pyc",让同名目录恢复成 namespace package。

背景
----
PyInstaller 的 PYZ 里,namespace package(没有 `__init__.py` 的包目录)会以一条
"空模块"记录存在 —— 它带 `package` 标志,所以冻结运行时知道该给它 `__path__`。
pyinstxtractor 拆包时丢掉了这个标志,把它写成一个字节数极小的普通模块 `.pyc`,
于是:

  * `import pywin32_system32` 拿到的是一个没有 `__path__` 的模块
    → pywin32 的引导代码 `AttributeError: module 'pywin32_system32' has no attribute '__path__'`
  * `from scipy.sparse.linalg._propack import _spropack` 找不到子模块
    → `ImportError: cannot import name '_spropack'`

判据(两者同时满足才算假):
  1. 该 `.pyc` 旁边存在同名目录(去掉 `.pyc` 后缀);
  2. 该 `.pyc` 反序列化出来的 code object 是"空模块" —— 没有嵌套 code object,
     除 RESUME / LOAD_CONST / RETURN_CONST 这类样板指令外没有有效字节码。
     文件被截断到只剩文件头(16 字节)的也算。

删掉之后,同名目录会作为 namespace package 生效,`__path__` 自然存在。

用法
----
    python fix_pyz.py <app_dir>            # 只看,不删
    python fix_pyz.py <app_dir> --apply    # 真删
"""

import marshal
import os
import sys
import types

PROLOGUE = {
    "RESUME", "CACHE", "NOP",
    "RETURN_CONST", "RETURN_VALUE",
    "LOAD_CONST", "POP_TOP",
    "COPY_FREE_VARS", "MAKE_CELL",
}


def _meaningful_ops(code):
    """扣掉函数/模块的样板指令后,还剩几条真正干活的字节码。"""
    import dis

    return sum(1 for ins in dis.get_instructions(code) if ins.opname not in PROLOGUE)


def is_stub_pyc(path):
    """这个 .pyc 是否是一个"空模块"(即 namespace package 的假替身)。"""
    try:
        if os.path.getsize(path) > 256:
            return False
        with open(path, "rb") as fh:
            data = fh.read()
        code = marshal.loads(data[16:])          # 跳过 16 字节 pyc 头
    except Exception:
        return True                              # 截断/无法解析 —— 就是坏的
    if any(isinstance(c, types.CodeType) for c in code.co_consts):
        return False                             # 里面有函数/类,不是空模块
    return _meaningful_ops(code) == 0


def find_victims(app_dir):
    victims = []
    for root, _dirs, files in os.walk(app_dir):
        for name in files:
            if not name.endswith(".pyc"):
                continue
            path = os.path.join(root, name)
            sibling = path[: -len(".pyc")]
            if not os.path.isdir(sibling):
                continue                         # 没有同名目录,不碰
            if is_stub_pyc(path):
                victims.append(path)
    return victims


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[-2].strip())
        return 2

    app_dir = os.path.abspath(argv[1])
    apply_ = "--apply" in argv[2:]
    if not os.path.isdir(app_dir):
        print(f"not a directory: {app_dir}")
        return 2

    victims = find_victims(app_dir)
    print(f"scanned: {app_dir}")
    print(f"stub .pyc shadowing a real directory: {len(victims)}")
    for path in victims:
        print("  " + os.path.relpath(path, app_dir))

    if not victims:
        print("nothing to do.")
        return 0
    if not apply_:
        print("\n(dry run; add --apply to delete)")
        return 0

    for path in victims:
        os.remove(path)
    print(f"\nremoved {len(victims)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
