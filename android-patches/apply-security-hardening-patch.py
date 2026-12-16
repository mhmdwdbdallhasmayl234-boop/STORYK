from pathlib import Path
import xml.etree.ElementTree as ET

root = Path("storyk_native/app/src/main")
push = root / "java/com/storyk/app/StorykPush.kt"
manifest = root / "AndroidManifest.xml"
if not push.is_file() or not manifest.is_file():
    raise SystemExit("Native STORYK sources are missing; refusing to apply security patch.")

src = push.read_text(encoding="utf-8")
anchor = 'private const val STORYK_CHANNEL = "storyk_messages"'
helper = '''private const val STORYK_CHANNEL = "storyk_messages"

private fun pushTokenPreferences(context: Context) =
    context.getSharedPreferences("storyk_push", Context.MODE_PRIVATE)

private fun migrateLegacyPushToken(context: Context) {
    val legacy = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
    val oldToken = legacy.getString("fcm_token", null)
    if (!oldToken.isNullOrBlank()) {
        pushTokenPreferences(context).edit().putString("fcm_token", oldToken).apply()
        legacy.edit().remove("fcm_token").apply()
    }
}'''
if "private fun pushTokenPreferences(" not in src:
    if src.count(anchor) != 1:
        raise SystemExit("Push channel insertion anchor is missing or ambiguous.")
    src = src.replace(anchor, helper, 1)

src = src.replace(
    '    fun initialize(context: Context) {\n        createChannel(context)',
    '    fun initialize(context: Context) {\n        migrateLegacyPushToken(context)\n        createChannel(context)', 1)
src = src.replace(
    '            val old = prefs.getString("fcm_token", null)',
    '            val old = pushTokenPreferences(context).getString("fcm_token", null)', 1)
src = src.replace(
    '            prefs.edit().remove("fcm_token").apply()',
    '            pushTokenPreferences(context).edit().remove("fcm_token").apply()', 1)
src = src.replace(
    '        context.getSharedPreferences("storyk", Context.MODE_PRIVATE).edit().putString("fcm_token", token).apply()',
    '        pushTokenPreferences(context).edit().putString("fcm_token", token).apply()', 1)

if 'getSharedPreferences("storyk", Context.MODE_PRIVATE).edit().putString("fcm_token", token)' in src:
    raise SystemExit("Legacy FCM token storage remains in StorykPush.kt.")
if 'pushTokenPreferences(context).edit().putString("fcm_token", token)' not in src:
    raise SystemExit("Could not verify FCM token is stored in the backup-excluded preferences file.")
push.write_text(src, encoding="utf-8")

xml = manifest.read_text(encoding="utf-8")
app_start = xml.find("<application ")
app_end = xml.find(">", app_start)
if app_start < 0 or app_end < 0:
    raise SystemExit("Android application manifest element not found.")
tag = xml[app_start:app_end]
for attr, value in [
    ("android:usesCleartextTraffic", "false"),
    ("android:fullBackupContent", "@xml/backup_rules"),
    ("android:dataExtractionRules", "@xml/data_extraction_rules"),
]:
    if attr not in tag:
        tag += f' {attr}="{value}"'
xml = xml[:app_start] + tag + xml[app_end:]
manifest.write_text(xml, encoding="utf-8")

values = root / "res/xml"
values.mkdir(parents=True, exist_ok=True)
(values / "backup_rules.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<full-backup-content>
    <exclude domain="sharedpref" path="storyk_push.xml" />
</full-backup-content>
''', encoding="utf-8")
(values / "data_extraction_rules.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="sharedpref" path="storyk_push.xml" />
    </cloud-backup>
    <device-transfer>
        <exclude domain="sharedpref" path="storyk_push.xml" />
    </device-transfer>
</data-extraction-rules>
''', encoding="utf-8")

# Parse the manifest after writing to catch malformed XML before Gradle runs.
ET.parse(manifest)
ET.parse(values / "backup_rules.xml")
ET.parse(values / "data_extraction_rules.xml")
print("STORYK Android security patch applied: HTTPS-only, FCM token excluded from backups.")
