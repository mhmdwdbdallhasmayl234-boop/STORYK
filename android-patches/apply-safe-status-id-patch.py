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

path.write_text(source.replace(old, new), encoding="utf-8")
print(f"Applied safe status ID parsing to {count} ID reads.")


# STORYK_FRIDAY_RAMADAN_CONTENT_V1
# Add original Friday and Ramadan statuses before Cloudflare publishes the content.
import json
asset = Path("storyk_native/app/src/main/assets/storyk_data.json")
data = json.loads(asset.read_text(encoding="utf-8"))
occasion_statuses = [
    ("daily", "الجمعة يوم طمأنينة؛ اللهم اجعل لنا فيه دعوة لا تُرد، ورزقاً لا يُعد، وباباً إلى الخير لا يُسد."),
    ("dua", "اللهم في يوم الجمعة اشرح صدورنا، ويسّر أمورنا، واغفر لنا ولوالدينا ولمن نحب."),
    ("religion", "في يوم الجمعة أكثروا من الصلاة على النبي ﷺ، فالقلب يطمئن بذكر الله."),
    ("daily", "صباح الجمعة يحمل أملاً جديداً؛ يا رب اجعل القادم أجمل مما نتمنى."),
    ("dua", "اللهم اجعل هذه الجمعة شاهدة لنا لا علينا، واكتب لنا فيها الخير والقبول."),
    ("religion", "ساعة الجمعة تذكير جميل بأن باب الدعاء مفتوح، فلا تنسوا أنفسكم ومن تحبون."),
    ("daily", "جمعة مباركة؛ اللهم سلاماً يملأ بيوتنا، وعافية تسكن أجسادنا، وفرحاً يطرق أبوابنا."),
    ("dua", "يا رب في هذه الجمعة ارزق كل مهموم فرجاً، وكل مريض شفاءً، وكل مشتاق لقاءً جميلاً."),
    ("religion", "من جمال الجمعة أن نبدأها بقلب نقي، ولسان ذاكر، ونية صادقة."),
    ("sudan", "اللهم في يوم الجمعة احفظ السودان وأهله، واجمع القلوب على السلام والرحمة."),
    ("dua", "اللهم لا تدع لنا في يوم الجمعة ذنباً إلا غفرته، ولا هماً إلا فرّجته، ولا حاجة خير إلا قضيتها."),
    ("daily", "في الجمعة مساحة للسكينة؛ خفّفوا عن قلوبكم، وأكثروا من الدعاء وحسن الظن بالله."),
    ("religion", "رمضان مدرسة للقلب؛ نتعلم فيه الصبر، ونراجع فيه أنفسنا، ونقترب فيه من الله."),
    ("dua", "اللهم بلغنا رمضان بقلوب سليمة، وأعنا فيه على الصيام والقيام وغض البصر وحفظ اللسان."),
    ("daily", "رمضان ليس جوعاً وعطشاً فقط؛ هو فرصة لنبدأ من جديد ونترك ما أثقل أرواحنا."),
    ("religion", "في رمضان، اجعل لك خبيئة من عمل صالح لا يعلم بها إلا الله."),
    ("dua", "اللهم اجعل رمضان شهر رحمة ومغفرة وعتق من النار لنا ولأهلنا وللمسلمين."),
    ("daily", "أجمل استعداد لرمضان أن نصلح ما بيننا وبين الله، وما بيننا وبين الناس."),
    ("religion", "الصيام يعلّمنا أن القوة ليست في امتلاك كل شيء، بل في القدرة على ضبط النفس."),
    ("dua", "يا رب في ليالي رمضان لا ترد لنا دعاء، ولا تخيّب لنا رجاء، واكتب لنا أجمل الأقدار."),
    ("daily", "رمضان فرصة للصلح؛ سامحوا، تصالحوا، وابدؤوا الشهر بقلوب أخف."),
    ("religion", "اجعل القرآن رفيق أيامك في رمضان، فبه تطمئن القلوب وتستقيم الخطوات."),
    ("dua", "اللهم أعنا على ذكرك وشكرك وحسن عبادتك في رمضان، وتقبل منا القليل بفضلك."),
    ("sudan", "اللهم اجعل رمضان على السودان وأهله أمناً وسلاماً، واجمع شمل الأحبة على خير."),
]
existing_texts = {str(item.get("text", "")).strip() for item in data["statuses"]}
next_id = max((int(item.get("id", 0)) for item in data["statuses"] if str(item.get("id", "")).lstrip("-").isdigit()), default=0) + 1
added = 0
for category, text in occasion_statuses:
    if text not in existing_texts:
        data["statuses"].append({"id": next_id, "cat": category, "text": text})
        existing_texts.add(text)
        next_id += 1
        added += 1
asset.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Added {added} unique Friday/Ramadan statuses; total={len(data['statuses'])}.")
