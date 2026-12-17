#!/usr/bin/env python3
"""find_settings.py JADX_SOURCES [OUT.tsv] [--min N]

Finds server-controlled settings (feature flags, experiments, remote config) in
decompiled Java, with their in-app DEFAULT values.

How: apps read remote settings through a few accessor methods that are called
hundreds of times with the same shape: accessor(..., "setting_name", default, ...).
Obfuscation renames the accessor (Uber's is aj4.b.i/j/k/l), but the shape survives.
So we collect every call that passes a snake_case string literal followed by a
literal default, then keep the accessors used at least --min times (default 20) whose class
mostly passes true/false defaults (that drops map.put, enums and string tables).
Known SDKs (Firebase Remote Config, LaunchDarkly, Statsig, Optimizely, GrowthBook,
Split, Amplitude Experiment) are always kept.

Output columns: namespace  key  default  accessor  file:line
namespace = the string passed to super("...") in the same class, when there is one.
The default is only what the app falls back to. The server can change it per user."""
import os, re, sys, collections

if len(sys.argv) < 2:
    sys.exit(__doc__)
SRC = sys.argv[1]
OUT = next((a for a in sys.argv[2:] if not a.startswith("--") and not a.isdigit()), None)
MIN = int(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 20

KEY = r'"([a-z][a-z0-9]*(?:[_.\-][a-z0-9]+)+)"'
LIT = r'(-?\d[\d.]*[LlFfDd]?|true|false|null|"[^"\\]*(?:\\.[^"\\]*)*")'
CALL = re.compile(r'([\w$.]+)\(([^;()"]*?)' + KEY + r'\s*,\s*' + LIT)
SDK = re.compile(r'\.(boolVariation|intVariation|doubleVariation|stringVariation|jsonValueVariation'  # LaunchDarkly
                 r'|checkGate|getExperiment|getDynamicConfig|getFeatureGate'                         # Statsig
                 r'|isFeatureEnabled|getFeatureVariable\w*'                                         # Optimizely
                 r'|getFeatureValue|isOn|getTreatment'                                              # GrowthBook / Split
                 r'|variant)\(\s*' + KEY)                                                           # Amplitude Experiment
FIREBASE = re.compile(r'\.(getBoolean|getLong|getDouble|getString|getValue)\(\s*' + KEY + r'\s*\)')
SUPER = re.compile(r'super\(\s*"([^"]+)"')

hits, per = [], collections.Counter()
for root, _, files in os.walk(SRC):
    for fn in files:
        if not fn.endswith(".java"):
            continue
        p = os.path.join(root, fn)
        try:
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if '"' not in text:
            continue
        ns = (SUPER.search(text) or [None, ""])[1]
        fb = "firebase.remoteconfig" in text
        rel = os.path.relpath(p, SRC)
        for i, line in enumerate(text.splitlines(), 1):
            if '"' not in line:
                continue
            for m in CALL.finditer(line):
                callee = m.group(1)
                hits.append((ns, m.group(3), m.group(4), callee, f"{rel}:{i}", False))
                per[callee] += 1
            for m in SDK.finditer(line):
                hits.append((ns, m.group(2), "", "sdk:" + m.group(1), f"{rel}:{i}", True))
            if fb:
                for m in FIREBASE.finditer(line):
                    hits.append((ns, m.group(2), "", "firebase:" + m.group(1), f"{rel}:{i}", True))

# Real settings accessors mostly carry true/false defaults. Judge per accessor class, since
# one class often has a boolean accessor plus number/string siblings (aj4.b.i / .k / .l).
grp = lambda c: c.rsplit(".", 1)[0] if "." in c.strip(".") else c
tot, boo = collections.Counter(), collections.Counter()
for h in hits:
    if not h[5]:
        tot[grp(h[3])] += 1
        boo[grp(h[3])] += h[2] in ("true", "false")
keep = {c for c, n in per.items() if n >= MIN and boo[grp(c)] >= 0.5 * tot[grp(c)]}
rows = [h for h in hits if h[5] or h[3] in keep]
seen, out = set(), []
for ns, key, dflt, callee, loc, _ in rows:
    if (ns, key, loc) in seen:
        continue
    seen.add((ns, key, loc))
    out.append((ns, key, dflt, callee, loc))
out.sort()
lines = ["namespace\tkey\tdefault\taccessor\tlocation"] + ["\t".join(r) for r in out]
if OUT:
    open(OUT, "w").write("\n".join(lines) + "\n")
else:
    print("\n".join(lines))
acc = collections.Counter(r[3] for r in out)
sys.stderr.write(f"{len(out)} settings in {len({r[0] for r in out})} namespaces\n")
sys.stderr.write("accessors: " + ", ".join(f"{c} x{n}" for c, n in acc.most_common(8)) + "\n")
