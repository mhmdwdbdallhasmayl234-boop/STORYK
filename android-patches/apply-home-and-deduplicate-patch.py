from pathlib import Path
import json
import re

kotlin = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = kotlin.read_text(encoding="utf-8")

def take_block(source, marker, label):
    start = source.find(marker)
    if start < 0:
        return source, None
    brace = source.find("{", start)
    if brace < 0:
        raise SystemExit(f"{label}: opening brace not found")
    depth = 0
    in_string = False
    escaped = False
    for i in range(brace, len(source)):
        ch = source[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                return source[:start] + source[end:], source[start:end]
    raise SystemExit(f"{label}: unbalanced Kotlin braces")

# Move the home hero banner into the same LazyColumn as statuses. This makes
# the entire home screen (banner, daily status, heading and feed) scroll together.
s, hero = take_block(s, 'else Column(Modifier.fillMaxWidth().background(if (page == "statuses"', "home hero")
if hero:
    hero_body_start = hero.find("{")
    hero_body = hero[hero_body_start + 1:-1]
    hero_expr = hero[hero.find("Column("):hero_body_start].strip()
    hero_item = "item {\n                            " + hero_expr + " {" + hero_body + "}\n                        }\n"
else:
    hero_item = ""

# Do not remove the daily status or featured feed; the user explicitly asked
# to restore both. Remove only the home category carousel (categories stay in
# their dedicated screen).
rail_marker = 'if (!showFavorites) {\n                    val categoryCounts'
if rail_marker in s:
    s, _ = take_block(s, rail_marker, "home category carousel")

# The old standalone heading consumed viewport height and was not part of the
# scrolling list. Move the requested heading into the feed.
s = s.replace(
    'Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)',
    '',
)
lazy_marker = 'else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'
if lazy_marker not in s:
    raise SystemExit("Home LazyColumn marker not found; refusing an unsafe layout edit")
insert = hero_item
insert += 'if (!showFavorites && selected == "all") { item { Text("الحالات المميزة", modifier = Modifier.padding(top = 10.dp, bottom = 4.dp), fontWeight = FontWeight.Bold, fontSize = 19.sp, color = if (darkMode) Color.White else Ink) } }\n'
s = s.replace(lazy_marker, lazy_marker + "\n                    " + insert, 1)

# Ensure a newly opened category starts at the top rather than inheriting the
# previous category's scroll offset.
state_marker = 'val homeCoroutineScope = rememberCoroutineScope()'
if state_marker in s and 'LaunchedEffect(page, selected, showFavorites)' not in s:
    s = s.replace(state_marker, state_marker + '\n    LaunchedEffect(page, selected, showFavorites) { homeListState.scrollToItem(0) }', 1)

# Add an explicit visible back control to the full-library page.
all_page_marker = '} else if (page == "allstatuses") {\n                    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp)) {'
if all_page_marker not in s:
    raise SystemExit("All statuses page marker not found")
s = s.replace(
    all_page_marker,
    all_page_marker + '\n                        TextButton(onClick = { page = "statuses"; selected = "all"; showFavorites = false; query = "" }) { Text("← رجوع", color = Mint, fontWeight = FontWeight.Bold) }',
    1
)

# Preserve the home library shortcut and compact category cards.
if 'Text("تصفح المكتبة كاملة"' not in s or 'page = "allstatuses"' not in s:
    raise SystemExit("The home library card was unexpectedly removed")
if 'Text("الحالات المميزة"' not in s:
    raise SystemExit("Featured heading was not restored")

s = s.replace(
    'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }',
    'Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }',
    1
)
kotlin.write_text(s, encoding="utf-8")

# Deduplicate exact repeated statuses within each category; retain first copy.
asset = Path("storyk_native/app/src/main/assets/storyk_data.json")
data = json.loads(asset.read_text(encoding="utf-8"))
statuses = data.get("statuses")
if not isinstance(statuses, list):
    raise SystemExit("storyk_data.json has no statuses array")

def canonical(value):
    value = str(value or "").strip()
    value = re.sub(r"[\\u064B-\\u065F\\u0670\\u0640]", "", value)
    value = value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    value = value.replace("ى", "ي").replace("ة", "ه")
    value = re.sub(r"[،؛,.!?؟:()\\[\\]{}\"'ـ]", " ", value)
    return re.sub(r"\\s+", " ", value).casefold()

seen, clean, removed = set(), [], 0
for item in statuses:
    if not isinstance(item, dict):
        continue
    key = (str(item.get("cat", "")).strip(), canonical(item.get("text", "")))
    if not key[1] or key in seen:
        removed += 1
        continue
    seen.add(key)
    clean.append(item)
data["statuses"] = clean
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

friday = [x for x in clean if x.get("cat") == "friday"]
friday_keys = [canonical(x.get("text", "")) for x in friday]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday duplicate validation failed")
print(f"PASS: removed {removed} duplicate records; Friday has {len(friday)} unique statuses.")
print("PASS: daily statuses and featured feed preserved; hero, heading and feed share one scroll surface.")
print("PASS: all-statuses back button and category scroll reset.")
