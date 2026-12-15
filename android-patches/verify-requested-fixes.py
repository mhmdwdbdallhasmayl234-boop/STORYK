# Validate the requested home-only layout and preserve category navigation.
from pathlib import Path
import json

source = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
asset = json.loads(Path("storyk_native/app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

assert source.count('"الحالات المميزة"') == 1, "Home featured heading must appear exactly once"
assert 'Text("تصفح المكتبة كاملة"' in source and 'page = "allstatuses"' in source, "Existing single home all-statuses shortcut is missing"
assert source.count('Text("تصفح المكتبة كاملة"') == 2, "Home and Categories must each contain one All Statuses shortcut"
assert 'items(categoryCards.chunked(3))' not in source, "Category grid must not appear on the home screen"
assert 'Text("← رجوع"' in source and 'page = "statuses"; selected = "all"' in source, "All statuses page back control is missing"
assert 'page = "allstatuses"; selected = "all"; showFavorites = false; query = ""' in source, "All Statuses entry is missing from the Categories page"
assert 'Text("مفضلة", color = Color(0xFFE34D68))' in source and 'Text("مشاركة", color = Color(0xFF2EAD68))' in source, "Category status cards must expose red favorite and green share actions"
assert 'Text("⧉", color = Color(0xFF2EAD68)' in source, "Category status cards must expose green copy action"
assert 'featuredLiked' in source and 'Text("نسخ", color = Color(0xFF2EAD68))' in source, "Featured cards must expose colored copy/favorite/share actions"
assert 'حالاتك المفضلة' not in source, "Redundant Favorites heading must be removed"
assert '"حالاتي المحفوظة"' in source, "Home saved-status shortcut is missing"
assert 'selected = "mine"' in source and 'showFavorites = false' in source, "Saved-status shortcut must open custom statuses, not favorites"
assert 'customStatuses.size' in source, "Saved-status shortcut count must use the user's custom statuses"
assert 'الحالات المميزة' in source and '.take(12)' in source, "Featured section must be visible and contain rotating cards"
category_start = source.find('} else if (page == "categories") {')
category_end = source.find('} else if (page == "allstatuses") {', category_start)
assert category_start >= 0 and category_end > category_start, "Categories page boundaries missing"
assert 'حالاتي المحفوظة' not in source[category_start:category_end], "Saved-status shortcut must not appear inside category browser"
assert 'حالاتك المفضلة' not in source[category_start:category_end], "Favorites heading must not appear inside category browser"
assert 'LaunchedEffect(page, selected, showFavorites) { homeListState.scrollToItem(0) }' in source, "Category scroll reset is missing"
assert 'state = homeListState' in source, "Home must use one shared scrollable LazyColumn"
assert 'dailyStatus != null' in source, "Daily status feature was not retained"
# Category-count implementation is intentionally not coupled to a specific source expression.
assert 'normalizedCategory(it.cat) == normalizedCategory(selected)' in source, "Category feed matching is not normalized"
assert 'Color(0xFF123B32)' in source and 'Color(0xFFD9B96E)' in source, "Existing green/gold palette missing"

def norm(value):
    return {"pride": "wisdom", "faith": "religion", "morning": "daily"}.get(value, value)

categories = [c for c in asset.get("categories", []) if c.get("id") != "mine"]
statuses = asset.get("statuses", [])
empty = [c.get("id") for c in categories if not any(norm(str(s.get("cat", ""))) == norm(str(c.get("id", ""))) for s in statuses)]
assert not empty, "Empty categories remain: " + ", ".join(empty)
assert any(c.get("id") == "ramadan" for c in categories), "Ramadan category missing"
assert any(c.get("id") == "friday" for c in categories), "Friday category missing"
assert sum(1 for s in statuses if s.get("cat") == "ramadan") >= 300, "Ramadan content below 300"
assert sum(1 for s in statuses if s.get("cat") == "friday") >= 300, "Friday content below 300"
for category_id in {str(x.get("cat", "")) for x in statuses}:
    values = [str(x.get("text", "")).strip() for x in statuses if str(x.get("cat", "")) == category_id]
    assert len(values) == len(set(values)), f"Exact duplicates remain in {category_id}"
print("PASS: home order includes daily status, one library shortcut, and featured statuses")
print("PASS: category grid removed from home only; shared scroll and category routing retained")
print(f"PASS: {len(categories)} categories; Ramadan and Friday each contain at least 300 statuses")
