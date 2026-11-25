"""Apply Koora Clash settings to the Capacitor native projects after `npx cap add`.

  python tools/patch_native.py android --version 1.0.0 --build 12
  python tools/patch_native.py ios --version 1.0.0 --build 12

Android: version, Arabic app name, release signing from env vars (KC_KEYSTORE, KC_KEYSTORE_PASSWORD,
KC_KEY_ALIAS, KC_KEY_PASSWORD; unsigned when they are not set).
iOS: version, export-compliance flag, English + Arabic localisations, display name.
"""
import argparse
import plistlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_EN, NAME_AR = "Koora Clash", "تحدي الكورة"


def fail(msg):
    print("ERROR:", msg)
    sys.exit(1)


def sub_once(pattern, repl, text, what):
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        fail("could not patch " + what)
    return new


def android(version, build):
    gradle = ROOT / "android" / "app" / "build.gradle"
    if not gradle.exists():
        fail("android/ not found: run `npx cap add android` first")
    g = gradle.read_text(encoding="utf-8")
    g = sub_once(r"versionCode\s+\d+", f"versionCode {build}", g, "versionCode")
    g = sub_once(r'versionName\s+"[^"]*"', f'versionName "{version}"', g, "versionName")
    if "KC_KEYSTORE" not in g:
        signing = '''    signingConfigs {
        release {
            if (System.getenv("KC_KEYSTORE")) {
                storeFile file(System.getenv("KC_KEYSTORE"))
                storePassword System.getenv("KC_KEYSTORE_PASSWORD")
                keyAlias System.getenv("KC_KEY_ALIAS")
                keyPassword System.getenv("KC_KEY_PASSWORD")
            }
        }
    }
    buildTypes {
        release {
            if (System.getenv("KC_KEYSTORE")) {
                signingConfig signingConfigs.release
            }'''
        g = sub_once(r"    buildTypes\s*\{\s*release\s*\{", signing.replace("\\", "\\\\"), g, "buildTypes/release")
    gradle.write_text(g, encoding="utf-8")

    res = ROOT / "android" / "app" / "src" / "main" / "res"
    ar = res / "values-ar"
    ar.mkdir(parents=True, exist_ok=True)
    (ar / "strings.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <string name="app_name">{NAME_AR}</string>\n'
        f'    <string name="title_activity_main">{NAME_AR}</string>\n'
        "</resources>\n", encoding="utf-8")
    print(f"OK  android patched: {version} ({build})")


def ios(version, build):
    app = ROOT / "ios" / "App"
    plist_path = app / "App" / "Info.plist"
    pbx = app / "App.xcodeproj" / "project.pbxproj"
    if not plist_path.exists() or not pbx.exists():
        fail("ios/ not found: run `npx cap add ios` first")
    with open(plist_path, "rb") as f:
        info = plistlib.load(f)
    info["CFBundleDisplayName"] = NAME_EN
    info["CFBundleDevelopmentRegion"] = "en"
    info["CFBundleLocalizations"] = ["en", "ar"]
    info["ITSAppUsesNonExemptEncryption"] = False  # only standard HTTPS/WebRTC encryption
    info["CFBundleShortVersionString"] = "$(MARKETING_VERSION)"
    info["CFBundleVersion"] = "$(CURRENT_PROJECT_VERSION)"
    with open(plist_path, "wb") as f:
        plistlib.dump(info, f)

    p = pbx.read_text(encoding="utf-8")
    p, n1 = re.subn(r"MARKETING_VERSION = [^;]+;", f"MARKETING_VERSION = {version};", p)
    p, n2 = re.subn(r"CURRENT_PROJECT_VERSION = [^;]+;", f"CURRENT_PROJECT_VERSION = {build};", p)
    if not n1 or not n2:
        fail("could not set MARKETING_VERSION / CURRENT_PROJECT_VERSION")
    pbx.write_text(p, encoding="utf-8")
    print(f"OK  ios patched: {version} ({build})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("platform", choices=["android", "ios"])
    ap.add_argument("--version", required=True)
    ap.add_argument("--build", required=True, type=int)
    a = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+", a.version):
        fail("version must look like 1.2.3")
    (android if a.platform == "android" else ios)(a.version, a.build)


if __name__ == "__main__":
    main()
