from pathlib import Path
p = Path('storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt')
s = p.read_text(encoding='utf-8')

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'{label}: expected 1 match, found {n}')
    s = s.replace(old, new, 1)

replace_once(
    'val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri -> studioImageUri = uri }',
    '''val context = LocalContext.current
    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try { context.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) } catch (_: Exception) {}
            studioImageUri = uri
        }
    }''',
    'persistent design image picker'
)
replace_once('imagePicker.launch("image/*")', 'imagePicker.launch(arrayOf("image/*"))', 'open document picker invocation')
# Remove the original context declaration after the picker, keeping the newly inserted one.
marker = 'val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument())'
pos = s.find(marker)
if pos < 0:
    raise SystemExit('open document picker marker missing')
ctx = s.find('    val context = LocalContext.current\n', pos + len(marker))
if ctx < 0:
    raise SystemExit('original context declaration after picker not found')
s = s[:ctx] + s[ctx + len('    val context = LocalContext.current\n'):]

old_state = '''    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try {
            val stored = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs", "[]") ?: "[]")
            for (i in 0 until stored.length()) stored.optString(i).takeIf { it.isNotBlank() }?.let { list.add(it) }
        } catch (_: Exception) {}
    } }'''
new_state = '''    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try {
            val stored = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs_v2", "[]") ?: "[]")
            for (i in 0 until stored.length()) stored.optString(i).takeIf { it.isNotBlank() }?.let { list.add(it) }
            if (list.isEmpty()) {
                val legacy = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs", "[]") ?: "[]")
                for (i in 0 until legacy.length()) {
                    val text = legacy.optString(i)
                    if (text.isNotBlank()) list.add(org.json.JSONObject().put("text", text).put("background", "sunset").put("textColor", "#FFFFFF").put("fontScale", 1f).toString())
                }
            }
        } catch (_: Exception) {}
    } }'''
replace_once(old_state, new_state, 'saved design state')

old_save = '''                    OutlinedButton(onClick = {
                        val value = studioText.trim()
                        if (value.isBlank()) Toast.makeText(context, "اكتب نص التصميم أولاً", Toast.LENGTH_SHORT).show()
                        else if (savedDesigns.contains(value)) Toast.makeText(context, "هذا التصميم محفوظ بالفعل", Toast.LENGTH_SHORT).show()
                        else {
                            savedDesigns.add(0, value)
                            while (savedDesigns.size > 100) savedDesigns.removeAt(savedDesigns.lastIndex)
                            val array = org.json.JSONArray()
                            savedDesigns.forEach { array.put(it) }
                            context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).edit().putString("saved_designs", array.toString()).apply()
                            Toast.makeText(context, "تم حفظ التصميم داخل استوريك", Toast.LENGTH_SHORT).show()
                        }
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("📚 حفظ داخل استوريك") }'''
new_save = '''                    OutlinedButton(onClick = {
                        val value = studioText.trim()
                        if (value.isBlank()) Toast.makeText(context, "اكتب نص التصميم أولاً", Toast.LENGTH_SHORT).show()
                        else {
                            val snapshot = org.json.JSONObject()
                                .put("text", value)
                                .put("background", studioBackground)
                                .put("textColor", studioTextColor)
                                .put("fontScale", studioFontScale.toDouble())
                                .put("imageUri", studioImageUri?.toString() ?: "")
                            val encoded = snapshot.toString()
                            if (savedDesigns.contains(encoded)) Toast.makeText(context, "هذا التصميم محفوظ بالفعل", Toast.LENGTH_SHORT).show()
                            else {
                                savedDesigns.add(0, encoded)
                                while (savedDesigns.size > 100) savedDesigns.removeAt(savedDesigns.lastIndex)
                                val array = org.json.JSONArray()
                                savedDesigns.forEach { array.put(it) }
                                context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).edit().putString("saved_designs_v2", array.toString()).apply()
                                Toast.makeText(context, "تم حفظ التصميم بعناصره كاملة داخل استوريك", Toast.LENGTH_SHORT).show()
                            }
                        }
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("📚 حفظ التصميم كاملاً داخل استوريك") }'''
replace_once(old_save, new_save, 'complete design save action')

