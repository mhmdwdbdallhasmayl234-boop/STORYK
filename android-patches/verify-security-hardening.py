from pathlib import Path
import xml.etree.ElementTree as ET

root = Path("storyk_native/app/src/main")
manifest = root / "AndroidManifest.xml"
push = root / "java/com/storyk/app/StorykPush.kt"
backup = root / "res/xml/backup_rules.xml"
extract = root / "res/xml/data_extraction_rules.xml"
gradle = root.parent.parent / "build.gradle.kts"

for path in (manifest, push, backup, extract, gradle):
    if not path.is_file():
        raise SystemExit(f"Missing security artifact: {path}")

manifest_root = ET.parse(manifest).getroot()
app = manifest_root.find("application")
if app is None:
    raise SystemExit("Manifest application element missing.")
ns = "{http://schemas.android.com/apk/res/android}"
assert app.get(ns + "usesCleartextTraffic") == "false", "Cleartext HTTP must be disabled."
assert app.get(ns + "fullBackupContent") == "@xml/backup_rules"
assert app.get(ns + "dataExtractionRules") == "@xml/data_extraction_rules"

permissions = {node.get(ns + "name") for node in manifest_root.findall("uses-permission")}
assert permissions <= {"android.permission.INTERNET", "android.permission.POST_NOTIFICATIONS"}, "Unexpected Android permission added"
assert "android.permission.INTERNET" in permissions, "Internet permission missing"
activities = manifest_root.findall(".//activity")
services = manifest_root.findall(".//service")
assert len(activities) == 1 and activities[0].get(ns + "name") == ".MainActivity"
assert activities[0].get(ns + "exported") == "true", "Only the launcher activity may be exported"
assert len(services) == 1 and services[0].get(ns + "name") == ".StorykMessagingService"
assert services[0].get(ns + "exported") == "false", "FCM service must remain private"
for component in manifest_root.findall(".//receiver") + manifest_root.findall(".//provider"):
    assert component.get(ns + "exported") != "true", "Unexpected exported receiver/provider"



main_source = (root / "java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
assert "12 * 1024 * 1024" in main_source, "remote image download cap missing"
assert "readStorykBoundedText(input: java.io.InputStream, maxBytes: Int)" in main_source, "bounded bootstrap text reader missing"
assert "readStorykBoundedText(it, 16 * 1024 * 1024)" in main_source, "bootstrap response cap not applied"
assert "import org.json.JSONObject" in main_source, "JSONObject import missing"
assert 'photoUrl.protocol.equals("https", ignoreCase = true)' in main_source, "remote images must use HTTPS"
assert "bounds.outWidth in 1..8192" in main_source, "remote image dimensions must be bounded"
assert "BitmapFactory.decodeByteArray(imageBytes" in main_source, "remote images must be decoded from bounded bytes"

source = push.read_text(encoding="utf-8")
assert 'getSharedPreferences("storyk_push", Context.MODE_PRIVATE)' in source
assert 'private fun migrateLegacyPushToken(context: Context)' in source
assert 'pushTokenPreferences(context).edit().putString("fcm_token", token)' in source
assert 'legacy.edit().remove("fcm_token").apply()' in source

assert "firebase-appcheck-playintegrity" in gradle.read_text(encoding="utf-8")
assert "PlayIntegrityAppCheckProviderFactory.getInstance()" in source
assert "FirebaseAppCheck.getInstance().getAppCheckToken(false)" in source
assert 'setRequestProperty("X-Firebase-AppCheck", appCheckToken)' in source
assert 'postWithAppCheck("/api/v1/devices/register", token)' in source
assert 'postWithAppCheck("/api/v1/devices/unregister", old)' in source

assert 'getSharedPreferences("storyk", Context.MODE_PRIVATE).edit().putString("fcm_token", token)' not in source

backup_root = ET.parse(backup).getroot()
assert any(x.get("domain") == "sharedpref" and x.get("path") == "storyk_push.xml" for x in backup_root.findall("exclude"))
extract_root = ET.parse(extract).getroot()
for section in ("cloud-backup", "device-transfer"):
    node = extract_root.find(section)
    assert node is not None and any(
        x.get("domain") == "sharedpref" and x.get("path") == "storyk_push.xml"
        for x in node.findall("exclude")
    ), f"FCM token backup exclusion missing from {section}"

print("STORYK Android security verification passed.")
