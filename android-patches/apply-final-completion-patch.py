from pathlib import Path
import json
import re
p=Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s=p.read_text(encoding="utf-8")
def once(a,b,label):
 global s
 n=s.count(a)
 if n!=1: raise SystemExit(f"{label}: expected 1 match, got {n}")
 s=s.replace(a,b,1)
# Green/gold home palette; leave every existing card's own styling untouched.
# Force the requested green/gold palette regardless of the source archive's prior colors.
s, mint_count = re.subn(r"private val Mint = Color\\(0x[0-9A-Fa-f]{8}\\)", "private val Mint = Color(0xFFD9B96E)", s, count=1)
s, ink_count = re.subn(r"private val Ink = Color\\(0x[0-9A-Fa-f]{8}\\)", "private val Ink = Color(0xFF123B32)", s, count=1)
if mint_count != 1 or ink_count != 1:
    raise SystemExit(f"Could not enforce home palette: Mint={mint_count}, Ink={ink_count}")
s, scaffold_count = re.subn(
    r'Scaffold\\(containerColor = .*?, topBar = \\{',
    'Scaffold(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF101827) else Surface, topBar = {',
    s, count=1
)
if scaffold_count != 1:
    raise SystemExit("Could not enforce green home Scaffold background")
s=s.replace('colors = TopAppBarDefaults.topAppBarColors(containerColor = Ink)',
            'colors = TopAppBarDefaults.topAppBarColors(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else Ink)',1)
s=s.replace('NavigationBar(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White)',
            'NavigationBar(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF1B2736) else Color.White)',1)
s=s.replace('Scaffold(containerColor = if (darkMode) Color(0xFF101827) else Surface, topBar = {','Scaffold(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF101827) else Surface, topBar = {')
s=s.replace('colors = TopAppBarDefaults.topAppBarColors(containerColor = Ink)','colors = TopAppBarDefaults.topAppBarColors(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else Ink)')
s=s.replace('NavigationBar(containerColor = if (darkMode) Color(0xFF1B2736) else Color.White)','NavigationBar(containerColor = if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else if (darkMode) Color(0xFF1B2736) else Color.White)')
s=s.replace('Column(Modifier.fillMaxWidth().background(Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {','Column(Modifier.fillMaxWidth().background(if (page == "statuses" && selected == "all" && !showFavorites) Color(0xFF123B32) else Ink).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 4.dp)) {')
# The home/category navigation is normalized by apply-quality-fixes-patch.py.
# Keep its tested multi-line route rather than matching an obsolete one-line anchor.
# Match category aliases consistently so a category cannot appear empty when its
# stored status ID uses the canonical equivalent (e.g. faith/religion).
once('''(selected == "all" || it.cat == selected) &&''',
      '''(selected == "all" || normalizedCategory(it.cat) == normalizedCategory(selected)) &&''',
      "category status matching")
s=s.replace('''else statuses.count { it.cat == category.id }''',
            '''else statuses.count { normalizedCategory(it.cat) == normalizedCategory(category.id) }''')
# Featured statuses heading is already placed above the featured feed by the
# preceding home redesign patch, after the category grid. Do not duplicate it.
# Reject incomplete/mismatched Cloudflare snapshots and fall back to cache/bundled
# content instead of displaying empty category pages.
validator='''private fun isValidStorykSnapshot(root: JSONObject): Boolean {
    val categories = root.optJSONArray("categories") ?: return false
    val statuses = root.optJSONArray("statuses") ?: return false
    if (categories.length() == 0 || statuses.length() == 0) return false
    val ids = (0 until categories.length()).mapNotNull { i ->
        categories.optJSONObject(i)?.optString("id")?.takeIf { it.isNotBlank() }
    }
    if (ids.isEmpty()) return false
    val counts = mutableMapOf<String, Int>()
    for (i in 0 until statuses.length()) {
        val cat = statuses.optJSONObject(i)?.optString("cat")?.takeIf { it.isNotBlank() } ?: continue
        val key = normalizedCategory(cat)
        counts[key] = (counts[key] ?: 0) + 1
    }
    return ids.all { counts.getOrDefault(normalizedCategory(it), 0) > 0 }
}

'''
if "private fun isValidStorykSnapshot(root: JSONObject)" not in s:
    insert_anchor='''class MainActivity : ComponentActivity() {'''
    if insert_anchor not in s: raise SystemExit("Could not find MainActivity insertion anchor")
    s=s.replace(insert_anchor, validator+insert_anchor, 1)
once('''require(root.has("categories") && root.has("statuses") && root.has("photoStatuses")) {
                        "Cloud content is missing required arrays"
                    }''',
     '''require(isValidStorykSnapshot(root) && root.has("photoStatuses")) {
                        "Cloud content is incomplete or has categories without matching statuses"
                    }''',
     "remote snapshot validation")
s=s.replace('''if (cache.isFile) return JSONObject(cache.readText(Charsets.UTF_8))''',
'''if (cache.isFile) {
                        val cached = JSONObject(cache.readText(Charsets.UTF_8))
                        if (isValidStorykSnapshot(cached)) return cached
                        cache.delete()
                        prefs.edit().remove("storyk_cloud_etag").apply()
                    }''')
