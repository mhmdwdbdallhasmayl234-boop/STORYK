from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# Replace the plain vertical category list with a three-column card grid.
old = '''                } else if (page == "categories") {
                    LazyColumn(contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        item { Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 22.sp) }
                        item { Card(Modifier.fillMaxWidth().clickable { selected = "all"; page = "statuses" }, shape = RoundedCornerShape(16.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) { Text("✨", fontSize = 25.sp); Spacer(Modifier.width(12.dp)); Column { Text("كل الحالات", fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text(statuses.size.toString() + " حالة", color = Color.Gray, fontSize = 12.sp) } } } }
                        items(categories) { category -> Card(Modifier.fillMaxWidth().clickable { selected = category.id; page = "statuses"; showFavorites = false }, shape = RoundedCornerShape(16.dp)) { Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) { Text(category.emoji, fontSize = 25.sp); Spacer(Modifier.width(12.dp)); Column { Text(category.name, fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink); Text(statuses.count { it.cat == category.id }.toString() + " حالة", color = Color.Gray, fontSize = 12.sp) } } } }
                    }
                }'''
new = '''                } else if (page == "categories") {
                    val categoryCards = listOf(StoryCategory("all", "كل الحالات", "✨")) + categories.filter { it.id != "mine" }
                    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        item { Text("أقسام استوريك", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 22.sp) }
                        items(categoryCards.chunked(3)) { rowItems ->
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                rowItems.forEach { category ->
                                    val isAll = category.id == "all"
                                    val count = if (isAll) statuses.count { it.cat != "mine" } else statuses.count { it.cat == category.id }
                                    Card(
                                        Modifier.weight(1f).heightIn(min = 118.dp).clickable {
                                            selected = if (isAll) "all" else category.id
                                            page = "statuses"
                                            showFavorites = false
                                        },
                                        shape = RoundedCornerShape(20.dp),
                                        colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2D3A) else Color.White),
                                        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
                                    ) {
                                        Column(Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                                            Text(category.emoji, fontSize = 30.sp)
                                            Spacer(Modifier.height(8.dp))
                                            Text(category.name, color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 14.sp, textAlign = TextAlign.Center, maxLines = 2)
                                            Spacer(Modifier.height(4.dp))
                                            Text("$count حالة", color = Mint, fontSize = 11.sp)
                                        }
                                    }
                                }
                                if (rowItems.size == 1) Spacer(Modifier.weight(1f))
                            }
                        }
                    }
                }'''
if old not in s:
    raise SystemExit("Category list source did not match; no changes made")
s = s.replace(old, new, 1)

# Give each home-feed status a substantial reading surface and a clear read affordance.
old_card = '''                        Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }, colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White), elevation = CardDefaults.cardElevation(1.dp)) {
                            Column(Modifier.fillMaxWidth().padding(16.dp)) {
                                Text(status.text, modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp), textAlign = TextAlign.Right, color = if (darkMode) Color(0xFFF2F5F8) else Ink, fontSize = 17.sp, lineHeight = 29.sp)'''
new_card = '''                        Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }, colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White), elevation = CardDefaults.cardElevation(2.dp)) {
                            Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 17.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text(status.text, modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp), textAlign = TextAlign.Right, color = if (darkMode) Color(0xFFF2F5F8) else Ink, fontSize = 19.sp, lineHeight = 33.sp)
                                Text("اضغط لقراءة الحالة كاملة", modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Start, color = Mint, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)'''
if old_card not in s:
    raise SystemExit("Home status card source did not match; no changes made")
s = s.replace(old_card, new_card, 1)

p.write_text(s, encoding="utf-8")
print("Home status cards enlarged and category screen converted to a three-column card grid.")
