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
    if settings_marker not in src: raise SystemExit("Settings insertion marker missing in generated activity")
    src = src.replace(settings_marker, settings_card, 1)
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

# STORYK_FINAL_HOME_SCROLL_AND_ICON_V1
# Run last in the build: resolve the featured-feed regression and make the whole
# home page a single vertically scrolling LazyColumn.
from pathlib import Path as _StorykPath
_storyk_root = _StorykPath("storyk_native/app/src/main")
_storyk_kt = _storyk_root / "java/com/storyk/app/MainActivity.kt"
_storyk_src = _storyk_kt.read_text(encoding="utf-8")

# Remove the fixed hero panel from above the list. Keep the selected-category heading.
_hero_start = _storyk_src.find('                if (selected != "all" && !showFavorites) { Row(Modifier.fillMaxWidth().background(Ink)')
if _hero_start < 0:
    raise SystemExit("Final home patch: category heading / fixed hero start not found")
_hero_end_marker = '\n                if (!showFavorites && selected == "all" && dailyStatus != null) {'
_hero_end = _storyk_src.find(_hero_end_marker, _hero_start)
if _hero_end < 0:
    raise SystemExit("Final home patch: fixed hero end marker not found")
_header_line_end = _storyk_src.find("\n", _hero_start)
_header_line = _storyk_src[_hero_start:_header_line_end]
_storyk_src = _storyk_src[:_hero_start] + _header_line + _storyk_src[_hero_end:]

# Move the daily card into the same scrolling feed.
_daily_start = _storyk_src.find('                if (!showFavorites && selected == "all" && dailyStatus != null) {')
_daily_end_marker = '\n                if (showFavorites) Text("حالاتك المفضلة"'
_daily_end = _storyk_src.find(_daily_end_marker, _daily_start)
if _daily_start < 0 or _daily_end < 0:
    raise SystemExit("Final home patch: daily card boundaries not found")
_storyk_src = _storyk_src[:_daily_start] + _storyk_src[_daily_end:]

# Replace the featured statuses block (reintroduced by the legacy home redesign patch).
_featured_start = _storyk_src.find('                    if (!showFavorites) item {\n                        val featuredStatuses =')
_items_marker = '                    items(visible, key = { it.id }) { status ->'
_items_pos = _storyk_src.find(_items_marker, _featured_start)
if _featured_start < 0 or _items_pos < 0:
    raise SystemExit("Final home patch: featured block / status list boundary not found")

_home_sections = r'''                    if (!showFavorites && selected == "all") {
                        item {
                            Column(Modifier.fillMaxWidth().background(Ink, RoundedCornerShape(22.dp)).padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                Text("🇸🇩 نكهة سودانية أصيلة", color = Color(0xFFE4C477), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text(remoteHomeTitle, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)
                                Text(remoteHomeSubtitle, color = Color(0xFFD0DDD7), fontSize = 12.sp, lineHeight = 19.sp)
                                TextButton(onClick = { page = "categories" }) { Text("كل أقسام استوريك ←", color = Color(0xFFE4C477), fontWeight = FontWeight.Bold) }
                            }
                        }
                        if (dailyStatus != null) item {
                            Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263B45) else Color(0xFFE4F1EC))) {
                                Column(Modifier.fillMaxWidth().padding(16.dp)) {
                                    Text("☀ حالة اليوم", color = if (darkMode) Color(0xFFBDE8D8) else Mint, fontWeight = FontWeight.Bold)
                                    Spacer(Modifier.height(8.dp))
                                    Text(dailyStatus.text, color = if (darkMode) Color.White else Ink, textAlign = TextAlign.Right, modifier = Modifier.fillMaxWidth(), fontSize = 16.sp, lineHeight = 27.sp)
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End, verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText("STORYK", dailyStatus.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, "تم نسخ حالة اليوم", Toast.LENGTH_SHORT).show() }) { Text("نسخ") }
                                        val dailyLiked = favorites.contains(dailyStatus.id.toString())
                                        IconButton(onClick = { if (dailyLiked) favorites.remove(dailyStatus.id.toString()) else favorites.add(dailyStatus.id.toString()); onFavoritesChanged(favorites.toSet()) }) {
                                            Icon(if (dailyLiked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = "إضافة حالة اليوم للمفضلة", tint = if (dailyLiked) Color(0xFFE34D68) else Color.Gray)
                                        }
                                        TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, dailyStatus.text + "\n— استوريك STORYK") }; context.startActivity(Intent.createChooser(send, "مشاركة حالة اليوم")) }) { Text("مشاركة") }
                                    }
                                }
                            }
                        }
                        item {
                            Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                    Text("تصفّح الأقسام", color = if (darkMode) Color.White else Ink, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                                    Text(categories.size.toString() + " قسماً", color = Mint, fontSize = 12.sp)
                                }
                                val homeCategories = listOf(StoryCategory("all", "كل الحالات", "✨")) + categories.filter { it.id != "mine" }
                                homeCategories.chunked(3).forEach { rowItems ->
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                                        rowItems.forEach { category ->
                                            val isAll = category.id == "all"
                                            val count = if (isAll) statuses.count { it.cat != "mine" } else statuses.count { it.cat == category.id }
                                            Card(Modifier.weight(1f).heightIn(min = 112.dp).clickable { selected = if (isAll) "all" else category.id; page = "statuses"; showFavorites = false }, shape = RoundedCornerShape(17.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2D3A) else Color.White), elevation = CardDefaults.cardElevation(2.dp)) {
                                                Column(Modifier.fillMaxSize().padding(9.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                                                    Text(category.emoji, fontSize = 25.sp)
                                                    Spacer(Modifier.height(6.dp))
                                                    Text(category.name, color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 12.sp, textAlign = TextAlign.Center, maxLines = 2, lineHeight = 17.sp)
                                                    Text(count.toString() + " حالة", color = Mint, fontSize = 10.sp)
                                                }
                                            }
                                        }
                                        repeat(3 - rowItems.size) { Spacer(Modifier.weight(1f)) }
                                    }
                                }
                            }
                        }
                    }
'''
_storyk_src = _storyk_src[:_featured_start] + _home_sections + _storyk_src[_items_pos:]

