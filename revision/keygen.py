"""PTA 工具箱 3.0 / Su1.0 密钥生成器 —— 由白盒分析得到的格式反向实现。

密钥结构(解密后,`#` 分隔):

    <part_main> # <yxq> # <cc_part_number> # <SID> # <cc>

  part_main      32 字符 = 16 位数字 x 与 16 位字母 L 交错
                 pm[2i] = x[i], pm[2i+1] = L[15-i]
                 L[i] = TABLE[int(x[i])],TABLE = "abcdefghij" (a=0 … j=9)
  x              16 位数字,偶数位拼出签发日 YYYYMMDD,奇数位是填充
                 即 x[::2] == issue_date  —— _parse_expiry_date 就是这么取的
  yxq            有效天数(int),到期日 = date(签发日) + timedelta(days=yxq)
  cc_part_number x 的 16 位数字之和
  SID            目标机器的 SID,原样(validate() 里 `username == self._get_sid()`)
  cc             sum(ord(c) for c in "<part_main>#<yxq>#<cc_part_number>#<SID>")

最后整体做凯撒偏移 +offset:每个字符 chr(ord(c) + offset)。校验时
_decrypt_key 会把 offset 从 0 试到 9,所以 0–9 任意一档都能用。

用法:
    python keygen.py --sid S-1-5-21-...-1003 --date 20260101 --days 365 [--offset 3]
    python keygen.py --verify          # 在当前进程里对着真 .pyd 自检
"""

import argparse
import datetime

TABLE = "abcdefghij"


def build(issue_date, days, sid, offset=0):
    """issue_date: 'YYYYMMDD' 字符串;days: 有效天数;sid: 目标机 SID 字符串。"""
    if len(issue_date) != 8 or not issue_date.isdigit():
        raise ValueError("issue_date must be YYYYMMDD")
    if not 0 <= offset <= 9:
        raise ValueError("offset must be 0..9")

    # 16 位数字串:偶数位放日期,奇数位填 0
    x = "".join(issue_date[i // 2] if i % 2 == 0 else "0" for i in range(16))
    letters = "".join(TABLE[int(c)] for c in x)
    part_main = "".join(x[i] + letters[-1 - i] for i in range(16))
    assert len(part_main) == 32

    light = f"{part_main}#{days}#{sum(int(c) for c in x)}#{sid}"
    key = light + "#" + str(sum(map(ord, light)))

    if offset:
        key = "".join(chr(ord(c) + offset) for c in key)
    return key


def expiry_of(issue_date, days):
    d = datetime.date(int(issue_date[0:4]), int(issue_date[4:6]), int(issue_date[6:8]))
    return d + datetime.timedelta(days=days)


def verify(sid=None, issue="20260101", days=365):
    """在当前进程里用真的 util.pyd 校验一把钥匙(需要能 import util)。"""
    import util

    V = util.Validate
    o = V.__new__(V)
    sid = sid or o._get_sid()

    print(f"SID      : {sid}")
    print(f"issue    : {issue}  (+{days}d -> {expiry_of(issue, days)})")
    ok = True
    for off in range(10):
        key = build(issue, days, sid, off)
        core = o._core_validation(key)
        val = o.validate(key)
        ok &= bool(core) and bool(val)
        print(f"  offset={off}  _core_validation={core!s:<5} validate={val!s:<5}  {key[:46]}...")
    print("\nall offsets pass:", ok)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sid", default=None, help="target machine SID (default: this machine)")
    ap.add_argument("--date", default="20260101", help="issue date YYYYMMDD")
    ap.add_argument("--days", type=int, default=365, help="valid days")
    ap.add_argument("--offset", type=int, default=0, help="caesar offset 0..9")
    ap.add_argument("--verify", action="store_true", help="verify against the real util.pyd")
    a = ap.parse_args()

    if a.verify:
        return 0 if verify(a.sid, a.date, a.days) else 1

    sid = a.sid
    if sid is None:
        import util  # 只在 frozen 运行时里可用
        sid = util.Validate.__new__(util.Validate)._get_sid()
        print(f"# SID auto-detected: {sid}", flush=True)

    print(build(a.date, a.days, sid, a.offset))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
