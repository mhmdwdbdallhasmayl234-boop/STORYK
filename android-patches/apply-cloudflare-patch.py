from pathlib import Path
import os
import json
import re

project = Path("storyk_native")
source = project / "app/src/main/java/com/storyk/app/MainActivity.kt"
if not source.exists():
    raise SystemExit(f"Missing Android source: {source}")

s = source.read_text(encoding="utf-8")
needle = 'val root = JSONObject(assets.open("storyk_data.json").bufferedReader().use { it.readText() })'
replacement = "val root = loadStorykData(this@MainActivity)"
if needle not in s:
    if replacement not in s:
        raise SystemExit("Could not find the bundled JSON loading statement")
else:
    s = s.replace(needle, replacement, 1)

imports = [
    "import android.content.Context",
    "import java.io.File",
    "import java.net.HttpURLConnection",
    "import java.net.URL",
]
for item in imports:
    if item not in s:
        first = s.find("\n")
        s = s[:first + 1] + item + "\n" + s[first + 1:]

api_url = os.environ.get("STORYK_API_BASE_URL", "").strip().rstrip("/")
api_literal = json.dumps(api_url, ensure_ascii=False)
helper = '''
private const val STORYK_API_BASE_URL = API_URL_PLACEHOLDER

private fun loadStorykData(context: Context): JSONObject {
    val cache = File(context.filesDir, "storyk_cloud_cache.json")
    val prefs = context.getSharedPreferences("storyk", Context.MODE_PRIVATE)
    if (STORYK_API_BASE_URL.isNotBlank()) {
        var connection: HttpURLConnection? = null
        try {
            connection = (URL(STORYK_API_BASE_URL.trimEnd('/') + "/api/v1/bootstrap").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 2500
                readTimeout = 8000
                setRequestProperty("Accept", "application/json")
                prefs.getString("storyk_cloud_etag", null)?.takeIf { it.isNotBlank() }?.let {
                    setRequestProperty("If-None-Match", it)
                }
            }
            when (connection.responseCode) {
                HttpURLConnection.HTTP_NOT_MODIFIED -> {
                    if (cache.isFile) return JSONObject(cache.readText(Charsets.UTF_8))
                    prefs.edit().remove("storyk_cloud_etag").apply()
                }
                HttpURLConnection.HTTP_OK -> {
                    val body = connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                    val root = JSONObject(body)
                    require(root.has("categories") && root.has("statuses") && root.has("photoStatuses")) {
                        "Cloud content is missing required arrays"
                    }
                    val temp = File(context.filesDir, "storyk_cloud_cache.tmp")
                    temp.writeText(body, Charsets.UTF_8)
                    if (!temp.renameTo(cache)) {
                        cache.writeText(body, Charsets.UTF_8)
                        temp.delete()
                    }
                    connection.getHeaderField("ETag")?.let {
                        prefs.edit().putString("storyk_cloud_etag", it).apply()
                    }
                    return root
                }
            }
        } catch (_: Exception) {
            // Keep the app usable from its last cached or bundled content.
        } finally {
            connection?.disconnect()
        }
    }
    if (cache.isFile) {
        try { return JSONObject(cache.readText(Charsets.UTF_8)) } catch (_: Exception) {
            cache.delete()
            prefs.edit().remove("storyk_cloud_etag").apply()
        }
    }
    return JSONObject(context.assets.open("storyk_data.json").bufferedReader(Charsets.UTF_8).use { it.readText() })
}
'''.replace("API_URL_PLACEHOLDER", api_literal)
marker = "private fun prefsOrEmpty("
if "private fun loadStorykData(context: Context)" not in s:
    idx = s.find(marker)
    if idx < 0:
        raise SystemExit("Could not find helper insertion point")
    s = s[:idx] + helper + "\n" + s[idx:]

source.write_text(s, encoding="utf-8")

# Cloud sync is a release feature; increment Android version for the one final package.
gradle_file = project / "app/build.gradle.kts"
g = gradle_file.read_text(encoding="utf-8")
g, code_count = re.subn(r"versionCode\\s*=\\s*\\d+", "versionCode = 4", g, count=1)
g, name_count = re.subn(r'versionName\\s*=\\s*"[^"]+"', 'versionName = "1.0.3"', g, count=1)
if code_count != 1 or name_count != 1:
    raise SystemExit("Could not safely update Android versionCode/versionName")
gradle_file.write_text(g, encoding="utf-8")
print(f"Cloudflare cache/sync patch applied. API base: {api_url or '(not configured)'}; Android 1.0.3 (4)")