s=s.replace('''try { return JSONObject(cache.readText(Charsets.UTF_8)) } catch (_: Exception) {
            cache.delete()
            prefs.edit().remove("storyk_cloud_etag").apply()
        }''',
'''try {
            val cached = JSONObject(cache.readText(Charsets.UTF_8))
            if (isValidStorykSnapshot(cached)) return cached
            cache.delete()
            prefs.edit().remove("storyk_cloud_etag").apply()
        } catch (_: Exception) {
            cache.delete()
            prefs.edit().remove("storyk_cloud_etag").apply()
        }''')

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
ramadan_stems = [
"في رمضان تتعلّم الروح أن السكينة أقرب مما نظن",
"رمضان موعد سنوي لنراجع قلوبنا ونصلح ما أفسدته الأيام",
"حين يهلّ رمضان تتجدد في النفس رغبة صادقة في التغيير",
"أجمل ما في رمضان أن أبواب الخير تفتح أمام من يطرقها",
"في ليالي رمضان يصبح الدعاء حديث القلب الذي لا ينقطع",
"الصيام مدرسة للصبر، ورمضان فرصة لنتخرج منها بقلوب أنقى",
"رمضان يذكّرنا أن القرب من الله راحة لا تشبهها راحة",
"ما أجمل أن نستقبل رمضان بنية صادقة وقلب يسامح",
"في رمضان نتعلم أن العطاء لا ينقص صاحبه بل يزيده بركة",
"كل يوم من رمضان فرصة جديدة للتوبة والعمل الصالح",
"رمضان ليس موسماً للطعام، بل موسم لإحياء القلب والروح",
"حين نقرأ القرآن في رمضان نشعر أن للروح بيتاً تعود إليه",
"من أجمل مكاسب رمضان أن نخرج منه بعادة خير لا نتركها",
"رمضان يعلّمنا أن نملك رغباتنا ولا نتركها تملكنا",
"في رمضان تتقارب القلوب وتلين النفوس وتكثر أبواب الرحمة",
"يا رب اجعل رمضان محطة تغيير حقيقية في أخلاقنا وأعمالنا",
"الصائم يتعلم الصبر في الخفاء قبل أن يظهر أثره في العلن",
"رمضان فرصة لنمد أيدينا بالخير ونخفف عن المتعبين",
"حين يقترب المغرب في رمضان نتذكر نعمة الرزق وحلاوة الحمد",
"أجمل ختام لرمضان أن نبدأ بعده بطاعة ثابتة"
]
ramadan_tails = [
"ونستقبل أيامه بقلب مطمئن ونية لا تتبدل.",
"ونسأل الله قبول العمل ومغفرة التقصير.",
"ونجعل للقرآن نصيباً ثابتاً من يومنا.",
"ونذكر أن الرحمة تبدأ أيضاً بحسن معاملتنا للناس.",
"ونغتنم ساعاته قبل أن تمضي سريعاً.",
"ونتذكر أن الله يعلم صدق النوايا وخفايا القلوب.",
"ونجعل الدعاء باباً للأمل واليقين.",
"ونواسي من ضاقت بهم الحياة بما نستطيع.",
"ونحفظ ألسنتنا ونصون قلوبنا عن الأذى.",
"ونطلب من الله الثبات بعد انقضاء الشهر.",
"ونفرح بالطاعة أكثر من انشغالنا بالمظاهر.",
"ونجعل التسامح زاداً يرافقنا طوال العام.",
"ونحمد الله على نعمة بلوغ أيامه ولياليه.",
"ونستودع الله أحبابنا وبلادنا وأمنياتنا.",
"ونسأله أن يكتب لنا فيه الخير حيث كان."
]
friday_stems = [
"يوم الجمعة فرصة لتهدأ الروح وتعود إلى ذكر الله",
"في الجمعة نرفع دعواتنا ونحسن الظن برب كريم",
"للجمعة في القلب مكان لا تصفه الكلمات",
"حين يأتي يوم الجمعة نتذكر فضل الصلاة على النبي",
"جمعة جديدة تعني أملاً جديداً ورجاءً لا ينقطع",
"في هذا اليوم المبارك نترك للقلوب مساحة للسكينة",
"الجمعة تذكير جميل بأن أبواب الرحمة لا تُغلق",
"ما أجمل الجمعة حين تبدأ بالصلاة وتنتهي بدعاء صادق",
"في الجمعة نتذكر من سبقونا إلى رحمة الله بالدعاء",
"يوم الجمعة يجمع بين الذكر والرجاء وحسن التوكل",
"اللهم اجعل هذه الجمعة بداية فرج لكل قلب متعب",
"في صباح الجمعة نرجو من الله لطفاً يبدل أحوالنا",
"الجمعة فرصة لنصلح ما بيننا وبين الله وما بيننا وبين الناس",
"ما خاب قلب جعل رجاءه في الله في يوم الجمعة",
"في يوم الجمعة نكثر من الصلاة والسلام على رسول الله",
"اللهم اجعل جمعتنا عامرة بالخير والطمأنينة",
"جمعة مباركة تحمل معها أملاً بأن القادم أجمل بإذن الله",
"في الجمعة نتذكر أن الدعاء عبادة وأمل ويقين",
"اللهم اجعل هذا اليوم رحمة للأحياء ومغفرة للأموات",
"يوم الجمعة يعلّمنا أن نبدأ أسبوعنا بقلب أقرب إلى الله"
]
friday_tails = [
"وأكثروا من الصلاة والسلام على النبي.",
"ولا تنسوا أحبابكم من دعوة صادقة بظهر الغيب.",
"وارجوا من الله فرجاً قريباً ورزقاً طيباً.",
"واجعلوا لأهل السودان نصيباً من دعائكم بالأمن والسلام.",
"وارحموا من غابوا عن أعيننا وبقوا في قلوبنا.",
"واستودعوا الله ما أثقل صدوركم وما عجزت أيديكم عنه.",
"وأحسنوا الظن بالله مهما تأخر الفرج.",
"واجعلوا التسامح طريقاً إلى راحة القلب.",
"واسألوا الله الشفاء لكل مريض والرحمة لكل ميت.",
"ولا تجعلوا الدعاء آخر اهتمامات يومكم.",
"واذكروا الله كثيراً لعل قلوبكم تطمئن.",
"واجعلوا الخير عادة لا ترتبط بيوم واحد.",
"وادعوا لمن تحبون بما تتمنونه لأنفسكم.",
"وتفاءلوا بلطف الله الذي يأتي في الوقت الأجمل.",
"وصلوا أرحامكم وطيبوا خواطر من حولكم."
]
for cat,texts in items.items():
 known={x.get("text") for x in sts if x.get("cat")==cat}
 stems,tails=(ramadan_stems,ramadan_tails) if cat=="ramadan" else (friday_stems,friday_tails)
 for stem in stems:
  for tail in tails:
   candidate=stem+"، "+tail
   if candidate not in known and candidate not in texts: texts.append(candidate)
 next_id=max((x.get("id",-1) for x in sts if isinstance(x.get("id"),int)),default=-1)+1
 added=0
 for t in texts:
  if t not in known:
   sts.append({"id":next_id,"cat":cat,"text":t})
   known.add(t); next_id+=1; added+=1
 if len([x for x in sts if x.get("cat")==cat]) < 300:
  raise SystemExit(f"{cat} content incomplete: {len([x for x in sts if x.get('cat')==cat])} statuses")
