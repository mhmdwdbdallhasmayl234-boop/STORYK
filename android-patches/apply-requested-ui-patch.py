from pathlib import Path
p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, found {n}")
    s = s.replace(old, new, 1)

for imp in ("import androidx.compose.foundation.verticalScroll", "import androidx.compose.foundation.rememberScrollState"):
    if imp not in s:
        s = s.replace("package com.storyk.app", "package com.storyk.app\n" + imp, 1)

context_anchor = "    val context = LocalContext.current"
generator = r'''
    val regenerateWriterText: () -> Unit = {
        val pool = statuses.filter { it.cat == writerCategory && it.cat != "mine" && (writerKeyword.isBlank() || it.text.contains(writerKeyword.trim(), ignoreCase = true)) }
        val fallback = statuses.filter { it.cat == writerCategory && it.cat != "mine" }
        val chosen = (if (pool.isNotEmpty()) pool else fallback).filterNot { it.text == lastGenerated }.randomOrNull() ?: fallback.randomOrNull()
        val base = chosen?.text ?: "ما لقينا حالة مناسبة؛ جرّب قسماً مختلفاً."
        val opener = when (writerMood) {
            "عميق" -> listOf("ومن جوة القلب: ", "في معنى ما بنقولو كل يوم: ").random()
            "قوي" -> "بكل ثقة: "
            "مرح" -> "وبكل بساطة يا زول: "
            "متفائل" -> "لسه في أمل: "
            else -> ""
        }
        val dialectPrefix = ""
        generatedText = (opener + dialectPrefix + base + if (writerKeyword.isNotBlank()) "\n\n" + (if (writerDialect == "عربية فصحى") "كلمة اليوم" else "والكلمة البتختصر إحساسي") + ": " + writerKeyword.trim() + "." else "").trim()
        lastGenerated = base
    }
'''
if "val regenerateWriterText: () -> Unit" not in s:
    once(context_anchor, context_anchor + "\n" + generator, "writer generator insertion")

writer_scroll_old = 'Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {'
writer_scroll_new = 'Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {'
if writer_scroll_old in s:
    s = s.replace(writer_scroll_old, writer_scroll_new, 1)
elif writer_scroll_new not in s:
    raise SystemExit("Writer scrolling anchor is neither original nor already patched")

writer_start = s.index('} else if (page == "writer") {')
button_start = s.index("                        Button(onClick = {", writer_start)
button_end_marker = ' { Text("✨ اكتب لي حالة") }'
button_end = s.index(button_end_marker, button_start) + len(button_end_marker)
s = s[:button_start] + '                        Button(onClick = { regenerateWriterText() }, modifier = Modifier.fillMaxWidth()) { Text("✨ اكتب لي حالة") }' + s[button_end:]

copy_button = '''                                    TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText("STORYK", generatedText); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show() }) { Text("نسخ") }'''
once(copy_button, copy_button + '\n                                    TextButton(onClick = { regenerateWriterText() }) { Text("صياغة أخرى") }', "alternate phrasing")

# Move the generated answer card before the personal draft card.
writer_start = s.index('} else if (page == "writer") {')
generated_start = s.index('                        if (generatedText.isNotBlank()) Card(', writer_start)
photos_marker = '                } else if (page == "photos") {'
photos_pos = s.index(photos_marker, generated_start)
column_close = s.rfind('\n                    }\n', generated_start, photos_pos)
if column_close < 0:
    raise SystemExit("Writer column closing anchor not found")
generated_block = s[generated_start:column_close]
s = s[:generated_start] + s[column_close:]
writer_start = s.index('} else if (page == "writer") {')
custom_card = s.index('                        Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp)) {', writer_start)
s = s[:custom_card] + generated_block + "\n" + s[custom_card:]

# Design preview save action is explicit and the gallery list receives the remaining screen height.
once(
    '                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("حفظ التصميم كصورة PNG") }',
    '                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("💾 حفظ التصميم في معرض الهاتف") }',
    "design save label"
)
design_list_old = 'else LazyColumn(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {'
design_list_new = 'else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {'
if design_list_old in s:
    s = s.replace(design_list_old, design_list_new, 1)
