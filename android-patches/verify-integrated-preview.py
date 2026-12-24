from pathlib import Path
import json

root = Path("storyk_native")
source_path = root / "app/src/main/java/com/storyk/app/MainActivity.kt"
asset_path = root / "app/src/main/assets/storyk_data.json"
source = source_path.read_text(encoding="utf-8")
data = json.loads(asset_path.read_text(encoding="utf-8"))

checks = {
    "single-scroll home branch": 'page == "statuses" && selected == "all" && !showFavorites && !showLibrary' in source and "LazyColumn(" in source,
    "one library entry on home": source.count('Text("تصفح المكتبة كاملة"') == 1,
    "featured section exactly once": source.count('Text("الحالات المميزة"') == 1,
    "12 featured cards": '.take(12)' in source,
    "daily status retained": "dailyStatus != null" in source,
    "studio screen retained": "استوديو التصميم" in source,
    "studio image save retained": "saveStoryImage(" in source,
    "copy/favorite/share controls": all(x in source for x in ["تم نسخ الحالة", "المفضلة", "مشاركة الحالة"]),
    "native Android package": "package com.storyk.app" in source,
}
failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("PASS: " if ok else "FAIL: ") + name)
categories = data.get("categories", [])
statuses = data.get("statuses", [])
assert len(categories) >= 13, f"Expected >=13 categories, found {len(categories)}"
assert len(statuses) >= 4000, f"Expected >=4000 statuses, found {len(statuses)}"
def norm(value):
    return {"pride":"wisdom", "faith":"religion", "morning":"daily"}.get(value, value)
empty = [c.get("id") for c in categories if not any(norm(str(s.get("cat",""))) == norm(str(c.get("id",""))) for s in statuses)]
assert not empty, "Empty categories: " + ", ".join(map(str, empty))
assert not failed, "Integrated UI checks failed: " + ", ".join(failed)
print(f"PASS: content integrity ({len(categories)} categories, {len(statuses)} statuses; no empty categories)")
