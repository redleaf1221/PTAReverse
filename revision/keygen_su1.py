#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PTA 工具箱 Su1.0 钥匙生成器（新协议：Tools/KeyValidator.py）

协议来源
--------
Su1.0 的 ``_internal/Tools/KeyValidator.pyd`` 被 Cython 编译过，但作者打包时没有把
``Tools/KeyValidator.py`` 从构建目录里清掉，于是 PyInstaller 又把它的字节码收进了
``Entry.exe`` 的 PYZ。``pyinstxtractor`` 解出来就是 ``KeyValidator.pyc``（magic 3.12）。
本文件里的格式完全来自那份字节码的反汇编，再用同目录的 ``.pyd`` 实机跑通。

钥匙格式
--------
明文由两层凯撒套娃构成，两层各自带一个校验码，校验码就是那一层用的偏移量::

    P1  = mixed + '#' + str(days)                    第一层明文
    F1  = caesar(P1 + '#' + str(o1), o1)   o1 = sum(ord(c) for c in P1)  % 10
    P2  = F1 + '#' + APP_ID + '#' + username         第二层明文
    KEY = caesar(P2 + '#' + str(o2), o2)   o2 = sum(ord(c) for c in P2)  % 10

``mixed`` 是 32 字符：16 位数字与 16 个字母交错::

    mixed = d0 l0 d1 l1 ... d15 l15
    letters[i] = chr(ord('a') + int(digits[15 - i]))     # 倒序映射
    digits[2k] = 发卡日期的第 k 位数字（YYYYMMDD）
    digits[2k+1] = 任意填充数字

于是 ``mixed[::2]`` 是 digits，``digits[::2]`` 正好是 8 位日期 —— 和 3.0 那套
``part_number[::2]`` 是同一个思路，只是换了字母侧的映射方式。

校验顺序（verify）：解二层 → 二层校验码 → 拆出 (F1, app_id, username) →
解一层 → 一层校验码 → 拆出 (mixed, days) → 字母数字互验 → 日期 8 位 →
日期可解析 → NTP 未过期 → app_id 匹配 → username 是本机 SID 或字面量 'public'。

用法
----
    python keygen_su1.py                       # 生成一把 'public' 钥匙（任意机器可用）
    python keygen_su1.py --days 3650           # 指定有效期
    python keygen_su1.py --user sid            # 绑定本机 SID
    python keygen_su1.py --out pta_key.txt     # 直接写盘（程序按 cwd 找这个文件）
    python keygen_su1.py --verify              # 生成后跑纯 Python 镜像 + 真实 .pyd
