from pathlib import Path
import xml.etree.ElementTree as ET

root = Path("storyk_native/app/src/main")
push = root / "java/com/storyk/app/StorykPush.kt"
main = root / "java/com/storyk/app/MainActivity.kt"
manifest = root / "AndroidManifest.xml"
gradle = root.parent.parent / "build.gradle.kts"
if not push.is_file() or not manifest.is_file() or not gradle.is_file():
    raise SystemExit("Native STORYK sources are missing; refusing to apply security patch.")

# Ensure the native activity initializes push/App Check and handles notification permission results.
main_source = main.read_text(encoding="utf-8")
# Bound remote content and image downloads to prevent memory exhaustion from oversized responses.
# Ensure JSONObject is explicitly imported; this source's bootstrap helper uses it.
if "import org.json.JSONObject" not in main_source:
    package_line = "package com.storyk.app\\n"
    if package_line not in main_source:
        raise SystemExit("MainActivity package declaration missing")
    main_source = main_source.replace(package_line, package_line + "\\nimport org.json.JSONObject\\n", 1)

bounded_helpers = """private fun readStorykBoundedBytes(input: java.io.InputStream, maxBytes: Int): ByteArray {
    val output = java.io.ByteArrayOutputStream()
    val buffer = ByteArray(8192)
    var total = 0
    while (true) {
        val count = input.read(buffer)
        if (count < 0) break
        total += count
        require(total <= maxBytes) { "Remote response exceeds the allowed size" }
        output.write(buffer, 0, count)
    }
    return output.toByteArray()
}

private fun readStorykBoundedText(input: java.io.InputStream, maxBytes: Int): String {
    return readStorykBoundedBytes(input, maxBytes).toString(Charsets.UTF_8)
}

"""
load_anchor = "class MainActivity : ComponentActivity() {"
if "readStorykBoundedBytes" not in main_source:
    if main_source.count(load_anchor) != 1:
        raise SystemExit("MainActivity class anchor missing or ambiguous")
    main_source = main_source.replace(load_anchor, bounded_helpers + load_anchor, 1)

old_body = 'val body = connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }'
new_body = 'val body = connection.inputStream.use { readStorykBoundedText(it, 16 * 1024 * 1024) }'
if old_body in main_source:
    main_source = main_source.replace(old_body, new_body, 1)
elif "STORYK_API_BASE_URL" in main_source:
    raise SystemExit("Remote bootstrap endpoint exists but its response-read pattern is unrecognized")
else:
    print("This native source has no remote bootstrap fetch; skipping that optional response cap.")

old_photo = 'val connection = java.net.URL(photo.url).openConnection().apply {'
new_photo = '''val photoUrl = java.net.URL(photo.url)
            require(photo.url.length <= 2048 && photoUrl.protocol.equals("https", ignoreCase = true)) {
                "Only bounded HTTPS image URLs are allowed"
            }
            val connection = photoUrl.openConnection().apply {'''
if old_photo in main_source:
    main_source = main_source.replace(old_photo, new_photo, 1)
elif "Only bounded HTTPS image URLs are allowed" not in main_source:
    raise SystemExit("Remote photo URL anchor missing")

old_decode = 'connection.getInputStream().use { stream -> bitmap = BitmapFactory.decodeStream(stream) }'
new_decode = '''val declaredLength = connection.contentLengthLong
            require(declaredLength <= 12L * 1024 * 1024) { "Image download exceeds the allowed size" }
            val imageBytes = connection.getInputStream().use { readStorykBoundedBytes(it, 12 * 1024 * 1024) }
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(imageBytes, 0, imageBytes.size, bounds)
            require(bounds.outWidth in 1..8192 && bounds.outHeight in 1..8192) { "Image dimensions are invalid or too large" }
            val sample = maxOf(1, maxOf(bounds.outWidth / 2048, bounds.outHeight / 2048))
            val options = BitmapFactory.Options().apply { inSampleSize = sample }
            bitmap = BitmapFactory.decodeByteArray(imageBytes, 0, imageBytes.size, options)'''
if old_decode in main_source:
    main_source = main_source.replace(old_decode, new_decode, 1)
elif "Image dimensions are invalid or too large" not in main_source:
    raise SystemExit("Remote image decode anchor missing")

