from pathlib import Path
import json
import re

kotlin = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = kotlin.read_text(encoding="utf-8")

# The final-completion patch may already have detached this branch. Remove it
# only when it is still a standalone else between the category header and feed.
header_marker = 'if (selected != "all" && !showFavorites) { Row('
header_pos = s.find(header_marker)
if header_pos < 0:
    raise SystemExit("Category header marker not found")
visible_pos = s.find("if (visible.isEmpty())", header_pos)
if visible_pos < 0:
    raise SystemExit("Visible-status feed condition not found after category header")
region = s[header_pos:visible_pos]
standalone_else = re.search(r"(?m)^[ \t]*else[ \t]*$", region)
if standalone_else:
    region = region[:standalone_else.start()] + region[standalone_else.end():]
    s = s[:header_pos] + region + s[visible_pos:]
# Whether it was already fixed or fixed here, ensure there is no standalone
# else connecting the category heading to the visible-status condition.
if re.search(r"(?m)^[ \t]*else[ \t]*$", region):
    raise SystemExit("Category header remains chained to the status feed")
if "if (visible.isEmpty())" not in s[header_pos:]:
    raise SystemExit("Status feed condition was lost during category repair")

# The dedicated all-statuses page must have an explicit return control.
all_page_marker = '} else if (page == "allstatuses") {\n                    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp)) {'
if all_page_marker not in s:
    raise SystemExit("All statuses page marker not found")
if 'Text("← رجوع"' not in s:
    s = s.replace(
        all_page_marker,
        all_page_marker + '\n                        TextButton(onClick = { page = "statuses"; selected = "all"; showFavorites = false; query = "" }) { Text("← رجوع", color = Mint, fontWeight = FontWeight.Bold) }',
        1
    )

# Reset the shared status list whenever a category or page is opened.
scroll_state_marker = 'val homeCoroutineScope = rememberCoroutineScope()'
if scroll_state_marker not in s:
    raise SystemExit("Home scroll coroutine state marker not found")
if 'LaunchedEffect(page, selected, showFavorites) { homeListState.scrollToItem(0) }' not in s:
    s = s.replace(scroll_state_marker, scroll_state_marker + '\n    LaunchedEffect(page, selected, showFavorites) { homeListState.scrollToItem(0) }', 1)

# Keep the featured-status section on the home screen, after the single
# existing All statuses shortcut. Remove only the category-grid rows from the
# home LazyColumn; category navigation remains available on its own page.
grid_marker = "items(categoryCards.chunked(3)) {"
grid_pos = s.find(grid_marker)
if grid_pos < 0:
    raise SystemExit("Home category grid marker not found")
open_brace = s.find("{", grid_pos)
depth = 0
close_brace = -1
for i in range(open_brace, len(s)):
    if s[i] == "{":
        depth += 1
    elif s[i] == "}":
        depth -= 1
        if depth == 0:
            close_brace = i + 1
            break
if close_brace < 0:
    raise SystemExit("Could not isolate home category grid")
# Remove the LazyColumn item call only, preserving category-page code.
line_start = s.rfind("\n", 0, grid_pos) + 1
line_end = s.find("\n", close_brace)
if line_end < 0:
    line_end = close_brace
s = s[:line_start] + s[line_end + (1 if line_end < len(s) else 0):]
if "items(categoryCards.chunked(3))" in s:
    raise SystemExit("Home category grid was not fully removed")
if '"الحالات المميزة"' not in s:
    raise SystemExit("Featured statuses section missing from home after category removal")
if 'Text("تصفح المكتبة كاملة"' not in s or 'page = "allstatuses"' not in s:
    raise SystemExit("Existing single all-statuses shortcut missing")
# Slightly compact the daily-status card without changing its design.
daily_marker = 'if (!showFavorites && selected == "all" && dailyStatus != null)'
daily_pos = s.find(daily_marker)
if daily_pos < 0:
    raise SystemExit("Daily status card marker not found")
daily_end = s.find('items(visible, key = { it.id })', daily_pos)
if daily_end < 0:
    raise SystemExit("Could not locate end of home header area")
daily_block = s[daily_pos:daily_end]
daily_block = daily_block.replace(".padding(16.dp)", ".padding(13.dp)", 1)
s = s[:daily_pos] + daily_block + s[daily_end:]

# Keep the version shown in Settings synchronized with the release configuration.
s, label_count = re.subn(r'الإصدار [0-9]+\.[0-9]+\.[0-9]+ · STORYK Android',
                         'الإصدار 1.0.7 · STORYK Android', s, count=1)
if label_count != 1:
    raise SystemExit("Settings version label was not found exactly once")
kotlin.write_text(s, encoding="utf-8")

gradle = Path("storyk_native/app/build.gradle.kts")
g = gradle.read_text(encoding="utf-8")
g, code_count = re.subn(r"versionCode\s*=\s*\d+", "versionCode = 8", g, count=1)
g, name_count = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "1.0.7"', g, count=1)
if code_count != 1 or name_count != 1:
    raise SystemExit("Could not set Android versionCode/versionName")
gradle.write_text(g, encoding="utf-8")

# Remove exact duplicate text records within the same category, preserving order.
asset = Path("storyk_native/app/src/main/assets/storyk_data.json")
data = json.loads(asset.read_text(encoding="utf-8"))
statuses = data.get("statuses")
if not isinstance(statuses, list):
    raise SystemExit("storyk_data.json has no statuses array")

def canonical(value):
    value = str(value or "").strip()
    value = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", value)
    value = value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    value = value.replace("ى", "ي").replace("ة", "ه")
    value = re.sub(r"""[،؛,.!?؟:()\[\]{}"'ـ]""", " ", value)
    return re.sub(r"\s+", " ", value).casefold()

seen = set()
clean = []
removed_duplicates = 0
for item in statuses:
    if not isinstance(item, dict):
        continue
    category = str(item.get("cat", "")).strip()
    text = canonical(item.get("text", ""))
    key = (category, text)
    if not text or key in seen:
        removed_duplicates += 1
        continue
    seen.add(key)
    clean.append(item)

data["statuses"] = clean
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

friday_keys = [canonical(x.get("text", "")) for x in clean if x.get("cat") == "friday"]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday statuses still contain duplicates")

print(f"PASS: category feed independent; removed {removed_duplicates} duplicate statuses.")
print(f"PASS: Android release version is 1.0.7 (versionCode 8); Friday statuses unique: {len(friday_keys)}.")
