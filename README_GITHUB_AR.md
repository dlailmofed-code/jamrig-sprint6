# jamrig — Windows Beta

هذا المستودع يحتوي على نسخة Beta محلية من jamrig. البناء النهائي لملف Windows Installer يتم تلقائيًا عبر GitHub Actions عند دفع Tag يبدأ بـ `v`.

لإنشاء إصدار، استخدم:

```bash
git tag v0.5.0-beta5
git push origin v0.5.0-beta5
```

بعد نجاح GitHub Actions، تحقق من ظهور المثبّت وملف SHA-256 في صفحة Releases قبل مشاركة رابط التنزيل. راجع `AI_HANDOFF_COMPLETE_AR.md` و`AI_NEXT_DEVELOPER_INSTRUCTIONS_AR.md` لمعرفة الحالة والميزات المتبقية.
