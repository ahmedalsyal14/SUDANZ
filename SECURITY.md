<div dir="rtl" lang="ar">

# أمن سودانز

هذا الملف يوثّق نموذج الأمان في الموقع: ما يحميه، وما لا يستطيع الموقع حمايته، وما يبقى على مالك الموقع فعله. آخر مراجعة: 31 ديسمبر 2026.

## بنية الموقع وأثره على الأمان

سودانز موقع ثابت: Hugo يبني ملفات HTML، وGitHub Actions ينشرها على GitHub Pages. لا يوجد باك-إند، ولا قاعدة بيانات، ولا تسجيل دخول، ولا حساب للزائر، ولا جلسات، ولا ملفات تعريف ارتباط. هذا يلغي بكامله أكثر أنواع الثغرات شيوعاً (تسريب بيانات مستخدمين، اختطاف جلسة، صلاحيات خاطئة، SQL injection)، ويترك سطحين فقط:

1. **المحتوى المنشور**: كل ما يظهر للقارئ.
2. **صلاحية الكتابة على المستودع**: من يملكها يملك النشر. هذه هي السطح الإداري الوحيد للموقع.

**حالة حماية الحساب (٣١ ديسمبر ٢٠٢٦):** التحقق بخطوتين غير مفعّل. صفحة Password and authentication تقول حرفياً «Two-factor authentication is not enabled yet»، وGitHub سيفرضه على الحساب في ٨ فبراير ٢٠٢٧. يوجد جهاز iPhone مسجّل في GitHub Mobile ويُستخدم للموافقة عند الدخول، وهذه حماية جهاز معروف لا عامل ثانٍ يُطلب في كل دخول. تفعيل التحقق بخطوتين مع اختيار GitHub Mobile كتطبيق مصادقة يحفظ نفس التجربة ويغلق هذه الفجوة.

## أين تذهب بيانات الزائر

| القناة | الجهة | ما يصل إليها |
| --- | --- | --- |
| نموذج التواصل والبلاغات (`static/support.html`) | Web3Forms | الاسم والبريد (اختياريان)، نوع الرسالة، رابط الموضوع، نص الرسالة |
| التعليقات | GraphComment | ما يكتبه المعلّق، بعد المراجعة |
| التفاعلات (👍 ❤️ 👏) | Reaction Count | عدّاد لكل مقال، بلا حساب |
| إحصاء الزيارات | GoatCounter | مسار الصفحة والمُحيل، بلا كوكيز |
| الوضع الليلي | متصفح الزائر فقط (localStorage) | تفضيل واحد، لا يخرج من الجهاز |
| التحقق من الرسائل الآلية | hCaptcha | إشارات كشف الروبوت |

الموقع نفسه لا يخزّن أي شيء من هذا على خوادمه، لأنها ليست له.

## ما هو مطبَّق الآن

- **سياسة أمان المحتوى (CSP)** في `layouts/partials/head.html` و`static/support.html`: تحدد المصادر المسموح لها بتحميل سكربت أو نمط أو إطار، وتمنع `object`، وتقصر إرسال النماذج على Web3Forms وReaction Count. القيمة موجودة في الملفين ويجب تحديثها معاً.
- **Referrer-Policy** عبر `<meta name="referrer">`: لا يُرسل المسار الكامل إلى المواقع الخارجية.
- **منع العرض داخل إطار (clickjacking)**: سكربت صغير يمنع تحميل الصفحة داخل iframe. الحماية القياسية عبر ترويسة `frame-ancestors` غير متاحة على GitHub Pages.
- **حارس HTML للمقالات**: `scripts/check_content_html.py` يفشل إذا دخل `content/` وسم قابل للتنفيذ. السبب أن `hugo.toml` يستخدم `unsafe = true` ليسمح بروابط المصادر والجداول داخل المقالات. الحارس يعمل في مسار الفحص، وفي مسار النشر نفسه قبل البناء، فأي مقال يحمل وسماً خطيراً يوقف النشر ويُبقي النسخة السابقة من الموقع.
- **لا أسرار في الكود**: توكن بوت تلغرام ومعرّف القناة في أسرار GitHub Actions فقط، ولا يظهران في المستودع ولا في تاريخ الـ commits ولا في الصفحات المنشورة.
- **لا ملفات مصدرية مكشوفة**: `.git` و`.env` وملفات المشروع ومصادر الخريطة كلها 404 على الموقع الحي؛ المنشور هو مجلد `public` فقط.
- **مفتاح Web3Forms**: مفتاح عميل عام بطبيعته، ويظهر في HTML، وتوثيق Web3Forms نفسه يذكر أن المفتاح عام بالتصميم. تقييد النطاقات (Restrict to Domain) ميزة مدفوعة في خطة Pro بسعر 12 دولاراً شهرياً، وليست متاحة في الخطة المجانية. في الخطة المجانية تبقى الحماية من الإساءة عبر hCaptcha وحماية السبام المدمجة وسقف 250 رسالة شهرياً. الإجراء المناسب عند وصول سبام: إلغاء المفتاح واستبداله.
- **تحديثات التبعيات**: `.github/dependabot.yml` يفتح تنبيهات أمنية لنسخ الـ actions وGradle.

## ما لا يستطيع الموقع تطبيقه على GitHub Pages

GitHub Pages لا يسمح بضبط ترويسات HTTP. لذلك هذه غير موجودة حالياً:

- `Strict-Transport-Security` (HSTS)
- `X-Content-Type-Options: nosniff`
- `frame-ancestors` كترويسة حقيقية
- تقييد `Access-Control-Allow-Origin` (GitHub يرسل `*`، ولا يضر هنا لعدم وجود كوكيز أو نقاط وصول محمية)

الحل الجذري: وضع Cloudflare (أو أي وكيل) أمام النطاق وضبط الترويسات هناك. حتى ذلك الحين، ما في هذا المستودع هو أقصى ما تسمح به المنصة.

## الإبلاغ عن مشكلة أمنية

استخدم نموذج التواصل في `https://sudanz.site/support.html` واذكر «بلاغ أمني» في نوع الرسالة. لا تُرسل تفاصيل ثغرة في تعليق عام.

</div>

## English summary

SudanZ is a static Hugo site on GitHub Pages: no backend, no database, no visitor accounts, no cookies. Visitor data goes only to third-party widgets (Web3Forms, GraphComment, Reaction Count, GoatCounter) and the site stores none of it. The only privileged surface is write access to this repository. A CSP, a referrer policy, a clickjacking guard and a content-HTML guard are enforced from the repository; HTTP security headers cannot be set on GitHub Pages and need a proxy such as Cloudflare. Report security issues through the contact form.
