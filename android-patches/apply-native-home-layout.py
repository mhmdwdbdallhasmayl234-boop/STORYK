from pathlib import Path
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")

state='    var query by remember { mutableStateOf("") }'
if s.count(state)!=1: raise SystemExit("query state anchor mismatch")
s=s.replace(state,state+'\n    var showLibrary by remember { mutableStateOf(false) }',1)

home_click='onClick = { page = "statuses"; showFavorites = false }'
if s.count(home_click)!=1: raise SystemExit("home navigation anchor mismatch")
s=s.replace(home_click,'onClick = { page = "statuses"; showFavorites = false; showLibrary = false; selected = "all" }',1)

anchor='''                } else {
                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 2.dp)) {'''
if s.count(anchor)!=1: raise SystemExit(f"status home branch anchor mismatch: {s.count(anchor)}")
home='''                } else if (page == "statuses" && selected == "all" && !showFavorites && !showLibrary) {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        item {
                            Card(
                                Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(20.dp),
                                colors = CardDefaults.cardColors(containerColor = Color(0xFF123B32))
                            ) {
                                Column(Modifier.fillMaxWidth().padding(18.dp)) {
                                    Text("🇸🇩 استوريك | STORYK", color = Color(0xFFE4C477), fontSize = 13.sp, fontWeight = FontWeight.Bold)
                                    Text("كل حالة بتحكي حكاية", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.ExtraBold)
                                    Text("حالات سودانية وعربية تعبّر عنك", color = Color(0xFFD5E5DE), fontSize = 13.sp)
                                }
                            }
                        }
                        if (dailyStatus != null) {
                            item {
                                Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp),
                                    colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263B45) else Color(0xFFE4F1EC))) {
                                    Column(Modifier.fillMaxWidth().padding(14.dp)) {
                                        Text("☀ حالة اليوم", color = if (darkMode) Color(0xFFBDE8D8) else Mint, fontWeight = FontWeight.Bold)
                                        Spacer(Modifier.height(5.dp))
                                        Text(dailyStatus.text, color = if (darkMode) Color.White else Ink, modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Right, fontSize = 15.sp, lineHeight = 24.sp)
                                    }
                                }
                            }
                        }
                        item {
                            Card(Modifier.fillMaxWidth().clickable { showLibrary = true },
                                shape = RoundedCornerShape(16.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF263648) else Color(0xFFE8F0E9))) {
                                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text("✦", fontSize = 24.sp)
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
                            Text("الحالات المميزة", modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                                color = if (darkMode) Color.White else Color(0xFFE4C477), fontWeight = FontWeight.ExtraBold,
                                fontSize = 19.sp, textAlign = TextAlign.Right)
                        }
                        items(statuses.filter { it.cat != "mine" }.take(12), key = { "featured-${it.id}" }) { featured ->
                            Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White),
                                elevation = CardDefaults.cardElevation(1.dp)) {
                                Column(Modifier.fillMaxWidth().padding(14.dp)) {
                                    Text(featured.text, modifier = Modifier.fillMaxWidth(), color = if (darkMode) Color.White else Ink,
                                        fontSize = 15.sp, lineHeight = 24.sp, textAlign = TextAlign.Right)
                                    val featuredLiked = favorites.contains(featured.id.toString())
                                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                        TextButton(onClick = {
                                            val clipboard = android.content.ClipData.newPlainText("STORYK", featured.text)
                                            (context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(clipboard)
                                            Toast.makeText(context, "تم نسخ الحالة", Toast.LENGTH_SHORT).show()
                                        }) { Text("نسخ", color = Color(0xFF2EAD68)) }
                                        TextButton(onClick = {
                                            if (featuredLiked) favorites.remove(featured.id.toString()) else favorites.add(featured.id.toString())
                                            onFavoritesChanged(favorites.toSet())
                                            Toast.makeText(context, if (featuredLiked) "أزيلت من المفضلة" else "أضيفت للمفضلة", Toast.LENGTH_SHORT).show()
                                        }) { Icon(if (featuredLiked) Icons.Default.Favorite else Icons.Default.FavoriteBorder, contentDescription = "المفضلة", tint = Color(0xFFE34D68)); Text(" مفضلة", color = Color(0xFFE34D68)) }
                                        TextButton(onClick = {
                                            val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, featured.text + "\\n— استوريك STORYK") }
                                            context.startActivity(Intent.createChooser(send, "مشاركة الحالة"))
                                        }) { Icon(Icons.Default.Share, contentDescription = "مشاركة", tint = Color(0xFF2EAD68)); Text(" مشاركة", color = Color(0xFF2EAD68)) }
                                    }
                                }
                            }
                        }
                    }
                } else {
                Column(Modifier.fillMaxWidth().background(Ink).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 2.dp)) {'''
s=s.replace(anchor,home,1)
# Library browser label changes according to mode and return affordance is explicit.
s=s.replace('Text("اختار الحالة البتشبه إحساسك اليوم", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)',
'''Text(if (showLibrary) "مكتبة الحالات كاملة" else "اختار الحالة البتشبه إحساسك اليوم", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)''',1)
# Home shortcut appears once, only in the home branch.
if s.count('تصفح المكتبة كاملة')!=1: raise SystemExit("library shortcut uniqueness check failed")
p.write_text(s,encoding="utf-8")
print("PASS: Native home rebuilt as one scrolling LazyColumn; library browser remains separately accessible.")
