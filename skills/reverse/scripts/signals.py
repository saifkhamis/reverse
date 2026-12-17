#!/usr/bin/env python3
"""signals.py JADX_SOURCES [--all]

Finds where the app reads signals about your phone: battery, charging, VPN, mock
GPS, temperature, battery saver, screen reader, installed apps, root/emulator
checks, sensors, ad IDs and more. Prints a Markdown table plus example locations.

Each hit only means the API is called somewhere. To claim the app collects it,
trace it: who calls that method, and does the value get put into a request or
event? (scripts/trace.py, then REA trace_android_references.)
Framework copies (android/, androidx/, kotlin/, java/) are skipped. --all keeps them."""
import os, re, sys, collections

if len(sys.argv) < 2:
    sys.exit(__doc__)
SRC = sys.argv[1]
SKIP = () if "--all" in sys.argv else ("android/", "androidx/", "kotlin/", "kotlinx/", "java/", "javax/", "j$/")
S = [  # (label, regex)
 ("Battery level", r"BATTERY_PROPERTY_CAPACITY|EXTRA_LEVEL\b|\"batteryLevel\"|getIntProperty\(4\)"),
 ("Charging state", r"EXTRA_PLUGGED|isCharging\(\)|BATTERY_STATUS_CHARGING|\"batteryStatus\""),
 ("Battery saver on", r"isPowerSaveMode\(\)"),
 ("Phone temperature (thermal)", r"getCurrentThermalStatus\(\)|getThermalHeadroom\("),
 ("Phone idle / Doze", r"isDeviceIdleMode\(\)"),
 ("Screen reader (TalkBack) on", r"isTouchExplorationEnabled\(\)"),
 ("Accessibility services list", r"getEnabledAccessibilityServiceList\("),
 ("Font size setting", r"\.fontScale\b"),
 ("VPN in use", r"TRANSPORT_VPN|hasTransport\(4\)|\"connectedVpn\"|\"tun0\"|\"ppp0\""),
 ("Mock / fake GPS", r"isFromMockProvider\(\)|\.isMock\(\)|\"mockGpsOn\"|ALLOW_MOCK_LOCATION|\"mock_location\""),
 ("Wi-Fi name / router (SSID, BSSID)", r"getSSID\(\)|getBSSID\(\)|getScanResults\(\)"),
 ("Mobile carrier / SIM country", r"getNetworkOperatorName\(\)|getSimOperator\w*\(\)|getSimCountryIso\(\)"),
 ("Installed apps", r"getInstalledPackages\(|getInstalledApplications\(|queryIntentActivities\("),
 ("Running apps / app usage", r"getRunningAppProcesses\(\)|UsageStatsManager|queryUsageStats\("),
 ("Root checks", r"\"/system/xbin/su\"|\"/sbin/su\"|Superuser\.apk|magisk|\"test-keys\"|isRooted"),
 ("Emulator checks", r"\"goldfish\"|\"ranchu\"|\"generic_x86|isEmulator|\"Genymotion\""),
 ("Debugger / developer mode", r"isDebuggerConnected\(\)|ADB_ENABLED|\"adb_enabled\"|DEVELOPMENT_SETTINGS_ENABLED|development_settings_enabled"),
 ("Advertising ID", r"getAdvertisingIdInfo\(|AdvertisingIdClient"),
 ("Android ID", r"\"android_id\"|Settings\.Secure\.ANDROID_ID"),
 ("Build fingerprint", r"Build\.FINGERPRINT"),
 ("Clipboard read", r"getPrimaryClip\(\)"),
 ("Contacts", r"ContactsContract"),
 ("Calendar", r"CalendarContract"),
 ("Call log / SMS", r"CallLog\.|Telephony\.Sms|\"content://sms"),
 ("Photos / media library", r"MediaStore\.(Images|Video)"),
 ("Screenshot / screen capture detection", r"registerScreenCaptureCallback|ScreenCaptureCallback|ContentObserver.*[Ss]creenshot"),
 ("Blocks screenshots (FLAG_SECURE)", r"FLAG_SECURE|addFlags\(8192\)|setFlags\(8192"),
 ("Screen lock set up", r"isDeviceSecure\(\)|isKeyguardSecure\(\)"),
 ("Volume level", r"getStreamVolume\("),
 ("Screen brightness", r"SCREEN_BRIGHTNESS|\"screen_brightness\""),
 ("Headphones connected", r"isWiredHeadsetOn\(\)|isBluetoothA2dpOn\(\)|getDevices\(2\)"),
 ("Paired Bluetooth devices", r"getBondedDevices\(\)"),
 ("Bluetooth scanning", r"startDiscovery\(\)|getBluetoothLeScanner\(\)|startScan\("),
 ("Activity recognition (walking, driving)", r"ActivityRecognition"),
 ("Phone language", r"getDefault\(\)\.getLanguage\(\)"),
 ("Time zone", r"TimeZone\.getDefault\(\)"),
 ("Notifications switched on", r"areNotificationsEnabled\(\)"),
 ("Free storage", r"getFreeBytes\(|getAvailableBytes\(|getAvailableBlocks"),
 ("Air pressure sensor", r"getDefaultSensor\(6\)|TYPE_PRESSURE"),
 ("Motion sensors", r"getDefaultSensor\((1|4|10|11)\)|TYPE_ACCELEROMETER|TYPE_GYROSCOPE"),
 ("Light / proximity sensor", r"getDefaultSensor\((5|8)\)|TYPE_LIGHT|TYPE_PROXIMITY"),
 ("Step counter", r"getDefaultSensor\((18|19)\)|TYPE_STEP_"),
]
RX = [(l, re.compile(r)) for l, r in S]
hits = collections.defaultdict(list)
for root, _, fs in os.walk(SRC):
    rel_root = os.path.relpath(root, SRC) + "/"
    if rel_root.startswith(SKIP):
        continue
    for f in fs:
        if not f.endswith(".java"):
            continue
        p = os.path.join(root, f)
        try:
            lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        rel = os.path.relpath(p, SRC)
        for i, line in enumerate(lines, 1):
            for l, r in RX:
                if r.search(line):
                    hits[l].append(f"{rel}:{i}")

SDKISH = ("com/google/", "com/facebook/", "io/", "org/", "okhttp3/", "com/squareup/")
print("| Signal | Calls | Files | In app code (not a known SDK path) |\n|---|---:|---:|---:|")
for l, _ in S:
    h = hits.get(l, [])
    if h:
        files = {x.rsplit(":", 1)[0] for x in h}
        own = {x for x in files if not x.startswith(SDKISH)}
        print(f"| {l} | {len(h)} | {len(files)} | {len(own)} |")
print("\n## Where (up to 6 each, app code first)\n")
for l, _ in S:
    h = hits.get(l, [])
    if h:
        h = sorted(h, key=lambda x: x.startswith(SDKISH))
        print(f"- **{l}**: " + ", ".join(f"`{x}`" for x in h[:6]))
missing = [l for l, _ in S if l not in hits]
if missing:
    print("\nNot found: " + ", ".join(missing) + ". (Obfuscated or reflective code can hide calls.)")
