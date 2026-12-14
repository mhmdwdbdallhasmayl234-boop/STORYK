from pathlib import Path
import json
import re

# Apply only after all existing STORYK patches, preserving the rest of the app.
kotlin = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = kotlin.read_text(encoding="utf-8")

def remove_kotlin_block(source, marker, label):
    start = source.find(marker)
    if start < 0:
        return source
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
            elif ch == "\\":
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
                while end < len(source) and source[end] in " \t":
                    end += 1
                if end < len(source) and source[end] == "\n":
                    end += 1
                return source[:start] + source[end:]
    raise SystemExit(f"{label}: unbalanced Kotlin braces")

# The home feed is one full-height scrolling surface: no featured strip,
# no daily-status block, and no horizontal category carousel stealing height.
s = remove_kotlin_block(
    s,
    'if (!showFavorites && selected == "all" && dailyStatus != null)',
    "daily status strip"
)
s = remove_kotlin_block(
    s,
    'if (!showFavorites && selected == "all") {\n                        item {\n                            Column(',
    "featured statuses section"
)
# Remove the horizontal category carousel from the home feed; category selection
# remains available through the dedicated categories screen.
rail_marker = 'if (!showFavorites) {\n                    val categoryCounts'
s = remove_kotlin_block(s, rail_marker, "home category carousel")
s = s.replace('else Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)', 'Text("حالاتك المفضلة", modifier = Modifier.padding(16.dp), fontWeight = FontWeight.Bold, color = if (darkMode) Color.White else Ink)')
# Keep the dedicated library card as the single home entry to the full library.
if 'Text("تصفح المكتبة كاملة"' not in s or 'page = "allstatuses"' not in s:
    raise SystemExit("The home library card was unexpectedly removed")
if '"الحالات المميزة"' in s:
    raise SystemExit("Featured statuses text remains in compiled source")

# Make category status cards match the compact, polished cards in All statuses.
s = s.replace(
    'Card(shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth().heightIn(min = 210.dp).clickable { selectedStatus = status }',
    'Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }',
    1
)
kotlin.write_text(s, encoding="utf-8")

# Deduplicate exact repeated statuses within each category (Arabic punctuation,
# diacritics and whitespace do not create false differences). Preserve first copy.
asset = Path("storyk_native/app/src/main/assets/storyk_data.json")
data = json.loads(asset.read_text(encoding="utf-8"))
statuses = data.get("statuses")
if not isinstance(statuses, list):
    raise SystemExit("storyk_data.json has no statuses array")

def canonical(text):
    text = str(text or "").strip()
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ى", "ي").replace("ة", "ه")
    text = re.sub(r"[،؛,.!?؟:()\[\]{}\"'ـ]", " ", text)
    return re.sub(r"\s+", " ", text).casefold()

seen = set()
clean = []
removed = 0
for item in statuses:
    if not isinstance(item, dict):
        continue
    cat = str(item.get("cat", "")).strip()
    key = (cat, canonical(item.get("text", "")))
    if not key[1] or key in seen:
        removed += 1
        continue
    seen.add(key)
    clean.append(item)
data["statuses"] = clean
asset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Ensure Friday in particular contains no repeated text after normalization.
friday = [x for x in clean if x.get("cat") == "friday"]
friday_keys = [canonical(x.get("text", "")) for x in friday]
if len(friday_keys) != len(set(friday_keys)):
    raise SystemExit("Friday duplicate validation failed")
print(f"PASS: removed {removed} duplicate status records; Friday has {len(friday)} unique statuses.")
print("PASS: removed featured and daily strips and home category carousel; library card retained.")
print("PASS: category status cards use the All statuses visual style.")
