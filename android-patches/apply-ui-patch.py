from pathlib import Path
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")
a=s.index('            } }, actions = {',s.index('Scaffold(containerColor'))
b=s.index('        }) { padding ->',a)
nav='''            } }, actions = {
                TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false; query = "" }) { Text("⌕", color = Color.White, fontSize = 25.sp) }
                TextButton(onClick = { page = "settings"; showFavorites = false }) { Text("⚙", color = Color.White, fontSize = 22.sp) }
                TextButton(onClick = { darkMode = !darkMode; onDarkModeChanged(darkMode) }) { Text(if (darkMode) "☀" else "☾", color = Color.White, fontSize = 20.sp) }
            }, colors = TopAppBarDefaults.topAppBarColors(containerColor = Ink))
        }, bottomBar = {
            NavigationBar(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White) {
                NavigationBarItem(selected = page == "statuses" && !showFavorites, onClick = { page = "statuses"; showFavorites = false; selected = "all" }, icon = { Text("⌂", fontSize = 21.sp) }, label = { Text("الرئيسية") })
                NavigationBarItem(selected = page == "writer", onClick = { page = "writer"; showFavorites = false }, icon = { Text("✍", fontSize = 19.sp) }, label = { Text("اكتب لي") })
                NavigationBarItem(selected = page == "photos", onClick = { page = "photos"; showFavorites = false }, icon = { Text("▧", fontSize = 19.sp) }, label = { Text("صور") })
                NavigationBarItem(selected = page == "categories", onClick = { page = "categories"; showFavorites = false }, icon = { Text("▦", fontSize = 19.sp) }, label = { Text("الأقسام") })
                NavigationBarItem(selected = page == "designs", onClick = { page = "designs"; showFavorites = false }, icon = { Text("✦", fontSize = 19.sp) }, label = { Text("التصميم") })
                NavigationBarItem(selected = showFavorites, onClick = { page = "statuses"; showFavorites = true; selected = "all"; query = "" }, icon = { Icon(Icons.Default.FavoriteBorder, null) }, label = { Text("المفضلة") })
            }
        '''
