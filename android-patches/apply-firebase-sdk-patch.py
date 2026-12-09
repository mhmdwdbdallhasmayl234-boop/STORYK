from pathlib import Path
import json
import os

# Validate and configure Firebase client SDK during the native release build.

project = Path("storyk_native")
app_gradle = project / "app/build.gradle.kts"
root_gradle = project / "build.gradle.kts"
manifest = project / "app/src/main/AndroidManifest.xml"
config_path = project / "app/google-services.json"

raw = os.environ.get("GOOGLE_SERVICES_JSON", "")
if not raw.strip():
    raise SystemExit("GOOGLE_SERVICES_JSON repository secret is missing")
try:
    cfg = json.loads(raw)
except Exception as exc:
    raise SystemExit("GOOGLE_SERVICES_JSON is not valid JSON") from exc

apps = cfg.get("client", [])
package_names = []
for client in apps:
    package_names.append(client.get("client_info", {}).get("android_client_info", {}).get("package_name"))
if "com.storyk.app" not in package_names:
    raise SystemExit("Firebase config does not contain Android package com.storyk.app")

config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

root = root_gradle.read_text(encoding="utf-8")
plugin_line = '    id("com.google.gms.google-services") version "4.4.2" apply false'
if "com.google.gms.google-services" not in root:
    if not root.rstrip().endswith("}"):
        raise SystemExit("Unexpected root Gradle plugin structure")
    root = root.rstrip()[:-1] + plugin_line + "\n}\n"
root_gradle.write_text(root, encoding="utf-8")

app = app_gradle.read_text(encoding="utf-8")
if 'id("com.google.gms.google-services")' not in app:
    marker = '    id("org.jetbrains.kotlin.plugin.compose")'
    if marker not in app:
        raise SystemExit("Could not locate Android app plugin block")
    app = app.replace(marker, marker + '\n    id("com.google.gms.google-services")', 1)
if 'firebase-bom' not in app:
    marker = 'dependencies {'
    deps = '''dependencies {
    implementation(platform("com.google.firebase:firebase-bom:34.0.0"))
    implementation("com.google.firebase:firebase-messaging")
'''
    if marker not in app:
        raise SystemExit("Could not locate Android dependencies block")
    app = app.replace(marker, deps, 1)
app_gradle.write_text(app, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
permission = '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
if "android.permission.POST_NOTIFICATIONS" not in m:
    m = m.replace('<application', permission + '\n    <application', 1)
manifest.write_text(m, encoding="utf-8")
print("Firebase Android SDK configured; package name verified: com.storyk.app")
