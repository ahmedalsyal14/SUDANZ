# سودانز — نسخة Hugo التجريبية

نسخة تجريبية محلية من موقع سودانز بمولّد Hugo، لم تُنشر ولم تمسّ الموقع الحي.

## المعاينة
```sh
~/workspace/tools/hugo server --source ~/workspace/sudanz-hugo
```
ثم افتح http://localhost:1313/

## البنية
- `content/<axis>/` ملف لكل خبر/مقال، والمحاور الستة أقسام: politics, economy, world, rights, tech, sports
- `layouts/` القوالب بنفس هوية الموقع الحالي
- `static/` interaction.js/css وsupport.html والصور كما هي من المستودع الحالي
- `.github/workflows/hugo-pages.yml` جاهز للنشر على GitHub Pages عند اعتماد التبديل (غير مفعّل)