s=s[:a]+nav+s[b:]
a=s.index('                if (page == "settings") {')
b=s.index(' else if (page == "writer") {',a)
settings='''                if (page == "settings") {
                    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(13.dp)) {
                        item { Column { Text("إعدادات استوريك ⚙️", color = if (darkMode) Color.White else Ink, fontSize = 23.sp, fontWeight = FontWeight.Bold); Text("تحكّم في تجربتك", color = Color.Gray, fontSize = 13.sp) } }
                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) { Column(Modifier.weight(1f)) { Text("المظهر", fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text(if (darkMode) "الوضع الداكن مفعّل" else "الوضع الفاتح مفعّل", color = Color.Gray, fontSize = 12.sp) }; Switch(checked = darkMode, onCheckedChange = { darkMode = it; onDarkModeChanged(it) }) } } }
                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) { Text("إعدادات «اكتب لي» ✍️", fontWeight = FontWeight.Bold, fontSize = 17.sp, color = if (darkMode) Color.White else Ink); Text("اللهجة الافتراضية", color = Color.Gray, fontSize = 12.sp); Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("سودانية", "عربية فصحى", "بيضاء بسيطة").forEach { value -> FilterChip(selected = writerDialect == value, onClick = { writerDialect = value }, label = { Text(value) }) } }; Text("الأسلوب الافتراضي", color = Color.Gray, fontSize = 12.sp); Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("هادئ", "عميق", "قوي", "مرح", "متفائل").forEach { value -> FilterChip(selected = writerMood == value, onClick = { writerMood = value }, label = { Text(value) }) } }; Text("تم تطبيق اختياراتك على جلسة الكتابة الحالية.", color = Mint, fontSize = 12.sp) } } }
                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) { Text("📖 دليل الاستخدام", fontWeight = FontWeight.Bold, fontSize = 17.sp, color = if (darkMode) Color.White else Ink); Text("""• تصفّح الحالات واختر القسم المناسب لإحساسك.
• استخدم البحث للوصول إلى حالة بكلمة مفتاحية.
• اضغط القلب لإضافة الحالة إلى المفضلة.
• انسخ الحالة أو شاركها مباشرة.
• من «اكتب لي» أنشئ حالة واحفظ كتاباتك الخاصة.
• من «صور» تصفّح الصور واحفظها أو شاركها.
• من «التصميم» أنشئ تصميماً بخلفية ونص من اختيارك.""", color = if (darkMode) Color.White else Ink, lineHeight = 25.sp, fontSize = 13.sp) } } }
                        item { Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp)) { Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) { Text("عن استوريك STORYK", fontWeight = FontWeight.Bold, fontSize = 19.sp, color = if (darkMode) Color.White else Ink); Text("كل حالة بتحكي حكاية", color = Mint, fontWeight = FontWeight.Bold); Text("استوريك مساحة سودانية وعربية تجمع الحالات النصية، والصور، والتصاميم، وأدوات الكتابة في تطبيق واحد.", color = if (darkMode) Color.White else Ink, lineHeight = 24.sp); Text("المحتوى: حالات سودانية وعربية في أقسام متنوعة، مع مكتبة صور وتصاميم.", color = if (darkMode) Color.White else Ink, lineHeight = 23.sp); Text("الإصدار 1.0.0 · STORYK Android", color = Color.Gray, fontSize = 12.sp); Text("صُنع بحب في السودان 🇸🇩", color = Mint, fontSize = 13.sp, fontWeight = FontWeight.SemiBold) } } }
                        item { OutlinedButton(onClick = { page = "statuses"; showFavorites = false; selected = "all" }, modifier = Modifier.fillMaxWidth()) { Text("العودة للرئيسية") } }
                    }
                } else if (page == "categories") {
                    LazyColumn(contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        item { Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 22.sp) }
                        item { Card(Modifier.fillMaxWidth().clickable { selected = "all"; page = "statuses" }, shape = RoundedCornerShape(16.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) { Text("✨", fontSize = 25.sp); Spacer(Modifier.width(12.dp)); Column { Text("كل الحالات", fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text(statuses.size.toString() + " حالة", color = Color.Gray, fontSize = 12.sp) } } } }
                        items(categories) { category -> Card(Modifier.fillMaxWidth().clickable { selected = category.id; page = "statuses"; showFavorites = false }, shape = RoundedCornerShape(16.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) { Text(category.emoji, fontSize = 25.sp); Spacer(Modifier.width(12.dp)); Column { Text(category.name, fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text(statuses.count { it.cat == category.id }.toString() + " حالة", color = Color.Gray, fontSize = 12.sp) } } } }
                    }
                }'''
s=s[:a]+settings+s[b:]
old='''                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 2.dp)) {
                    Text("اختار الحالة البتشبه إحساسك اليوم", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)
                    Text("محتوى سوداني وعربي في مكان واحد", color = Color(0xFFB9C8D5), fontSize = 12.sp, modifier = Modifier.padding(top = 5.dp))
                    Spacer(Modifier.height(14.dp))'''
new='''                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {
                    Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(20.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFF18382F))) {
                        Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("🇸🇩 نكهة سودانية أصيلة", color = Color(0xFFE4C477), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("كل حالة بتحكي حكاية", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)
                                Text("مكتبة حالات سودانية وعربية، وصور تعبّر عن إحساسك.", color = Color(0xFFD0DDD7), fontSize = 12.sp, lineHeight = 19.sp)
                                TextButton(onClick = { page = "categories" }) { Text("اكتشف الحالات ←", color = Color(0xFFE4C477), fontWeight = FontWeight.Bold) }
                            }
                            Text("🌴", fontSize = 38.sp)
                        }
                    }
                    Spacer(Modifier.height(12.dp))'''
