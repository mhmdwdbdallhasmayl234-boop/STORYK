from pathlib import Path
import json
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")
def once(a,b,label):
 global s
 n=s.count(a)
 if n!=1: raise SystemExit(f"{label}: expected 1 match, got {n}")
 s=s.replace(a,b,1)
# Green/gold home palette; leave every existing card's own styling untouched.
s=s.replace("private val Mint = Color(0xFF6C2BD9)","private val Mint = Color(0xFFD9B96E)")
s=s.replace("private val Ink = Color(0xFF101827)","private val Ink = Color(0xFF123B32)")
s=s.replace('Scaffold(containerColor = if (darkMode) Color(0xFF101827) else Surface, topBar = {','Scaffold(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF101827) else Surface, topBar = {')
s=s.replace('colors = TopAppBarDefaults.topAppBarColors(containerColor = Ink)','colors = TopAppBarDefaults.topAppBarColors(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else Ink)')
s=s.replace('NavigationBar(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White)','NavigationBar(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF1B2736) else Color.White)')
s=s.replace('Column(Modifier.fillMaxWidth().background(Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {','Column(Modifier.fillMaxWidth().background(if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {')
# Visible feed title below the categories.
once('                    items(visible, key = { it.id }) { status ->','''                    item {
                        Text("الحالات", modifier = Modifier.fillMaxWidth().padding(start = 4.dp, end = 4.dp, top = 10.dp, bottom = 2.dp), color = Color(0xFFE4C477), fontWeight = FontWeight.ExtraBold, fontSize = 22.sp, textAlign = TextAlign.Right)
                    }
                    items(visible, key = { it.id }) { status ->''',"home feed title")
# Tap home tab to scroll the home LazyColumn to the top.
for imp in ("import androidx.compose.foundation.lazy.rememberLazyListState","import kotlinx.coroutines.launch"):
 if imp not in s: s=s.replace("package com.storyk.app\n","package com.storyk.app\n"+imp+"\n",1)
once('    var query by remember { mutableStateOf("") }','''    var query by remember { mutableStateOf("") }
    val homeListState = rememberLazyListState()
    val homeCoroutineScope = rememberCoroutineScope()''',"home scroll state")
once('NavigationBarItem(selected = page == "statuses" && !showFavorites, onClick = { page = "statuses"; showFavorites = false; selected = "all" },','NavigationBarItem(selected = page == "statuses" && !showFavorites, onClick = { page = "statuses"; showFavorites = false; selected = "all"; query = ""; homeCoroutineScope.launch { homeListState.animateScrollToItem(0) } },',"home tab click")
once('else LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {','else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {',"home list state")
p.write_text(s,encoding="utf-8")
# Publish real, separate Ramadan and Friday sections and content to Cloudflare.
dp=Path("storyk_native/app/src/main/assets/storyk_data.json")
d=json.loads(dp.read_text(encoding="utf-8"))
cats=d.setdefault("categories",[]); sts=d.setdefault("statuses",[])
for c in [{"id":"ramadan","name":"حالات رمضان","emoji":"🌙"},{"id":"friday","name":"حالات الجمعة","emoji":"🕌"}]:
 if not any(x.get("id")==c["id"] for x in cats): cats.append(c)
items={
"ramadan":[
"رمضان فرصة جديدة نرتّب فيها قلوبنا قبل أيامنا، ونقترب من الله بخطوة صادقة.",
"اللهم بلّغنا رمضان بقلوب مطمئنة، وأعنّا فيه على الصيام والقيام وحسن العبادة.",
"في رمضان، أجمل ما نكسبه ليس كثرة الكلام، بل قلب أهدأ ونفس أقرب إلى الله.",
"يا رب اجعل هذا الشهر بداية خير، ومغفرة تمحو ما مضى، ورحمة تضيء ما هو آتٍ.",
"رمضان شهر الجبر؛ اللهم اجبر خواطرنا، واشف مرضانا، وارحم من فقدنا.",
"ما أجمل ليالي رمضان حين يجتمع الدعاء والقرآن وطمأنينة القلب.",
"اللهم ارزقنا في رمضان صدق التوبة، وقبول العمل، وحلاوة القرب منك.",
"رمضان ليس تغيير مواعيد الطعام فقط؛ هو فرصة لتغيير ما يحتاج الإصلاح فينا.",
"اللهم اجعل صيامنا صيام المقبولين، وقيامنا قيام الصالحين، ودعاءنا دعاء المستجابين.",
"في رمضان نتعلّم أن القليل مع الإخلاص كثير، وأن باب الله لا يُغلق.",
"يا رب لا تجعل رمضان يمر إلا وقد غفرت لنا، وطمأنت قلوبنا، وحققت خير أمنياتنا.",
"اللهم أعد علينا رمضان أعواماً عديدة ونحن في صحة وأمان وستر."],
"friday":[
"جمعة مباركة؛ اللهم اجعل لنا فيها دعوة لا تُرد، ورزقاً لا يُعد، وباباً إلى الجنة لا يُسد.",
"في يوم الجمعة، أكثروا من الصلاة على النبي، واملؤوا قلوبكم رجاءً بالله.",
"اللهم في هذه الجمعة ارحم من غابوا عن أعيننا، وما غابوا عن دعائنا.",
"يا رب اجعلها جمعة فرج لكل مهموم، وشفاء لكل مريض، ورحمة لكل ميت.",
"اللهم ارزقنا راحة البال، وسعة الرزق، وحسن التوكل عليك في هذه الجمعة.",
"جمعة طيبة؛ عسى دعواتكم تجد طريقها إلى السماء وتعود إليكم بالبشائر.",
"اللهم اغسل قلوبنا من الهم، وأيامنا من التعب، واملأها برضاك.",
"اللهم صل وسلم على نبينا محمد، صلاة تشرح بها صدورنا وتغفر بها ذنوبنا.",
"في الجمعة ساعة رجاء؛ لا تنسوا أنفسكم وأحبابكم من صالح الدعاء.",
"يا رب اكتب لنا في هذه الجمعة خيراً يفوق توقعاتنا، وفرحاً يليق بكرمك.",
"اللهم اجعل القرآن ربيع قلوبنا، ونور صدورنا، وجلاء أحزاننا.",
"جمعة مباركة على أهلنا وأحبابنا؛ حفظ الله السودان وأهله، وأبدل خوفهم أمناً وسلاماً."]}
for cat,texts in items.items():
 known={x.get("text") for x in sts if x.get("cat")==cat}
 next_id = max((x.get("id", -1) for x in sts if isinstance(x.get("id"), int)), default=-1) + 1
 for t in texts:
  if t not in known:
   sts.append({"id":next_id,"cat":cat,"text":t})
   next_id += 1
dp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
# Keep the native asset validator aligned with the two additional first-class categories.
vp=Path("storyk_native/scripts/validate_assets.py")
vs=vp.read_text(encoding="utf-8")
vs=vs.replace("len(data['categories']) == 13", "len(data['categories']) == 15")
vs=vs.replace("Expected 13 content categories", "Expected 15 content categories")
vp.write_text(vs,encoding="utf-8")
print("Final home palette/title/scroll and Ramadan/Friday content patch applied.")
