from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

old_click = 'page = "statuses"; selected = "all"; showFavorites = true; query = ""'
new_click = 'page = "statuses"; selected = "mine"; showFavorites = false; query = ""'
if old_click not in s:
    raise SystemExit("Saved-statuses card click target not found")
s = s.replace(old_click, new_click, 1)

old_count = 'Text("${favorites.size} حالة محفوظة", color = Color.Gray, fontSize = 12.sp)'
new_count = 'Text("${customStatuses.size} حالة محفوظة", color = Color.Gray, fontSize = 12.sp)'
if old_count not in s:
    raise SystemExit("Saved-statuses count target not found")
s = s.replace(old_count, new_count, 1)

old_title = '"statuses" -> if (selected != "all" && !showFavorites) categories.firstOrNull { it.id == selected }?.name ?: "حالات تعبّر عنك" else "حالات تعبّر عنك"'
new_title = '"statuses" -> if (selected == "mine" && !showFavorites) "حالاتي المحفوظة" else if (selected != "all" && !showFavorites) categories.firstOrNull { it.id == selected }?.name ?: "حالات تعبّر عنك" else "حالات تعبّر عنك"'
if old_title not in s:
    raise SystemExit("Statuses top-bar title target not found")
s = s.replace(old_title, new_title, 1)

old_section_title = 'Text(categories.firstOrNull { it.id == selected }?.name ?: "القسم", color = Color.White, fontSize = 19.sp, fontWeight = FontWeight.Bold)'
new_section_title = 'Text(if (selected == "mine") "حالاتي المحفوظة" else categories.firstOrNull { it.id == selected }?.name ?: "القسم", color = Color.White, fontSize = 19.sp, fontWeight = FontWeight.Bold)'
if old_section_title not in s:
    raise SystemExit("Selected-category heading target not found")
s = s.replace(old_section_title, new_section_title, 1)

old_empty = 'Text(if (showFavorites && favorites.isEmpty()) "ما أضفت حالات للمفضلة لسه" else "ما لقينا حالات مطابقة لبحثك", color = Color.Gray)'
new_empty = 'Text(if (selected == "mine" && customStatuses.isEmpty()) "لسه ما أضفت حالات خاصة بك" else if (showFavorites && favorites.isEmpty()) "ما أضفت حالات للمفضلة لسه" else "ما لقينا حالات مطابقة لبحثك", color = Color.Gray)'
if old_empty not in s:
    raise SystemExit("Empty-state message target not found")
s = s.replace(old_empty, new_empty, 1)

p.write_text(s, encoding="utf-8")
print("PASS: saved statuses now open the user's own custom statuses (cat=mine), not favorites; count and headings updated.")
