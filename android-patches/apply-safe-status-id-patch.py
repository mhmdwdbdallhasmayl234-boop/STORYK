from pathlib import Path

path = Path("storyk_native/app/src/main/java/com/storyk/app/MainActivity.kt")
if not path.is_file():
    raise SystemExit(f"Android source not found: {path}")

source = path.read_text(encoding="utf-8")
old = 'it.getInt("id")'
new = '(it.optString("id").toLongOrNull()?.let { value -> value.toInt() } ?: (it.optString("id").hashCode() and Int.MAX_VALUE))'

count = source.count(old)
if count == 0:
    if new in source:
        print("Safe status ID parsing is already applied.")
        raise SystemExit(0)
    raise SystemExit('Expected status ID parser was not found; refusing an unsafe blind patch.')
if count != 1:
    raise SystemExit(f"Expected exactly one status ID parser, found {count}; refusing to patch.")

path.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Applied safe status ID parsing: numeric and string IDs can no longer crash JSON loading.")
