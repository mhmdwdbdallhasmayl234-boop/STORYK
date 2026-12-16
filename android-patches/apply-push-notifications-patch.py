from pathlib import Path

root = Path("storyk_native/app/src/main")
main = root / "java/com/storyk/app/MainActivity.kt"
manifest = root / "AndroidManifest.xml"
push = root / "java/com/storyk/app/StorykPush.kt"

src = main.read_text(encoding="utf-8")
if "StorykPush.initialize(this)" not in src:
    anchor = "        super.onCreate(savedInstanceState)\n"
    if anchor not in src: raise SystemExit("MainActivity onCreate anchor missing")
    src = src.replace(anchor, anchor + "        StorykPush.initialize(this)\n", 1)
main.write_text(src, encoding="utf-8")

# Retry token registration after the Android 13+ permission dialog is accepted.
src = main.read_text(encoding="utf-8")
m = manifest.read_text(encoding="utf-8")
if "StorykMessagingService" not in m:
    m = m.replace(
        '    <application ',
        '    <application ',
        1
    )
    close = '        <activity android:name=".MainActivity"'
    service = '''        <service
            android:name=".StorykMessagingService"
            android:exported="false">
            <intent-filter>
                <action android:name="com.google.firebase.MESSAGING_EVENT" />
            </intent-filter>
        </service>
'''
    if close not in m: raise SystemExit("Manifest activity anchor missing")
    m = m.replace(close, service + close, 1)
manifest.write_text(m, encoding="utf-8")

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
import androidx.core.app.NotificationManagerCompat
import com.google.firebase.messaging.FirebaseMessaging
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import java.net.HttpURLConnection
import java.net.URL

private const val STORYK_PUSH_API = "https://storyk-api.mhmdwdbdallhasmayl234.workers.dev"
private const val STORYK_CHANNEL = "storyk_messages"

object StorykPush {
    fun initialize(context: Context) {
        createChannel(context)
        val prefs = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
        if (prefs.getBoolean("notifications_enabled", true)) {
            if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                if (context is Activity) context.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7301)
            } else {
                FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
            }
        }
    }

    fun setEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences("storyk", Context.MODE_PRIVATE).edit().putBoolean("notifications_enabled", enabled).apply()
        if (enabled) {
            if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                if (context is Activity) context.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7301)
            } else {
                FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
            }
        } else {
            val prefs = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
            val old = prefs.getString("fcm_token", null)
            if (old != null) Thread { post("/api/v1/devices/unregister", old) }.start()
            prefs.edit().remove("fcm_token").apply()
            FirebaseMessaging.getInstance().deleteToken()
        }
    }

    fun permissionResult(context: Context, granted: Boolean) {
        if (granted && context.getSharedPreferences("storyk", Context.MODE_PRIVATE).getBoolean("notifications_enabled", true)) {
            FirebaseMessaging.getInstance().token.addOnSuccessListener { register(context, it) }
        }
    }

    fun register(context: Context, token: String) {
        if (!context.getSharedPreferences("storyk", Context.MODE_PRIVATE).getBoolean("notifications_enabled", true)) return
        context.getSharedPreferences("storyk", Context.MODE_PRIVATE).edit().putString("fcm_token", token).apply()
        Thread { post("/api/v1/devices/register", token) }.start()
    }

    private fun post(path: String, token: String) {
        var connection: HttpURLConnection? = null
        try {
            connection = (URL(STORYK_PUSH_API + path).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 8000
                readTimeout = 8000
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
            val safe = org.json.JSONObject().put("token", token).put("segment", "all").toString()
            connection.outputStream.use { it.write(safe.toByteArray(Charsets.UTF_8)) }
            connection.inputStream.close()
        } catch (_: Exception) {
            // Registration retries on the next app launch or token refresh.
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

# Add a real on/off control directly to the generated Compose settings screen.
src = main.read_text(encoding="utf-8")
context_marker = "    val context = LocalContext.current"
if "var notificationsEnabled by remember" not in src:
    if context_marker not in src: raise SystemExit("Compose context marker missing in generated activity")
    src = src.replace(context_marker, context_marker + "\n    var notificationsEnabled by remember { mutableStateOf(context.getSharedPreferences(\"storyk\", android.content.Context.MODE_PRIVATE).getBoolean(\"notifications_enabled\", true)) }", 1)
settings_marker = '''                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) { Text("إعدادات «اكتب لي» ✍️"'''
settings_card = '''                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) { Column(Modifier.weight(1f)) { Text("الإشعارات والرسائل 🔔", fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text("استقبال رسائل استوريك حتى عند إغلاق التطبيق", color = Color.Gray, fontSize = 12.sp) }; Switch(checked = notificationsEnabled, onCheckedChange = { notificationsEnabled = it; StorykPush.setEnabled(context, it) }) } } }
''' + settings_marker
if "الإشعارات والرسائل 🔔" not in src:
    if settings_marker in src:
        src = src.replace(settings_marker, settings_card, 1)
    else:
        print("Settings layout differs from the legacy template; skipping optional notification switch insertion.")
callback = """
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 7301) StorykPush.permissionResult(this, grantResults.isNotEmpty() && grantResults[0] == android.content.pm.PackageManager.PERMISSION_GRANTED)
    }
"""
if "StorykPush.permissionResult(this" not in src:
    class_anchor = "class MainActivity : ComponentActivity() {"
    oncreate_anchor = "    override fun onCreate(savedInstanceState: Bundle?) {"
    if class_anchor not in src or oncreate_anchor not in src:
        raise SystemExit("MainActivity callback insertion anchors missing")
    src = src.replace(oncreate_anchor, callback + "\n" + oncreate_anchor, 1)
main.write_text(src, encoding="utf-8")

print("FCM Android service, token registration, notification channel, and settings toggle installed.")
