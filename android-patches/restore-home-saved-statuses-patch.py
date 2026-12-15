from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

# Put the user's own saved/custom statuses on the home screen, immediately
# after the All Statuses shortcut and before Featured statuses.
heading = '''item {
                            Text(
                                "الحالات المميزة",'''
if s.count(heading) != 1:
    raise SystemExit(f"Expected one home featured heading, found {s.count(heading)}")

saved_card = '''item {
                            Card(
                                Modifier.fillMaxWidth().clickable {
                                    page = "statuses"
                                    selected = "mine"
                                    showFavorites = false
                                    query = ""
                                },
                                shape = RoundedCornerShape(18.dp),
                                colors = CardDefaults.cardColors(
                                    containerColor = if (darkMode) Color(0xFF263447) else Color(0xFFE8F0E9)
                                ),
                                elevation = CardDefaults.cardElevation(2.dp)
                            ) {
                                Row(
                                    Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp),
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Text("▣", fontSize = 25.sp, color = Mint)
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(
                                            "حالاتي المحفوظة",
                                            color = if (darkMode) Color.White else Ink,
                                            fontWeight = FontWeight.Bold,
                                            fontSize = 16.sp
                                        )
                                        Text(
                                            if (customStatuses.isEmpty()) "احفظ كتاباتك لتجدها هنا" else "${customStatuses.size} حالة من كتاباتك",
                                            color = Color.Gray,
                                            fontSize = 12.sp
                                        )
                                    }
                                    Text("←", color = Mint, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                        '''
s = s.replace(heading, saved_card + heading, 1)

# Remove the obsolete wording wherever it appears in the Favorites view.
if "حالاتك المفضلة" not in s:
    raise SystemExit("Expected obsolete Favorites heading was not found")
s = s.replace("حالاتك المفضلة", "المفضلة")

# Guard against accidental route regressions: custom statuses are filtered by cat=mine.
required = [
    'Text(\n                                            "حالاتي المحفوظة"',
    'selected = "mine"',
    'showFavorites = false',
    'customStatuses.size',
    'selected == "mine" && !showFavorites',
]
for token in required:
    if token not in s:
        raise SystemExit("Missing saved-status route/data binding: " + token)
if "حالاتك المفضلة" in s:
    raise SystemExit("Redundant Favorites heading still exists")

p.write_text(s, encoding="utf-8")
print("PASS: home saved-status shortcut restored and linked to custom statuses; redundant Favorites heading removed.")
