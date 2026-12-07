# البنية السحابية لاستوريك

هذه الحزمة تجهّز Worker API وD1 ومزامنة المحتوى. لا تعتبر الخدمة منشورة حتى إنشاء قاعدة D1 ونشر Worker واختبار عنوانه الفعلي.

## المسارات

- `GET /api/v1/health` فحص الخدمة.
- `GET /api/v1/bootstrap` تنزيل الأقسام والحالات والصور، مع ETag لدعم عدم تنزيل المحتوى إذا لم يتغير.
- `GET /api/v1/content` مسار بديل لنفس المحتوى.
- `POST /api/v1/admin/import` استيراد المحتوى، محمي بسر `ADMIN_TOKEN`.

## قاعدة البيانات

المخطط في `worker/migrations/0001_initial.sql`. المحتوى محفوظ بإصدارات؛ لا يتحول الإصدار النشط إلا بعد اكتمال إدخال جميع العناصر، لتجنب نشر نسخة جزئية.

## النشر الأول مرة واحدة

1. أنشئ قاعدة D1 باسم `storyk-db` من لوحة Cloudflare.
2. انسخ Database ID وضعه في نسخة `wrangler.toml` باسم `wrangler.toml` بدلاً من ملف المثال.
3. أنشئ API Token بصلاحيات Workers Scripts:Edit وD1:Edit للحساب المقصود، مع صلاحية قراءة معلومات الحساب عند الحاجة.
4. نفّذ من مجلد `cloudflare/worker`:
   - `npm install`
   - `npx wrangler d1 migrations apply storyk-db --remote`
   - `npx wrangler secret put ADMIN_TOKEN`
   - `npx wrangler deploy`
5. استخرج ملف `storyk_data.json` من مشروع Android الأصلي، ثم نفّذ:
   `node scripts/publish-content.mjs /path/to/storyk_data.json https://storyk-api.<workers-subdomain>.workers.dev YOUR_ADMIN_TOKEN`
6. اختبر `/api/v1/health` و`/api/v1/bootstrap`.

لا تضع API Token أو ADMIN_TOKEN داخل التطبيق أو مستودع GitHub. التطبيق يحتاج عنوان Worker العام فقط. النسخة الحالية من Android لم تُربط بهذه الخدمة بعد؛ يجب دمج عميل المزامنة واختباره ثم إعادة بناء APK/AAB مرة أخيرة بعد تحديد عنوان Worker الحقيقي.
