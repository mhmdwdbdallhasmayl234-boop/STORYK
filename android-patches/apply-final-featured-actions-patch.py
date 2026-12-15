from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# Restore the featured section title on the home screen, immediately before its feed.
anchor = 'items(statuses.filter { it.cat != "mine" }.take(6), key = { "featured-${it.id}" }) { featured ->'
if s.count(anchor) != 1:
    raise SystemExit(f"Expected one home featured feed, found {s.count(anchor)}")
title = '''item {
                            Text(
                                "الحالات المميزة",
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 6.dp),
                                color = if (darkMode) Color.White else Color(0xFFE4C477),
                                fontWeight = FontWeight.ExtraBold,
                                fontSize = 20.sp,
                                textAlign = TextAlign.Right
                            )
                        }
                        '''
s = s.replace(anchor, title + anchor.replace(".take(6)", ".take(12)"), 1)

# Remove the saved-status shortcut card from the Categories page; it belongs outside category feeds.
marker = 'Text("حالاتي المحفوظة"'
pos = s.find(marker)
if pos < 0:
    raise SystemExit("Saved-status shortcut label not found in categories page")
item_start = s.rfind("                        item {", 0, pos)
if item_start < 0:
    raise SystemExit("Could not locate saved-status category item")
brace = s.find("{", item_start)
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
    raise SystemExit("Could not isolate saved-status category item")
s = s[:item_start] + s[end:]
# Remove the now-unneeded leading blank line if present.
s = s.replace(") {\n\n                        item {\n                            Text(\"أقسام استوريك\"",
              ") {\n                        item {\n                            Text(\"أقسام استوريك\"", 1)

# Apply the requested action colors to category cards: copy/share green, favorite red.
s = s.replace('Text("نسخ", color = Mint)', 'Text("نسخ", color = Color(0xFF2EAD68))', 1)
s = s.replace('tint = if (liked) Color(0xFFE34D68) else Mint); Spacer(Modifier.width(4.dp)); Text("مفضلة", color = if (liked) Color(0xFFE34D68) else Mint)',
              'tint = Color(0xFFE34D68)); Spacer(Modifier.width(4.dp)); Text("مفضلة", color = Color(0xFFE34D68))', 1)
s = s.replace('Text("مشاركة", color = Mint)', 'Text("مشاركة", color = Color(0xFF2EAD68))', 1)

# Add matching copy/favorite/share actions to every featured home card.
read_line = 'Text("اقرأ الحالة ←", modifier = Modifier.fillMaxWidth(), color = Mint, fontSize = 11.sp, textAlign = TextAlign.Start, fontWeight = FontWeight.Bold)'
if s.count(read_line) != 1:
    raise SystemExit(f"Expected one featured-card read label, found {s.count(read_line)}")
actions = read_line + '''
                                    Row(
                                        Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        TextButton(onClick = {
                                            val clipboard = android.content.ClipData.newPlainText("STORYK", featured.text)
                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                        }) {
                                            Text("⧉", color = Color(0xFF2EAD68), fontSize = 17.sp)
                                            Spacer(Modifier.width(4.dp))
                                            Text("نسخ", color = Color(0xFF2EAD68))
                                        }
                                        val featuredLiked = favorites.contains(featured.id.toString())
                                        TextButton(onClick = {
                                            if (featuredLiked) favorites.remove(featured.id.toString()) else favorites.add(featured.id.toString())
                                            onFavoritesChanged(favorites.toSet())
                                            Toast.makeText(context, if (featuredLiked) "أزيلت من المفضلة" else "أضيفت للمفضلة", Toast.LENGTH_SHORT).show()
                                        }) {
                                            Icon(if (featuredLiked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = null, tint = Color(0xFFE34D68))
                                            Spacer(Modifier.width(4.dp))
                                            Text("مفضلة", color = Color(0xFFE34D68))
                                        }
                                        TextButton(onClick = {
                                            val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, featured.text) }
                                            context.startActivity(Intent.createChooser(send, "مشاركة الحالة"))
                                        }) {
                                            Icon(Icons.Default.Share, contentDescription = null, tint = Color(0xFF2EAD68))
                                            Spacer(Modifier.width(4.dp))
                                            Text("مشاركة", color = Color(0xFF2EAD68))
                                        }
                                    }'''
s = s.replace(read_line, actions, 1)

# The title must remain a home-only heading and the featured list must remain daily-rotating.
home_start = s.find('} else if (page == "statuses" && selected == "all" && !showFavorites) {')
home_end = s.find('} else {\n                if (selected != "all" && !showFavorites)', home_start)
if home_start < 0 or home_end < 0:
    raise SystemExit("Could not isolate home content branch")
home = s[home_start:home_end]
if '"الحالات المميزة"' not in home or '.take(12)' not in home or 'featuredLiked' not in home:
    raise SystemExit("Home featured heading/actions/feed validation failed")

p.write_text(s, encoding="utf-8")
print("PASS: home featured title restored; featured cards now have copy/favorite/share; action colors updated; saved-status shortcut removed from category browser.")
