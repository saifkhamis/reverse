#!/usr/bin/env python3
"""trace.py JADX_SOURCES "setting_or_string"

First step of the trace (defined -> read -> sent -> used -> on by default):
1. where the string is defined, and the field it is stored in
2. the getter methods that return that field
3. files that use the class, and the lines that call those getters

Plain text search over decompiled code, so treat it as leads. For exact incoming
references, follow up with REA: trace_android_references on the class and method
this prints (it reads the DEX directly)."""
import os, re, sys

if len(sys.argv) < 3:
    sys.exit(__doc__)
SRC, Q = sys.argv[1], sys.argv[2]
java = []
for root, _, fs in os.walk(SRC):
    java += [os.path.join(root, f) for f in fs if f.endswith(".java")]
read = lambda p: open(p, encoding="utf-8", errors="replace").read()

defs = []
for p in java:
    t = read(p)
    if Q in t:
        for i, line in enumerate(t.splitlines(), 1):
            if Q in line:
                defs.append((p, i, line.strip()))
if not defs:
    sys.exit(f'"{Q}" not found.')
print(f'## "{Q}" appears {len(defs)} time(s)\n')
for p, i, line in defs[:15]:
    print(f"- `{os.path.relpath(p, SRC)}:{i}`  {line[:160]}")

for p, i, line in defs[:5]:
    m = re.search(r"this\.(\w+)\s*=", line)
    if not m:
        continue
    field, rel = m.group(1), os.path.relpath(p, SRC)
    cls = rel[:-5].replace("/", ".")
    pkg, simple = (cls.rsplit(".", 1) + [""])[:2] if "." in cls else ("", cls)
    t = read(p)
    getters = re.findall(r"public (?:final )?[\w.<>\[\]]+ (\w+)\(\)\s*\{\s*return [^;]*this\." + field + r"\b", t)
    print(f"\n## Stored in `{cls}.{field}`")
    print("- getters: " + (", ".join(f"`{g}()`" for g in getters) if getters else "none found (it may be read directly, or by a Kotlin property)"))
    users = []
    for q in java:
        if q == p:
            continue
        u = read(q)
        same_pkg = os.path.dirname(q) == os.path.dirname(p) and re.search(r"\b" + re.escape(simple) + r"\b\s+\w+[;,)=]", u)
        if cls in u or same_pkg:
            calls = [(n, l.strip()) for n, l in enumerate(u.splitlines(), 1)
                     if any(re.search(r"\." + g + r"\(\)", l) for g in getters)]
            users.append((os.path.relpath(q, SRC), calls))
    print(f"- {len(users)} file(s) use this class:")
    for f, calls in users[:12]:
        print(f"  - `{f}`" + ("" if calls else " (no getter call seen; it may pass the object on)"))
        for n, l in calls[:4]:
            print(f"    - `{f}:{n}`  {l[:150]}")
    print(f"\nNext: REA `trace_android_references` on `{cls}`" + (f" method `{getters[0]}`" if getters else "") +
          ", then read each caller to see whether the value is sent in a request, logged, or only changes the UI.")