# Assert the requested writer actions are present and wired to real handlers.
if 'newPlainText("STORYK", generatedText)' not in _storyk_src:
    raise SystemExit("Final home patch: writer Copy action is missing")
if 'TextButton(onClick = { regenerateWriterText() }) { Text("صياغة أخرى") }' not in _storyk_src:
    raise SystemExit("Final home patch: alternate phrasing action is missing")

_storyk_kt.write_text(_storyk_src, encoding="utf-8")
print("Final home patch: featured statuses removed; hero, daily status and 3-column category grid now scroll together in one full-height feed.")

# Replace the external launcher icon with a clear STORYK speech/page mark; no star glyph.
_storyk_drawable = _storyk_root / "res/drawable"
_storyk_drawable.mkdir(parents=True, exist_ok=True)
(_storyk_drawable / "storyk_icon.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#103D36" android:pathData="M0,0h108v108h-108z" />
    <path android:fillColor="#F4E7C5" android:pathData="M25,24h58c5.5,0 10,4.5 10,10v35c0,5.5 -4.5,10 -10,10h-22l-17,13v-13h-19c-5.5,0 -10,-4.5 -10,-10v-35c0,-5.5 4.5,-10 10,-10z" />
    <path android:fillColor="#103D36" android:pathData="M35,42h38v5h-38zM35,54h38v5h-38zM35,66h26v5h-26z" />
</vector>
''', encoding="utf-8")
print("Launcher icon replaced with a speech/page symbol (no star or sparkle).")

# Close the StorykApp composable scope before top-level image helper functions.
# The legacy home-screen branch leaves one enclosing Compose scope open after
# the unified LazyColumn replacement; without this closure Kotlin treats the
# image helpers below as illegal local private functions.
_scope_marker = "private fun studioPalette(preset: String): List<Color> = when (preset) {"
if _storyk_src.count(_scope_marker) != 1:
    raise SystemExit("Final scope repair: expected one top-level studioPalette helper")
_scope_pos = _storyk_src.find(_scope_marker)
_prefix = _storyk_src[:_scope_pos]
if not _prefix.rstrip().endswith("}"):
    raise SystemExit("Final scope repair: unexpected boundary before studioPalette")
# Insert only if the immediately preceding structure has not already been fixed.
if not _prefix.rstrip().endswith("}\n\n}"):
    _storyk_src = _prefix.rstrip() + "\n}\n\n" + _storyk_src[_scope_pos:]
    _storyk_kt.write_text(_storyk_src, encoding="utf-8")
print("Final scope repair: StorykApp closed before top-level image helpers.")

