# revision

`blog.md` 里「大追其踪 / 大密其钥」两章的可复现产物。四个脚本各自对应文中的一个结论,不是通用工具集。

| 文件 | 对应结论 |
| --- | --- |
| `keygen.py` | 钥匙格式(32 字符 `part_main` + 数字串偶数位藏日期 + 凯撒偏移)完全反出,可为任意 SID 生成能过 `validate()` 的钥匙 |
| `keygen_su1.py` | Su1.0 第二代协议(`Tools/KeyValidator`):两层凯撒套娃、两层各带一个可枚举校验码、`app_id` 与 SID/`public` 双绑定。生成的钥匙在真 `.pyd` 上 `verify()` 返回 `True`,四种失败分支的 `error_message` 与镜像逐字一致 |
| `verify_key.py` | 六个原语按反编译重写后与真 `.pyd` 逐位一致(`_decrypt_key` / `_split_main_part` / `_verify_char_mapping` / `_verify_number_sum` / `_verify_checksum` / `_parse_expiry_date`,各 0 不一致) |
| `crack_test.py` | `validate()` 原样返回 `None`、patch 后返回 `True`;以及 `qwerasdfzxcv` 单独设置不起作用 |
| `pep709_demo.py` | 读 `frame.f_locals` 会把 PEP 709 内联推导式的**隐藏槽位**(`CO_FAST_HIDDEN`,只有模块/类作用域才有)从"未绑定"绑成 `None`,循环变量被污染 —— 这是 `no_locals_filters` 存在的原因。3.12 独有,3.13/3.14 已不复现 |

另外有一个**环境准备**用的脚本(不对应结论,但没它后面全跑不起来):

| 文件 | 用途 |
| --- | --- |
| `fix_pyz.py` | 删掉 pyinstxtractor 写出的"假 `.pyc`",让同名目录恢复成 namespace package。不清这些,`import pywin32_system32` 会 `AttributeError: no attribute '__path__'`,`scipy.sparse.linalg._propack` 会 `ImportError: cannot import name '_spropack'` |

```powershell
python fix_pyz.py <app>\_internal            # 先看
python fix_pyz.py <app>\_internal --apply    # 再删
```


`pep709_demo.py` 任意 CPython 3.12+ 直接跑。另外三个需要"能和目标 `.pyd` 对话"的解释器。

## 第二代协议(Su1.0 的启动门)

`Tools/KeyValidator.py` 的字节码跟着 PYZ 一起进了 `Entry.exe`。大概是作者 Cython 编完没把 `.py` 从构建目录里清掉,
PyInstaller 又把同一份源码当纯 Python 模块收了一遍;`pyinstxtractor` 解出来的 `KeyValidator.pyc` 就是它。
运行时 `.pyd` 因为扩展名后缀优先级高过 PYZ,赢下 import,所以那份泄漏字节码**从不执行** —— 但它把算法原样交了底。

```
P1  = mixed + '#' + str(days)                  第一层明文
F1  = caesar(P1 + '#' + str(o1), o1)           o1 = sum(map(ord, P1)) % 10
P2  = F1 + '#' + 'phiratoadofai' + '#' + username
KEY = caesar(P2 + '#' + str(o2), o2)           o2 = sum(map(ord, P2)) % 10
```

`caesar(t, n)` 就是整串 `chr(ord(c) + n)`;解密的 `Tools.decrypt(t, n)` 是减。
`mixed` 32 字符:16 位数字与 16 个字母交错,字母是数字的 `a + digit` 映射再整串倒序,数字的偶数位是发卡日期 `YYYYMMDD`。
`username` 要么是本机 SID,要么是字面量 `public`(通用钥匙)。两层各自把 `#<offset>` 明文尾巴编码进密文,
校验码就是这个 offset —— 所以解密端只要拿 0..9 挨个试,谁能让密文尾对上 `#自己` 谁就是对的。

```powershell
python keygen_su1.py --verify                        # 生成 + 纯 Python 镜像 + 真 .pyd 三重自检
python keygen_su1.py --user sid --out pta_key.txt    # 绑定本机 SID 并写盘(程序按 cwd 找这个文件)
```

顺带一个坑:`get_state()` 在校验失败时会 `Tools.save_key('', key_path)`,**一把坏钥匙会把你原来的钥匙文件清空**。

## 环境

目标用的是 **CPython 3.12.9** + PyInstaller(3.0 是 onefile,Su1.0 是 onedir),`.pyd` 是 Cython 编译产物。最稳的做法是**用同版本 pyinstaller 造一个 `hack.exe` 放进目标目录**,共用目标自己的 `_internal`:

```powershell
conda create -y -n pta312 python=3.12.9
conda run -n pta312 python -m pip install pyinstaller colorama
conda run -n pta312 python -m PyInstaller --onedir --console --name hack hack.py
```

`hack.py`:

```python
import sys
if len(sys.argv) > 1 and sys.argv[1].endswith(".py"):
    import runpy
    runpy.run_path(sys.argv[1], run_name="__main__")
else:
    import code
    code.interact(local=locals())
```

然后把 `hack.exe` 放进目标目录、把 `pyinstxtractor` 解出来的 `PYZ*_extracted` 全倒进 `_internal`,再设两个环境变量:

```powershell
$env:TCL_LIBRARY = "$app\_internal\_tcl_data"
$env:TK_LIBRARY  = "$app\_internal\_tk_data"
```

## 两个坑

- **pyinstxtractor 会给 namespace package 写出只有文件头的假 `.pyc`**(16 或 98 字节)。这些包在 PYZ 里带 `package` 标志,拆成普通模块就丢了 `__path__`,于是 `import pywin32_system32`、`import scipy.sparse.linalg._propack` 全炸。判据:一个 `.pyc` 旁边有同名目录、且字节码是空的 —— 删掉,让目录当 namespace package。
- **别用 conda 的 python 直接 `PYTHONPATH=_internal`**。numba 解不了 Anaconda 的 `sys.version`(`3.12.9 | packaged by Anaconda, Inc. | …`),`platform._sys_version` 直接抛 `ValueError`;后面还会撞上 `_MEIPASS` 缺失带来的 sys.path / tcl 问题。用目标自带的运行时省掉全部麻烦。

## 跑法

```powershell
# 在目标目录下,用重建出来的 hack.exe
.\hack.exe keygen.py --verify
.\hack.exe verify_key.py
.\hack.exe crack_test.py <payload_dir> v3
```

`crack_test.py` 是直接喂 `sys.path` 的版本(不依赖 hack.exe),所以它能接受任意 PyInstaller 载荷目录。
