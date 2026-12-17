---
name: reverse
description: Reverse engineer an Android app from its APK to find out what it checks, predicts and switches on about you, with file-and-line evidence for every claim. Static only. Use for "reverse engineer this app", "what does this app collect", "decompile this APK", "app teardown", or a hidden feature you noticed and want proven in code. Builds on REA (morluto/rea) for exact class, method and reference lookups.
---

# Reverse: Android app teardown

You turn an APK into a findings report a normal person can read: what the app
checks about the phone, what it predicts about the user, which hidden features
the company can switch on, and the defaults baked into the app. Every claim
points to a file and line.

Scripts live in `scripts/` next to this file. Call them by absolute path.

## Rules (do not bend these)

- **Static only.** Read the APK as data. Never install, run, patch, re-sign or
  repackage it. No network interception, no Frida, no runtime hooking. If a
  question can only be answered at runtime, say so in the report and stop there.
- **A copy the user got themselves.** Pulled from their own phone, or downloaded
  from a store mirror for research. Check the signature before trusting it.
- **Never publish decompiled code.** The report quotes short lines (a field, a
  setting name, a call) with file:line. No dumps of classes.
- **Keep "the code does X" apart from "this could mean Y".** Write them in
  separate lines. Most interesting features are server-controlled: the APK only
  holds the default, so say "the app has a setting that…" / "can switch on",
  never "always does".
- No "spying", "secretly", "sells your data", "rigged" unless the code shows
  exactly that. Usually it does not, and the honest version is more convincing.

## 0. Check the tools

```bash
command -v jadx apktool python3 unzip
```
Missing: `brew install jadx apktool` (Linux: the JADX and apktool releases on
GitHub; JADX needs Java 11+). Big apps need memory: `decompile.sh` sets
`JAVA_OPTS=-Xmx6g`; raise it if JADX runs out.

REA is optional but makes tracing exact. If REA tools (`inspect_android_package`,
`trace_android_references`...) are available, use them. If not, everything below
still works with JADX + the scripts. Do not run REA setup unless the user asks.

## 1. Get the APK

Ask which app and how they got it. Options:

- **From their own phone** (USB debugging on):
  ```bash
  adb shell pm path com.example.app          # lists base.apk + split APKs
  mkdir app && for p in $(adb shell pm path com.example.app | sed 's/package://'); do adb pull "$p" app/; done
  cd app && zip ../app.apks *.apk
  ```
- **Downloaded**: `apkeep -a com.example.app .` (APKPure by default), or an
  XAPK/APKM the user already has.

Verify it is the real, store-signed app: `apksigner verify --print-certs`
(Android build-tools), or REA `inspect_apk_signature`. Note the signer, cert
SHA-256 and version in the report. A wrong signer means a repack: stop.

## 2. Decompile and scan (one command)

```bash
scripts/decompile.sh APP.apk|.xapk|.apks|.apkm OUT_DIR [--smali]
```
It unpacks split bundles, decompiles base + feature splits with JADX, optionally
runs apktool for smali, then writes `OUT_DIR/report/`:

| File | What it holds |
|---|---|
| `manifest.md` | permissions (runtime ones marked), exported components with no permission guard, other apps it asks to see (`<queries>`), providers, SDK keys in meta-data |
| `settings.tsv` | every server-controlled setting with its in-app default, namespace and file:line (`find_settings.py`) |
| `sdks.md` | bundled SDKs by package, plus SDKs wrapped under the app's own names |
| `signals.md` | where it reads battery, charging, VPN, mock GPS, temperature, battery saver, screen reader, installed apps, root/emulator checks, sensors, ad IDs and more |

A big app (100k+ classes) takes 10-30 minutes; run it in the background. JADX
always reports some errors on big apps. That is normal.

## 3. Hunt

Read the four reports, then search `settings.tsv` and the code for things about
**the user**, not the app's plumbing:

- **Pricing and offers**: discount, promo, intervention, surge, dwell, timer,
  coupon, retention, churn, winback, cancel, tip.
- **Predictions about the user**: score, propensity, likelihood, probability,
  predicted, p_ / p-prefixed doubles (Uber's `pRequest`), segment, cohort, tier.
- **Behaviour timing**: dwell, linger, time on screen, seconds, impression,
  scroll depth, hesitation, back press.
- **Device signals sent with requests**: models named DeviceData, DeviceInfo,
  Fingerprint, RiskSignals, Telemetry: which fields, and which request carries them.
- **Other apps**: `<queries>` packages (root tools, competitors, banking apps),
  installed-app checks.
- **Nudges**: notification re-asks on specific visits (trip 3/5/7), rating
  prompts, upsell timing.
- **Exported components with no guard**, debug or override receivers left in.

Ignore things that only look scary: the app's own memory use, uptime counters,
crash reporters reading the device model, standard SDK init.

## 4. Trace before you claim

For each candidate, walk the chain and record each step with file:line:

**defined → read → sent / used → default → on in production**

1. `scripts/trace.py OUT/jadx/sources "setting_or_string"`: where it is
   defined, the field, its getters, and the lines that call them.
2. With REA: `trace_android_references` on that class/method for exact incoming
   references; `inspect_android_method` to decompile a method JADX failed on
   (or read the smali from `--smali`).
3. Follow the value: does it go into a request model, an analytics event, or
   only change the screen? A signal that is read but never sent is a weaker claim.
4. Default: from `settings.tsv`. A default of false/-1 means the code exists and
   the company can switch it on. Whether it is on for anyone right now cannot be
   seen in the APK. Say that.

Drop a finding if the chain breaks. Say what is unproven instead of guessing.

## 5. Write the report

Copy `templates/FINDINGS.md` to the user's folder and fill it: source and
signature first, then a top 10 ranked by how much it affects a normal user,
each with **What the code does** (proven, with file:line) and **What it could
mean** (clearly marked), then an appendix (manifest, SDKs, signals, all
settings worth a look, what was checked and found nothing).

Read every claim back against the code before handing it over.
