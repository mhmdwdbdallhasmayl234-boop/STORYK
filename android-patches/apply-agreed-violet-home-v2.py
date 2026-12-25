from pathlib import Path
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text()
s=s.replace('private val Ink = Color(0xFF101827)\nprivate val Mint = Color(0xFF16A085)\nprivate val Surface = Color(0xFFF3F6F8)', 'private val Ink = Color(0xFF302044)\nprivate val Mint = Color(0xFF8B5AA8)\nprivate val Surface = Color(0xFFF7F1FA)\nprivate val Violet = Color(0xFF70428B)\nprivate val Gold = Color(0xFFD6AD63)')
s=s.replace('import androidx.compose.material.icons.filled.Share', 'import androidx.compose.material.icons.filled.Share\nimport androidx.compose.material.icons.filled.Settings')
s=s.replace('lightColorScheme(primary = Mint, background = Surface, surface = Color.White)', 'lightColorScheme(primary = Violet, background = Surface, surface = Color.White)')
s=s.replace('containerColor = Ink))','containerColor = Violet))')
old='''                NavigationBarItem(selected = showFavorites && page == "statuses", onClick = { page = "statuses"; selected = "all"; showFavorites = true }, icon = { Icon(Icons.Default.Favorite, null) }, label = { Text("المفضلة") })
            }'''
new='''                NavigationBarItem(selected = page == "writer", onClick = { page = "writer"; showFavorites = false }, icon = { Icon(Icons.Default.Share, null) }, label = { Text("اكتب لي") })
                NavigationBarItem(selected = page == "settings", onClick = { page = "settings"; showFavorites = false }, icon = { Icon(Icons.Default.Settings, null) }, label = { Text("الإعدادات") })
            }'''
assert old in s
s=s.replace(old,new)
anchor='''    val context = LocalContext.current
    BackHandler'''
replace='''    val context = LocalContext.current
    val designPrefs = remember { context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE) }
    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try { val arr = org.json.JSONArray(designPrefs.getString("saved_design_texts", "[]")); for (i in 0 until arr.length()) list.add(arr.getString(i)) } catch (_: Exception) { }
    } }
    fun persistDesigns() {
        val arr = org.json.JSONArray()
        savedDesigns.forEach { arr.put(it) }
        designPrefs.edit().putString("saved_design_texts", arr.toString()).apply()
    }
    BackHandler'''
assert anchor in s
s=s.replace(anchor,replace)
anchor='''                } else if (page == "designs") {
                    Text("استوديو التصميم"'''
replace='''                } else if (page == "saved_designs") {
                    Column(Modifier.fillMaxSize().padding(14.dp)) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Text("معرض تصاميمي المحفوظة", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 19.sp)
                            TextButton(onClick = { page = "designs" }) { Text("الاستوديو") }
                        }
                        if (savedDesigns.isEmpty()) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text("لم تحفظ تصاميم بعد. أنشئ تصميماً من الاستوديو وسيظهر هنا.", color = Color.Gray, textAlign = TextAlign.Center) }
                        else LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            items(savedDesigns.toList(), key = { it.hashCode().toString() }) { design ->
                                Card(shape = RoundedCornerShape(18.dp)) {
                                    Column(Modifier.fillMaxWidth().padding(14.dp)) {
                                        Box(Modifier.fillMaxWidth().height(125.dp).background(Brush.linearGradient(studioPalette("sunset")), RoundedCornerShape(12.dp)).padding(12.dp), contentAlignment = Alignment.Center) {
                                            Text(design, color = Color.White, textAlign = TextAlign.Center, fontWeight = FontWeight.Bold, fontSize = 16.sp, maxLines = 4)
                                        }
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                            TextButton(onClick = { saveStoryImage(context, design) }) { Text("حفظ PNG") }
                                            TextButton(onClick = { savedDesigns.remove(design); persistDesigns() }) { Text("حذف", color = Color(0xFFE34D68)) }
                                        }
                                    }
                                }
                            }
                        }
                    }
                } else if (page == "designs") {
                    Text("استوديو التصميم"'''
assert anchor in s
s=s.replace(anchor,replace)
anchor='''                    Text("استوديو التصميم", modifier = Modifier.padding(start = 16.dp, top = 14.dp), color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    OutlinedTextField'''
replace='''                    Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Column {
                            Text("استوديو التصميم", color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.Bold, fontSize = 19.sp)
                            Text("مساحة مستقلة لإنشاء تصاميمك — لا تحتاج إلى الذكاء الاصطناعي", color = Color.Gray, fontSize = 11.sp)
                        }
                        OutlinedButton(onClick = { page = "saved_designs" }) { Text("معرض تصاميمي") }
                    }
                    OutlinedTextField'''