if "StorykPush.initialize(this)" not in main_source:
    on_create = "        super.onCreate(savedInstanceState)\n"
    if main_source.count(on_create) != 1:
        raise SystemExit("MainActivity onCreate anchor missing or ambiguous.")
    main_source = main_source.replace(on_create, on_create + "        StorykPush.initialize(this)\n", 1)
if "StorykPush.permissionResult(this" not in main_source:
    on_create_decl = "    override fun onCreate(savedInstanceState: Bundle?) {"
    callback = """    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 7301) StorykPush.permissionResult(this, grantResults.isNotEmpty() && grantResults[0] == android.content.pm.PackageManager.PERMISSION_GRANTED)
    }

"""
    if main_source.count(on_create_decl) != 1:
        raise SystemExit("MainActivity onCreate declaration missing or ambiguous.")
    main_source = main_source.replace(on_create_decl, callback + on_create_decl, 1)
main.write_text(main_source, encoding="utf-8")

# Keep the FCM registration token out of Android cloud/device backups.
push.write_text(r"""package com.storyk.app

import android.Manifest
import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import com.google.firebase.appcheck.FirebaseAppCheck
import com.google.firebase.appcheck.playintegrity.PlayIntegrityAppCheckProviderFactory
import com.google.firebase.messaging.FirebaseMessaging
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import java.net.HttpURLConnection
import java.net.URL

private const val STORYK_PUSH_API = "https://storyk-api.mhmdwdbdallhasmayl234.workers.dev"
private const val STORYK_CHANNEL = "storyk_messages"

object StorykPush {
    @Volatile private var appCheckInitialized = false

    @Synchronized
    private fun ensureAppCheckProvider() {
        if (appCheckInitialized) return
        try {
            FirebaseAppCheck.getInstance().installAppCheckProviderFactory(
                PlayIntegrityAppCheckProviderFactory.getInstance()
            )
            appCheckInitialized = true
        } catch (_: Exception) {
            // Registration falls back to legacy mode until server-side enforcement is enabled.
        }
    }

    private fun pushTokenPreferences(context: Context) =
        context.getSharedPreferences("storyk_push", Context.MODE_PRIVATE)

    private fun migrateLegacyPushToken(context: Context) {
        val legacy = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
        val oldToken = legacy.getString("fcm_token", null)
        if (!oldToken.isNullOrBlank()) {
            pushTokenPreferences(context).edit().putString("fcm_token", oldToken).apply()
            legacy.edit().remove("fcm_token").apply()
        }
    }

    fun initialize(context: Context) {
        migrateLegacyPushToken(context)
        ensureAppCheckProvider()
        createChannel(context)
        val prefs = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
        if (prefs.getBoolean("notifications_enabled", true)) {
            if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                if (context is Activity) context.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7301)
            } else {
                FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
            }
        } else {
            val old = pushTokenPreferences(context).getString("fcm_token", null)
            if (old != null) {
                postWithAppCheck("/api/v1/devices/unregister", old) {
                    pushTokenPreferences(context).edit().remove("fcm_token").apply()
                }
            }
        }
    }

    fun setEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences("storyk", Context.MODE_PRIVATE).edit()
            .putBoolean("notifications_enabled", enabled).apply()
        ensureAppCheckProvider()
        if (enabled) {
            if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                if (context is Activity) context.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7301)
            } else {
                FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
            }
        } else {
            val old = pushTokenPreferences(context).getString("fcm_token", null)
            if (old != null) {
                postWithAppCheck("/api/v1/devices/unregister", old) {
                    pushTokenPreferences(context).edit().remove("fcm_token").apply()
                }
            }
            FirebaseMessaging.getInstance().deleteToken()
        }
    }

    fun permissionResult(context: Context, granted: Boolean) {
        if (granted && context.getSharedPreferences("storyk", Context.MODE_PRIVATE).getBoolean("notifications_enabled", true)) {
            ensureAppCheckProvider()
            FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
        }
    }

    fun register(context: Context, token: String) {
        ensureAppCheckProvider()
        if (!context.getSharedPreferences("storyk", Context.MODE_PRIVATE).getBoolean("notifications_enabled", true)) {
            val old = pushTokenPreferences(context).getString("fcm_token", null)
            if (old != null) {
                postWithAppCheck("/api/v1/devices/unregister", old) {
                    pushTokenPreferences(context).edit().remove("fcm_token").apply()
                }
            }
            return
        }
        pushTokenPreferences(context).edit().putString("fcm_token", token).apply()
        postWithAppCheck("/api/v1/devices/register", token)
    }

    private fun postWithAppCheck(path: String, token: String, onSuccess: (() -> Unit)? = null) {
        ensureAppCheckProvider()
        try {
            FirebaseAppCheck.getInstance().getAppCheckToken(false)
                .addOnSuccessListener { appCheckToken ->
                    Thread {
                        if (post(path, token, appCheckToken.token)) onSuccess?.invoke()
                    }.start()
                }
                .addOnFailureListener {
                    // Compatibility while APP_CHECK_ENFORCED is false. The Worker rejects
                    // missing tokens as soon as enforcement is enabled after APK rollout.
                    Thread {
                        if (post(path, token, null)) onSuccess?.invoke()
                    }.start()
                }
        } catch (_: Exception) {
            Thread {
                if (post(path, token, null)) onSuccess?.invoke()
            }.start()
        }
    }

    private fun post(path: String, token: String, appCheckToken: String?): Boolean {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(STORYK_PUSH_API + path).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 8000
                readTimeout = 8000
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
                if (!appCheckToken.isNullOrBlank()) setRequestProperty("X-Firebase-AppCheck", appCheckToken)
            }
            val safe = org.json.JSONObject().put("token", token).put("segment", "all").toString()
            connection.outputStream.use { it.write(safe.toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            if (status in 200..299) {
                connection.inputStream?.close()
                true
            } else {
                connection.errorStream?.close()
                false
            }
        } catch (_: Exception) {
            false
        } finally {
            connection?.disconnect()
        }
    }

    fun createChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= 26) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(NotificationChannel(STORYK_CHANNEL, "رسائل استوريك", NotificationManager.IMPORTANCE_DEFAULT).apply {
                description = "تنبيهات ورسائل تطبيق استوريك"
            })
        }
    }
}

class StorykMessagingService : FirebaseMessagingService() {
    override fun onNewToken(token: String) {
        super.onNewToken(token)
        StorykPush.register(this, token)
    }

    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        if (!getSharedPreferences("storyk", Context.MODE_PRIVATE).getBoolean("notifications_enabled", true)) return
        StorykPush.createChannel(this)
        val title = message.notification?.title ?: message.data["title"] ?: "رسالة من استوريك"
        val body = message.notification?.body ?: message.data["body"] ?: ""
        val open = PendingIntent.getActivity(
            this, 7302, Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_UPDATE_CURRENT or if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0
        )
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, STORYK_CHANNEL) else Notification.Builder(this)
        val notification = builder.setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(title).setContentText(body).setStyle(Notification.BigTextStyle().bigText(body))
            .setAutoCancel(true).setContentIntent(open).build()
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        manager.notify((System.currentTimeMillis() % Int.MAX_VALUE).toInt(), notification)
    }
}
""", encoding="utf-8")

