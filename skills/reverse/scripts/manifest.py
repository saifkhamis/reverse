#!/usr/bin/env python3
"""manifest.py AndroidManifest.xml   (the decoded text one: apktool/AndroidManifest.xml or jadx/resources/AndroidManifest.xml)

Prints, as Markdown: package and SDK levels, permissions (runtime ones marked),
exported components anyone on the phone can call, which other apps it asks to see
(<queries>), content providers, and SDK keys left in <meta-data>."""
import sys, xml.etree.ElementTree as ET

if len(sys.argv) < 2:
    sys.exit(__doc__)
A = "{http://schemas.android.com/apk/res/android}"
if open(sys.argv[1], "rb").read(2) == b"\x03\x00":
    sys.exit("This is the binary manifest. Use the decoded one: jadx/resources/AndroidManifest.xml "
             "(or run apktool d without -s/-r).")
root = ET.parse(sys.argv[1]).getroot()
g = lambda e, k: e.get(A + k)

# Runtime ("dangerous") permissions: the user is asked for these.
RUNTIME = set("""ACCESS_FINE_LOCATION ACCESS_COARSE_LOCATION ACCESS_BACKGROUND_LOCATION ACCESS_MEDIA_LOCATION
CAMERA RECORD_AUDIO READ_CONTACTS WRITE_CONTACTS GET_ACCOUNTS READ_CALENDAR WRITE_CALENDAR READ_PHONE_STATE
READ_PHONE_NUMBERS CALL_PHONE READ_CALL_LOG WRITE_CALL_LOG ADD_VOICEMAIL USE_SIP ANSWER_PHONE_CALLS
SEND_SMS RECEIVE_SMS READ_SMS RECEIVE_MMS RECEIVE_WAP_PUSH BODY_SENSORS BODY_SENSORS_BACKGROUND
ACTIVITY_RECOGNITION READ_EXTERNAL_STORAGE WRITE_EXTERNAL_STORAGE READ_MEDIA_IMAGES READ_MEDIA_VIDEO
READ_MEDIA_AUDIO READ_MEDIA_VISUAL_USER_SELECTED POST_NOTIFICATIONS NEARBY_WIFI_DEVICES BLUETOOTH_SCAN
BLUETOOTH_CONNECT BLUETOOTH_ADVERTISE UWB_RANGING""".split())
# Normal but worth a look in a privacy teardown.
NOTABLE = set("""QUERY_ALL_PACKAGES PACKAGE_USAGE_STATS SYSTEM_ALERT_WINDOW REQUEST_INSTALL_PACKAGES
FOREGROUND_SERVICE_LOCATION SCHEDULE_EXACT_ALARM USE_EXACT_ALARM READ_PRIVILEGED_PHONE_STATE AD_ID
ACCESS_ADSERVICES_ATTRIBUTION ACCESS_ADSERVICES_AD_ID ACCESS_ADSERVICES_TOPICS BIND_ACCESSIBILITY_SERVICE
HIGH_SAMPLING_RATE_SENSORS ACCESS_WIFI_STATE CHANGE_WIFI_STATE READ_CLIPBOARD""".split())

app = root.find("application")
sdk = root.find("uses-sdk")
print(f"# Manifest: {root.get('package')}\n")
print(f"- version: {g(root,'versionName') or '? (split APK: read the base APK manifest)'} (code {g(root,'versionCode') or '?'})")
if sdk is not None:
    print(f"- minSdk {g(sdk,'minSdkVersion')}, targetSdk {g(sdk,'targetSdkVersion')}")
tgt = int(g(sdk, "targetSdkVersion") or 0) if sdk is not None else 0

perms = sorted({g(p, "name") for p in root.iter() if p.tag.startswith("uses-permission") and g(p, "name")})
print(f"\n## Permissions ({len(perms)})\n")
for p in perms:
    short = p.rsplit(".", 1)[-1]
    tag = " **(runtime: the user is asked)**" if short in RUNTIME and p.startswith("android.") else (" *(notable)*" if short in NOTABLE else "")
    print(f"- `{p}`{tag}")

print("\n## Exported components (other apps can start or call these)\n")
n = 0
for kind in ("activity", "activity-alias", "service", "receiver", "provider"):
    for c in (app.findall(kind) if app is not None else []):
        exp = g(c, "exported")
        has_filter = c.find("intent-filter") is not None
        if exp == "true" or (exp is None and has_filter and tgt < 31):
            n += 1
            perm = g(c, "permission")
            acts = [g(a, "name") for f in c.findall("intent-filter") for a in f.findall("action")]
            print(f"- {kind} `{g(c,'name')}`" + (f" (guarded by `{perm}`)" if perm else " **(no permission guard)**")
                  + (f": actions {', '.join(f'`{x}`' for x in acts[:4])}" if acts else ""))
if not n:
    print("- none")

q = root.find("queries")
print("\n## Other apps it asks to see (<queries>)\n")
if q is None:
    print("- none declared")
else:
    pk = [g(p, "name") for p in q.findall("package")]
    if pk:
        print(f"- packages ({len(pk)}): " + ", ".join(f"`{x}`" for x in pk))
    for it in q.findall("intent"):
        act = [g(a, "name") for a in it.findall("action")]
        dat = [f"{g(d,'scheme') or ''}{'://'+g(d,'host') if g(d,'host') else ''}{g(d,'mimeType') or ''}" for d in it.findall("data")]
        print(f"- intent: {', '.join(act)} {' '.join(dat)}".rstrip())
    for p in q.findall("provider"):
        print(f"- provider: `{g(p,'authorities')}`")

provs = app.findall("provider") if app is not None else []
print(f"\n## Content providers ({len(provs)})\n")
for p in provs:
    print(f"- `{g(p,'name')}` authorities `{g(p,'authorities')}` exported={g(p,'exported')}")

md = app.findall("meta-data") if app is not None else []
print(f"\n## <meta-data> ({len(md)}), often SDK keys and switches\n")
for m in md:
    v = g(m, "value") or g(m, "resource") or ""
    print(f"- `{g(m,'name')}` = `{v[:80]}`")
