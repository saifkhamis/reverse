# Reverse

The skill I use to reverse engineer Android apps with Claude Code. Give it an
APK and it decompiles the app, scans it, and helps you write a findings report
where every claim points to a file and line in the code.

It builds on [REA](https://github.com/morluto/rea) by morluto. REA does the
exact work: decompiling single methods, following references, checking
signatures. This skill adds the Android teardown workflow on top: one command
from APK to reports, scanners for the things that matter to a normal user, and
rules that keep the claims honest.

## What it found in Uber

From Uber's Android app (4.661.10004), static analysis only:

- A setting called `promo_intervention` that counts the seconds you spend on the
  price screen and can show a discount when you press back. Defaults in the app:
  a 10 second timer and at least 10% off.
- A number called `pRequest` on every ride option: the app's prediction of how
  likely you are to book it, sent back to Uber with the ride you pick.
- A setting that attaches your battery level, charging state, Wi-Fi, VPN and
  mock-GPS status to the ride request. It sits in Uber's fraud code and is added
  after the price is set. Nothing in the app uses it to set prices.

All of these are server-controlled: the app holds the default, Uber decides who
gets what.

## What you get

One command, `decompile.sh`, takes an `.apk`, `.xapk`, `.apks` or `.apkm` and writes:

- **settings.tsv**: every server-controlled setting (feature flags, experiments,
  remote config) with its default value and file:line. It finds the settings
  accessor even when the code is obfuscated: on Uber it pulled out 12,962.
- **manifest.md**: permissions, exported components with no permission guard,
  which other apps it asks to see, SDK keys.
- **sdks.md**: attribution, ads, analytics, session replay, fraud and other SDKs,
  including ones the app wraps under its own names.
- **signals.md**: where the app reads battery, charging, VPN, mock GPS, phone
  temperature, battery saver, screen reader, installed apps, root and emulator
  checks, sensors, ad IDs and more.

Then `trace.py` follows any setting or string from where it is defined to the
code that reads it, and the skill walks Claude through checking each claim
(defined → read → sent → default) before it goes in the report.

## Install

You need [Claude Code](https://claude.com/claude-code), Python 3, Java 11+, and
JADX and apktool:

```bash
brew install jadx apktool
```

Then in Claude Code:

```
/plugin marketplace add saifkhamis/reverse
/plugin install reverse@reverse
/plugin install rea@reverse
```

The second plugin is REA itself, installed from its own npm package. You can
skip it; the skill still works with JADX alone, but tracing is less exact.

Or copy the skill without the plugin system:

```bash
git clone https://github.com/saifkhamis/reverse
cp -r reverse/skills/reverse ~/.claude/skills/
```

## Use it

Ask Claude Code something like:

> Reverse engineer this APK and find what it checks about me: ~/Downloads/app.xapk

Or run the scripts yourself:

```bash
skills/reverse/scripts/decompile.sh app.xapk out/
skills/reverse/scripts/trace.py out/jadx/sources "some_setting_name"
```

A big app takes 10-30 minutes to decompile.

## Rules it follows

- Static only. The app is never installed, run, patched or hooked, and no
  network traffic is intercepted.
- Use a copy you got yourself, and check its signature.
- Never publish decompiled code. Quote short lines with file:line.
- Keep "the code does X" separate from "this could mean Y".

Check the app's terms and your local law before you publish anything. Decompiling
for research and commentary is treated differently in different places.

## Credits

- [REA](https://github.com/morluto/rea) by morluto (MIT)
- [JADX](https://github.com/skylot/jadx) (Apache 2.0)
- [apktool](https://github.com/iBotPeaches/Apktool) (Apache 2.0)

## License

MIT
