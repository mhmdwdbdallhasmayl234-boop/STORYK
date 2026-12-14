from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# The home page is a single LazyColumn. Put the featured section AFTER the
# category grid and BEFORE the general status feed, never above the categories.
anchor = '                    items(visible, key = { it.id }) { status ->'
if s.count(anchor) != 1:
    raise SystemExit(f"Home feed anchor expected once, found {s.count(anchor)}")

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
if '"الحالات المميزة"' not in s:
    s = s.replace(anchor, featured + anchor, 1)
else:
    # Do not accept a title elsewhere in the app as proof. It must be in the
    # home LazyColumn immediately before the general feed.
    home_start = s.find('val homeCategories =')
    title_pos = s.find('"الحالات المميزة"', home_start)
    feed_pos = s.find(anchor, home_start)
    if title_pos < 0 or feed_pos < 0 or title_pos > feed_pos:
        raise SystemExit("Featured title exists outside the required position; refusing duplicate insertion")

# The home 'All statuses' card must open the dedicated all-statuses page.
if 'page = if (isAll) "allstatuses" else "statuses"' not in s:
    old_route = 'selected = if (isAll) "all" else category.id; page = "statuses"; showFavorites = false'
    new_route = 'selected = if (isAll) "all" else category.id; page = if (isAll) "allstatuses" else "statuses"; showFavorites = false; query = ""'
    if old_route in s:
        s = s.replace(old_route, new_route, 1)
    else:
        import re
        pattern = r'selected = if \\(isAll\\) "all" else category\\.id;\\s*page = "statuses";\\s*showFavorites = false'
        s, n = re.subn(pattern, new_route, s, count=1)
        if n != 1:
            raise SystemExit("Home all-statuses navigation anchor not found")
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

# Keep home/category navigation visible even when a query or category has no matches.
old_empty = '''                if (visible.isEmpty()) Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) { Text(if (showFavorites && favorites.isEmpty()) "ما أضفت حالات للمفضلة لسه" else "ما لقينا حالات مطابقة لبحثك", color = Color.Gray) }
                else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'''
new_empty = '''                LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'''
if old_empty in s:
    s = s.replace(old_empty, new_empty, 1)
elif new_empty not in s:
    raise SystemExit("Home empty-state wrapper not found")
old_feed = '                    items(visible, key = { it.id }) { status ->'
new_feed = '''                    if (visible.isEmpty()) item {
                        Box(Modifier.fillMaxWidth().heightIn(min = 180.dp), contentAlignment = Alignment.Center) {
                            Text(if (showFavorites && favorites.isEmpty()) "ما أضفت حالات للمفضلة لسه" else "لا توجد حالات في هذا القسم حالياً", color = Color.Gray)
                        }
                    } else items(visible, key = { it.id }) { status ->'''
if old_feed in s:
    s = s.replace(old_feed, new_feed, 1)
elif new_feed not in s:
    raise SystemExit("Status feed anchor not found")

p.write_text(s, encoding="utf-8")

# Assertions are intentional: fail the build if the requested UI is not in
# the compiled Kotlin source at the required location.
check = p.read_text(encoding="utf-8")
home_start = check.find('val homeCategories =')
title_pos = check.find('"الحالات المميزة"', home_start)
feed_pos = check.find(anchor, home_start)
if title_pos < 0 or feed_pos < 0 or title_pos > feed_pos:
    raise SystemExit("Validation failed: featured title is not below the home categories")
if new_route not in check:
    raise SystemExit("Validation failed: home All statuses route is missing")
if 'normalizedCategory(it.cat) == normalizedCategory(category.id)' not in check:
    raise SystemExit("Validation failed: normalized home category counts are missing")
print("PASS: featured title below categories; home All statuses opens dedicated page; category counts normalized.")