old_chip = '''                            items(savedDesigns) { saved -> AssistChip(onClick = { studioText = saved }, label = { Text(saved.take(28) + if (saved.length > 28) "…" else "") }) }'''
new_chip = '''                            items(savedDesigns) { saved ->
                                val snapshot = try { org.json.JSONObject(saved) } catch (_: Exception) { org.json.JSONObject().put("text", saved) }
                                val savedLabel = snapshot.optString("text", "تصميم محفوظ")
                                AssistChip(onClick = {
                                    studioText = savedLabel
                                    studioBackground = snapshot.optString("background", "sunset")
                                    studioTextColor = snapshot.optString("textColor", "#FFFFFF")
                                    studioFontScale = snapshot.optDouble("fontScale", 1.0).toFloat()
                                    val uriText = snapshot.optString("imageUri", "")
                                    studioImageUri = if (uriText.isBlank()) null else try { android.net.Uri.parse(uriText) } catch (_: Exception) { null }
                                    Toast.makeText(context, "تم استرجاع عناصر التصميم المحفوظ", Toast.LENGTH_SHORT).show()
                                }, label = { Text(savedLabel.take(28) + if (savedLabel.length > 28) "…" else "") })
                            }'''
replace_once(old_chip, new_chip, 'saved design restore chip')

replace_once(
    'TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false; query = "" }) { Text("⌕", color = Color.White, fontSize = 25.sp) }',
    'TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false }) { Text("⌕", color = Color.White, fontSize = 25.sp) }',
    'top search navigation'
)
p.write_text(s, encoding='utf-8')
print('Quality patch applied: complete design snapshots and search query preservation.')


# Final requested home and writer behavior fixes.
# Rephrase the current generated text instead of selecting an unrelated status.
start = s.find('    val regenerateWriterText: () -> Unit = {')
end = s.find('\n\n    BackHandler', start)
if start < 0 or end < 0:
    raise SystemExit('writer generation block boundaries not found')
writer_block = '''    val regenerateWriterText: () -> Unit = {
        if (generatedText.isBlank()) {
            val pool = statuses.filter { it.cat == writerCategory && it.cat != "mine" && (writerKeyword.isBlank() || it.text.contains(writerKeyword.trim(), ignoreCase = true)) }
            val fallback = statuses.filter { it.cat == writerCategory && it.cat != "mine" }
            val chosen = (if (pool.isNotEmpty()) pool else fallback).randomOrNull()
            val base = chosen?.text ?: "ما لقينا حالة مناسبة؛ جرّب قسماً مختلفاً."
            val opener = when (writerMood) {
                "عميق" -> "ومن جوة القلب: "
                "قوي" -> "بكل ثقة: "
                "مرح" -> "وبكل بساطة يا زول: "
                "متفائل" -> "لسه في أمل: "
                else -> ""
            }
            generatedText = (opener + base + if (writerKeyword.isNotBlank()) "\\n\\n" + (if (writerDialect == "عربية فصحى") "كلمة اليوم" else "والكلمة البتختصر إحساسي") + ": " + writerKeyword.trim() + "." else "").trim()
            lastGenerated = base
        } else {
            val oldPrefixes = listOf("ومن جوة القلب: ", "بكل ثقة: ", "وبكل بساطة يا زول: ", "لسه في أمل: ", "خليني أعبّر عنها بصورة مختلفة: ", "وبصياغة أقرب للقلب: ", "المعنى ذاته بكلمات جديدة: ", "اسمعها من زاوية تانية: ")
            var core = oldPrefixes.fold(generatedText.trim()) { value, prefix -> value.removePrefix(prefix) }.trim()
            val replacements = if (writerDialect == "عربية فصحى") {
                listOf("الحياة" to "الدنيا", "القلب" to "الفؤاد", "الأمل" to "الرجاء", "الناس" to "البشر", "جميل" to "رائع", "أحب" to "أعشق", "أحياناً" to "في بعض الأوقات")
            } else {
                listOf("الحياة" to "الدنيا", "القلب" to "الروح", "الأمل" to "الرجاء", "الناس" to "الخلق", "جميل" to "سمح", "أحب" to "بموت في", "أحياناً" to "مرات", "كثيراً" to "كتير")
            }
            var changed = false
            for ((from, to) in replacements) {
                if (core.contains(from) && !core.contains(to)) {
                    core = core.replace(from, to)
                    changed = true
                }
            }
            val sentences = core.split(Regex("(?<=[.!؟])\\\\s+")).filter { it.isNotBlank() }
            if (sentences.size > 1) {
                core = (if (changed) sentences.drop(1) + sentences.first() else sentences.reversed()).joinToString(" ")
                changed = true
            }
            if (!changed) {
                val words = core.split(Regex("\\\\s+")).filter { it.isNotBlank() }
                if (words.size >= 4) {
                    val pivot = words.size / 2
                    core = (words.drop(pivot) + words.take(pivot)).joinToString(" ")
                } else {
                    core = "بمعنى تاني: " + core
                }
            }
            val next = listOf("خليني أعبّر عنها بصورة مختلفة: ", "وبصياغة أقرب للقلب: ", "المعنى ذاته بكلمات جديدة: ", "اسمعها من زاوية تانية: ").firstOrNull { !generatedText.startsWith(it) } ?: "صياغة جديدة: "
            generatedText = (next + core).trim()
        }
    }'''