assert anchor in s
s=s.replace(anchor,replace)
old='''                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("حفظ التصميم كصورة PNG") }'''
new='''                    Button(onClick = {
                        if (studioText.isNotBlank()) {
                            val design = studioText.trim()
                            if (!savedDesigns.contains(design)) { savedDesigns.add(0, design); persistDesigns() }
                            saveStoryImage(context, design, studioImageUri, studioBackground, studioTextColor, studioFontScale)
                        } else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show()
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("حفظ التصميم في المعرض وكصورة PNG") }'''
assert old in s
s=s.replace(old,new)
start='''                } else {
                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 2.dp)) {'''
idx=s.find(start)
assert idx!=-1
end_marker='''                }
            }
        }
    }
}'''
end=s.rfind(end_marker)
assert end>idx
home=r'''                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color(0xFFF4EAF8), Color(0xFFFFFBF4), Color(0xFFF7F1FA)))),
                        contentPadding = PaddingValues(bottom = 18.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        item {
                            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp)) {
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                    Column {
                                        Text("STORYK", color = Violet, fontSize = 25.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 2.sp)
                                        Text("كل حالة بتحكي حكاية", color = Color(0xFF9A7742), fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                    }
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = { page = "settings" }) { Text("⚙", color = Violet, fontSize = 19.sp) }
                                        TextButton(onClick = { showFavorites = !showFavorites; selected = "all"; query = "" }) { Text(if (showFavorites) "الكل" else "♡", color = Violet, fontSize = 18.sp) }
                                    }
                                }
                                Spacer(Modifier.height(10.dp))
                                val hero = photos.firstOrNull { !it.generated && it.url.isNotBlank() }
                                Box(Modifier.fillMaxWidth().height(156.dp).background(Brush.linearGradient(listOf(Color(0xFF56366D), Color(0xFFB68A9B))), RoundedCornerShape(22.dp))) {
                                    if (hero != null) AsyncImage(model = hero.url, contentDescription = "مشهد سوداني", modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                    Column(Modifier.align(Alignment.BottomStart).fillMaxWidth().background(Color(0x660F0A16)).padding(14.dp)) {
                                        Text("حكايات من روح السودان", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                                        Text("كلمات وصور تعبّر عنك", color = Color(0xFFFFE8B7), fontSize = 12.sp)
                                    }
                                }
                            }
                        }
                        item {
                            Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                Card(Modifier.weight(1f).height(76.dp).clickable { page = "designs" }, shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Violet)) {
                                    Column(Modifier.fillMaxSize().padding(12.dp), verticalArrangement = Arrangement.Center) {
                                        Text("🎨 استوديو التصميم", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                        Text("صمّم حالتك بطريقتك", color = Color(0xFFF2DFF8), fontSize = 11.sp)
                                    }
                                }
                                Card(Modifier.weight(1f).height(76.dp).clickable { page = "writer" }, shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFB28A52))) {
                                    Column(Modifier.fillMaxSize().padding(12.dp), verticalArrangement = Arrangement.Center) {
                                        Text("✍️ اكتب لي", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                        Text("مساعد الكتابة المحلي", color = Color(0xFFFFF3D9), fontSize = 11.sp)
                                    }
                                }
                            }
                        }
                        item {
                            Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp).background(Color.White, RoundedCornerShape(16.dp)).padding(horizontal = 12.dp, vertical = 13.dp), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.Search, contentDescription = "بحث", tint = Violet)
                                Spacer(Modifier.width(8.dp))
                                Box(Modifier.weight(1f)) {
                                    if (query.isEmpty()) Text("ابحث عن كلمة أو حالة...", color = Color.Gray, fontSize = 14.sp)
                                    BasicTextField(value = query, onValueChange = { query = it }, singleLine = true, textStyle = androidx.compose.ui.text.TextStyle(color = Ink, fontSize = 14.sp, textAlign = TextAlign.Right), modifier = Modifier.fillMaxWidth())
                                }
                            }
                        }
                        if (!showFavorites && dailyStatus != null) item {
                            Card(Modifier.fillMaxWidth().padding(horizontal = 14.dp), shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Color.White)) {
                                Column(Modifier.fillMaxWidth().padding(14.dp)) {
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                        Text("الحالات اليومية", color = Violet, fontWeight = FontWeight.Bold)
                                        Text("✦ اليوم", color = Gold, fontWeight = FontWeight.Bold)
                                    }
                                    Spacer(Modifier.height(7.dp))
                                    Text(dailyStatus.text, color = Ink, textAlign = TextAlign.Right, modifier = Modifier.fillMaxWidth(), fontSize = 16.sp, lineHeight = 27.sp)
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                                        TextButton(onClick = { val clip = android.content.ClipData.newPlainText("STORYK", dailyStatus.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clip); Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show() }) { Text("نسخ", color = Violet) }
                                        TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, dailyStatus.text) }; context.startActivity(Intent.createChooser(send, "مشاركة")) }) { Text("مشاركة", color = Violet) }
                                        TextButton(onClick = { val id = dailyStatus.id.toString(); if (favorites.contains(id)) favorites.remove(id) else favorites.add(id); onFavoritesChanged(favorites.toSet()) }) { Text(if (favorites.contains(dailyStatus.id.toString())) "♥" else "♡", color = Color(0xFFE34D68)) }
                                    }
                                }
                            }
                        }
                        if (!showFavorites) {
                            item {
                                Column {
                                    Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                        Text("الحالات المميزة", color = Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                                        Text("مختارة لك", color = Color(0xFF9A7742), fontSize = 11.sp)
                                    }
                                    LazyRow(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                        items(photos.take(10), key = { "featured-@@{it.id}" }) { photo ->
                                            Card(Modifier.width(210.dp).height(136.dp).clickable { selectedPhoto = photo }, shape = RoundedCornerShape(18.dp)) {
                                                Box(Modifier.fillMaxSize().background(Brush.linearGradient(listOf(Color(0xFF5B3B70), Color(0xFFB47C8C))))) {
                                                    if (!photo.generated && photo.url.isNotBlank()) AsyncImage(model = photo.url, contentDescription = photo.text, modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                                    Text(photo.text, Modifier.align(Alignment.BottomCenter).fillMaxWidth().background(Color(0x770E0814)).padding(10.dp), color = Color.White, fontWeight = FontWeight.SemiBold, maxLines = 3, textAlign = TextAlign.Center, fontSize = 12.sp)
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            item {
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text("تصفّح الأقسام", modifier = Modifier.padding(horizontal = 16.dp), color = Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                                    categories.chunked(2).forEachIndexed { rowIndex, pair ->
                                        Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                                            pair.forEachIndexed { index, category ->
                                                val active = selected == category.id
                                                val colors = listOf(Color(0xFFE8D9F1), Color(0xFFF6E8D2), Color(0xFFDCEBE5), Color(0xFFF2DDE5), Color(0xFFE2E7F5), Color(0xFFF3E8C9))
                                                Card(Modifier.weight(1f).height(76.dp).clickable { selected = category.id; showFavorites = false }, shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = if (active) Color(0xFFD7BCE7) else colors[(rowIndex * 2 + index) % colors.size])) {
                                                    Column(Modifier.fillMaxSize().padding(10.dp), verticalArrangement = Arrangement.Center) {
                                                        Text("@@{category.emoji}  @@{category.name}", color = Ink, fontWeight = FontWeight.Bold, fontSize = 13.sp, maxLines = 1)
                                                        Text("@@{statuses.count { it.cat == category.id }} حالة", color = Color(0xFF6D5B70), fontSize = 10.sp)
                                                    }
                                                }
                                            }
                                            if (pair.size == 1) Spacer(Modifier.weight(1f))
                                        }
                                    }
                                    OutlinedButton(onClick = { selected = "all"; showFavorites = false }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("تصفّح كل الحالات") }
                                }
                            }
                        } else item { Text("حالاتك المفضلة", modifier = Modifier.padding(horizontal = 16.dp), color = Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp) }
                        if (visible.isEmpty()) item {
                            Box(Modifier.fillMaxWidth().height(130.dp), contentAlignment = Alignment.Center) { Text(if (showFavorites && favorites.isEmpty()) "ما أضفت حالات للمفضلة لسه" else "ما لقينا حالات مطابقة لبحثك", color = Color.Gray) }
                        } else items(visible, key = { "status-@@{it.id}" }) { status ->
                            Card(Modifier.fillMaxWidth().padding(horizontal = 14.dp), shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Color.White), elevation = CardDefaults.cardElevation(1.dp)) {
                                Column(Modifier.fillMaxWidth().padding(15.dp)) {
                                    Text(status.text, modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp), textAlign = TextAlign.Right, color = Ink, fontSize = 16.sp, lineHeight = 28.sp)
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = { val clipboard = android.content.ClipData.newPlainText("STORYK", status.text); (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard); Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show() }) { Text("نسخ", color = Violet) }
                                        val liked = favorites.contains(status.id.toString())
                                        IconButton(onClick = { if (liked) favorites.remove(status.id.toString()) else favorites.add(status.id.toString()); onFavoritesChanged(favorites.toSet()) }) { Icon(if (liked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = "المفضلة", tint = if (liked) Color(0xFFE34D68) else Color.Gray) }
                                        TextButton(onClick = { val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, status.text) }; context.startActivity(Intent.createChooser(send, "مشاركة الحالة")) }) { Text("مشاركة", color = Violet) }
                                        if (status.cat == "mine") TextButton(onClick = { customStatuses.removeAll { it.id == status.id }; favorites.remove(status.id.toString()); onFavoritesChanged(favorites.toSet()); onCustomStatusesChanged(customStatuses.toList()) }) { Text("حذف", color = Color(0xFFE34D68)) }
                                    }
                                }
                            }
                        }
                    }
                }
'''
home=home.replace("@@","$")
s=s[:idx]+home+s[end+len('''                }
'''):]
p.write_text(s)
print("patched",len(s))
