# reconstruct —— Su1.0 的原始工程重建

来源:`PTA工具箱-vSu1.0/Entry.exe` 里的 PYZ。作者 Cython 编译时没把 `.py` 从构建目录清掉,
PyInstaller 又把同一份源码当纯 Python 模块收了一遍,于是 **20 个模块的字节码原样进了 PYZ**。

```powershell
python pyinstxtractor.py "PTA工具箱-vSu1.0\Entry.exe"
# 产物在 Entry.exe_extracted\PYZ.pyz_extracted\
```

## 目录

```
src/
├── Entry.py                  ← 从 Entry.pyc(203 B)还原,只有四行
├── UI.py                     ← 57013 B
├── Core/                     ← __init__ / AudioGenerator / LevelDataManager / Parser / Scripter
├── Modules/                  ← __init__ + 8 个 *Module
└── Tools/                    ← __init__ / Init_Settings / KeyValidator / Logger / SettingsManager
```

`__init__.py` 三个是按各自 `co_names` 手写的(反编译器的输出名字冲突,不可信)。

## 缺了什么

**`Demo` 没有源码。** 它只在 `_internal/Demo.pyd`(837120 B)里,PYZ 里没有对应条目。
这和之前的结论一致:`Demo` 是孤儿模块 —— 没有任何模块 import 它,`Validate` 那套
第一代授权协议在 Su1.0 里是死代码。所以整个工程不依赖它,能完整跑起来。

## 反编译

pylingual(`syssec-utd/pylingual` @ `11a1516`),离线跑,CPython 3.12。

自检通过率(把反编译结果重新编译成字节码、与原件逐字节比对):

| 文件 | code object 一致率 |
| --- | --- |
| `UI.pyc` | 68.49% |
| `Modules/*.pyc` | 66.67% ~ 81.82% |
| `Tools/*`、`Core/*`、`Logger`、`SettingsManager` | **100%** |

不一致的集中在两类函数:

- `*.create_widgets`(`Different bytecode`)—— 结果是合法 Python,只是 lambda/内联表达式有出入;
- `make` / `parse_midi_file` / `execute` / `Verify.verify`(`Compilation Error`)—— 产出无法编译。

## 手工修过的地方

反编译失败的函数按**字节码逐条重写**,不是猜:

| 文件 | 函数 | 修法 |
| --- | --- | --- |
| `Tools/KeyValidator.py` | `save_key` / `load_key` / `verify` | 按字节码重写;`verify` 与真 `.pyd` 逐用例对照 |
| `UI.py` | `MidiToAdofaiLessTab/MidiToAdofaiTab/MidiToAdofaiNewTab.execute` | 三个 try/except 结构按异常表还原 |
| `Modules/MusicToAdofaiModule.py` | `make` | 完整重写(79 项 `settings` 字典从 `MAP_ADD` 序列还原) |
| `Modules/JoinLevelMidspinModule.py` | `make` | 完整重写(68 项) |
| `Modules/MidiToAdofaiModule.py` | `make` | 后半段重写(68 项) |
| `Modules/MidiToAdofaiLessModule.py` | `make` | 后半段重写(68 项) |
| `Modules/MidiToAdofaiNewModule.py` | `make` | 后半段重写(68 项) |
| `Modules/PhiraToAdofaiModule.py` | `make` | 后半段重写(68 项) |

大字典都是从字节码的 `BUILD_MAP`/`MAP_ADD` 序列机械还原的,没有凭记忆补。
工具留在 `lab/dict_from_bytecode.py`。

顺手发现反编译器的几处错译,已按字节码纠正,例如 `MusicToAdofaiModule` 里原稿写成
`'levelTags': 'https://space.bilibili.com/616045770'`,实际是 `'levelTags': ''` +
`'artistLinks': 'https://...'`。

## 验证

```powershell
python import_test.py     # 逐个 import Tools / Core / Modules / UI
python verify_parity.py   # 重建源码的 Verify.verify() vs 真 .pyd
python smoke_test.py      # 走一遍 UI.main():启动门 -> MainWindow(把 mainloop 换成直接返回)
```

三个都通过了。

`smoke_test.py` 的实测输出:

```
=== 调 UI.main() ===
KeyValidator | ℹ️ INFO | 密钥验证成功 已保存密钥文件
MidiToAdofaiNew | ℹ️ INFO | MidiToAdofaiNewModule初始化完成 喵
AdofaiToHitSound | ℹ️ INFO | AdofaiToHitSoundModule初始化完成 喵
WavToHitSound | ℹ️ INFO | WavToHitSoundModule初始化完成 喵
>>> MainWindow 构造完成,控件数: 2
>>> mainloop() 直接返回
=== UI.main() 返回 ===
```

`import_test.py` 已经通过:四个包全部 import 成功,`UI.Verify is Tools.KeyValidator.Verify`。

`verify_parity.py` 的结果:

| 钥匙 | 重建源码 | 真 `.pyd` |
| --- | --- | --- |
| 正常 public | `(True, '')` | `(True, '')` |
| 过期 | `(False, '密钥已过期')` | `(False, '密钥已过期')` |
| 垃圾 `123` | `(False, '无法解密第二层加密')` | `(False, '无法解密第二层加密')` |

两组脚本都需要把目标 `_internal` 挂到 `sys.path` / `add_dll_directory`,里面已有现成代码。

## 跑起来

```powershell
cd src
python Entry.py
```

`Entry.main()` → `Verify()`(读 cwd 下的 `pta_key.txt`)→ `MainWindow()`。
钥匙可以用 `../revision/keygen_su1.py` 生成。
