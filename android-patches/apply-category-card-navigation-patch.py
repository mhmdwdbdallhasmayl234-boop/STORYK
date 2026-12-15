from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# Render the category browser as a two-column card grid, with saved statuses as a first-class card.
start = s.find('} else if (page == "categories") {')
end = s.find('} else if (page == "allstatuses") {', start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate categories page boundaries")
block = '''} else if (page == "categories") {
                    val categoryCards = categories.filter { it.id != "mine" }
                    val categoryCounts = remember(statuses) {
                        statuses.groupingBy { normalizedCategory(it.cat) }.eachCount()
                    }
                    LazyColumn(
                        Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 14.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "statuses"; selected = "all"; showFavorites = true; query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263447) else Color(0xFFE4F1EC))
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
                        item { Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 21.sp) }
                        items(categoryCards.chunked(2), key = { row -> "category-row-${row.first().id}" }) { row ->
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                row.forEach { category ->
                                    Card(
                                        Modifier.weight(1f).heightIn(min = 116.dp).clickable {
                                            selected = category.id
                                            page = "statuses"
                                            showFavorites = false
                                            query = ""
                                        },
                                        shape = RoundedCornerShape(18.dp),
                                        colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White),
                                        elevation = CardDefaults.cardElevation(2.dp)
                                    ) {
                                        Column(
                                            Modifier.fillMaxWidth().padding(12.dp),
                                            horizontalAlignment = Alignment.CenterHorizontally,
                                            verticalArrangement = Arrangement.Center
                                        ) {
                                            Text(category.emoji, fontSize = 27.sp)
                                            Spacer(Modifier.height(5.dp))
                                            Text(category.name, color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 14.sp, textAlign = TextAlign.Center, maxLines = 2)
                                            Text("${categoryCounts[normalizedCategory(category.id)] ?: 0} حالة", color = Color.Gray, fontSize = 11.sp)
                                        }
                                    }
                                }
                                if (row.size == 1) Spacer(Modifier.weight(1f))
                            }
                        }
                    }
                '''
s = s[:start] + block + s[end:]

# When a category is opened, do not render the horizontal strip of all other categories above it.
old = 'if (!showFavorites) {\n                    val categoryCounts = remember(statuses) { statuses.groupingBy { it.cat }.eachCount() }'
new = 'if (!showFavorites && selected == "all") {\n                    val categoryCounts = remember(statuses) { statuses.groupingBy { it.cat }.eachCount() }'
if old not in s:
    raise SystemExit("Could not find category strip condition")
s = s.replace(old, new, 1)

# Use a book/library glyph instead of the AI sparkle on the All Statuses shortcut.
old_icon = 'Text("✨", fontSize = 20.sp); Text("كل الحالات"'
if old_icon not in s:
    raise SystemExit("Could not find All Statuses sparkle icon")
s = s.replace(old_icon, 'Text("▤", fontSize = 20.sp); Text("كل الحالات"', 1)

# Make status cards inside a selected category match the All Statuses card style.
old_card = 'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }'
new_card = 'Card(shape = RoundedCornerShape(if (selected != "all" && !showFavorites) 18.dp else 22.dp), modifier = Modifier.fillMaxWidth().then(if (selected != "all" && !showFavorites) Modifier else Modifier.heightIn(min = 210.dp)).clickable { selectedStatus = status }'
if old_card not in s:
    raise SystemExit("Could not find shared status card")
s = s.replace(old_card, new_card, 1)
old_padding = 'Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 17.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                                Text(status.text, modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp), textAlign = TextAlign.Right, color = if (darkMode) Color(0xFFF2F5F8) else Ink, fontSize = 19.sp, lineHeight = 33.sp)'
new_padding = 'Column(Modifier.fillMaxWidth().padding(if (selected != "all" && !showFavorites) 16.dp else 18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                                Text(status.text, modifier = Modifier.fillMaxWidth().padding(vertical = if (selected != "all" && !showFavorites) 0.dp else 8.dp), textAlign = TextAlign.Right, color = if (darkMode) Color(0xFFF2F5F8) else Ink, fontSize = if (selected != "all" && !showFavorites) 17.sp else 19.sp, lineHeight = if (selected != "all" && !showFavorites) 29.sp else 33.sp)'
if old_padding not in s:
    raise SystemExit("Could not find shared status card typography")
s = s.replace(old_padding, new_padding, 1)

p.write_text(s, encoding="utf-8")
print("PASS: two-column category cards, saved-statuses card, category-only screen without other-category strip, All Statuses card styling, library icon.")