s = s[:start] + writer_block + s[end:]

# Remove the duplicate search field from the home hero; the top-bar search action remains.
search_start = s.find('                    Row(Modifier.fillMaxWidth().background(Color.White, RoundedCornerShape(14.dp))')
if search_start < 0:
    raise SystemExit('home search row start not found')
search_end = s.find('\n                }\n                if (!showFavorites && selected == "all" && dailyStatus != null)', search_start)
if search_end < 0:
    raise SystemExit('home search row end not found')
s = s[:search_start] + s[search_end:]

# Move featured statuses into the same vertical LazyColumn as the regular status feed.
featured_start = s.find('                if (!showFavorites) {\\n                    val featuredStatuses = statuses.filter')
if featured_start < 0:
    featured_start = s.find('                if (!showFavorites) {\n                    val featuredStatuses = statuses.filter')
featured_end_marker = '                } else Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)'
featured_end = s.find(featured_end_marker, featured_start)
if featured_start < 0 or featured_end < 0:
    raise SystemExit('featured statuses block boundaries not found')
s = s[:featured_start] + '                if (showFavorites) Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)\n' + s[featured_end + len(featured_end_marker):]

lazy_marker = '                else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {\n                    items(visible, key = { it.id }) { status ->'
lazy_replacement = '''                else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (!showFavorites) item {
                        val featuredStatuses = statuses.filter { it.cat != "mine" }.take(8)
                        Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                Text("⭐ الحالات المميزة", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.ExtraBold, fontSize = 17.sp)
                                TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false }) { Text("عرض كل الحالات ←", color = Mint, fontSize = 12.sp) }
                            }
                            featuredStatuses.forEach { status ->
                                Card(Modifier.fillMaxWidth().heightIn(min = 82.dp).clickable { selectedStatus = status }, shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263447) else Color(0xFFF3EEFF)), elevation = CardDefaults.cardElevation(2.dp)) {
                                    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                        Text(status.text, color = if (darkMode) Color.White else Ink, fontSize = 14.sp, lineHeight = 22.sp, maxLines = 3, textAlign = TextAlign.Right, modifier = Modifier.fillMaxWidth())
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                            Text("✦ استوريك", color = Mint, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                            Text("اقرأ الحالة ←", color = Mint, fontSize = 11.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }
                    items(visible, key = { it.id }) { status ->'''
if lazy_marker not in s:
    raise SystemExit('main status LazyColumn marker not found')
s = s.replace(lazy_marker, lazy_replacement, 1)

# Keep the top-bar search control beside favorites and settings, and make its purpose explicit.
s = s.replace('TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false }) { Text("⌕", color = Color.White, fontSize = 25.sp) }',
              'TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false }) { Icon(Icons.Default.Search, contentDescription = "بحث في الحالات", tint = Color.White) }', 1)

p.write_text(s, encoding="utf-8")
print("Applied writer rephrase, home search relocation, and vertical featured feed fixes.")