# Repair any genuinely empty category before bundling/publishing content.
# Prefer semantically related existing content; only synthesize a short fallback
# when no related source category exists at all.
alias_sources = {
    "separation": ["longing", "sad"], "longing": ["separation", "sad"],
    "joy": ["success", "daily"], "dua": ["religion"], "faith": ["religion"],
    "morning": ["daily"], "pride": ["wisdom"], "society": ["sudan"],
    "sudan": ["society"], "poetry": ["wisdom"], "reproach": ["sad"],
    "fun": ["joy", "daily"], "ramadan": ["religion", "dua"],
    "friday": ["dua", "religion"],
}
def norm_cat(value):
    return {"pride": "wisdom", "faith": "religion", "morning": "daily"}.get(value, value)
for category in cats:
    cid = str(category.get("id", "")).strip()
    if not cid or cid == "mine":
        continue
    if any(norm_cat(str(item.get("cat", ""))) == norm_cat(cid) for item in sts):
        continue
    source_items = []
    for donor in alias_sources.get(cid, []) + ["religion", "daily", "wisdom"]:
        source_items = [item for item in sts if norm_cat(str(item.get("cat", ""))) == norm_cat(donor)]
        if source_items:
            break
    if source_items:
        for item in source_items[:8]:
            sts.append({"id": next_id, "cat": cid, "text": item.get("text", "").strip()})
            next_id += 1
    else:
        for value in [
            f"في قسم {category.get('name', cid)} نترك مساحة للكلمات التي تشبه إحساسنا وتعبّر عما في قلوبنا.",
            f"كل يوم فرصة جديدة لنختار من {category.get('name', cid)} ما يضيف إلى حياتنا معنى أجمل.",
            f"اجعل كلمات {category.get('name', cid)} تذكيراً بالأمل والهدوء وحسن الظن بالله.",
        ]:
            sts.append({"id": next_id, "cat": cid, "text": value})
            next_id += 1
    print(f"Filled empty category: {cid}")
dp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
# Keep the native asset validator aligned with the two additional first-class categories.
vp=Path("storyk_native/scripts/validate_assets.py")
vs=vp.read_text(encoding="utf-8")
vs=vs.replace("len(data['categories']) == 13", "len(data['categories']) == 15")
vs=vs.replace("Expected 13 content categories", "Expected 15 content categories")
vp.write_text(vs,encoding="utf-8")
print("Final home palette/title/scroll and Ramadan/Friday content patch applied.")
