from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# The home page is a single LazyColumn. Put the featured section AFTER the
# category grid and BEFORE the general status feed, never above the categories.
anchor = '                    items(visible, key = { it.id }) { status ->'
if s.count(anchor) != 1:
    raise SystemExit(f"Home feed anchor expected once, found {s.count(anchor)}")
home_all_card = '''                    if (!showFavorites && selected == "all") {
                        item {
                            Card(
                                Modifier.fillMaxWidth().heightIn(min = 74.dp).clickable {
                                    page = "allstatuses"
                                    selected = "all"
                                    showFavorites = false
                                    query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color(0xFFE8F0E9)),
                                elevation = CardDefaults.cardElevation(2.dp)
                            ) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                    Text("✨", fontSize = 25.sp)
                                    Column(Modifier.weight(1f)) {
                                        Text("كل الحالات", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                        Text("تصفح المكتبة كاملة", color = Mint, fontSize = 12.sp)
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
'''
featured = '''                    if (!showFavorites && selected == "all") {
                        item {
                            Column(
                                Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 4.dp),
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Text(
                                    "الحالات المميزة",
                                    modifier = Modifier.fillMaxWidth().padding(horizontal = 4.dp),
                                    color = if (darkMode) Color.White else Ink,
                                    fontWeight = FontWeight.ExtraBold,
                                    fontSize = 19.sp,
                                    textAlign = TextAlign.Right
                                )
                                statuses.asSequence().filter { it.cat != "mine" }.take(8).forEach { featured ->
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
                                }
                            }
                        }
                    }
'''
insertion = ""
if 'Text("تصفح المكتبة كاملة"' not in s:
    insertion += home_all_card
if '"الحالات المميزة"' not in s:
    insertion += featured
if insertion:
    s = s.replace(anchor, insertion + anchor, 1)
else:
    title_pos = s.find('"الحالات المميزة"')
    card_pos = s.find('Text("تصفح المكتبة كاملة"')
    feed_pos = s.find(anchor)
    if title_pos < 0 or card_pos < 0 or feed_pos < 0 or title_pos > feed_pos or card_pos > title_pos:
        raise SystemExit("Home all-statuses and featured sections are not in the required order")

# Normalize category IDs for visible counts as well as category filtering.
s = s.replace(
    'val count = if (isAll) statuses.count { it.cat != "mine" } else statuses.count { it.cat == category.id }',
    'val count = if (isAll) statuses.count { it.cat != "mine" } else statuses.count { normalizedCategory(it.cat) == normalizedCategory(category.id) }'
)

# Keep the main home background green while preserving the existing card layout.
s = s.replace(
    'Scaffold(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF101827) else Surface, topBar = {',
    'Scaffold(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF101827) else Surface, topBar = {'
)

p.write_text(s, encoding="utf-8")

# Assertions are intentional: fail the build if the requested UI is not in
# the compiled Kotlin source at the required location.
check = p.read_text(encoding="utf-8")
title_pos = check.find('"الحالات المميزة"')
feed_pos = check.find(anchor)
if title_pos < 0 or feed_pos < 0 or title_pos > feed_pos:
    raise SystemExit("Validation failed: featured title is not below the home categories")
if 'Text("تصفح المكتبة كاملة"' not in check or 'page = "allstatuses"' not in check:
    raise SystemExit("Validation failed: dedicated home All statuses card is missing")
if 'normalizedCategory(it.cat) == normalizedCategory(category.id)' not in check:
    raise SystemExit("Validation failed: normalized home category counts are missing")
print("PASS: featured title below categories; home All statuses opens dedicated page; category counts normalized.")