gradle_text = gradle.read_text(encoding="utf-8")
if "firebase-bom" not in gradle_text:
    marker = "dependencies {"
    if marker not in gradle_text:
        raise SystemExit("Android Gradle dependencies block missing.")
    gradle_text = gradle_text.replace(
        marker,
        marker + '\n    implementation(platform("com.google.firebase:firebase-bom:34.0.0"))' +
        '\n    implementation("com.google.firebase:firebase-messaging")' +
        '\n    implementation("com.google.firebase:firebase-appcheck-playintegrity")',
        1
    )
else:
    if 'implementation("com.google.firebase:firebase-messaging")' not in gradle_text:
        marker = '    implementation(platform("com.google.firebase:firebase-bom:34.0.0"))'
        if marker not in gradle_text:
            raise SystemExit("Firebase BoM dependency anchor missing.")
        gradle_text = gradle_text.replace(
            marker, marker + '\n    implementation("com.google.firebase:firebase-messaging")', 1
        )
    if "firebase-appcheck-playintegrity" not in gradle_text:
        marker = '    implementation("com.google.firebase:firebase-messaging")'
        if marker not in gradle_text:
            raise SystemExit("Firebase Messaging Gradle dependency anchor missing.")
        gradle_text = gradle_text.replace(
            marker, marker + '\n    implementation("com.google.firebase:firebase-appcheck-playintegrity")', 1
        )
gradle.write_text(gradle_text, encoding="utf-8")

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

ET.parse(manifest)
ET.parse(values / "backup_rules.xml")
ET.parse(values / "data_extraction_rules.xml")
print("STORYK Android security patch applied: HTTPS-only, backup-excluded FCM token, Play Integrity App Check.")
