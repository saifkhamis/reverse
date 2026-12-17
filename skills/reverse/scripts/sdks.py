#!/usr/bin/env python3
"""sdks.py JADX_SOURCES

Lists third-party SDKs bundled in the app, by package path, grouped by what they
do (attribution, ads, analytics, session replay...). Most SDKs keep their package
names even in obfuscated apps. Absence here is not proof: a renamed SDK will not
show, so confirm with strings or the manifest."""
import os, sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
SRC = sys.argv[1]
KNOWN = {
 "Attribution / install tracking": {"com/appsflyer": "AppsFlyer", "com/adjust/sdk": "Adjust", "io/branch": "Branch",
    "com/singular/sdk": "Singular", "com/kochava": "Kochava", "com/tenjin": "Tenjin", "com/airbridge": "Airbridge"},
 "Ads": {"com/google/android/gms/ads": "Google Mobile Ads", "com/facebook/ads": "Meta Audience Network",
    "com/applovin": "AppLovin", "com/unity3d/ads": "Unity Ads", "com/ironsource": "ironSource", "com/vungle": "Vungle",
    "com/chartboost": "Chartboost", "com/mbridge": "Mintegral", "com/bytedance/sdk/openadsdk": "Pangle (TikTok ads)",
    "com/inmobi": "InMobi", "com/moloco": "Moloco", "com/google/ads/interactivemedia": "Google IMA"},
 "Marketing / social SDKs": {"com/facebook/appevents": "Meta App Events", "com/facebook/FacebookSdk": "Meta SDK",
    "com/tiktok": "TikTok business SDK", "com/snap/corekit": "Snap Kit", "com/twitter/sdk": "X/Twitter kit",
    "com/pinterest": "Pinterest SDK"},
 "Analytics": {"com/google/firebase/analytics": "Firebase Analytics", "com/google/android/gms/measurement": "Google Analytics for Firebase",
    "com/mixpanel": "Mixpanel", "com/amplitude": "Amplitude", "com/segment/analytics": "Segment", "io/heap": "Heap",
    "com/clevertap": "CleverTap", "com/rudderstack": "RudderStack", "com/posthog": "PostHog", "com/microsoft/clarity": "Microsoft Clarity"},
 "Session replay / UX recording": {"com/fullstory": "FullStory", "com/uxcam": "UXCam", "com/contentsquare": "Contentsquare",
    "com/smartlook": "Smartlook", "com/quantummetric": "Quantum Metric", "com/glassbox": "Glassbox", "io/logrocket": "LogRocket",
    "com/datadog/android/sessionreplay": "Datadog Session Replay"},
 "Messaging / engagement": {"com/braze": "Braze", "com/appboy": "Braze (Appboy)", "com/onesignal": "OneSignal",
    "com/iterable": "Iterable", "com/leanplum": "Leanplum", "com/airship": "Airship", "com/urbanairship": "Airship",
    "io/intercom": "Intercom", "com/zendesk": "Zendesk", "com/sendbird": "Sendbird"},
 "Crash / performance": {"io/sentry": "Sentry", "com/bugsnag": "Bugsnag", "com/google/firebase/crashlytics": "Crashlytics",
    "com/newrelic": "New Relic", "com/datadog": "Datadog", "com/instabug": "Instabug", "com/embrace": "Embrace", "io/bitdrift": "bitdrift"},
 "Feature flags / experiments": {"com/launchdarkly": "LaunchDarkly", "com/statsig": "Statsig", "com/optimizely": "Optimizely",
    "io/split": "Split", "growthbook": "GrowthBook", "com/google/firebase/remoteconfig": "Firebase Remote Config", "com/amplitude/experiment": "Amplitude Experiment"},
 "Fraud / device fingerprinting": {"com/sift": "Sift", "siftscience": "Sift", "com/threatmetrix": "ThreatMetrix (LexisNexis)",
    "com/lexisnexisrisk": "LexisNexis ThreatMetrix", "com/iovation": "iovation (TransUnion)", "com/fingerprintjs": "Fingerprint",
    "com/incognia": "Incognia", "com/forter": "Forter", "com/riskified": "Riskified", "com/seon": "SEON",
    "com/google/android/play/core/integrity": "Play Integrity", "com/google/android/gms/safetynet": "SafetyNet"},
 "Identity / KYC": {"com/onfido": "Onfido", "com/jumio": "Jumio", "com/veriff": "Veriff", "com/persona": "Persona", "com/socure": "Socure"},
 "Payments": {"com/stripe": "Stripe", "com/braintreepayments": "Braintree", "com/paypal": "PayPal", "com/adyen": "Adyen",
    "com/google/android/gms/wallet": "Google Pay", "com/checkout": "Checkout.com", "com/klarna": "Klarna", "com/afterpay": "Afterpay"},
 "Maps / location": {"com/google/android/gms/maps": "Google Maps", "com/mapbox": "Mapbox", "com/here": "HERE",
    "com/google/android/gms/location": "Fused Location", "com/radar": "Radar", "com/foursquare": "Foursquare"},
}

