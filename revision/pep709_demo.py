"""Minimal demonstration: observing a class-body frame's f_locals mutates it.

CPython 3.12 inlines comprehensions into the enclosing frame (PEP 709), so a
comprehension inside a class body keeps its loop variables in *hidden* fast
local slots (CO_FAST_HIDDEN).  Reading frame.f_locals goes through

    _PyFrame_GetLocals(frame, include_hidden=1)

whose comment says those hidden slots are returned in a *copy* but "not in
frame->f_locals".  Reading also sets f_fast_as_locals, after which the tracing
path merges locals back with PyFrame_LocalsToFast(frame, clear=1) -- and
clear=1 means "anything missing from the mapping gets bound to None"
(RuntimeWarning: assigning None to unbound local ...).

Net effect: one read of f_locals turns the comprehension's `op` from
"unbound" into "bound to None", and the comprehension starts feeding None
into whatever it calls.

Two axes matter, and only one combination breaks:

    comprehension in  | don't read f_locals | read f_locals
    ------------------+---------------------+----------------
    a function body   | [1, 1, 2, 2]        | [1, 1, 2, 2]
    a class body      | [1, 1, 2, 2]        | [None, None, None, None]

This is what killed numba during import: numba builds class bodies with
comprehensions in them (see numba/core/typing/old_builtins.py,
BitwiseShiftOperation), and `signature(max(op, types.intp), op, op2)` turned
into `max(None, Integer)` -> "'>' not supported between instances of 'Integer'
and 'NoneType'".

The last row is CPython 3.12 only -- 3.13 switched frame.f_locals to a
write-through proxy (PEP 667) and the same script is fine there.  Run this with
3.12 to see the corruption, with 3.13/3.14 to see it gone.
"""

import sys
import warnings

warnings.simplefilter("ignore")  # the RuntimeWarning is part of the effect

calls = []


def max_(a, b):
    calls.append(a)
    return -1


def signature(*a):
    return a


CLASS_BODY = """
class BSO:
    cases = [signature(max(op, 0), op, op2)
             for op in (1, 2)
             for op2 in ('u64', 'i64')]
"""

FUNC_BODY = """
def work():
    return [signature(max(op, 0), op, op2)
            for op in (1, 2)
            for op2 in ('u64', 'i64')]
"""


def run(src, kind, read_locals):
    calls.clear()

    def tracer(frame, event, arg):
        if read_locals and event == "line" and frame.f_code.co_name in ("BSO", "work"):
            frame.f_locals  # <- the only difference
        return tracer

    namespace = {"signature": signature, "max": max_}
    sys.settrace(tracer)
    try:
        exec(compile(src, "<demo>", "exec"), namespace)
        result = namespace["work"]() if kind == "func" else namespace["BSO"].cases
    finally:
        sys.settrace(None)
    return list(calls), result


def main() -> int:
    print("CPython", sys.version.split()[0])
    print()
    print(f"{'comprehension in':18s} {'read f_locals':13s}  max() 收到的首参")
    for kind, src, label in (("func", FUNC_BODY, "a function body"), ("class", CLASS_BODY, "a class body")):
        for read in (False, True):
            got, result = run(src, kind, read)
            print(f"{label:18s} {str(read):13s}  {got}")

    # extra: f_locals is a freshly built copy while hidden slots are involved
    probe = """
import sys
class C:
    at_body  = sys._getframe().f_locals is sys._getframe().f_locals
    in_inline = [(sys._getframe().f_locals is sys._getframe().f_locals) for _ in range(1)][0]
"""
    ns = {}
    exec(compile(probe, "<probe>", "exec"), ns)
    print()
    print("类体顶层   f_locals is f_locals ->", ns["C"].at_body)
    print("推导式内部 f_locals is f_locals ->", ns["C"].in_inline, "(副本, 说明隐藏槽位生效)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
