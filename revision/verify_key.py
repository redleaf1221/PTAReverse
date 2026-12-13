"""Re-implement the 3.0 key algorithm from scratch and diff it against util.pyd."""
import random
import string
import datetime

import util

V = util.Validate
o = V.__new__(V)
real_date = datetime.date

# ---------------- my model ----------------
TABLE = "abcdefghij"


def m_decrypt(key, offset):
    s = "".join(chr(ord(c) - offset) for c in key)
    parts = s.split("#")
    if len(parts) < 4:
        return None
    try:
        return "#".join(parts[:-1]), int(parts[-1])
    except ValueError:
        return None


def m_parse(light):
    parts = light.split("#")
    if len(parts) < 4:
        return None
    try:
        return {"part_main": parts[-4], "yxq": int(parts[-3]),
                "cc_part_number": int(parts[-2]), "username": parts[-1]}
    except ValueError:
        return None


def m_split(main):
    return main[::2], main[1::2][::-1]


def m_char_mapping(num, letters):
    # no length check: zip() truncates, so trailing digits/letters are ignored
    try:
        return all(TABLE.index(c) == int(d) for d, c in zip(num, letters))
    except ValueError:
        return False


def m_number_sum(num, n):
    try:
        return sum(int(c) for c in num) == n
    except ValueError:
        return False


def m_checksum(light, cc):
    return sum(map(ord, light)) == cc


def m_verify_user(username, sid):
    return username == sid


def m_expiry(part_number, valid_days):
    s = str(valid_days)          # <- the bug: slices valid_days, not part_number
    if len(s) != 8:
        return None
    try:
        d = real_date(int(s[0:4]), int(s[4:6]), int(s[6:8]))
        return d + datetime.timedelta(days=part_number)
    except Exception:
        return None


# ---------------- diff harness ----------------
random.seed(7)
CS = string.ascii_letters + string.digits + "#-._"
report = []


def diff(label, mine, real, n):
    bad = 0
    for _ in range(n):
        k = "".join(random.choice(CS) for _ in range(random.randint(1, 14)))
        off = random.randint(0, 11)
        a, b = mine(k, off), real(k, off)
        if a != b:
            bad += 1
            if bad <= 2:
                print(f"  MISMATCH {label}: {k!r} off={off} mine={a!r} real={b!r}")
    report.append((label, n, bad))


diff("_decrypt_key", m_decrypt, lambda k, off: o._decrypt_key(k, off), 400)

bad = 0
for _ in range(400):
    pm = "".join(random.choice("0123456789abcdefghij") for _ in range(random.choice([2, 4, 6, 8, 10])))
    a, b = m_split(pm), o._split_main_part(pm)
    if a != b:
        bad += 1
        if bad <= 3:
            print(f"  MISMATCH _split_main_part: {pm!r} mine={a!r} real={b!r}")
report.append(("_split_main_part", 400, bad))

bad = 0
for _ in range(400):
    n = random.choice([1, 2, 3, 5, 8])
    num = "".join(random.choice("0123456789") for _ in range(n))
    let = "".join(random.choice("abcdefghij") for _ in range(n if random.random() < .7 else max(1, n - 1)))
    a, b = m_char_mapping(num, let), o._verify_char_mapping(num, let)
    if a != b:
        bad += 1
        if bad <= 3:
            print(f"  MISMATCH _verify_char_mapping: {num!r},{let!r} mine={a!r} real={b!r}")
report.append(("_verify_char_mapping", 400, bad))

bad = 0
for _ in range(400):
    num = "".join(random.choice("0123456789") for _ in range(random.randint(1, 6)))
    n = random.randint(0, 60)
    a, b = m_number_sum(num, n), o._verify_number_sum(num, n)
    if a != b:
        bad += 1
report.append(("_verify_number_sum", 400, bad))

bad = 0
for _ in range(300):
    s = "".join(random.choice(CS) for _ in range(random.randint(1, 20)))
    cc = random.choice([sum(map(ord, s)), sum(map(ord, s)) + 1, 0])
    a, b = m_checksum(s, cc), o._verify_checksum(s, cc)
    if a != b:
        bad += 1
report.append(("_verify_checksum", 300, bad))

bad = 0
for _ in range(120):
    pn = random.choice(["20260101", "1", "365", "", "2026121", "202601011"])
    vd = random.choice([365, 0, 20260101, 1, 240101])
    a = m_expiry(pn, vd) if isinstance(vd, int) else None
    b = o._parse_expiry_date(pn, vd)
    if a != b:
        bad += 1
        if bad <= 3:
            print(f"  MISMATCH _parse_expiry_date: {pn!r},{vd!r} mine={a!r} real={b!r}")
report.append(("_parse_expiry_date", 120, bad))

print("\n=== diff report (mismatches / samples) ===")
for label, n, bad in report:
    print(f"  {label:<24} {bad:>4} / {n}")

# does _parse_expiry_date ever fire datetime.date()?  (proves the arg swap)
calls = []
datetime.date = lambda *a, **k: (calls.append(a), real_date(*a, **k))[1]
try:
    r = o._parse_expiry_date("20260101", 20260101)
    print(f"\n_parse_expiry_date('20260101', 20260101) = {r!r}; date() called with {calls}")
finally:
    datetime.date = real_date

# full validation with expiry patched
SID = o._get_sid()
def make(date8, days):
    letters = "".join(TABLE[int(d)] for d in date8)
    pm = "".join(date8[i] + letters[-1 - i] for i in range(8))
    light = f"{pm}#{days}#{sum(int(d) for d in date8)}#{SID}"
    return light + "#" + str(sum(map(ord, light)))

key = make("20260101", 365)
print(f"\nkey = {key}")
print("  pristine                      ->", o._core_validation(key))
V._parse_expiry_date = lambda *a, **k: real_date(2099, 1, 1)
print("  expiry forced to 2099-01-01   ->", o._core_validation(key))
V._parse_expiry_date = lambda *a, **k: real_date(2000, 1, 1)
print("  expiry forced to 2000-01-01   ->", o._core_validation(key))
