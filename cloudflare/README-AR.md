# الربط السحابي لاستوريك — إعداد واحد

جهّزنا Worker API وD1 ومزامنة Android داخل المستودع. بعد إضافة أسرار Cloudflare مرة واحدة، تنفّذ GitHub Actions بقية العمل في تشغيل واحد: إنشاء قاعدة D1 إن لم تكن موجودة، تطبيق المخطط، نشر Worker، استيراد محتوى التطبيق، ربط Android بعنوان API، ثم بناء APK وAAB الموقّعين.

## واجهات الخدمة

- `GET /api/v1/health` فحص الخدمة.
- `GET /api/v1/bootstrap` تنزيل الأقسام والحالات والصور مع ETag.
- `GET /api/v1/content` مسار بديل للمحتوى.
- `POST /api/v1/admin/import/start` بدء نشر إصدار محتوى.
- `POST /api/v1/admin/import/chunk` رفع دفعات صغيرة.
- `POST /api/v1/admin/import/commit` تفعيل الإصدار بعد التحقق من اكتماله.

يستخدم Android عنوان Worker العام فقط، ويخزن آخر محتوى ناجح محلياً. إذا انقطع الإنترنت أو تعذّر الاتصال، يستخدم آخر نسخة مخزنة ثم المحتوى المضمّن في APK. يستخدم ETag لتجنب تنزيل المحتوى مجدداً إذا لم يتغير.

## المطلوب مرة واحدة من حساب Cloudflare

1. من لوحة Cloudflare أنشئ API Token مخصصاً للحساب، بصلاحيتين:
   - **D1: Write** (لإنشاء قاعدة D1)
   - **Workers Scripts: Write** (لنشر Worker وقراءة workers.dev subdomain)
2. انسخ **Account ID** من صفحة الحساب.
3. أنشئ قيمة سرية طويلة عشوائية باسم `STORYK_ADMIN_TOKEN` لاستخدامها لحماية واجهات الإدارة.

لا ترسل هذه القيم في المحادثة ولا تضعها داخل ملفات التطبيق.

## أضف ثلاثة GitHub Actions Secrets

في مستودع STORYK افتح Settings → Secrets and variables → Actions → New repository secret، وأضف:

| الاسم | القيمة |
|---|---|
| `CLOUDFLARE_API_TOKEN` | رمز API الذي أنشأته |
| `CLOUDFLARE_ACCOUNT_ID` | Account ID |
| `STORYK_ADMIN_TOKEN` | السر الإداري الطويل |

بعدها افتح Actions وشغّل **Build STORYK Android APK** مرة واحدة باستخدام Run workflow.

## ما الذي يحدث تلقائياً؟

- ينشئ workflow قاعدة `storyk-db` إذا لم تكن موجودة، ويحافظ على نفس القاعدة في التشغيلات التالية.
- يجهز workers.dev subdomain تلقائياً باسم مقترح مشتق من Account ID إذا لم يكن مفعّلاً. قد تتطلب Cloudflare موافقة أولية على شروط Workers.
- يطبق D1 migration وينشر `storyk-api`.
- يستورد الأقسام الـ13 والحالات الـ4,370 وعناصر المعرض الـ1,210 على دفعات آمنة، ولا يفعّل إصدار المحتوى إلا بعد التحقق من أعداد العناصر.
- يختبر `/api/v1/health`.
- يدمج عنوان Worker الحقيقي داخل تطبيق Android، ثم يبني APK وAAB موقّعين.

## إدارة المحتوى لاحقاً

يمكن نشر ملف `storyk_data.json` جديد إلى D1 عبر `worker/scripts/publish-content.mjs` بعد تعديل المحتوى. لا تضع `STORYK_ADMIN_TOKEN` داخل التطبيق. لوحة إدارة مرئية للمستخدم ليست ضمن هذه الحزمة بعد؛ الموجود الآن واجهات إدارة محمية وآلية نشر محتوى.

## حدود التحديث

الحالات والأقسام وبيانات الصور يمكن تحديثها سحابياً دون إعادة تثبيت APK. أما تغييرات Kotlin أو الواجهات أو صلاحيات Android أو الوظائف الأصلية فتحتاج إصدار APK جديداً.