if old not in s: raise SystemExit("home header marker missing")
s=s.replace(old,new,1)
s=s.replace('"settings" -> "إعدادات التطبيق"; else -> "استوديو تصاميمك"','"settings" -> "إعدادات التطبيق"; "categories" -> "أقسام استوريك"; else -> "استوديو تصاميمك"')

# Layout and usability hardening for compact Android screens.
s=s.replace('prefs.getBoolean("dark_mode", false)', 'prefs.getBoolean("dark_mode", true)', 1)
if 'import androidx.compose.foundation.verticalScroll' not in s:
    s=s.replace('import androidx.compose.foundation.horizontalScroll\n', 'import androidx.compose.foundation.horizontalScroll\nimport androidx.compose.foundation.verticalScroll\n', 1)
s=s.replace('Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {', 'Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {', 1)
s=s.replace('LazyColumn(contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) { items(filteredPhotos', 'LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) { items(filteredPhotos', 1)
s=s.replace('else LazyColumn(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {', 'else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {', 1)
s=s.replace('else LazyColumn(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {', 'else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {', 1)
s=s.replace('if (visible.isEmpty()) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center)', 'if (visible.isEmpty()) Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center)', 1)
s=s.replace('Text(c.name, color = if (darkMode && !active) Color.White else Ink, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, maxLines = 1)', 'Text(c.name, color = if (darkMode && !active) Color.White else Ink, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, maxLines = 2, textAlign = TextAlign.Center, lineHeight = 13.sp)', 1)
s=s.replace('Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("سودانية", "عربية فصحى", "بيضاء بسيطة").forEach', 'Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("سودانية", "عربية فصحى", "بيضاء بسيطة").forEach', 1)
s=s.replace('Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("هادئ", "عميق", "قوي", "مرح", "متفائل").forEach', 'Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(7.dp)) { listOf("هادئ", "عميق", "قوي", "مرح", "متفائل").forEach', 1)
# Keep five primary destinations in the bottom bar; move favorites to the top bar.
s=s.replace('''                TextButton(onClick = { page = "settings"; showFavorites = false }) { Text("⚙", color = Color.White, fontSize = 22.sp) }''', '''                IconButton(onClick = { page = "statuses"; showFavorites = true; selected = "all"; query = "" }) { Icon(Icons.Default.FavoriteBorder, contentDescription = "المفضلة", tint = Color.White) }
                TextButton(onClick = { page = "settings"; showFavorites = false }) { Text("⚙", color = Color.White, fontSize = 22.sp) }''', 1)
s=s.replace('''                NavigationBarItem(selected = showFavorites, onClick = { page = "statuses"; showFavorites = true; selected = "all"; query = "" }, icon = { Icon(Icons.Default.FavoriteBorder, null) }, label = { Text("المفضلة") })''', '', 1)
# Order photo-gallery categories and keep genuine photographs at the end.
photo_anchor = '                    LazyRow(contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {'
photo_replacement = '''                    val photoCategoryRank: (String) -> Int = { raw -> when {
                        normalizeArabic(raw).contains("حكم") -> 0
                        normalizeArabic(raw).contains("موعظ") -> 1
                        normalizeArabic(raw).contains("حب") -> 2
                        normalizeArabic(raw).contains("حزن") || normalizeArabic(raw).contains("فراق") -> 3
                        normalizeArabic(raw).contains("شوق") || normalizeArabic(raw).contains("حنين") -> 4
                        normalizeArabic(raw).contains("فرح") || normalizeArabic(raw).contains("مناسبات") -> 5
                        else -> 6
                    } }
                    LazyRow(contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {'''
