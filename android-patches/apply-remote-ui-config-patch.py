from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

old = 'val categories = (0 until categoriesJson.length()).map { i -> categoriesJson.getJSONObject(i).let { StoryCategory(it.getString("id"), it.getString("name"), it.getString("emoji")) } } + StoryCategory("mine", "حالاتي", "✍️")'
new = '''val rawCategories = (0 until categoriesJson.length()).map { i -> categoriesJson.getJSONObject(i).let { StoryCategory(it.getString("id"), it.getString("name"), it.getString("emoji")) } } + StoryCategory("mine", "حالاتي", "✍️")
                val ui = root.optJSONObject("uiConfig") ?: JSONObject()
                val hidden = ui.optJSONArray("hiddenCategories")?.let { a -> (0 until a.length()).map { a.optString(it) }.toSet() } ?: emptySet()
                val order = ui.optJSONArray("categoryOrder")?.let { a -> (0 until a.length()).map { a.optString(it) } } ?: emptyList()
                val categories = rawCategories.filterNot { it.id in hidden || it.id == "mine" }.sortedBy { c -> val i = order.indexOf(c.id); if (i < 0) Int.MAX_VALUE else i } + rawCategories.filter { it.id == "mine" }
                prefsOrEmpty(getSharedPreferences("storyk", MODE_PRIVATE), "remote_accent")
                getSharedPreferences("storyk", MODE_PRIVATE).edit().putString("remote_accent", ui.optString("accentColor", "#16A085").takeIf { it.matches(Regex("#[0-9A-Fa-f]{6}")) } ?: "#16A085").apply()
                getSharedPreferences("storyk", MODE_PRIVATE).edit().putString("remote_home_title", ui.optString("homeTitle", "كل حالة بتحكي حكاية").take(60)).putString("remote_home_subtitle", ui.optString("homeSubtitle", "مكتبة حالات سودانية وعربية، وصور تعبّر عن إحساسك.").take(100)).apply()'''
if old in s:
    s = s.replace(old, new, 1)
elif "val rawCategories =" not in s:
    raise SystemExit("Category parsing anchor missing")

old_call = 'StorykApp(loaded.first, loaded.second, loaded.third, saved, prefs.getBoolean("dark_mode", false),'
new_call = 'StorykApp(loaded.first, loaded.second, loaded.third, saved, prefs.getBoolean("dark_mode", true), prefs.getString("remote_accent", "#16A085") ?: "#16A085", prefs.getString("remote_home_title", "كل حالة بتحكي حكاية") ?: "كل حالة بتحكي حكاية", prefs.getString("remote_home_subtitle", "مكتبة حالات سودانية وعربية، وصور تعبّر عن إحساسك.") ?: "مكتبة حالات سودانية وعربية، وصور تعبّر عن إحساسك.",'
if old_call in s:
    s = s.replace(old_call, new_call, 1)
elif "prefs.getString(\"remote_accent\"" not in s:
    raise SystemExit("StorykApp invocation anchor missing")

old_sig = 'fun StorykApp(categories: List<StoryCategory>, statuses: List<StoryStatus>, photos: List<PhotoStatus>, savedFavorites: Set<String>, initialDarkMode: Boolean, onDarkModeChanged:'
new_sig = 'fun StorykApp(categories: List<StoryCategory>, statuses: List<StoryStatus>, photos: List<PhotoStatus>, savedFavorites: Set<String>, initialDarkMode: Boolean, remoteAccentHex: String, remoteHomeTitle: String, remoteHomeSubtitle: String, onDarkModeChanged:'
if old_sig in s:
    s = s.replace(old_sig, new_sig, 1)
elif "remoteAccentHex: String" not in s:
    raise SystemExit("StorykApp signature anchor missing")

theme_marker = '    MaterialTheme(colorScheme = if (darkMode) darkColorScheme(primary = Color(0xFF56C9A9), background = Color(0xFF101827), surface = Color(0xFF1B2736)) else lightColorScheme(primary = Mint, background = Surface, surface = Color.White)) {'
theme_new = '    val remoteAccent = remember(remoteAccentHex) { try { Color(android.graphics.Color.parseColor(remoteAccentHex)) } catch (_: Exception) { Mint } }\n    MaterialTheme(colorScheme = if (darkMode) darkColorScheme(primary = remoteAccent, background = Color(0xFF101827), surface = Color(0xFF1B2736)) else lightColorScheme(primary = remoteAccent, background = Surface, surface = Color.White)) {'
if theme_marker in s:
    s = s.replace(theme_marker, theme_new, 1)
elif "val remoteAccent = remember(remoteAccentHex)" not in s:
    raise SystemExit("Theme anchor missing")

s = s.replace('Text("مكتبة حالات سودانية وعربية، وصور تعبّر عن إحساسك.", color = Color(0xFFD0DDD7)', 'Text(remoteHomeSubtitle, color = Color(0xFFD0DDD7)', 1)
s = s.replace('Text("كل حالة بتحكي حكاية", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)', 'Text(remoteHomeTitle, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)', 1)

p.write_text(s, encoding="utf-8")
print("Remote UI config patch applied: accent color, category visibility/order, and home hero text.")
