from pathlib import Path
import re

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# Restore a real categories browser: the prior screen rendered only its title.
start = s.find('} else if (page == "categories") {')
end = s.find('} else if (page == "allstatuses") {', start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate categories page boundaries")
category_page = '''} else if (page == "categories") {
                    val categoryCards = categories.filter { it.id != "mine" }
                    val categoryCounts = remember(statuses) {
                        statuses.groupingBy { normalizedCategory(it.cat) }.eachCount()
                    }
                    LazyColumn(
                        Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "statuses"; selected = "all"; showFavorites = true; query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263447) else Color(0xFFE8F0E9))
                            ) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Default.Favorite, contentDescription = null, tint = Color(0xFFE34D68))
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text("حالاتي المحفوظة", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                        Text("${favorites.size} حالة محفوظة", color = Color.Gray, fontSize = 12.sp)
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp)
                                }
                            }
                        }
                        item { Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 22.sp) }
                        items(categoryCards, key = { "category-${it.id}" }) { category ->
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    selected = category.id
                                    page = "statuses"
                                    showFavorites = false
                                    query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White),
                                elevation = CardDefaults.cardElevation(2.dp)
                            ) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text(category.emoji, fontSize = 25.sp)
                                    Spacer(Modifier.width(13.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(category.name, color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                        Text("${categoryCounts[normalizedCategory(category.id)] ?: 0} حالة", color = Color.Gray, fontSize = 12.sp)
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                '''
s = s[:start] + category_page + s[end:]

# Make featured statuses plentiful, rotate daily, and use the same full card language as the library.
needle = '''                        items(statuses.filter { it.cat != "mine" }.take(6), key = { "featured-${it.id}" }) { featured ->
                            Card(
                                Modifier.fillMaxWidth().heightIn(min = 82.dp).clickable { selectedStatus = featured },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color(0xFFF3F6F1)),
                                elevation = CardDefaults.cardElevation(2.dp)
                            ) {
                                Column(Modifier.fillMaxWidth().padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text(featured.text, modifier = Modifier.fillMaxWidth(), color = if (darkMode) Color.White else Ink, fontSize = 15.sp, lineHeight = 24.sp, maxLines = 3, textAlign = TextAlign.Right)
                                    Text("اقرأ الحالة ←", modifier = Modifier.fillMaxWidth(), color = Mint, fontSize = 11.sp, textAlign = TextAlign.Start, fontWeight = FontWeight.Bold)
                                }
                            }
                        }'''
replacement = '''                        val featuredPool = remember(statuses) { statuses.filter { it.cat != "mine" }.distinctBy { normalizeArabic(it.text) } }
                        val featuredStart = if (featuredPool.isEmpty()) 0 else Math.floorMod(java.util.Calendar.getInstance().get(java.util.Calendar.DAY_OF_YEAR), featuredPool.size)
                        val featuredStatuses = (0 until minOf(12, featuredPool.size)).map { featuredPool[(featuredStart + it) % featuredPool.size] }
                        items(featuredStatuses, key = { "featured-${it.id}" }) { featured ->
                            Card(
                                Modifier.fillMaxWidth().heightIn(min = 150.dp).clickable { selectedStatus = featured },
                                shape = RoundedCornerShape(22.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White),
                                elevation = CardDefaults.cardElevation(2.dp)
                            ) {
                                Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 17.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text(featured.text, modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp), textAlign = TextAlign.Right, color = if (darkMode) Color(0xFFF2F5F8) else Ink, fontSize = 17.sp, lineHeight = 29.sp)
                                    Text("اضغط لقراءة الحالة كاملة", modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Start, color = Mint, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = {
                                            val clip = android.content.ClipData.newPlainText("STORYK", featured.text)
                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clip)
                                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                        }) { Text("نسخ", color = Mint) }
                                        val liked = favorites.contains(featured.id.toString())
                                        TextButton(onClick = {
                                            if (liked) favorites.remove(featured.id.toString()) else favorites.add(featured.id.toString())
                                            onFavoritesChanged(favorites.toSet())
                                        }) { Text(if (liked) "♥ محفوظة" else "♡ حفظ", color = Color(0xFFE34D68)) }
                                    }
                                }
                            }
                        }'''
if needle not in s:
    raise SystemExit("Featured cards block not found exactly; no changes written")
s = s.replace(needle, replacement, 1)

# Use a neutral library/book glyph instead of the AI-like sparkle.
s = s.replace('Text("✦", fontSize = 25.sp)', 'Text("▤", fontSize = 25.sp)', 1)

p.write_text(s, encoding="utf-8")
print("PASS: category browser, saved statuses shortcut, daily rotating 12 featured library-style cards, neutral library icon.")