if photo_anchor not in s: raise SystemExit("Photo gallery anchor missing")
s = s.replace(photo_anchor, photo_replacement, 1)
old_chips = 'items(photos.map { it.cat }.distinct()) { cat -> FilterChip'
new_chips = 'items(photos.map { it.cat }.distinct().sortedWith(compareBy<String> { cat -> if (photos.any { !it.generated && it.cat == cat }) 99 else photoCategoryRank(cat) }.thenBy { it })) { cat -> FilterChip'
if old_chips not in s: raise SystemExit("Photo category chips anchor missing")
s = s.replace(old_chips, new_chips, 1)
old_list = 'val filteredPhotos = photos.filter { (photoCategory == "الكل" || it.cat == photoCategory) && (photoQuery.isBlank() || normalizeArabic(it.cat).contains(normalizeArabic(photoQuery)) || normalizeArabic(it.text).contains(normalizeArabic(photoQuery))) }'
new_list = 'val filteredPhotos = photos.filter { (photoCategory == "الكل" || it.cat == photoCategory) && (photoQuery.isBlank() || normalizeArabic(it.cat).contains(normalizeArabic(photoQuery)) || normalizeArabic(it.text).contains(normalizeArabic(photoQuery))) }.sortedWith(compareBy<PhotoStatus> { if (it.generated) 0 else 1 }.thenBy { photoCategoryRank(it.cat) }.thenBy { it.id })'
if old_list not in s: raise SystemExit("Filtered photo list anchor missing")
s = s.replace(old_list, new_list, 1)


# Open a selected home-feed status in a spacious, near-full-screen reader.
# This avoids tiny preview areas while preserving the existing home layout.
state_anchor = '    var selectedPhoto by remember { mutableStateOf<PhotoStatus?>(null) }'
if 'var selectedStatus by remember { mutableStateOf<StoryStatus?>(null) }' not in s:
    if state_anchor not in s:
        raise SystemExit("selectedPhoto state anchor missing")
    s = s.replace(state_anchor, state_anchor + '\n    var selectedStatus by remember { mutableStateOf<StoryStatus?>(null) }', 1)

dialog_anchor = '        selectedPhoto?.let { photo ->'
status_dialog = '''        selectedStatus?.let { status ->
            Dialog(onDismissRequest = { selectedStatus = null }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
                Column(
                    Modifier.fillMaxWidth(0.94f).fillMaxHeight(0.86f)
                        .background(if (darkMode) Color(0xFF172333) else Color.White, RoundedCornerShape(26.dp))
                        .padding(horizontal = 20.dp, vertical = 18.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("حالة مختارة من استوريك", color = if (darkMode) Color(0xFFBDE8D8) else Mint, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                        TextButton(onClick = { selectedStatus = null }) { Text("إغلاق", fontSize = 15.sp) }
                    }
                    Box(Modifier.weight(1f).fillMaxWidth().background(if (darkMode) Color(0xFF203447) else Color(0xFFF1F7F4), RoundedCornerShape(22.dp)).padding(22.dp), contentAlignment = Alignment.Center) {
                        Text(status.text, modifier = Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), color = if (darkMode) Color.White else Ink, textAlign = TextAlign.Center, fontSize = 24.sp, lineHeight = 39.sp, fontWeight = FontWeight.SemiBold)
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
                        TextButton(onClick = {
                            val clipboard = android.content.ClipData.newPlainText("STORYK", status.text)
                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                        }) { Text("نسخ", fontSize = 15.sp) }
                        val isLiked = favorites.contains(status.id.toString())
                        TextButton(onClick = {
                            if (isLiked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())
                            onFavoritesChanged(favorites.toSet())
                            Toast.makeText(context, if (isLiked) "أزيلت من المفضلة" else "أضيفت للمفضلة", Toast.LENGTH_SHORT).show()
                        }) { Text(if (isLiked) "♥ في المفضلة" else "♡ المفضلة", color = Color(0xFFE34D68), fontSize = 15.sp) }
                        TextButton(onClick = {
                            val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, status.text + "\\n— استوريك STORYK") }
                            context.startActivity(Intent.createChooser(send, "مشاركة الحالة"))
                        }) { Text("مشاركة", fontSize = 15.sp) }
                    }
                }
            }
        }
'''
if 'حالة مختارة من استوريك' not in s:
    if dialog_anchor not in s: raise SystemExit("dialog insertion anchor missing")
    s=s.replace(dialog_anchor,status_dialog+dialog_anchor,1)

