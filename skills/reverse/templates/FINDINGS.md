# [App] Android teardown: findings

**Scope.** Static analysis of my own copy of [App] for Android. Nothing was
installed, run, modified or watched on the network. Every claim points to a file
and line in the decompiled code. "What the code does" is proven; "What it could
mean" is my reading, and it is marked as such.

**Source.** [package] [versionName] (version code [n], minSdk [n], targetSdk [n]),
obtained [date] from [own phone via adb / apkeep / ...] as [APK / XAPK with N splits].
Signed by [subject], cert SHA-256 `[...]`. [Signature verified with apksigner / REA.]

**Tools.** JADX [version], apktool [version], REA [version if used],
reverse skill scripts (settings, manifest, SDK and signal scans).

**How to read settings.** [N] server-controlled settings in this build. The value
in the app is only the default. The company can change it per user, city or
experiment from its servers, and that cannot be seen in the APK.

---

## Top 10

### 1. [One-line finding a normal person understands]
**What the code does**
- `[setting_or_class]` ([namespace]), default `[value]`: `[path/File.java:line]`
- Read by `[Class.method()]`: `[path:line]`
- Sent in / used by `[request model / screen / event]`: `[path:line]`

**What it could mean**
- [Interpretation, clearly an interpretation.]

**Not shown by the code**
- [Whether it is switched on now, how the server uses the value, ...]

### 2. ...

---

## Appendix

### A. Manifest
Permissions (runtime ones), exported components without a guard, `<queries>`
packages and why they matter. (From `report/manifest.md`.)

### B. SDKs
By package and wrapped. What each one is for. (From `report/sdks.md`.)

### C. Device signals
Table from `report/signals.md`, with a note on which ones were traced to a
request and which were only read.

### D. Settings worth a look
Name, namespace, default, file:line.

### E. Checked and not found / not worth claiming
Things that look scary but are not (and why).

### F. Verification
How each top-10 claim was re-checked against the code.
