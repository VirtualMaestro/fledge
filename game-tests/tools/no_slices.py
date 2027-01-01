#!/usr/bin/env python3
"""no_slices.py GENERATOR.py ARGS...: runs a generator whose programs shorten their lists with `pop` and `remove` where they had a slice
(`w.us = w.us[5..]`). A slice gives each item a second place, so a loop with one may free no value of that type, and a wrong free
in the same loop stays unseen."""
import os, re, sys
f = os.path.abspath(sys.argv[1]); s = open(f).read(); n = [0]
def rep(m):
    n[0] += 1; o, c = ("{{", "}}") if "{{" in m[0] else ("{", "}"); v = m[1]
    return f"while len({v})>{m[2]} {o} " + (f"pop({v})" if n[0] % 2 else f"remove({v}, 0)") + f" {c}"
s = re.sub(r"if len\((\w+\.\w+)\) ?> ?(\d+) \{\{? \1 = \1\[\d*\.\.\d*\] \}\}?", rep, s)
if not n[0]: sys.exit("no slice in " + f)
sys.argv = sys.argv[1:]; sys.path.insert(0, os.path.dirname(f)); exec(compile(s, f, "exec"), {"__name__": "__main__", "__file__": f})
