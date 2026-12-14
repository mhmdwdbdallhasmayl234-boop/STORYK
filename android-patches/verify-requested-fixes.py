from pathlib import Path
import json

source = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
asset = json.loads(Path("storyk_native/app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

assert '"الحالات المميزة"' not in source, "Featured statuses section must be completely removed"
assert 'Text("تصفح المكتبة كاملة"' in source and 'page = "allstatuses"' in source, "Dedicated home all-statuses card is missing"
assert 'normalizedCategory(it.cat) == normalizedCategory(category.id)' in source, "Category counts are not normalized"
assert 'normalizedCategory(it.cat) == normalizedCategory(selected)' in source, "Category feed matching is not normalized"
assert 'RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth().clickable { selectedStatus = status }' in source, "Category cards do not match All statuses style"
assert 'Color(0xFF123B32)' in source and 'Color(0xFFD9B96E)' in source, "Green/gold home palette missing"

def norm(value):
    return {"pride": "wisdom", "faith": "religion", "morning": "daily"}.get(value, value)

categories = [c for c in asset.get("categories", []) if c.get("id") != "mine"]
statuses = asset.get("statuses", [])
empty = [c.get("id") for c in categories if not any(norm(str(s.get("cat", ""))) == norm(str(c.get("id", ""))) for s in statuses)]
assert not empty, "Empty categories remain in bundled data: " + ", ".join(empty)
assert any(c.get("id") == "ramadan" for c in categories), "Ramadan category missing"
assert any(c.get("id") == "friday" for c in categories), "Friday category missing"
assert sum(1 for s in statuses if s.get("cat") == "ramadan") >= 300, "Ramadan content below 300"
assert sum(1 for s in statuses if s.get("cat") == "friday") >= 300, "Friday content below 300"
for category_id in {str(x.get("cat", "")) for x in statuses}:
    values = [str(x.get("text", "")).strip() for x in statuses if str(x.get("cat", "")) == category_id]
    assert len(values) == len(set(values)), f"Exact duplicate statuses remain in {category_id}"

print("PASS: featured statuses section fully removed")
print("PASS: dedicated home all-statuses card")
print("PASS: normalized category matching/counts")
print("PASS: green/gold home palette")
print(f"PASS: {len(categories)} non-empty categories; Ramadan and Friday each contain at least 300 statuses")
