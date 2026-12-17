# API داخلی تیموجی
مسیر پایه `/api/`؛ درخواست‌های JSON با `Content-Type: application/json`، مسیرهای محافظت‌شده با `Authorization: Bearer <token>`؛ توکن با POST login و داده امضاشده SDK صادر می‌شود. هیچ endpoint زیر متعلق به API ایتا نیست.

| روش | مسیر | عملکرد |
|---|---|---|
| POST | login/ | initData → token, name, start |
| POST | demo/ | نشست آزمایشی فقط در حالت توسعه |
| GET | me/ | حساب |
| GET / POST | channels/ | کانال‌های مالک / ثبت handle,title |
| PATCH | channels/{id}/ | auto,negative,anonymous,max_reactions,defaults |
| GET / POST | posts/ | پست‌های مالک / url,text,allowed,starts,ends,automatic |
| GET / PATCH | posts/{uuid}/ | مشاهده شمارنده عمومی / active فقط مالک |
| POST | posts/{uuid}/react/ | emoji,selected (idempotent) |
| GET / POST | packs/ | بسته‌ها، جستجو q / name,category,public |
| POST | packs/{id}/upload/ | multipart: name,file |
| POST | packs/{id}/favorite/ | selected |
| POST | packs/{id}/report/ | reason |
| GET | stats/ | channel,from,to,export=csv یا xlsx |
| GET | history/ | واکنش‌های فعلی کاربر، نه لاگ حذف‌ها |
| POST | suggest/ | text → پیشنهاد قاعده‌محور |
| WebSocket | /ws/posts/{uuid}/ | اعلان تغییر شمارنده بدون داده هویتی؛ سپس GET |

مثال ورود: `{"initData":"<raw SDK value>"}`
مثال ساخت پست یا ورود از نرم‌افزار ناشر (پس از انتشار مجاز در ایتا):
```json
{"url":"https://eitaa.com/example/123","text":"متن پست","allowed":["❤️","👍","😂"],"automatic":true}
```
در پاسخ `link` وجود دارد. ناشر می‌تواند آن را با روش انتشار مجاز به متن پست یا پیام تکمیلی اضافه کند. بدون مجوز، این قابلیت پست را در ایتا ویرایش نمی‌کند. شناسه واکنش اختصاصی `custom:<id>` است. ارسال `selected:false` واکنش را حذف می‌کند. تاریخ شروع و پایان ISO-8601 با offset و فیلتر آمار تاریخ YYYY-MM-DD است. خروجی آمار CSV/XLSX شامل فراوانی واکنش‌هاست. پاسخ خطا DRF JSON، وضعیت‌های 400،403،404،429 و خطای سرور ممکن است.

## لینک شیشه‌ای و شمارش تجمیعی
پس از تنظیم `EITAA_MINIAPP_URL` روی آدرس واقعی، `link` شامل `startapp=<uuid>` و `btn` با متن دکمه خواهد بود. اگر تنظیم نشده باشد لینک وب محلی خروجی می‌شود. ثبت دوباره همان پست، همان شناسه را بازمی‌گرداند و پست تکراری نمی‌سازد. شمارنده هر `emoji` در سطح پست تجمیع می‌شود. `selected:true` برای همان کاربر و ایموجی تکرارپذیر و بدون افزایش اضافی است. `selected:false` فقط رأی همان کاربر را حذف می‌کند.