def count(path):
    n = 0
    for _, _, fs in os.walk(path):
        n += sum(f.endswith(".java") for f in fs)
    return n

found = 0
for group, sdks in KNOWN.items():
    rows = []
    for path, name in sdks.items():
        p = os.path.join(SRC, path)
        if os.path.isdir(p):
            rows.append((name, path, count(p)))
        elif os.path.isfile(p + ".java"):
            rows.append((name, path, 1))
    if rows:
        print(f"\n## {group}")
        for name, path, n in rows:
            print(f"- {name}  (`{path.replace('/', '.')}`, {n} classes)")
        found += len(rows)
print(f"\n{found} SDKs found by package.")

# Pass 2: apps often wrap an SDK in their own code (Uber wraps Singular), so the
# package is gone but the name survives in class names and strings.
import re
MENTION = {"Singular": r"singular(?:sdk|link|status|config|analytics)|enablesingular", "AppsFlyer": r"appsflyer", "Adjust": r"com\.adjust|adjust_?sdk",
    "Branch": r"io\.branch|branch\.io|\.app\.link", "Kochava": r"kochava", "Meta / Facebook": r"facebook|meta_install_referrer|fbclid",
    "TikTok": r"tiktok", "Snapchat": r"snapchat|snapkit", "Braze": r"braze|appboy", "Mixpanel": r"mixpanel", "Amplitude": r"com\.amplitude|amplitude\.com|amplitudeclient",
    "Segment": r"segment\.io\b|segment\.com\b|com\.segment\.analytics", "Sentry": r"sentry", "Datadog": r"datadog", "ThreatMetrix": r"threatmetrix|lexisnexis",
    "Sift": r"siftscience|sift\.com", "Onfido": r"onfido", "Jumio": r"jumio", "Persona": r"withpersona", "DataMi": r"datami",
    "Google Advertising ID": r"advertisingidclient|getadvertisingidinfo|adservices", "Play Install Referrer": r"installreferrer",
    "Google Play Integrity / SafetyNet": r"playintegrity|integritymanager|safetynet"}
rx = {k: re.compile(v) for k, v in MENTION.items()}
files = {k: [] for k in MENTION}
for root, _, fs in os.walk(SRC):
    for f in fs:
        if not f.endswith(".java"):
            continue
        p = os.path.join(root, f)
        t = open(p, encoding="utf-8", errors="replace").read().lower()
        for k, r in rx.items():
            if r.search(t):
                files[k].append(os.path.relpath(p, SRC))
print("\n## Mentioned by name (wrapped, renamed, or just a reference: open the files to confirm)")
for k, v in sorted(files.items(), key=lambda x: -len(x[1])):
    if v:
        print(f"- {k}: {len(v)} files, e.g. " + ", ".join(f"`{x}`" for x in v[:3]))
