from pathlib import Path

p = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
s = p.read_text(encoding="utf-8")

context_anchor = '    val context = LocalContext.current\n'
state = '''    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try {
            val stored = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs", "[]") ?: "[]")
            for (i in 0 until stored.length()) stored.optString(i).takeIf { it.isNotBlank() }?.let { list.add(it) }
        } catch (_: Exception) {}
    } }
'''
if "val savedDesigns = remember" not in s:
    if context_anchor not in s: raise SystemExit("Context state anchor missing")
    s = s.replace(context_anchor, context_anchor + state, 1)

gallery_button = '                    Button(onClick = { if (studioText.isNotBlank()) saveStoryImage(context, studioText.trim(), studioImageUri, studioBackground, studioTextColor, studioFontScale) else Toast.makeText(context, "اكتب النص أولاً", Toast.LENGTH_SHORT).show() }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("💾 حفظ التصميم في معرض الهاتف") }'
internal_button = gallery_button + '''
                    OutlinedButton(onClick = {
                        val value = studioText.trim()
                        if (value.isBlank()) Toast.makeText(context, "اكتب نص التصميم أولاً", Toast.LENGTH_SHORT).show()
                        else if (savedDesigns.contains(value)) Toast.makeText(context, "هذا التصميم محفوظ بالفعل", Toast.LENGTH_SHORT).show()
                        else {
                            savedDesigns.add(0, value)
                            while (savedDesigns.size > 100) savedDesigns.removeAt(savedDesigns.lastIndex)
                            val array = org.json.JSONArray()
                            savedDesigns.forEach { array.put(it) }
                            context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).edit().putString("saved_designs", array.toString()).apply()
                            Toast.makeText(context, "تم حفظ التصميم داخل استوريك", Toast.LENGTH_SHORT).show()
                        }
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("📚 حفظ داخل استوريك") }
                    if (savedDesigns.isNotEmpty()) {
                        Text("تصاميمي المحفوظة", modifier = Modifier.padding(start = 16.dp, top = 8.dp), color = if (darkMode) Color.White else Ink, fontWeight = FontWeight.SemiBold)
                        LazyRow(contentPadding = PaddingValues(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            items(savedDesigns) { saved -> AssistChip(onClick = { studioText = saved }, label = { Text(saved.take(28) + if (saved.length > 28) "…" else "") }) }
                        }
                    }'''
if gallery_button in s:
    s = s.replace(gallery_button, internal_button, 1)
elif "📚 حفظ داخل استوريك" not in s:
    raise SystemExit("Gallery save button anchor missing")

p.write_text(s, encoding="utf-8")
print("Persistent in-app saved designs added.")