# Category cards: expose only the requested Save and Copy actions.
p = Path('storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt')
s = p.read_text(encoding='utf-8')
old_actions = "                                Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {\n                                    TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText(\"STORYK\", status.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, \"تم نسخ الحالة\", Toast.LENGTH_SHORT).show() }) { Text(\"نسخ\", color = Mint) }\n                                    val liked = favorites.contains(status.id.toString())\n                                    IconButton(onClick = {\n                                        if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())\n                                        onFavoritesChanged(favorites.toSet())\n                                    }) { Icon(if (liked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = \"المفضلة\", tint = if (liked) Color(0xFFE34D68) else Color.Gray) }\n                                    TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = \"text/plain\"; putExtra(Intent.EXTRA_TEXT, status.text) }; context.startActivity(Intent.createChooser(send, \"مشاركة الحالة\")) }) { Icon(Icons.Default.Share, null, tint = Mint); Spacer(Modifier.width(5.dp)); Text(\"مشاركة\", color = Mint) }\n                                    if (status.cat == \"mine\") TextButton(onClick = { customStatuses.removeAll { it.id == status.id }; favorites.remove(status.id.toString()); onFavoritesChanged(favorites.toSet()); onCustomStatusesChanged(customStatuses.toList()) }) { Text(\"حذف\", color = Color(0xFFE34D68)) }\n                                }"
new_actions = "                                if (selected != \"all\" && !showFavorites) {\n                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {\n                                        val liked = favorites.contains(status.id.toString())\n                                        TextButton(onClick = {\n                                            if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())\n                                            onFavoritesChanged(favorites.toSet())\n                                            Toast.makeText(context, if (liked) \"أزيلت الحالة من المحفوظات\" else \"تم حفظ الحالة\", Toast.LENGTH_SHORT).show()\n                                        }) { Text(if (liked) \"✓ محفوظ\" else \"♡ حفظ\", color = if (liked) Color(0xFFE34D68) else Mint) }\n                                        TextButton(onClick = {\n                                            val clipboard = android.content.ClipData.newPlainText(\"STORYK\", status.text)\n                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)\n                                            Toast.makeText(context, \"تم نسخ الحالة\", Toast.LENGTH_SHORT).show()\n                                        }) { Text(\"نسخ\", color = Mint) }\n                                    }\n                                } else {\n                                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {\n                                        TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText(\"STORYK\", status.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, \"تم نسخ الحالة\", Toast.LENGTH_SHORT).show() }) { Text(\"نسخ\", color = Mint) }\n                                        val liked = favorites.contains(status.id.toString())\n                                        IconButton(onClick = {\n                                            if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())\n                                            onFavoritesChanged(favorites.toSet())\n                                        }) { Icon(if (liked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = \"المفضلة\", tint = if (liked) Color(0xFFE34D68) else Color.Gray) }\n                                        TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = \"text/plain\"; putExtra(Intent.EXTRA_TEXT, status.text) }; context.startActivity(Intent.createChooser(send, \"مشاركة الحالة\")) }) { Icon(Icons.Default.Share, null, tint = Mint); Spacer(Modifier.width(5.dp)); Text(\"مشاركة\", color = Mint) }\n                                        if (status.cat == \"mine\") TextButton(onClick = { customStatuses.removeAll { it.id == status.id }; favorites.remove(status.id.toString()); onFavoritesChanged(favorites.toSet()); onCustomStatusesChanged(customStatuses.toList()) }) { Text(\"حذف\", color = Color(0xFFE34D68)) }\n                                    }\n                                }"
replace_once(old_actions, new_actions, 'category save and copy actions')
p.write_text(s, encoding='utf-8')
print('Applied category-only save and copy buttons.')


# Move the existing gallery-save and clipboard actions to the top of the studio.
p = Path('storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt')
s = p.read_text(encoding='utf-8')
heading_start = s.find('Text("استوديو التصميم"')
if heading_start < 0:
    raise SystemExit('design studio heading marker not found')
heading_end = s.find('\n', heading_start)
if heading_end < 0:
    raise SystemExit('design studio heading line end not found')
# Remove the former save-to-gallery control, which was below the preview.
save_line = '                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("💾 حفظ التصميم في معرض الهاتف") }'
if s.count(save_line) != 1:
    raise SystemExit(f'old studio gallery-save control expected once, found {s.count(save_line)}')
s = s.replace(save_line + '\n', '', 1)
# Remove the former copy control below the preview.
copy_start = s.find('                    OutlinedButton(onClick = {\n                        if (studioText.isBlank())', heading_start)
if copy_start < 0:
    raise SystemExit('old studio copy control start not found')
copy_end_marker = '}, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("نسخ نص التصميم") }'
copy_end = s.find(copy_end_marker, copy_start)
if copy_end < 0:
    raise SystemExit('old studio copy control end not found')
copy_end += len(copy_end_marker)
if s[copy_end:copy_end+1] == '\n':
    copy_end += 1
s = s[:copy_start] + s[copy_end:]
# Re-find the heading after removing the old controls and insert both actions directly below it.
heading_start = s.find('Text("استوديو التصميم"')
heading_end = s.find('\n', heading_start)
actions = '''
                    Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Button(onClick = {
                            if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale)
                            else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show()
                        }, modifier = Modifier.weight(1f)) { Text("💾 حفظ التصميم") }
                        OutlinedButton(onClick = {
                            if (studioText.isBlank()) Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show()
                            else {
                                val clip = android.content.ClipData.newPlainText("STORYK design", studioText.trim())
                                (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clip)
                                Toast.makeText(context, "تم نسخ نص التصميم", Toast.LENGTH_SHORT).show()
                            }
                        }, modifier = Modifier.weight(1f)) { Text("نسخ التصميم") }
                    }
'''
if heading_start < 0 or heading_end < 0:
    raise SystemExit('design studio heading unavailable for action insertion')
s = s[:heading_end+1] + actions + s[heading_end+1:]
p.write_text(s, encoding='utf-8')
print("Moved design studio Save and Copy actions directly under its title.")

p.write_text(s, encoding='utf-8')
print("Applied always-visible design studio actions.")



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
