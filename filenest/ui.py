TEXT = {
    "start": (
        "به FileNest خوش آمدید. برای دریافت فایل، لینک اشتراک را باز کنید.",
        "Welcome to FileNest. Open a shared link to receive files.",
    ),
    "receive": (
        "لینک اشتراک فایل را از فرستنده بگیرید و روی آن بزنید. اگر تلگرام دکمهٔ شروع را نشان داد، آن را بزنید.",
        "Open the file link shared with you. If Telegram shows a Start button, tap it.",
    ),
    "help": (
        "لینک فایل را باز کنید و در کانال‌های موردنیاز عضو شوید. فایل را پیش از حذف در Saved Messages ذخیره کنید.\nحذف اطلاعات حساب: /delete_me",
        "Open a file link and join the required channels. Save files to Saved Messages before deletion.\nDelete account data: /delete_me",
    ),
    "invalid": (
        "این لینک غیرفعال یا نامعتبر است.",
        "This link is inactive or invalid.",
    ),
    "join": (
        "برای دریافت فایل عضو کانال‌ها شوید، سپس بررسی عضویت را بزنید.",
        "Join the required channels, then check membership.",
    ),
    "check": ("بررسی عضویت", "Check membership"),
    "check_error": (
        "بررسی عضویت ممکن نشد؛ بعداً تلاش کنید یا به مدیر اطلاع دهید.",
        "Membership could not be checked. Try later or contact the owner.",
    ),
    "failed": (
        "ارسال کامل نشد؛ می‌توانید دوباره لینک را باز کنید.",
        "Delivery was incomplete. You can reopen the link.",
    ),
    "cooldown": (
        "درخواست این لینک به‌تازگی ثبت شده. برای دریافت دوباره چند ثانیه صبر کنید.",
        "This link was just requested. Wait a few seconds before trying again.",
    ),
    "expiry": (
        "⏳ پیام‌های فایل پس از {seconds} ثانیه حذف می‌شوند؛ همین حالا در Saved Messages ذخیره کنید.",
        "⏳ File messages will be deleted after {seconds} seconds. Save them to Saved Messages now.",
    ),
    "permanent": (
        "فایل‌ها آماده‌اند. حذف خودکار خاموش است.",
        "Your files are ready. Auto-delete is disabled.",
    ),
    "blocked": ("دسترسی شما مسدود است.", "Your access is blocked."),
    "privacy": (
        "شناسهٔ تلگرام، زبان، زمان عضویت و سابقهٔ دریافت ذخیره می‌شود. فایل‌ها روی تلگرام می‌مانند. مدیر به آمار و شناسه‌ها دسترسی دارد. حذف نسخهٔ بات، نسخه‌های ذخیره یا فورواردشده را حذف نمی‌کند. /delete_me",
        "We store your Telegram ID, language, signup time and delivery history. Files remain on Telegram. The owner can access statistics and IDs. Deletion does not remove saved or forwarded copies. /delete_me",
    ),
}


def text(key, lang="fa", **kwargs):
    return TEXT[key][lang == "en"].format(**kwargs)
