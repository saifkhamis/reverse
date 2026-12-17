#!/usr/bin/env bash
# decompile.sh APP.apk|APP.xapk|APP.apks|APP.apkm OUT_DIR [--smali] [--dry-run]
#
# Static only: reads the APK as data. Never installs or runs it.
#  1. unpacks split bundles (XAPK/APKS/APKM are zips of APKs)
#  2. prints signing certificate (apksigner if present; otherwise use REA inspect_apk_signature)
#  3. JADX -> OUT/jadx (Java + decoded AndroidManifest.xml)
#  4. --smali: apktool -> OUT/apktool (smali, for methods JADX fails on)
#  5. runs the scanners -> OUT/report/{settings.tsv,manifest.md,sdks.md,signals.md}
set -euo pipefail
[ $# -ge 2 ] || { sed -n 2,10p "$0"; exit 1; }
IN=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); OUT=$2; shift 2
SMALI=0; DRY=0
for a in "$@"; do case $a in --smali) SMALI=1;; --dry-run) DRY=1;; esac; done
HERE=$(cd "$(dirname "$0")" && pwd)
run() { echo "+ $*" >&2; [ $DRY = 1 ] || "$@"; }
for t in jadx python3 unzip; do command -v $t >/dev/null || { echo "missing: $t (see README: Install)"; exit 1; }; done
[ $SMALI = 0 ] || command -v apktool >/dev/null || { echo "missing: apktool"; exit 1; }
mkdir -p "$OUT/report"

case "$IN" in
  *.xapk|*.apks|*.apkm|*.zip)
    run unzip -o -q "$IN" -d "$OUT/apks"
    APKS=$(find "$OUT/apks" -name '*.apk' 2>/dev/null | sort || true)
    [ $DRY = 1 ] && APKS=$(unzip -Z1 "$IN" | grep '\.apk$' | sed "s#^#$OUT/apks/#")
    # config splits (config.en, X.config.arm64_v8a...) hold only resources/native libs; the rest carry code
    NOCFG=$(echo "$APKS" | grep -v -E '(/|\.)config\.' || true)
    PKG=$(unzip -p "$IN" manifest.json 2>/dev/null | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("package_name",""))' 2>/dev/null || true)
    BASE=$(echo "$NOCFG" | grep -E "/(base|${PKG:-__none__})\.apk$" | head -1 || true)
    [ -n "$BASE" ] || BASE=$(echo "$NOCFG" | head -1)
    CODE=$(echo "$NOCFG" | tr '\n' ' ')
    ;;
  *.apk) BASE=$IN; CODE=$IN ;;
  *) echo "expected .apk, .xapk, .apks or .apkm"; exit 1 ;;
esac
echo "base APK: $BASE"
echo "code APKs: $(echo $CODE | wc -w | tr -d ' ')"

if command -v apksigner >/dev/null; then
  run apksigner verify --print-certs -v "$BASE" | grep -E 'Verified using|Signer #1 certificate (DN|SHA-256)' || true
else
  echo "(no apksigner: check the signature with REA inspect_apk_signature before trusting this copy)"
fi

export JAVA_OPTS=${JAVA_OPTS:--Xmx6g}
# shellcheck disable=SC2086
run jadx --show-bad-code -j "$(sysctl -n hw.ncpu 2>/dev/null || nproc)" -d "$OUT/jadx" $CODE > "$OUT/jadx.log" 2>&1 || \
  echo "jadx finished with errors (normal for big apps; see $OUT/jadx.log, use --smali or REA for the failed classes)"
[ $SMALI = 0 ] || run apktool d -f -o "$OUT/apktool" "$BASE" > "$OUT/apktool.log" 2>&1

S="$OUT/jadx/sources"; R="$OUT/report"
[ $DRY = 1 ] && { echo "dry run: stop before scanners"; exit 0; }
python3 -I "$HERE/manifest.py" "$OUT/jadx/resources/AndroidManifest.xml" > "$R/manifest.md"
python3 -I "$HERE/find_settings.py" "$S" "$R/settings.tsv"
python3 -I "$HERE/sdks.py" "$S" > "$R/sdks.md"
python3 -I "$HERE/signals.py" "$S" > "$R/signals.md"
echo
echo "done: $R"
ls -la "$R"
echo "next: read report/*.md, then $HERE/trace.py $S \"<setting or string>\" for anything worth a claim"
