# AutoCut AI Studio — إصدار Beta محسن

## ما تم تنفيذه في هذا الإصدار

- إصلاح إخراج TikTok وInstagram من 540x1920 إلى المقاس القياسي 1080x1920 عند اختيار 1080p.
- دعم المقاسات الرأسية المتناسبة مع 2K و4K.
- تحسين رندر المقاطع الترويجية الرأسية لملء إطار 9:16 بدل تصغير الفيديو داخل حواف سوداء.
- إضافة Quality Gate تلقائي بعد الرندر باستخدام FFprobe.
- التحقق من وجود ملف الفيديو، وصحة القراءة، ووجود مساري الفيديو والصوت، والمدة، والأبعاد المطلوبة.
- حفظ نتائج الفحص داخل `processing_report.json` في الحقل `quality`.
- إضافة تحذير واضح عند فشل فحص أي مخرج.

## ما لم يكتمل بعد

هذا الإصدار لا يدّعي أنه محرر مونتاج ذاتي كامل. ما زالت الميزات التالية تحتاج تطويرًا واختبارًا منفصلًا:

- تطبيق قرارات Director على الفيديو الطويل بعد مراجعتها.
- Reframe ذكي يتتبع الوجه أو المتحدث.
- ترجمة عربية RTL احترافية ومؤثرات متقدمة.
- Thumbnail وIntro وOutro وQuality Repair Loop كامل.
- اختبار Ollama وWhisper وRTX على جهاز Windows فعلي.

## بناء ملف التثبيت على Windows

افتح PowerShell داخل مجلد المشروع على Windows 10/11 x64 مع Python 3.11 وInno Setup 6، ثم نفّذ:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\installer\build_windows.ps1
```

إذا لم يكن Inno Setup مثبتًا، سيُنشأ مجلد Portable في `dist\AutoCutAIStudio`.

## التحقق المحلي الذي تم تنفيذه

- `python3 -m compileall -q app engine tests` نجح.
- تمت معالجة فيديو تجريبي فعليًا.
- YouTube خرج 1920x1080.
- TikTok خرج 1080x1920.
- Instagram خرج 1080x1920.
- Quality Gate أعاد `ok: true` لكل المخرجات.
