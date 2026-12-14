from pathlib import Path
import json

source = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
asset = json.loads(Path("storyk_native/app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

title = source.find('"الحالات المميزة"')
feed = source.find('items(visible, key = { it.id })')
assert title >= 0 and feed > title, "Featured title is not below the home category grid"
assert 'Text("تصفح المكتبة كاملة"' in source and 'page = "allstatuses"' in source, "Dedicated home all-statuses card is missing"
assert 'normalizedCategory(it.cat) == normalizedCategory(category.id)' in source, "Category counts are not normalized"
assert 'normalizedCategory(it.cat) == normalizedCategory(selected)' in source, "Category feed matching is not normalized"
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

print("PASS: featured section follows the home category grid")
print("PASS: dedicated home all-statuses card")
print("PASS: normalized category matching/counts")
print("PASS: green/gold home palette")
print(f"PASS: {len(categories)} non-empty categories; Ramadan and Friday each contain at least 300 statuses")
