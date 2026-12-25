from pathlib import Path
import json

root=Path("storyk_native")
source=(root/"app/src/main/java/com/storyk/app/MainActivity.kt").read_text(encoding="utf-8")
data=json.loads((root/"app/src/main/assets/storyk_data.json").read_text(encoding="utf-8"))

home_start=source.find('if (page == "statuses")')
search_at=source.find('ابحث عن كلمة أو حالة...', home_start)
studio_at=source.find('Text("استوديو التصميم"', home_start)
writer_at=source.find('Text("اكتب لي"', home_start)
checks={
 "violet home surface": "Color(0xFFF5F0FA)" in source and "Color(0xFFE9DFF3)" in source,
 "gold accent": "Color(0xFFB58A3A)" in source,
 "studio and writer shortcuts are on home before search": home_start >= 0 and home_start < studio_at < search_at and home_start < writer_at < search_at,
 "independent studio screen and PNG save": 'page == "designs"' in source and "saveStoryImage(" in source,
 "five bottom navigation items": source.count("NavigationBarItem(") == 5,
 "daily status": "dailyStatus != null" in source,
 "native package": "package com.storyk.app" in source,
 "copy/favorite/share actions": all(x in source for x in ["تم نسخ الحالة","المفضلة","مشاركة الحالة"]),
}
for label,ok in checks.items():
 print(("PASS: " if ok else "FAIL: ")+label)
failed=[k for k,v in checks.items() if not v]
assert not failed, "Preview checks failed: "+", ".join(failed)
assert len(data.get("categories",[]))>=13, "Original category library unexpectedly incomplete"
assert len(data.get("statuses",[]))>=4000, "Original status library unexpectedly incomplete"
print(f"PASS: bundled library retained ({len(data['categories'])} categories, {len(data['statuses'])} statuses)")
