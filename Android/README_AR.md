# Damen Data Downloader - Android

نسخة Android مستقلة عن برنامج Damen POS Manager وعن نسخة Windows.

## متطلبات البناء
- JDK 17
- Gradle 8.9
- Android Gradle Plugin 8.7.3
- Android SDK Platform 35

## الحالة الحالية
هذه نسخة تأسيسية 0.1.0 تعرض لوحة عربية وتفتح بوابة ضامن وملفي Google Sheets في المتصفح الخارجي لتسجيل الدخول. لم يتم بعد تنفيذ التنزيل الآلي أو حفظ جلسات الدخول أو تكامل Google OAuth.

## بناء APK
من مجلد Android شغّل: gradle assembleDebug

ملف APK الناتج: app/build/outputs/apk/debug/app-debug.apk

## الأمان
لا تضع كلمات المرور أو رموز التحقق داخل المصدر. يجب تنفيذ تسجيل الدخول إلى Google باستخدام OAuth الرسمي، وفصل جلسة حساب ضامن الثاني عن الحساب المعتاد.