card_anchor='''                        Card(shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White), elevation = CardDefaults.cardElevation(1.dp)) {'''
card_new='''                        Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }, colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White), elevation = CardDefaults.cardElevation(1.dp)) {'''
if 'clickable { selectedStatus = status }' not in s:
    if card_anchor not in s: raise SystemExit("status card anchor missing")
    s=s.replace(card_anchor,card_new,1)


p.write_text(s, encoding="utf-8")

# Ensure Compose scrolling imports exist (the source archive may not include them).
package_line = "package com.storyk.app"
imports = [
    "import androidx.compose.foundation.verticalScroll",
    "import androidx.compose.foundation.horizontalScroll",
    "import androidx.compose.foundation.rememberScrollState",
]
missing = [line for line in imports if line not in s]
if missing:
    s = s.replace(package_line, package_line + "\n" + "\n".join(missing), 1)


# Give each selected category a dedicated detail view with a predictable back route.
s = s.replace(
    'BackHandler(enabled = page != "statuses" || showFavorites) { page = "statuses"; showFavorites = false; selected = "all" }',
    'BackHandler(enabled = page != "statuses" || showFavorites || selected != "all") { if (page == "statuses" && selected != "all" && !showFavorites) { page = "categories"; selected = "all" } else { page = "statuses"; showFavorites = false; selected = "all" } }',
    1
)
s = s.replace(
    'Text(when (page) { "statuses" -> "حالات تعبّر عنك"; "photos" -> "معرض الصور والتصاميم"; "writer" -> "مساعد كتابة الحالات"; "settings" -> "إعدادات التطبيق"; "categories" -> "أقسام استوريك"; else -> "استوديو تصاميمك" }, color = Color(0xFFB9C8D5), fontSize = 12.sp)',
    'Text(when (page) { "statuses" -> if (selected != "all" && !showFavorites) categories.firstOrNull { it.id == selected }?.name ?: "حالات تعبّر عنك" else "حالات تعبّر عنك"; "photos" -> "معرض الصور والتصاميم"; "writer" -> "مساعد كتابة الحالات"; "settings" -> "إعدادات التطبيق"; "categories" -> "أقسام استوريك"; else -> "استوديو تصاميمك" }, color = Color(0xFFB9C8D5), fontSize = 12.sp)',
    1
)
s = s.replace(
    '                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {',
    '                if (selected != "all" && !showFavorites) { Row(Modifier.fillMaxWidth().background(Ink).padding(horizontal = 14.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) { TextButton(onClick = { page = "categories"; selected = "all" }) { Text("← الأقسام", color = Color(0xFFE4C477), fontWeight = FontWeight.Bold) }; Spacer(Modifier.weight(1f)); Text(categories.firstOrNull { it.id == selected }?.name ?: "القسم", color = Color.White, fontSize = 19.sp, fontWeight = FontWeight.Bold) } } else Column(Modifier.fillMaxWidth().background(Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {',
    1
)
s = s.replace('if (!showFavorites && dailyStatus != null) {', 'if (!showFavorites && selected == "all" && dailyStatus != null) {', 1)
s = s.replace('if (!showFavorites) {\\n                    val categoryCounts', 'if (!showFavorites && selected == "all") {\\n                    val categoryCounts', 1)
# Prevent the Android launch window from flashing white while local JSON is loaded.
styles = Path("storyk_native/app/src/main/res/values/styles.xml")
if styles.exists():
    st = styles.read_text(encoding="utf-8")
    if "android:windowBackground" not in st:
        st = st.replace('<item name="android:fontFamily">sans</item>', '<item name="android:fontFamily">sans</item><item name="android:windowBackground">#101827</item>', 1)
    styles.write_text(st, encoding="utf-8")


