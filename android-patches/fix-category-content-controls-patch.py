from pathlib import Path
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")

# Restore the dedicated All Statuses entry at the top of the Categories page.
marker='''                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "statuses"; selected = "mine"; showFavorites = false; query = ""
'''
insert='''                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "allstatuses"; selected = "all"; showFavorites = false; query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF183B32) else Color(0xFFE4F1EC))
                            ) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text("▤", fontSize = 25.sp, color = Mint)
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text("كل الحالات", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                                        Text("تصفح المكتبة كاملة", color = Mint, fontSize = 12.sp)
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp)
                                }
                            }
                        }
                        item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "statuses"; selected = "mine"; showFavorites = false; query = ""
'''
if marker not in s: raise SystemExit('categories page saved-card insertion anchor missing')
s=s.replace(marker,insert,1)

# Remove the redundant featured heading; keep the curated cards themselves.
heading='''                        item {
                            Text(
                                "الحالات المميزة",
                                modifier = Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 4.dp),
                                color = if (darkMode) Color.White else Color(0xFFE4C477),
                                fontWeight = FontWeight.ExtraBold,
                                fontSize = 19.sp,
                                textAlign = TextAlign.Right
                            )
                        }
'''
if heading not in s: raise SystemExit('featured heading anchor missing')
s=s.replace(heading,'',1)

# Give every category status the same three actions as the All Statuses feed.
old='''                                if (selected != "all" && !showFavorites) {
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                        val liked = favorites.contains(status.id.toString())
                                        TextButton(onClick = {
                                            if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())
                                            onFavoritesChanged(favorites.toSet())
                                            Toast.makeText(context, if (liked) "أزيلت الحالة من المحفوظات" else "تم حفظ الحالة", Toast.LENGTH_SHORT).show()
                                        }) { Text(if (liked) "✓ محفوظ" else "♡ حفظ", color = if (liked) Color(0xFFE34D68) else Mint) }
                                        TextButton(onClick = {
                                            val clipboard = android.content.ClipData.newPlainText("STORYK", status.text)
                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                        }) { Text("نسخ", color = Mint) }
                                    }
                                } else {
'''
new='''                                if (selected != "all" && !showFavorites) {
                                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = {
                                            val clipboard = android.content.ClipData.newPlainText("STORYK", status.text)
                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                        }) { Text("⧉", color = Mint, fontSize = 17.sp); Spacer(Modifier.width(4.dp)); Text("نسخ", color = Mint) }
                                        val liked = favorites.contains(status.id.toString())
                                        TextButton(onClick = {
                                            if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString())
                                            onFavoritesChanged(favorites.toSet())
                                            Toast.makeText(context, if (liked) "أزيلت الحالة من المفضلة" else "أضيفت الحالة للمفضلة", Toast.LENGTH_SHORT).show()
                                        }) { Icon(if (liked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = null, tint = if (liked) Color(0xFFE34D68) else Mint); Spacer(Modifier.width(4.dp)); Text("مفضلة", color = if (liked) Color(0xFFE34D68) else Mint) }
                                        TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, status.text) }; context.startActivity(Intent.createChooser(send, "مشاركة الحالة")) }) { Icon(Icons.Default.Share, contentDescription = null, tint = Mint); Spacer(Modifier.width(4.dp)); Text("مشاركة", color = Mint) }
                                    }
                                } else {
'''
if old not in s: raise SystemExit('category status actions anchor missing')
s=s.replace(old,new,1)

# Replace the sparkle on the home All Statuses shortcut with a library symbol.
old_icon='''                                    Text("✦", fontSize = 25.sp)
                                    Column(Modifier.weight(1f)) {
                                        Text("كل الحالات"'''
new_icon='''                                    Text("▤", fontSize = 25.sp)
                                    Column(Modifier.weight(1f)) {
                                        Text("كل الحالات"'''
if old_icon not in s: raise SystemExit('All Statuses sparkle icon anchor missing')
s=s.replace(old_icon,new_icon,1)

p.write_text(s,encoding="utf-8")
print("PASS: All Statuses restored in categories; featured heading removed; category cards have copy/favorite/share; library icon applied.")
