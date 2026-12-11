from pathlib import Path
p = Path('storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt')
s = p.read_text(encoding='utf-8')

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'{label}: expected 1 match, found {n}')
    s = s.replace(old, new, 1)

replace_once(
    'val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri -> studioImageUri = uri }',
    '''val context = LocalContext.current
    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try { context.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) } catch (_: Exception) {}
            studioImageUri = uri
        }
    }''',
    'persistent design image picker'
)
replace_once('imagePicker.launch("image/*")', 'imagePicker.launch(arrayOf("image/*"))', 'open document picker invocation')
# Remove the original context declaration after the picker, keeping the newly inserted one.
marker = 'val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument())'
pos = s.find(marker)
if pos < 0:
    raise SystemExit('open document picker marker missing')
ctx = s.find('    val context = LocalContext.current\\n', pos + len(marker))
if ctx < 0:
    raise SystemExit('original context declaration after picker not found')
s = s[:ctx] + s[ctx + len('    val context = LocalContext.current\\n'):]

old_state = '''    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try {
            val stored = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs", "[]") ?: "[]")
            for (i in 0 until stored.length()) stored.optString(i).takeIf { it.isNotBlank() }?.let { list.add(it) }
        } catch (_: Exception) {}
    } }'''
new_state = '''    val savedDesigns = remember { mutableStateListOf<String>().also { list ->
        try {
            val stored = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs_v2", "[]") ?: "[]")
            for (i in 0 until stored.length()) stored.optString(i).takeIf { it.isNotBlank() }?.let { list.add(it) }
            if (list.isEmpty()) {
                val legacy = org.json.JSONArray(context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).getString("saved_designs", "[]") ?: "[]")
                for (i in 0 until legacy.length()) {
                    val text = legacy.optString(i)
                    if (text.isNotBlank()) list.add(org.json.JSONObject().put("text", text).put("background", "sunset").put("textColor", "#FFFFFF").put("fontScale", 1f).toString())
                }
            }
        } catch (_: Exception) {}
    } }'''
replace_once(old_state, new_state, 'saved design state')

old_save = '''                    OutlinedButton(onClick = {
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
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("📚 حفظ داخل استوريك") }'''
new_save = '''                    OutlinedButton(onClick = {
                        val value = studioText.trim()
                        if (value.isBlank()) Toast.makeText(context, "اكتب نص التصميم أولاً", Toast.LENGTH_SHORT).show()
                        else {
                            val snapshot = org.json.JSONObject()
                                .put("text", value)
                                .put("background", studioBackground)
                                .put("textColor", studioTextColor)
                                .put("fontScale", studioFontScale.toDouble())
                                .put("imageUri", studioImageUri?.toString() ?: "")
                            val encoded = snapshot.toString()
                            if (savedDesigns.contains(encoded)) Toast.makeText(context, "هذا التصميم محفوظ بالفعل", Toast.LENGTH_SHORT).show()
                            else {
                                savedDesigns.add(0, encoded)
                                while (savedDesigns.size > 100) savedDesigns.removeAt(savedDesigns.lastIndex)
                                val array = org.json.JSONArray()
                                savedDesigns.forEach { array.put(it) }
                                context.getSharedPreferences("storyk", android.content.Context.MODE_PRIVATE).edit().putString("saved_designs_v2", array.toString()).apply()
                                Toast.makeText(context, "تم حفظ التصميم بعناصره كاملة داخل استوريك", Toast.LENGTH_SHORT).show()
                            }
                        }
                    }, modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { Text("📚 حفظ التصميم كاملاً داخل استوريك") }'''
replace_once(old_save, new_save, 'complete design save action')

old_chip = '''                            items(savedDesigns) { saved -> AssistChip(onClick = { studioText = saved }, label = { Text(saved.take(28) + if (saved.length > 28) "…" else "") }) }'''
new_chip = '''                            items(savedDesigns) { saved ->
                                val snapshot = try { org.json.JSONObject(saved) } catch (_: Exception) { org.json.JSONObject().put("text", saved) }
                                val savedLabel = snapshot.optString("text", "تصميم محفوظ")
                                AssistChip(onClick = {
                                    studioText = savedLabel
                                    studioBackground = snapshot.optString("background", "sunset")
                                    studioTextColor = snapshot.optString("textColor", "#FFFFFF")
                                    studioFontScale = snapshot.optDouble("fontScale", 1.0).toFloat()
                                    val uriText = snapshot.optString("imageUri", "")
                                    studioImageUri = if (uriText.isBlank()) null else try { android.net.Uri.parse(uriText) } catch (_: Exception) { null }
                                    Toast.makeText(context, "تم استرجاع عناصر التصميم المحفوظ", Toast.LENGTH_SHORT).show()
                                }, label = { Text(savedLabel.take(28) + if (savedLabel.length > 28) "…" else "") })
                            }'''
replace_once(old_chip, new_chip, 'saved design restore chip')

replace_once(
    'TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false; query = "" }) { Text("⌕", color = Color.White, fontSize = 25.sp) }',
    'TextButton(onClick = { page = "allstatuses"; selected = "all"; showFavorites = false }) { Text("⌕", color = Color.White, fontSize = 25.sp) }',
    'top search navigation'
)
p.write_text(s, encoding='utf-8')
print('Quality patch applied: complete design snapshots and search query preservation.')
