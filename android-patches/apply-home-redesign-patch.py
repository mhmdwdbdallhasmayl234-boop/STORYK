from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

start = '''                if (!showFavorites) {
                    val categoryCounts = remember(statuses) { statuses.groupingBy { it.cat }.eachCount() }
                    LazyRow(contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(9.dp)) {'''
end = '''                } else Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)'''
replacement = '''                item {\n                if (!showFavorites) {
                    val categoryCounts = remember(statuses) { statuses.groupingBy { it.cat }.eachCount() }
                    val homeCategories = categories.filter { it.id != "mine" }
                    val featuredStatuses = statuses.filter { it.cat != "mine" }.take(8)
                    Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.ExtraBold, fontSize = 17.sp)
                            TextButton(onClick = { page = "categories"; selected = "all" }) { Text("عرض الكل ←", color = Mint, fontSize = 12.sp) }
                        }
                        homeCategories.chunked(3).forEach { rowItems ->
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                rowItems.forEach { c ->
                                    val active = selected == c.id
                                    Card(Modifier.weight(1f).height(78.dp).clickable { selected = c.id; page = "statuses"; showFavorites = false }, shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = if (active) Color(0xFFEDE5FF) else if (darkMode) Color(0xFF1B2736) else Color.White), elevation = CardDefaults.cardElevation(2.dp)) {
                                        Column(Modifier.fillMaxSize().padding(7.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                                            Text(c.emoji, fontSize = 21.sp)
                                            Text(c.name, color = if (darkMode && !active) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 11.sp, maxLines = 1, textAlign = TextAlign.Center)
                                            Text("${categoryCounts[c.id] ?: 0} حالة", color = Mint, fontSize = 9.sp)
                                        }
                                    }
                                }
                                repeat(3 - rowItems.size) { Spacer(Modifier.weight(1f)) }
                            }
                        }
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("⭐ الحالات المميزة", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp)
                            TextButton(onClick = { page = "allstatuses"; selected = "all" }) { Text("المزيد ←", color = Mint, fontSize = 12.sp) }
                        }
                        LazyRow(contentPadding = PaddingValues(bottom = 3.dp), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                            items(featuredStatuses, key = { "featured-${it.id}" }) { status ->
                                Card(Modifier.width(238.dp).height(86.dp).clickable { selectedStatus = status }, shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263447) else Color(0xFFF3EEFF)), elevation = CardDefaults.cardElevation(2.dp)) {
                                    Column(Modifier.fillMaxSize().padding(11.dp), verticalArrangement = Arrangement.SpaceBetween) {
                                        Text(status.text, color = if (darkMode) Color.White else Ink, fontSize = 12.sp, lineHeight = 18.sp, maxLines = 2, textAlign = TextAlign.Right, modifier = Modifier.fillMaxWidth())
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                            Text("✦ استوريك", color = Mint, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                                            Text("اقرأ الحالة ←", color = Mint, fontSize = 10.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }
                } else Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)\n                }'''
if start in s and end in s:
    start_index = s.index(start)
    end_index = s.index(end, start_index) + len(end)
    s = s[:start_index] + replacement + s[end_index:]
elif 'val homeCategories = categories.filter { it.id != "mine" }.take(6)' not in s:
    raise SystemExit("Home category strip anchor not found; refusing partial rewrite")

save_anchor = '''                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("💾 حفظ التصميم في معرض الهاتف") }'''
copy_button = save_anchor + '''
                    OutlinedButton(onClick = {
                        if (studioText.isBlank()) Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show()
                        else {
                            val clipboard = android.content.ClipData.newPlainText("STORYK design", studioText.trim())
                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                            Toast.makeText(context, "تم نسخ نص التصميم", Toast.LENGTH_SHORT).show()
                        }
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("نسخ نص التصميم") }'''
if save_anchor in s:
    s = s.replace(save_anchor, copy_button, 1)
elif 'Text("نسخ نص التصميم")' not in s:
    raise SystemExit("Design save button anchor not found")

# Preserve the app's existing startup theme preference; do not force light mode.
s = s.replace('private val Mint = Color(0xFF16A085)', 'private val Mint = Color(0xFF6C2BD9)', 1)
p.write_text(s, encoding="utf-8")
print("STORYK home redesign applied.")