"""

from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import os
import random
import subprocess
import sys
import tempfile
import types

# ---------------------------------------------------------------------------
# 协议常量
# ---------------------------------------------------------------------------

APP_ID = "phiratoadofai"      # Verify.app_id（类属性，硬编码）
PUBLIC_USER = "public"        # username 等于它时跳过 SID 校验 —— 通用钥匙
KEY_FILENAME = "pta_key.txt"  # Verify.key_path，相对 cwd


# ---------------------------------------------------------------------------
# 基础原语
# ---------------------------------------------------------------------------

def caesar(text: str, offset: int) -> str:
    """Tools.decrypt 的逆运算：整串 unicode 码点 +offset。"""
    return "".join(chr(ord(c) + offset) for c in text)


def uncaesar(text: str, offset: int) -> str:
    """Tools.decrypt：整串 unicode 码点 -offset。"""
    return "".join(chr(ord(c) - offset) for c in text)


def checksum(text: str) -> int:
    """sum(map(ord, text)) % 10"""
    return sum(map(ord, text)) % 10


# ---------------------------------------------------------------------------
# mixed 段
# ---------------------------------------------------------------------------

def build_mixed(date_str: str, filler: str) -> tuple[str, str, str]:
    """把 8 位日期与 8 位填充数字装进 32 字符的 mixed 段。

    返回 (mixed, digits, letters)。
    """
    if len(date_str) != 8 or not date_str.isdigit():
        raise ValueError("date_str 必须是 8 位数字")
    if len(filler) != 8 or not filler.isdigit():
        raise ValueError("filler 必须是 8 位数字")

    digits = "".join(date_str[i] + filler[i] for i in range(8))          # 16 位
    letters = "".join(chr(ord("a") + int(digits[15 - i])) for i in range(16))
    mixed = "".join(digits[i] + letters[i] for i in range(16))           # 32 字符
    return mixed, digits, letters


def split_mixed(mixed: str) -> tuple[str, str, str]:
    """复刻 verify 里的拆解：mixed[::2] 是数字，mixed[1::2] 是字母。"""
    digits = mixed[::2]
    letters = mixed[1::2]
    expected = "".join(chr(ord("a") + int(d)) for d in digits)[::-1]
    return digits, letters, expected


# ---------------------------------------------------------------------------
# 生成
# ---------------------------------------------------------------------------

def make_key(
    date: _dt.date,
    days: int,
    username: str = PUBLIC_USER,
    filler: str | None = None,
    app_id: str = APP_ID,
) -> tuple[str, dict]:
    """生成一把 Su1.0 钥匙。返回 (key, 明细)。"""
    date_str = date.strftime("%Y%m%d")
    if filler is None:
        # 确定性填充：同样的日期与天数永远生成同一把钥匙，方便复现
        rng = random.Random(f"{date_str}|{days}|{username}")
        filler = "".join(rng.choice("0123456789") for _ in range(8))

    mixed, digits, letters = build_mixed(date_str, filler)

    # 第一层
    p1 = f"{mixed}#{days}"
    o1 = checksum(p1)
    f1 = caesar(f"{p1}#{o1}", o1)

    # 第二层
    p2 = f"{f1}#{app_id}#{username}"
    o2 = checksum(p2)
    key = caesar(f"{p2}#{o2}", o2)

    return key, {
        "date": date_str,
        "days": days,
        "username": username,
        "filler": filler,
        "digits": digits,
        "letters": letters,
        "mixed": mixed,
        "o1": o1,
        "o2": o2,
        "p1": p1,
        "p2": p2,
        "date_check": digits[::2],
        "expires": date + _dt.timedelta(days=days),
    }


# ---------------------------------------------------------------------------
# 纯 Python 镜像（1:1 复刻 Verify.verify，方便在没有 pyd 的机器上自检）
# ---------------------------------------------------------------------------

def verify_mirror(
    key: str,
    *,
    app_id: str = APP_ID,
    sid: str | None = None,
    now: float | None = None,
) -> tuple[bool, str, dict]:
    """返回 (是否通过, error_message, key_info)。"""
    if now is None:
        now = _dt.datetime.now().timestamp()

    vp = 0
    created_time = 0
    username = ""
    product_id = ""
    etn = False
    error_message = ""

    try:
        for _ in range(10):                       # 源码就是 range(10)，成功也只是 continue
            # --- 第二层 ---
            second_decrypted = None
            second_checkcode = None
            for offset in range(10):
                try:
                    temp = uncaesar(key, offset)
                    if temp.endswith(f"#{offset}"):
                        second_decrypted = temp[:-2]
                        second_checkcode = offset
                        break
                except Exception:
                    continue
            if second_decrypted is None:
                error_message = "无法解密第二层加密"
                continue
            if checksum(second_decrypted) != second_checkcode:
                error_message = (
                    f"第二层校验码验证失败：期望{checksum(second_decrypted)}，实际{second_checkcode}"
                )
                continue
            second_parts = second_decrypted.split("#")
            if len(second_parts) < 3:
                error_message = "第二层内容格式错误"
                continue
            first_encrypted = second_parts[0]
            product_id = second_parts[1]
            username = second_parts[2]

            # --- 第一层 ---
            first_decrypted = None
            first_checkcode = None
            for offset in range(10):
                try:
                    temp = uncaesar(first_encrypted, offset)
                    if temp.endswith(f"#{offset}"):
                        first_decrypted = temp[:-2]
                        first_checkcode = offset
                        break
                except Exception:
                    continue
            if first_decrypted is None:
                error_message = "无法解密第一层加密"
                continue
            if checksum(first_decrypted) != first_checkcode:
                error_message = (
                    f"第一层校验码验证失败：期望{checksum(first_decrypted)}，实际{first_checkcode}"
                )
                continue
            first_parts = first_decrypted.split("#")
            if len(first_parts) < 2:
                error_message = "第一层内容格式错误"
                continue
            mixed_part = first_parts[0]
            vp = int(first_parts[1])

            if len(mixed_part) % 2 != 0:
                error_message = "混合部分格式错误"
                continue
            digits, letters, expected_letters = split_mixed(mixed_part)
            if letters != expected_letters:
                error_message = "字母数字转换验证失败"
                continue
            date_part = digits[::2]
            if len(date_part) != 8:
                error_message = "日期部分格式错误"
                continue
            try:
                year = int(date_part[:4])
                month = int(date_part[4:6])
                day = int(date_part[6:8])
                created_time = int(_dt.datetime(year, month, day).timestamp())
            except ValueError:
                error_message = "日期解析错误"
                continue

            # --- 时效 / 绑定 ---
            if now > created_time + vp * 24 * 60 * 60:
                error_message = "密钥已过期"
                break
            if product_id != app_id:
                error_message = "产品id验证失败"
                break
            if username != sid and username != PUBLIC_USER:
                error_message = "用户sid验证失败"
                break
            etn = True
            continue                              # 源码这里也是 continue，不是 break
    except Exception as exc:                      # noqa: BLE001
        error_message = f"验证过程中发生错误：{exc}"
        return False, error_message, {}

    info = {
        "vp": vp,
        "created_time": created_time,
        "app_id": product_id,
        "username": username,
        "etn": etn,
    }
    return etn, error_message, info


# ---------------------------------------------------------------------------
# 实机验证：直接加载编译好的 KeyValidator.pyd
# ---------------------------------------------------------------------------

def _prepare_runtime(internal: str) -> None:
    """让 _internal 里的 pywin32 / colorama / ntplib 能被 import。"""
    internal = os.path.abspath(internal)
    for sub in ("", "win32", "pywin32_system32"):
        path = os.path.join(internal, sub) if sub else internal
        if not os.path.isdir(path):
            continue
        try:
            os.add_dll_directory(path)
        except (AttributeError, OSError):
            pass
        if path in sys.path:
            continue
        if sub:
            sys.path.insert(0, path)   # win32api / 运行时 DLL 独占的名字，插到前面
        else:
            sys.path.append(path)      # _internal 里混着一堆 stdlib 同名 .pyc，放最后免得抢戏


def _install_fake_ntp(now: float) -> None:
    """把 ntplib 换掉，避免真的发 NTP 请求。"""
    module = types.ModuleType("ntplib")

    class NTPClient:
        def request(self, host, version=2, timeout=5):
            return types.SimpleNamespace(tx_time=now)

    class NTPException(Exception):
        pass

    module.NTPClient = NTPClient
    module.NTPException = NTPException
    sys.modules["ntplib"] = module


def verify_with_pyd(
    key: str,
    pyd_path: str,
    *,
    internal: str | None = None,
    app_id: str = APP_ID,
) -> tuple[bool, str, dict]:
    """用真实的 KeyValidator.pyd 跑一遍 Verify.verify()。"""
    now = _dt.datetime.now().timestamp()
    if internal:
        _prepare_runtime(internal)
    _install_fake_ntp(now)

    spec = importlib.util.spec_from_file_location("KeyValidator", os.path.abspath(pyd_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {pyd_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["KeyValidator"] = module
    spec.loader.exec_module(module)
    module.logger.setLevel(100)  # 静音

    cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix="pta_key_")
    try:
        with open(os.path.join(tmp, KEY_FILENAME), "w", encoding="utf-8") as fh:
            fh.write(key)
        os.chdir(tmp)
        verify = module.Verify(root=None, save_key=False)
        result = verify.verify()
        info = vars(verify.key_info) if result else {}
        return bool(result), verify.error_message, info
    finally:
        os.chdir(cwd)


# ---------------------------------------------------------------------------
# SID
# ---------------------------------------------------------------------------

def get_sid() -> str | None:
    """取当前用户的 SID，优先 pywin32，退回 whoami。"""
    try:  # 装了 pywin32 的话最省事
        import win32api
        import win32security

        username = win32api.GetUserName()
        domain = win32api.GetComputerName()
        sid, _, _ = win32security.LookupAccountName(domain, username)
        return win32security.ConvertSidToStringSid(sid)
    except Exception:
        pass
    try:
        out = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            capture_output=True, text=True, timeout=15,
        ).stdout
        for token in out.replace('"', ",").split(","):
            token = token.strip()
            if token.startswith("S-1-"):
                return token
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="PTA 工具箱 Su1.0 钥匙生成器（Tools/KeyValidator 新协议）",
    )
    parser.add_argument("--days", type=int, default=36500, help="有效期天数（默认 36500 ≈ 100 年）")
    parser.add_argument("--date", default=None, help="发卡日期 YYYY-MM-DD（默认今天）")
    parser.add_argument(
        "--user", default="public",
        help="绑定目标：public（默认，通用）/ sid（本机 SID）/ 直接给 SID 字符串",
    )
    parser.add_argument("--filler", default=None, help="8 位填充数字（默认按日期确定性生成）")
    parser.add_argument("--out", default=None, help=f"写入文件的路径（程序读的是 cwd 下的 {KEY_FILENAME}）")
    parser.add_argument("--verify", action="store_true", help="生成后跑镜像 + 真实 .pyd 验证")
    parser.add_argument("--pyd", default=None, help="KeyValidator.pyd 路径（--verify 用）")
    parser.add_argument("--internal", default=None, help="_internal 目录（--verify 用）")
    parser.add_argument("--quiet", action="store_true", help="只输出钥匙本身")
    args = parser.parse_args(argv)

    if args.user == "sid":
        sid = get_sid()
        if not sid:
            print("拿不到本机 SID，改用 public", file=sys.stderr)
            username = PUBLIC_USER
        else:
            username = sid
    else:
        username = args.user

    date = _dt.date.today()
    if args.date:
        date = _dt.datetime.strptime(args.date, "%Y-%m-%d").date()

    key, meta = make_key(date, args.days, username=username, filler=args.filler)

    if not args.quiet:
        print("Su1.0 钥匙（Tools/KeyValidator）")
        print(f"  发卡日期   : {meta['date']}")
        print(f"  有效期     : {meta['days']} 天 → {meta['expires']:%Y-%m-%d}")
        print(f"  绑定       : {meta['username']}")
        print(f"  digits     : {meta['digits']}")
        print(f"  letters    : {meta['letters']}")
        print(f"  日期在偶数位 : {meta['date_check']}")
        print(f"  一层偏移 o1 : {meta['o1']}   二层偏移 o2 : {meta['o2']}")
        print(f"  长度       : {len(key)} 字符")
        print()
    print(key)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(key)
        if not args.quiet:
            print(f"已写入 {args.out}")

    if args.verify:
        sid = get_sid()
        ok, err, info = verify_mirror(key, sid=sid)
        print(f"[镜像 ] {'通过' if ok else '失败'}" + (f"  error_message={err!r}" if err else ""))
        if ok and not args.quiet:
            print(f"        key_info={info}")

        pyd_path = args.pyd
        internal = args.internal
        if pyd_path is None:
            candidate = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..", "..", "PTA工具箱-vSu1.0", "_internal", "Tools", "KeyValidator.pyd",
            )
            if os.path.isfile(candidate):
                pyd_path = os.path.normpath(candidate)
                if internal is None:
                    # KeyValidator.pyd 在 _internal/Tools/ 下，往上一层就是 _internal
                    internal = os.path.dirname(os.path.dirname(pyd_path))
        if pyd_path and os.path.isfile(pyd_path):
            try:
                ok2, err2, info2 = verify_with_pyd(key, pyd_path, internal=internal)
                print(f"[pyd  ] {'通过' if ok2 else '失败'}" + (f"  error_message={err2!r}" if err2 else ""))
                if ok2 and not args.quiet:
                    print(f"        key_info={info2}")
            except Exception as exc:  # noqa: BLE001
                print(f"[pyd  ] 无法加载，跳过：{exc}")
        else:
            print("[pyd  ] 未找到 KeyValidator.pyd，跳过")
        if not ok:
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
