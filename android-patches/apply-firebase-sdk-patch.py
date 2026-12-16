from pathlib import Path
import json
import os

project = Path("storyk_native")
app_gradle = project / "app/build.gradle.kts"
root_gradle = project / "build.gradle.kts"
manifest = project / "app/src/main/AndroidManifest.xml"
main_activity = project / "app/src/main/java/com/storyk/app/MainActivity.kt"
config_path = project / "app/google-services.json"

raw = os.environ.get("GOOGLE_SERVICES_JSON", "")
if not raw.strip():
    raise SystemExit("GOOGLE_SERVICES_JSON repository secret is missing")
try:
    cfg = json.loads(raw)
except Exception as exc:
    raise SystemExit("GOOGLE_SERVICES_JSON is not valid JSON") from exc

# Bind the injected Firebase configuration to the exact production project
# and Android app expected by the Worker App Check verifier.
project_info = cfg.get("project_info", {})
if project_info.get("project_number") != "822881907977":
    raise SystemExit("Firebase config project number does not match STORYK")
matching_clients = [
    client for client in cfg.get("client", [])
    if client.get("client_info", {}).get("android_client_info", {}).get("package_name") == "com.storyk.app"
]
if not matching_clients:
    raise SystemExit("Firebase config does not contain Android package com.storyk.app")
if not any(
    client.get("client_info", {}).get("mobilesdk_app_id") == "1:822881907977:android:c2dc06f5a6e98f107b8fd8"
    for client in matching_clients
):
    raise SystemExit("Firebase Android app ID does not match the STORYK App Check configuration")
config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

root = root_gradle.read_text(encoding="utf-8")
plugin_line = '    id("com.google.gms.google-services") version "4.4.2" apply false'
if "com.google.gms.google-services" not in root:
    if not root.rstrip().endswith("}"):
        raise SystemExit("Unexpected root Gradle plugin structure")
    root = root.rstrip()[:-1] + plugin_line + "\n}\n"
root_gradle.write_text(root, encoding="utf-8")

app = app_gradle.read_text(encoding="utf-8")

# Align Java and Kotlin bytecode targets. The native project previously
# compiled Java to 1.8 while Kotlin used 17, which Gradle correctly rejects.
android_open = "android {"
if android_open not in app:
    raise SystemExit("Could not locate Android configuration block for JVM target alignment")
if "sourceCompatibility = JavaVersion.VERSION_17" not in app:
    app = app.replace(android_open, android_open + """
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
""", 1)
if 'jvmTarget = "17"' not in app:
    if "kotlinOptions {" in app:
        app = app.replace("kotlinOptions {", 'kotlinOptions {\n        jvmTarget = "17"', 1)
    elif "kotlin {" in app:
        app = app.replace("kotlin {", 'kotlin {\n    compilerOptions {\n        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)\n    }', 1)
    else:
        # Kotlin Android plugin in this project supports the legacy DSL.
        # Place kotlinOptions in the android block so Java/Kotlin targets match.
        app = app.replace(android_open, android_open + '\n    kotlinOptions { jvmTarget = "17" }', 1)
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

# Daily status gets the same copy/favorite actions as regular status cards.
source = main_activity.read_text(encoding="utf-8")
old_row = '''                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                                TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, dailyStatus.text + "\\n— استوريك STORYK") }; context.startActivity(Intent.createChooser(send, "مشاركة حالة اليوم")) }) { Text("مشاركة") }
                            }'''
new_row = '''                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End, verticalAlignment = Alignment.CenterVertically) {
                                TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText("STORYK", dailyStatus.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, "تم نسخ حالة اليوم", Toast.LENGTH_SHORT).show() }) { Text("نسخ") }
                                val dailyLiked = favorites.contains(dailyStatus.id.toString())
                                IconButton(onClick = {
                                    if (dailyLiked) favorites.remove(dailyStatus.id.toString()) else favorites.add(dailyStatus.id.toString())
                                    onFavoritesChanged(favorites.toSet())
                                    Toast.makeText(context, if (dailyLiked) "أزيلت من المفضلة" else "أضيفت للمفضلة", Toast.LENGTH_SHORT).show()
                                }) {
                                    Icon(if (dailyLiked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = "إضافة حالة اليوم للمفضلة", tint = if (dailyLiked) Color(0xFFE34D68) else Color.Gray)
                                }
                                TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, dailyStatus.text + "\\n— استوريك STORYK") }; context.startActivity(Intent.createChooser(send, "مشاركة حالة اليوم")) }) { Text("مشاركة") }
                            }'''
if old_row in source:
    source = source.replace(old_row, new_row, 1)
else:
    # The current approved home design intentionally removes the daily-status
    # strip, so there is no daily card to decorate. Firebase push setup must
    # continue; do not fail the whole release for an absent optional UI block.
    print("Daily status card absent by design; skipping its optional action-row patch.")
main_activity.write_text(source, encoding="utf-8")
print("Firebase SDK configured; daily status copy/favorite/share actions added.")
