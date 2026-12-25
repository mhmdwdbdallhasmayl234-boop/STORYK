from pathlib import Path
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")

def replace_once(old,new,label):
    global s
    n=s.count(old)
    if n!=1:
        raise SystemExit(f"{label}: expected one match, got {n}")
    s=s.replace(old,new,1)

# Apply the agreed soft violet / gold visual system without changing stored data.
replace_once("private val Ink = Color(0xFF101827)", "private val Ink = Color(0xFF392B50)", "ink palette")
replace_once("private val Mint = Color(0xFF16A085)", "private val Mint = Color(0xFFB58A3A)", "gold accent")
replace_once("private val Surface = Color(0xFFF3F6F8)", "private val Surface = Color(0xFFF5F0FA)", "lavender surface")
replace_once("lightColorScheme(primary = Mint, background = Surface, surface = Color.White)",
             "lightColorScheme(primary = Mint, background = Surface, surface = Color.White, secondary = Color(0xFF8D70B2))",
             "light theme")
replace_once('Scaffold(containerColor = if (darkMode) Color(0xFF101827) else Surface, topBar = {',
             'Scaffold(containerColor = if (darkMode) Color(0xFF171321) else Color(0xFFF5F0FA), topBar = {',
             "scaffold surface")
replace_once('colors = TopAppBarDefaults.topAppBarColors(containerColor = Ink)',
             'colors = TopAppBarDefaults.topAppBarColors(containerColor = if (darkMode) Color(0xFF211B2D) else Color(0xFFE9DFF3))',
             "top bar")
# Replace the old dark hero strip with a soft violet panel and dark readable text.
replace_once('Column(Modifier.fillMaxWidth().background(Ink).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 2.dp)) {',
             'Column(Modifier.fillMaxWidth().background(Color(0xFFE9DFF3)).padding(start = 18.dp, end = 18.dp, bottom = 16.dp, top = 8.dp)) {',
             "home hero")
replace_once('Text("اختار الحالة البتشبه إحساسك اليوم", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)',
             'Text("اختار الحالة البتشبه إحساسك اليوم", color = Color(0xFF392B50), fontSize = 17.sp, fontWeight = FontWeight.SemiBold)',
             "home hero title")
replace_once('Text("محتوى سوداني وعربي في مكان واحد", color = Color(0xFFB9C8D5), fontSize = 12.sp, modifier = Modifier.padding(top = 5.dp))',
             'Text("محتوى سوداني وعربي في مكان واحد", color = Color(0xFF756782), fontSize = 12.sp, modifier = Modifier.padding(top = 5.dp))',
             "home hero subtitle")
# Put the two agreed feature shortcuts above search, keeping them as separate destinations.
anchor='''                    Spacer(Modifier.height(14.dp))
                    Row(Modifier.fillMaxWidth().background(Color.White, RoundedCornerShape(14.dp)).padding(horizontal = 12.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {'''
shortcuts='''                    Spacer(Modifier.height(12.dp))
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Card(Modifier.weight(1f).height(76.dp).clickable { page = "designs"; showFavorites = false },
                            shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFDCCCEB))) {
                            Column(Modifier.fillMaxSize().padding(10.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                                Text("🎨", fontSize = 21.sp)
                                Text("استوديو التصميم", color = Color(0xFF392B50), fontWeight = FontWeight.Bold, fontSize = 12.sp)
                            }
                        }
                        Card(Modifier.weight(1f).height(76.dp).clickable { page = "writer"; showFavorites = false },
                            shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFF1E4C9))) {
                            Column(Modifier.fillMaxSize().padding(10.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                                Text("✍️", fontSize = 21.sp)
                                Text("اكتب لي", color = Color(0xFF392B50), fontWeight = FontWeight.Bold, fontSize = 12.sp)
                            }
                        }
                    }
                    Spacer(Modifier.height(14.dp))
                    Row(Modifier.fillMaxWidth().background(Color.White, RoundedCornerShape(14.dp)).padding(horizontal = 12.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {'''
replace_once(anchor,shortcuts,"home shortcuts")
# Five bottom destinations: add Settings as the fifth tab; no existing route is removed.
anchor='''                NavigationBarItem(selected = page == "writer", onClick = { page = "writer"; showFavorites = false }, icon = { Icon(Icons.Default.Share, null) }, label = { Text("اكتب لي") })'''
replace_once(anchor,anchor+'''
                NavigationBarItem(selected = page == "settings", onClick = { page = "settings"; showFavorites = false }, icon = { Text("⚙") }, label = { Text("الإعدادات") })''',"fifth navigation item")
# Give the daily card a warm light-gold tint while preserving dark mode.
replace_once('else Color(0xFFE4F1EC)', 'else Color(0xFFF4EBD8)', "daily card")
# Keep title and action labels readable on the new light top bar.
replace_once('Text("استوريك", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 23.sp)',
             'Text("استوريك", color = if (darkMode) Color.White else Color(0xFF392B50), fontWeight = FontWeight.Bold, fontSize = 23.sp)',
             "top bar title contrast")
replace_once('}, color = Color(0xFFB9C8D5), fontSize = 12.sp)',
             '}, color = if (darkMode) Color(0xFFB9C8D5) else Color(0xFF756782), fontSize = 12.sp)',
             "top bar subtitle contrast")
# Ensure the home subtitle matches the approved product tagline.
replace_once('"statuses" -> "حالات تعبّر عنك"', '"statuses" -> "كل حالة بتحكي حكاية"', "tagline")
p.write_text(s,encoding="utf-8")
print("PASS: STORYK violet/gold home styling, studio/writer shortcuts, five bottom destinations.")

# Preview build trigger: isolated workflow configuration is enabled on the default branch.
