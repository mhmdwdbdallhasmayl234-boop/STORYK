from pathlib import Path
import json

root = Path("storyk_native")
source = (root / "app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
data = json.loads((root / "app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

checks = {
    "violet and gold palette": "Color(0xFF70428B)" in source and "Color(0xFFD6AD63)" in source,
    "single scrolling home": "LazyColumn(" in source and "الحالات اليومية" in source,
    "brand and Sudanese hero": "كل حالة بتحكي حكاية" in source and "حكايات من روح السودان" in source,
    "studio and local writer shortcuts": "استوديو التصميم" in source and "مساعد الكتابة المحلي" in source,
    "featured photo cards": "الحالات المميزة" in source and "photos.take(10)" in source,
    "category cards": "تصفّح الأقسام" in source,
    "saved designs gallery": 'page == "saved_designs"' in source and "saved_design_texts" in source,
    "native studio PNG export": 'page == "designs"' in source and "saveStoryImage(" in source,
    "five bottom navigation items": source.count("NavigationBarItem(") == 5,
    "daily status and actions": "dailyStatus != null" in source and "تم نسخ الحالة" in source and "مشاركة الحالة" in source,
    "native package": "package com.storyk.app" in source,
}
for label, ok in checks.items():
    print(("PASS: " if ok else "FAIL: ") + label)
failed = [label for label, ok in checks.items() if not ok]
assert not failed, "Preview checks failed: " + ", ".join(failed)
assert len(data.get("categories", [])) >= 13, "Original category library unexpectedly incomplete"
assert len(data.get("statuses", [])) >= 4000, "Original status library unexpectedly incomplete"
assert len(data.get("photoStatuses", [])) >= 1000, "Original photo/design library unexpectedly incomplete"
print(f"PASS: original library retained ({len(data['categories'])} categories, {len(data['statuses'])} statuses, {len(data['photoStatuses'])} photo/design items)")
