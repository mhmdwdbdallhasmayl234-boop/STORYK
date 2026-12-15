from pathlib import Path
import re

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# The home body must be ONE LazyColumn: header, daily card, existing library
# shortcut, and featured statuses all participate in the same vertical scroll.
anchor = '} else {\n                if (selected != "all" && !showFavorites) { Row('
if s.count(anchor) != 1:
    raise SystemExit(f"Expected the statuses-page branch once, found {s.count(anchor)}")

home = '''} else if (page == "statuses" && selected == "all" && !showFavorites) {
                    LazyColumn(
                        state = homeListState,
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(20.dp),
                                colors = CardDefaults.cardColors(containerColor = Color(0xFF18382F))
                            ) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Column(Modifier.weight(1f)) {
                                        Text("🇸🇩 نكهة سودانية أصيلة", color = Color(0xFFE4C477), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                        Text(remoteHomeTitle, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)
                                        Text(remoteHomeSubtitle, color = Color(0xFFD0DDD7), fontSize = 12.sp, lineHeight = 19.sp)
                                        TextButton(onClick = { page = "categories" }) { Text("اكتشف الحالات ←", color = Color(0xFFE4C477), fontWeight = FontWeight.Bold) }
                                    }
                                    Text("🌴", fontSize = 38.sp)
                                }
                            }
                        }
                        if (dailyStatus != null) {
                            item {
                                Card(
                                    Modifier.fillMaxWidth(),
                                    shape = RoundedCornerShape(18.dp),
                                    colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263B45) else Color(0xFFE4F1EC))
                                ) {
                                    Column(Modifier.fillMaxWidth().padding(13.dp)) {
                                        Text("☀ حالة اليوم", color = if (darkMode) Color(0xFFBDE8D8) else Mint, fontWeight = FontWeight.Bold)
                                        Spacer(Modifier.height(5.dp))
                                        Text(dailyStatus.text, color = if (darkMode) Color.White else Ink, textAlign = TextAlign.Right, modifier = Modifier.fillMaxWidth(), fontSize = 15.sp, lineHeight = 24.sp)
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End, verticalAlignment = Alignment.CenterVertically) {
                                            TextButton(onClick = {
                                                val clipboard = android.content.ClipData.newPlainText("STORYK", dailyStatus.text)
                                                (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                                                Toast.makeText(context, "تم نسخ حالة اليوم", Toast.LENGTH_SHORT).show()
                                            }) { Text("نسخ") }
                                            val dailyLiked = favorites.contains(dailyStatus.id.toString())
                                            IconButton(onClick = {
                                                if (dailyLiked) favorites.remove(dailyStatus.id.toString()) else favorites.add(dailyStatus.id.toString())
                                                onFavoritesChanged(favorites.toSet())
                                                Toast.makeText(context, if (dailyLiked) "أزيلت من المفضلة" else "أضيفت للمفضلة", Toast.LENGTH_SHORT).show()
                                            }) {
                                                Icon(if (dailyLiked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = "إضافة حالة اليوم للمفضلة", tint = if (dailyLiked) Color(0xFFE34D68) else Color.Gray)
                                            }
                                            TextButton(onClick = {
                                                val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, dailyStatus.text + "\\n— استوريك STORYK") }
                                                context.startActivity(Intent.createChooser(send, "مشاركة حالة اليوم"))
                                            }) { Text("مشاركة") }
                                        }
                                    }
                                }
                            }
                        }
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
                                    Text("✦", fontSize = 25.sp)
                                    Column(Modifier.weight(1f)) {
                                        Text("كل الحالات", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                        Text("تصفح المكتبة كاملة", color = Mint, fontSize = 12.sp)
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                        item {
                            Text(
                                "الحالات المميزة",
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 4.dp),
                                color = if (darkMode) Color.White else Color(0xFFE4C477),
                                fontWeight = FontWeight.ExtraBold,
                                fontSize = 19.sp,
                                textAlign = TextAlign.Right
                            )
                        }
                        items(statuses.filter { it.cat != "mine" }.take(6), key = { "featured-${it.id}" }) { featured ->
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
                } else {
                if (selected != "all" && !showFavorites) { Row('''

s = s.replace(anchor, home, 1)

# Remove the old shortcut from the secondary/category list. The new home list
# above is the sole place where this shortcut is rendered.
marker = 'if (!showFavorites && selected == "all") {'
removed = 0
while marker in s:
    start = s.find(marker)
    brace = s.find("{", start)
    depth = 0
    end = -1
    for i in range(brace, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        raise SystemExit("Could not isolate legacy all-statuses shortcut")
    line_start = s.rfind("\\n", 0, start) + 1
    line_end = s.find("\\n", end)
    if line_end < 0:
        line_end = end
    s = s[:line_start] + s[line_end + (1 if line_end < len(s) else 0):]
    removed += 1
if removed == 0:
    raise SystemExit("No legacy all-statuses shortcut block was found")
print(f"Removed {removed} legacy all-statuses shortcut blocks; the new home has the sole library button.")

# The home no longer renders the horizontal category carousel.
if 'LazyRow(contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp)' not in s:
    raise SystemExit("Expected legacy category carousel marker not found")
# It remains unreachable in the home branch; retain it only for non-home states.
p.write_text(s, encoding="utf-8")

# Structural assertions verify a single home scroll container and exact order.
check = p.read_text(encoding="utf-8")
home_pos = check.find('} else if (page == "statuses" && selected == "all" && !showFavorites) {')
home_end = check.find('} else {\\n                if (selected != "all" && !showFavorites)', home_pos)
if home_pos < 0 or home_end < 0:
    raise SystemExit("Home-only scroll branch boundaries are missing")
block = check[home_pos:home_end]
for required in ['LazyColumn(', 'remoteHomeTitle', 'dailyStatus.text', 'تصفح المكتبة كاملة', 'الحالات المميزة', 'items(statuses.filter']:
    if required not in block:
        raise SystemExit("Home scroll branch missing: " + required)
if block.count('LazyColumn(') != 1:
    raise SystemExit("Home must contain exactly one LazyColumn")
if 'LazyRow(' in block:
    raise SystemExit("Home category carousel still exists")
if check.count('Text("تصفح المكتبة كاملة"') != 1:
    raise SystemExit("Expected exactly one all-statuses shortcut in the app source")
print("PASS: the complete home body is one LazyColumn; daily, library shortcut and featured statuses scroll together.")