elif design_list_new not in s:
    raise SystemExit("Design list scrolling anchor is neither original nor already patched")
once(
    'if (designItems.isEmpty()) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center)',
    'if (designItems.isEmpty()) Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center)',
    "empty design list"
)

# Larger home category cards and a dedicated all-statuses destination.
once(
    'Modifier.width(104.dp).height(82.dp).clickable { selected = "all" }',
    'Modifier.width(142.dp).height(112.dp).clickable { page = "allstatuses"; selected = "all"; showFavorites = false }',
    "home all statuses card"
)
once(
    'Modifier.width(112.dp).height(82.dp).clickable { selected = c.id }',
    'Modifier.width(142.dp).height(112.dp).clickable { selected = c.id; page = "statuses"; showFavorites = false }',
    "home category cards"
)
old_label = 'fontSize = 11.sp, maxLines = 1); Text("' + chr(36) + '{categoryCounts[c.id] ?: 0} حالة"'
new_label = 'fontSize = 12.sp, maxLines = 2, textAlign = TextAlign.Center, lineHeight = 15.sp); Text((categoryCounts[c.id] ?: 0).toString() + " حالة"'
once(old_label, new_label, "home category labels")
once(
    '                                            page = "statuses"\n                                            showFavorites = false',
    '                                            page = if (isAll) "allstatuses" else "statuses"\n                                            showFavorites = false',
    "all statuses category route"
)
once(
    '"statuses" -> if (selected != "all" && !showFavorites) categories.firstOrNull { it.id == selected }?.name ?: "حالات تعبّر عنك" else "حالات تعبّر عنك";',
    '"allstatuses" -> "كل الحالات"; "statuses" -> if (selected != "all" && !showFavorites) categories.firstOrNull { it.id == selected }?.name ?: "حالات تعبّر عنك" else "حالات تعبّر عنك";',
    "all statuses title"
)

all_page = r'''                } else if (page == "allstatuses") {
                    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp)) {
                        Text("كل الحالات", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 22.sp)
                        Text(visible.size.toString() + " حالة متاحة للتصفح والقراءة", color = Color.Gray, fontSize = 12.sp, modifier = Modifier.padding(top = 3.dp, bottom = 10.dp))
                        OutlinedTextField(value = query, onValueChange = { query = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("ابحث في كل الحالات") })
                        LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            items(visible, key = { "all-status-" + it.id }) { status ->
                                Card(Modifier.fillMaxWidth().clickable { selectedStatus = status }, shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White)) {
                                    Column(Modifier.fillMaxWidth().padding(16.dp)) {
                                        Text(status.text, modifier = Modifier.fillMaxWidth(), color = if (darkMode) Color.White else Ink, textAlign = TextAlign.Right, fontSize = 17.sp, lineHeight = 29.sp)
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                            TextButton(onClick = {
                                                val clip = android.content.ClipData.newPlainText("STORYK", status.text)
                                                (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clip)
                                                Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                            }) { Text("نسخ") }
                                            val liked = favorites.contains(status.id.toString())
                                            TextButton(onClick = {
                                                if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())
                                                onFavoritesChanged(favorites.toSet())
                                            }) { Text(if (liked) "♥ في المفضلة" else "♡ المفضلة", color = Color(0xFFE34D68)) }
                                            TextButton(onClick = {
                                                val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, status.text + "\n— استوريك STORYK") }
                                                context.startActivity(Intent.createChooser(send, "مشاركة الحالة"))
                                            }) { Text("مشاركة") }
                                        }
                                        Text("اضغط على الحالة لقراءتها كاملة", color = Mint, fontSize = 11.sp)
                                    }
                                }
                            }
                        }
                    }
'''
if 'page == "allstatuses"' not in s:
    marker = '                } else if (page == "writer") {'
    if s.count(marker) != 1:
        raise SystemExit("Writer branch insertion anchor not found")
    s = s.replace(marker, all_page + marker, 1)

p.write_text(s, encoding="utf-8")
print("Combined UI patch applied: home category cards, dedicated all-statuses page, writer answer before personal draft with copy and alternate phrasing, and prominent design save.")