# Move the large bundled JSON parse off the Android main thread and render a branded
# Compose loading screen immediately, eliminating the blank launch while data is read.
for imp in [
    "import androidx.lifecycle.lifecycleScope",
    "import kotlinx.coroutines.Dispatchers",
    "import kotlinx.coroutines.launch",
    "import kotlinx.coroutines.withContext",
]:
    if imp not in s:
        s = s.replace("import androidx.activity.ComponentActivity", "import androidx.activity.ComponentActivity" + chr(10) + imp, 1)

start = s.index("class MainActivity : ComponentActivity() {")
end = s.index("private fun prefsOrEmpty", start)
async_activity = '''class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = android.graphics.Color.rgb(16, 24, 39)
        window.navigationBarColor = android.graphics.Color.rgb(16, 24, 39)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF56C9A9), background = Ink, surface = Color(0xFF1B2736))) {
                Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color(0xFF101827), Color(0xFF172B38)))), contentAlignment = Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Text("STORYK", color = Color(0xFFF0D69A), fontSize = 34.sp, fontWeight = FontWeight.ExtraBold)
                        Text("استوريك", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                        CircularProgressIndicator(color = Color(0xFF56C9A9), strokeWidth = 3.dp, modifier = Modifier.size(28.dp))
                        Text("كل حالة بتحكي حكاية", color = Color(0xFFB9C8D5), fontSize = 13.sp)
                    }
                }
            }
        }
        lifecycleScope.launch {
            val loaded = withContext(Dispatchers.IO) {
                val root = JSONObject(assets.open("storyk_data.json").bufferedReader().use { it.readText() })
                val categoriesJson = root.getJSONArray("categories")
                val statusesJson = root.getJSONArray("statuses")
                val categories = (0 until categoriesJson.length()).map { i -> categoriesJson.getJSONObject(i).let { StoryCategory(it.getString("id"), it.getString("name"), it.getString("emoji")) } } + StoryCategory("mine", "حالاتي", "✍️")
                val baseStatuses = (0 until statusesJson.length()).map { i -> statusesJson.getJSONObject(i).let { StoryStatus(it.getInt("id"), normalizedCategory(it.getString("cat")), it.getString("text")) } }
                val customArray = try { org.json.JSONArray(prefsOrEmpty(getSharedPreferences("storyk", MODE_PRIVATE), "custom_statuses")) } catch (_: Exception) { org.json.JSONArray() }
                val customStatuses = (0 until customArray.length()).mapNotNull { i -> try { customArray.getJSONObject(i).let { StoryStatus(it.getInt("id"), "mine", it.getString("text")) } } catch (_: Exception) { null } }
                val statuses = baseStatuses + customStatuses
                val photoJson = root.optJSONArray("photoStatuses")
                val photos = (0 until (photoJson?.length() ?: 0)).map { i -> photoJson!!.getJSONObject(i).let { PhotoStatus(it.getInt("id"), it.getString("cat"), it.getString("text"), it.optString("url"), it.optString("credit"), it.optString("source"), it.optBoolean("generated", false), it.optString("group"), it.optString("emoji", "✦")) } }
                Triple(categories, statuses, photos)
            }
            val prefs = getSharedPreferences("storyk", MODE_PRIVATE)
            val saved = prefs.getStringSet("favorites", emptySet())?.toSet() ?: emptySet()
            setContent {
                StorykApp(loaded.first, loaded.second, loaded.third, saved, prefs.getBoolean("dark_mode", true),
                    onDarkModeChanged = { prefs.edit().putBoolean("dark_mode", it).apply() },
                    onFavoritesChanged = { prefs.edit().putStringSet("favorites", it.toSet()).apply() },
                    onCustomStatusesChanged = { list -> val arr = org.json.JSONArray(); list.forEach { item -> arr.put(org.json.JSONObject().put("id", item.id).put("text", item.text)) }; prefs.edit().putString("custom_statuses", arr.toString()).apply() })
            }
        }
    }
}

'''
s = s[:start] + async_activity + s[end:]

p.write_text(s, encoding="utf-8")
