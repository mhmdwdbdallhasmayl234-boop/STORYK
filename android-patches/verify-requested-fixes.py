# Re-run verification after fixing JSON serialization in the content patch.
from pathlib import Path
import json

source = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
asset = json.loads(Path("storyk_native/app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

assert 'الحالات المميزة' not in source, "Featured statuses section must be removed from the home screen"
assert 'Text("تصفح المكتبة كاملة"' in source and 'page = "allstatuses"' in source, "Dedicated home all-statuses card is missing"
assert 'Text("← رجوع"' in source and 'page = "statuses"; selected = "all"' in source, "All statuses visible back button is missing"
assert 'LaunchedEffect(page, selected, showFavorites) { homeListState.scrollToItem(0) }' in source, "Category scroll reset is missing"
assert 'dailyStatus != null' in source, "Daily status feature was not restored"
assert 'normalizedCategory(it.cat) == normalizedCategory(category.id)' in source, "Category counts are not normalized"
assert 'normalizedCategory(it.cat) == normalizedCategory(selected)' in source, "Category feed matching is not normalized"
assert 'items(categoryCards.chunked(3))' in source and 'Modifier.weight(1f).heightIn(min = 118.dp).clickable' in source and 'page = if (isAll) "allstatuses" else "statuses"' in source, "Three-column category navigation is missing"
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

print("PASS: daily status feature retained; featured statuses section removed")
print("PASS: all statuses back control and scroll-to-top on category changes")
print("PASS: normalized category matching, home library shortcut, green/gold palette")
print(f"PASS: {len(categories)} categories; Ramadan and Friday each contain at least 300 statuses")
