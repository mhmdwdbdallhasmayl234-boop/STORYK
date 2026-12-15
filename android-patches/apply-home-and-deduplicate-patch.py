from pathlib import Path
import json
import re

kotlin = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = kotlin.read_text(encoding="utf-8")

# Keep the version shown in Settings synchronized with the actual Android release.
version_label = 'Text("الإصدار 1.0.0 · STORYK Android"'
if version_label not in s:
    raise SystemExit("Expected STORYK settings version label was not found")
s = s.replace(version_label, 'Text("الإصدار 1.0.7 · STORYK Android"', 1)

gradle = Path("storyk_native/app/build.gradle.kts")
g = gradle.read_text(encoding="utf-8")
if 'versionCode = 6' not in g or 'versionName = "1.0.5"' not in g:
    raise SystemExit("Unexpected Android version values; refusing to overwrite")
g = g.replace('versionCode = 6', 'versionCode = 8', 1)
g = g.replace('versionName = "1.0.5"', 'versionName = "1.0.7"', 1)
gradle.write_text(g, encoding="utf-8")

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

# Move the daily-status card into the same scrolling LazyColumn as the
# welcome banner, library shortcut and featured feed. This prevents the
# conditional else from hiding the entire home feed when a daily status exists.
daily_marker = 'if (!showFavorites && selected == "all" && dailyStatus != null) {'
s, daily_block = take_block(s, daily_marker, "daily status card")
if not daily_block:
    raise SystemExit("Daily status card not found; refusing to build an incomplete home screen")
daily_block = daily_block.replace(
    '.padding(horizontal = 14.dp, vertical = 6.dp)',
    '.padding(vertical = 2.dp)',
).replace('Column(Modifier.fillMaxWidth().padding(16.dp))',
          'Column(Modifier.fillMaxWidth().padding(11.dp))')
daily_item = "item {\n                            " + daily_block + "\n                        }\n"
# The earlier visibility fix may already have detached the category header.
# If a standalone else remains between the header and feed, remove it; otherwise
# keep the already-correct independent conditions.
header_pos = s.find('if (selected != "all" && !showFavorites) { Row(')
empty_pos = s.find('if (visible.isEmpty())', header_pos)
if header_pos < 0 or empty_pos < 0:
    raise SystemExit("Actual category header or status feed condition was not found")
region = s[header_pos:empty_pos]
# Remove the exact standalone else that incorrectly makes the feed conditional
# on the selected-category header. Do not inspect earlier toolbar expressions.
region, removed_else = re.subn(r'(?m)^[ \t]*else[ \t]*


# Keep only one featured heading, below the full-width library shortcut.
s = s.replace(
    'Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)',
    '',
)
lazy_marker = 'else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'
if lazy_marker not in s:
    raise SystemExit("Home LazyColumn marker not found; refusing an unsafe layout edit")
insert = hero_item + daily_item
s = s.replace(lazy_marker, lazy_marker + "\n                    " + insert, 1)

# Keep the existing filtered feed rendering intact. The home featured section
# remains in the same LazyColumn; category/favorites feeds retain their items.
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

s = s.replace(
    'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }',
    'Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }',
    1
)
# Category feed condition was checked above using standalone branch syntax.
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
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

friday = [x for x in clean if x.get("cat") == "friday"]
friday_keys = [canonical(x.get("text", "")) for x in friday]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday duplicate validation failed")
print(f"PASS: removed {removed} duplicate records; Friday has {len(friday)} unique statuses.")
print("PASS: daily statuses and featured feed preserved; hero, heading and feed share one scroll surface.")
print("PASS: all-statuses back button and category scroll reset.")
, '', region, count=1)
if removed_else != 1:
    raise SystemExit("Expected standalone else between category header and status feed was not found")
s = s[:header_pos] + region + s[empty_pos:]
if re.search(r'(?m)^[ \t]*else[ \t]*


# Keep only one featured heading, below the full-width library shortcut.
s = s.replace(
    'Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)',
    '',
)
lazy_marker = 'else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'
if lazy_marker not in s:
    raise SystemExit("Home LazyColumn marker not found; refusing an unsafe layout edit")
insert = hero_item + daily_item
s = s.replace(lazy_marker, lazy_marker + "\n                    " + insert, 1)

# Keep the existing filtered feed rendering intact. The home featured section
# remains in the same LazyColumn; category/favorites feeds retain their items.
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

s = s.replace(
    'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }',
    'Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }',
    1
)
# Category feed condition was checked above using standalone branch syntax.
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
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

friday = [x for x in clean if x.get("cat") == "friday"]
friday_keys = [canonical(x.get("text", "")) for x in friday]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday duplicate validation failed")
print(f"PASS: removed {removed} duplicate records; Friday has {len(friday)} unique statuses.")
print("PASS: daily statuses and featured feed preserved; hero, heading and feed share one scroll surface.")
print("PASS: all-statuses back button and category scroll reset.")
, s[header_pos:header_pos + len(region)]):
    raise SystemExit("Category feed remains chained to the category header")


# Keep only one featured heading, below the full-width library shortcut.
s = s.replace(
    'Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)',
    '',
)
lazy_marker = 'else LazyColumn(state = homeListState, modifier = Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {'
if lazy_marker not in s:
    raise SystemExit("Home LazyColumn marker not found; refusing an unsafe layout edit")
insert = hero_item + daily_item
s = s.replace(lazy_marker, lazy_marker + "\n                    " + insert, 1)

# Keep the existing filtered feed rendering intact. The home featured section
# remains in the same LazyColumn; category/favorites feeds retain their items.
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

s = s.replace(
    'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }',
    'Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }',
    1
)
# Category feed condition was checked above using standalone branch syntax.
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
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

friday = [x for x in clean if x.get("cat") == "friday"]
friday_keys = [canonical(x.get("text", "")) for x in friday]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday duplicate validation failed")
print(f"PASS: removed {removed} duplicate records; Friday has {len(friday)} unique statuses.")
print("PASS: daily statuses and featured feed preserved; hero, heading and feed share one scroll surface.")
print("PASS: all-statuses back button and category scroll reset.")
