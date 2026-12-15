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

# Make featured statuses plentiful, distinct, daily-rotating, and visually consistent.
featured_anchor = 'statuses.asSequence().filter { it.cat != "mine" }.take(8).forEach { featured ->'
if featured_anchor not in s:
    raise SystemExit("Featured statuses source anchor not found")
featured_replacement = '''val featuredPool = statuses.asSequence()
                                    .filter { it.cat != "mine" }
                                    .distinctBy { it.text.trim().replace(Regex("\\s+"), " ") }
                                    .toList()
                                val featuredStart = if (featuredPool.isEmpty()) 0 else Math.floorMod(java.util.Calendar.getInstance().get(java.util.Calendar.DAY_OF_YEAR), featuredPool.size)
                                featuredPool.indices
                                    .map { featuredPool[(featuredStart + it) % featuredPool.size] }
                                    .take(12)
                                    .forEach { featured ->'''
s = s.replace(featured_anchor, featured_replacement, 1)
# Update only the featured-card styling, leaving its existing click behavior intact.
home_featured_start = s.find('val featuredPool = statuses.asSequence()')
home_featured_end = s.find('''                                    }
                                }
                            }
                        }
                    }''', home_featured_start)
if home_featured_start < 0 or home_featured_end < 0:
    raise SystemExit("Could not isolate featured card section for styling")
featured_region = s[home_featured_start:home_featured_end]
featured_region = featured_region.replace('.heightIn(min = 82.dp)', '.heightIn(min = 150.dp)')
featured_region = featured_region.replace('RoundedCornerShape(18.dp)', 'RoundedCornerShape(22.dp)')
featured_region = featured_region.replace('else Color(0xFFF3F6F1)', 'else Color.White')
featured_region = featured_region.replace('padding(15.dp)', 'padding(horizontal = 18.dp, vertical = 17.dp)')
featured_region = featured_region.replace('fontSize = 15.sp, lineHeight = 24.sp, maxLines = 3', 'fontSize = 17.sp, lineHeight = 29.sp')
s = s[:home_featured_start] + featured_region + s[home_featured_end:]

# Use a neutral library/book glyph instead of the AI-like sparkle.
s = s.replace('Text("✨", fontSize = 25.sp)', 'Text("▤", fontSize = 25.sp)', 1)
s = s.replace('Text("✦", fontSize = 25.sp)', 'Text("▤", fontSize = 25.sp)', 1)

p.write_text(s, encoding="utf-8")
print("PASS: category browser, saved statuses shortcut, daily rotating 12 featured library-style cards, neutral library icon.")
