import asyncio
import csv
import io
import logging
import os
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton as Button
from telegram import InlineKeyboardMarkup as Markup
from telegram import Update
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .store import Store
from .ui import text

log = logging.getLogger("filenest")
MEDIA = (
    "animation",
    "document",
    "video",
    "audio",
    "voice",
    "video_note",
    "sticker",
    "photo",
)


def db(ctx):
    return ctx.application.bot_data["store"]


def owner(update, ctx):
    return update.effective_user.id == ctx.application.bot_data["owner"]


def colored_button(label, style, **kwargs):
    marker = {"primary": "🔵", "success": "🟢", "danger": "🔴"}[style]
    return Button(f"{marker} {label}", style=style, **kwargs)


def keyboard(rows):
    return Markup(
        [
            [
                colored_button(label, button_style(value), callback_data=value)
                for label, value in row
            ]
            for row in rows
        ]
    )


def button_style(value):
    action = value.removeprefix("a:").removeprefix("u:").split(":")[0]
    if action in {
        "forget",
        "delete",
        "remove",
        "cancelcast",
        "cancelupload",
        "clearcaption",
        "deleteaccount",
        "dismiss",
    }:
        return "danger"
    if action in {
        "send",
        "get",
        "upload",
        "publish",
        "backup",
        "export",
        "receive",
        "lang",
    }:
        return "success"
    return "primary"


ADMIN_SECTIONS = {
    "library": (
        "📁 فایل‌ها",
        "📁 Library",
        [
            ("آپلود فایل / مجموعه", "Upload files / bundle", "upload"),
            ("فایل‌ها و لینک‌ها", "Files & links", "files:0"),
        ],
    ),
    "access": (
        "👥 کاربران و دسترسی",
        "👥 Users & access",
        [
            ("کانال‌های اجباری", "Required channels", "channels"),
            ("کاربران / مسدودسازی", "Users / blocking", "users"),
        ],
    ),
    "settings": (
        "⚙️ تنظیمات",
        "⚙️ Settings",
        [
            ("حذف خودکار", "Auto-delete", "timer"),
            ("متن شروع", "Welcome text", "welcome"),
            ("متن راهنما", "Help text", "helptext"),
        ],
    ),
    "broadcasts": (
        "📣 پیام همگانی",
        "📣 Broadcasts",
        [
            ("پیام همگانی جدید", "New broadcast", "broadcast"),
            ("وضعیت ارسال‌ها", "Broadcast queue", "jobs"),
        ],
    ),
    "reports": (
        "📊 آمار و پشتیبان",
        "📊 Reports & backup",
        [
            ("آمار", "Statistics", "stats"),
            ("پشتیبان دیتابیس", "Database backup", "backup"),
            ("خروجی کاربران CSV", "Users CSV export", "export"),
            ("گزارش مدیریت", "Audit log", "audit"),
        ],
    ),
}


def admin_menu(lang, section=None):
    fa = lang == "fa"
    if section:
        _, _, labels = ADMIN_SECTIONS[section]
        rows = [[(a if fa else b, "a:" + action)] for a, b, action in labels]
        rows.append([("بازگشت به پنل" if fa else "Back to dashboard", "a:home")])
    else:
        entries = [
            (a if fa else b, "a:section:" + key)
            for key, (a, b, _) in ADMIN_SECTIONS.items()
        ]
        rows = [entries[i : i + 2] for i in range(0, len(entries), 2)]
    return keyboard(rows)


def admin_title(store, lang):
    seconds = store.get("delete_seconds", 60)
    due = store.rows("SELECT COUNT(*) AS n FROM deletions")[0]["n"]
    if lang == "fa":
        return f"مدیریت FileNest\nحذف پیش‌فرض: {str(seconds) + ' ثانیه' if seconds else 'خاموش'} · در صف حذف: {due}"
    return f"FileNest dashboard\nDefault deletion: {str(seconds) + ' seconds' if seconds else 'off'} · Pending: {due}"


def user_menu(lang, is_owner=False):
    fa = lang == "fa"
    rows = [
        [("دریافت فایل" if fa else "Get a file", "u:receive")],
        [
            ("راهنما" if fa else "Help", "u:help"),
            ("زبان" if fa else "Language", "u:language"),
        ],
        [("حریم خصوصی" if fa else "Privacy", "u:privacy")],
    ]
    if is_owner:
        rows.append([("پنل مدیریت" if fa else "Owner panel", "a:home")])
    return keyboard(rows)


def user_back(lang):
    return [("بازگشت به منو" if lang == "fa" else "Back to menu", "u:home")]


async def show_user_menu(update, ctx, lang):
    await update.effective_message.reply_text(
        db(ctx).get("welcome_" + lang, text("start", lang)),
        reply_markup=user_menu(lang, owner(update, ctx)),
    )


async def language(update, ctx):
    lang = db(ctx).user(update.effective_user.id)["lang"]
    await update.effective_message.reply_text(
        "زبان / Language",
        reply_markup=keyboard(
            [[("فارسی", "lang:fa"), ("English", "lang:en")], user_back(lang)]
        ),
    )


async def start(update, ctx):
    ctx.user_data.pop("pending", None)
    user = db(ctx).user(update.effective_user.id)
    if user["banned"] and not owner(update, ctx):
        return
    if ctx.args:
        code = ctx.args[0]
        await deliver(update, ctx, code)
        return
    await show_user_menu(update, ctx, user["lang"])


async def help_command(update, ctx):
    lang = db(ctx).user(update.effective_user.id)["lang"]
    await update.effective_message.reply_text(
        db(ctx).get("help_" + lang, text("help", lang)),
        reply_markup=keyboard([user_back(lang)]),
    )


async def privacy(update, ctx):
    lang = db(ctx).user(update.effective_user.id)["lang"]
    await update.effective_message.reply_text(
        text("privacy", lang),
        reply_markup=keyboard(
            [
                [
                    (
                        "حذف اطلاعات حساب" if lang == "fa" else "Delete account data",
                        "u:deleteaccount",
                    )
                ],
                user_back(lang),
            ]
        ),
    )


async def delete_me(update, ctx):
    lang = db(ctx).user(update.effective_user.id)["lang"]
    await update.effective_message.reply_text(
        "حذف اطلاعات حساب؟" if lang == "fa" else "Delete account data?",
        reply_markup=keyboard(
            [
                [
                    ("تأیید حذف" if lang == "fa" else "Confirm deletion", "forget"),
                    ("انصراف" if lang == "fa" else "Cancel", "u:privacy"),
                ]
            ]
        ),
    )


async def admin(update, ctx):
    if owner(update, ctx):
        ctx.user_data.pop("state", None)
        ctx.user_data.pop("upload_code", None)
        lang = db(ctx).user(update.effective_user.id)["lang"]
        await update.effective_message.reply_text(
            admin_title(db(ctx), lang),
            reply_markup=admin_menu(lang),
        )


async def membership(ctx, uid):
    channels = db(ctx).rows("SELECT * FROM channels")
    if not channels:
        return True
    any_channel = db(ctx).get("join_mode", "all") == "any"
    check_error = None
    for channel in channels:
        try:
            member = await ctx.bot.get_chat_member(channel["id"], uid)
        except TelegramError as exc:
            check_error = exc
            continue
        joined = member.status in ("creator", "administrator", "member") or (
            member.status == "restricted" and member.is_member
        )
        if joined == any_channel:
            return any_channel
    if check_error is not None:
        raise check_error
    return not any_channel


def retry_seconds(error):
    delay = error.retry_after
    return delay.total_seconds() if hasattr(delay, "total_seconds") else delay


async def send_delivery_message(send, **kwargs):
    try:
        return await send(**kwargs)
    except RetryAfter as exc:
        delay = retry_seconds(exc)
        if delay > 5:
            raise
        await asyncio.sleep(delay + 0.25)
        return await send(**kwargs)


async def deliver(update, ctx, code):
    store = db(ctx)
    uid = update.effective_user.id
    user = store.user(uid)
    lang = user["lang"]
    message = update.effective_message
    if user["banned"] and not owner(update, ctx):
        await message.reply_text(text("blocked", lang))
        return
    bundle = store.rows("SELECT * FROM bundles WHERE code=? AND active=1", (code,))
    files = store.rows("SELECT * FROM files WHERE bundle=? ORDER BY id", (code,))
    if not bundle or not files:
        await message.reply_text(text("invalid", lang))
        return
    try:
        allowed = owner(update, ctx) or await membership(ctx, uid)
    except TelegramError:
        await message.reply_text(text("check_error", lang))
        return
    if not allowed:
        rows = [
            [colored_button(c["title"], "primary", url=c["url"])]
            for c in store.rows("SELECT * FROM channels")
        ]
        rows.append(
            [
                colored_button(
                    text("check", lang), "success", callback_data="get:" + code
                )
            ]
        )
        await message.reply_text(text("join", lang), reply_markup=Markup(rows))
        return
    if ctx.user_data.get("delivering"):
        return
    if (
        ctx.user_data.get("last_delivery_code") == code
        and time.monotonic() - ctx.user_data["last_delivery"] < 5
    ):
        await message.reply_text(text("cooldown", lang))
        return
    ctx.user_data["delivering"] = True
    ctx.user_data["last_delivery_code"] = code
    ctx.user_data["last_delivery"] = time.monotonic()
    seconds = bundle[0]["delete_seconds"]
    if seconds is None:
        seconds = store.get("delete_seconds", 60)
    result = store.execute(
        "INSERT INTO deliveries(user,code,status,created) VALUES(?,?,?,?)",
        (uid, code, "started", time.time()),
    )
    delivery_id = result.lastrowid
    try:
        await message.reply_text(
            text("expiry", lang, seconds=seconds)
            if seconds
            else text("permanent", lang)
        )
        if bundle[0]["link_caption"]:
            caption_message = await send_delivery_message(
                ctx.bot.send_message,
                chat_id=uid,
                text=bundle[0]["link_caption"],
                protect_content=False,
            )
            store.schedule(caption_message.chat_id, caption_message.message_id, seconds)
        for item in files:
            method = getattr(ctx.bot, "send_" + item["kind"])
            kwargs = {
                "chat_id": uid,
                item["kind"]: item["file_id"],
                "protect_content": False,
            }
            if item["caption"] and item["kind"] not in ("sticker", "video_note"):
                kwargs["caption"] = item["caption"]
            sent = await send_delivery_message(method, **kwargs)
            store.schedule(sent.chat_id, sent.message_id, seconds)
            await asyncio.sleep(0.06)
        store.execute(
            "UPDATE deliveries SET status='complete' WHERE id=?", (delivery_id,)
        )
    except TelegramError:
        ctx.user_data.pop("last_delivery_code", None)
        store.execute(
            "UPDATE deliveries SET status='partial' WHERE id=?", (delivery_id,)
        )
        await message.reply_text(text("failed", lang))
    finally:
        ctx.user_data["delivering"] = False


async def list_files(update, ctx, page=0):
    store = db(ctx)
    rows = store.rows(
        "SELECT b.*,COUNT(f.id) AS total FROM bundles b LEFT JOIN files f ON b.code=f.bundle GROUP BY b.code ORDER BY b.created DESC LIMIT 9 OFFSET ?",
        (page * 8,),
    )
    buttons = [
        [
            (
                f"{'🟢' if b['active'] else '🔴'} {b['title'][:35]} ({b['total']})",
                "a:detail:" + b["code"],
            )
        ]
        for b in rows[:8]
    ]
    nav = []
    if page:
        nav.append(("←", f"a:files:{page - 1}"))
    if len(rows) > 8:
        nav.append(("→", f"a:files:{page + 1}"))
    if nav:
        buttons.append(nav)
    await update.effective_message.reply_text(
        "فایل‌ها / Files", reply_markup=keyboard(buttons) if buttons else None
    )


async def callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_chat.type != "private":
        return
    data = query.data
    store = db(ctx)
    uid = update.effective_user.id
    user = store.user(uid)
    lang = user["lang"]
    if data.startswith("lang:"):
        lang = data.split(":")[1]
        if lang not in ("fa", "en"):
            return
        store.execute("UPDATE users SET lang=? WHERE id=?", (lang, uid))
        await show_user_menu(update, ctx, lang)
        return
    if data == "u:home":
        await show_user_menu(update, ctx, lang)
        return
    if data == "u:receive":
        await query.message.reply_text(
            text("receive", lang), reply_markup=keyboard([user_back(lang)])
        )
        return
    if data.startswith("u:"):
        handler = {
            "u:help": help_command,
            "u:language": language,
            "u:privacy": privacy,
            "u:deleteaccount": delete_me,
        }.get(data)
        if handler:
            await handler(update, ctx)
        return
    if data == "forget":
        # Keep the minimum ban marker so deletion cannot bypass moderation.
        store.execute("DELETE FROM deliveries WHERE user=?", (uid,))
        store.execute(
            "UPDATE users SET lang='fa',created=0 WHERE id=? AND banned=1", (uid,)
        )
        store.execute("DELETE FROM users WHERE id=? AND banned=0", (uid,))
        ctx.user_data.clear()
        await query.message.reply_text("اطلاعات حساب حذف شد. / Account data deleted.")
        return
    if data.startswith("get:"):
        await deliver(update, ctx, data[4:])
        return
    if not owner(update, ctx) or not data.startswith("a:"):
        return
    action = data[2:]
    if not action.startswith(("publish:", "cancelupload:")) and action not in (
        "mode:all",
        "mode:any",
    ):
        ctx.user_data.pop("state", None)
        ctx.user_data.pop("upload_code", None)
    fa = lang == "fa"
    if action == "home":
        await query.message.reply_text(
            admin_title(store, lang), reply_markup=admin_menu(lang)
        )
    elif action.startswith("section:") and action[8:] in ADMIN_SECTIONS:
        section = action[8:]
        await query.message.reply_text(
            ADMIN_SECTIONS[section][not fa], reply_markup=admin_menu(lang, section)
        )
    elif action.startswith(("publish:", "cancelupload:")):
        verb, code = action.split(":", 1)
        if code != ctx.user_data.get("upload_code"):
            return
        if verb == "publish":
            await done(update, ctx)
        else:
            await cancel(update, ctx)
    elif action == "upload":
        ctx.user_data["state"] = "title"
        await query.message.reply_text(
            "نام فایل یا مجموعه را بفرستید."
            if fa
            else "Send a title for the file or bundle."
        )
    elif action.startswith("files:"):
        await list_files(update, ctx, int(action.split(":")[1]))
    elif action.startswith("detail:"):
        code = action.split(":")[1]
        found = store.rows("SELECT * FROM bundles WHERE code=?", (code,))
        if not found:
            return
        b = found[0]
        count = store.rows("SELECT COUNT(*) n FROM files WHERE bundle=?", (code,))[0][
            "n"
        ]
        me = await ctx.bot.get_me()
        downloads = store.rows(
            "SELECT COUNT(*) n FROM deliveries WHERE code=? AND status='complete'",
            (code,),
        )[0]["n"]
        timer = b["delete_seconds"]
        detail = (
            f"دریافت موفق: {downloads}\nزمان حذف: {timer if timer is not None else 'پیش‌فرض'}"
            if fa
            else f"Completed deliveries: {downloads}\nDelete delay: {timer if timer is not None else 'default'}"
        )
        await query.message.reply_text(
            f"{b['title']}\n{count} files\n{detail}\n📝 {b['link_caption'] or '—'}\nhttps://t.me/{me.username}?start={code}",
            reply_markup=keyboard(
                [
                    [
                        (
                            "فعال / غیرفعال" if fa else "Enable / disable",
                            "a:toggle:" + code,
                        )
                    ],
                    [("تغییر نام" if fa else "Rename", "a:rename:" + code)],
                    [("کپشن لینک" if fa else "Link caption", "a:caption:" + code)],
                    [("بازگشت به فایل‌ها" if fa else "Back to files", "a:files:0")],
                    [
                        (
                            "زمان حذف این لینک" if fa else "Link deletion delay",
                            "a:linktimer:" + code,
                        )
                    ],
                    [("حذف مجموعه" if fa else "Delete bundle", "a:delete:" + code)],
                ]
            ),
        )
    elif action.startswith("toggle:"):
        code = action.split(":")[1]
        store.execute("UPDATE bundles SET active=1-active WHERE code=?", (code,))
        store.log("toggle bundle " + code)
        await query.message.reply_text("انجام شد / Done")
    elif action.startswith("caption:"):
        code = action.split(":")[1]
        ctx.user_data["state"] = action
        await query.message.reply_text(
            "متن کپشن لینک را بفرستید. برای حذف کپشن از دکمهٔ زیر استفاده کنید."
            if fa
            else "Send the link caption, or use the button below to clear it.",
            reply_markup=keyboard(
                [
                    [
                        (
                            "پاک کردن کپشن" if fa else "Clear caption",
                            "a:clearcaption:" + code,
                        )
                    ]
                ]
            ),
        )
    elif action.startswith("clearcaption:"):
        store.execute(
            "UPDATE bundles SET link_caption=NULL WHERE code=?", (action.split(":")[1],)
        )
        store.log("clear link caption")
        await query.message.reply_text("کپشن پاک شد." if fa else "Caption cleared.")
    elif action.startswith("rename:"):
        ctx.user_data["state"] = action
        await query.message.reply_text("نام جدید / New title")
    elif action.startswith("linktimer:"):
        ctx.user_data["state"] = action
        await query.message.reply_text(
            "ثانیه (۰ خاموش، حداکثر ۸۶۴۰۰) یا default برای تنظیم عمومی"
            if fa
            else "Seconds (0 disables, max 86400) or default to inherit the global setting"
        )
    elif action.startswith("delete:"):
        await query.message.reply_text(
            "حذف غیرقابل‌بازگشت مجموعه؟ / Permanently delete bundle?",
            reply_markup=keyboard(
                [[("تأیید / Confirm", "a:remove:" + action.split(":")[1])]]
            ),
        )
    elif action.startswith("remove:"):
        code = action.split(":")[1]
        store.delete_bundle(code)
        store.log("delete bundle " + code)
        await query.message.reply_text("حذف شد / Deleted")
    elif action == "stats":
        counts = {
            table: store.rows(f"SELECT COUNT(*) n FROM {table}")[0]["n"]
            for table in ("users", "bundles", "files", "deletions")
        }
        complete = store.rows(
            "SELECT COUNT(*) n FROM deliveries WHERE status='complete'"
        )[0]["n"]
        daily = store.rows(
            "SELECT COUNT(*) n FROM deliveries WHERE status='complete' AND created>?",
            (time.time() - 86400,),
        )[0]["n"]
        active = store.rows(
            "SELECT COUNT(DISTINCT user) n FROM deliveries WHERE created>?",
            (time.time() - 86400,),
        )[0]["n"]
        await query.message.reply_text(
            f"کاربران: {counts['users']}\nمجموعه‌ها: {counts['bundles']}\nفایل‌ها: {counts['files']}\nدریافت کامل: {complete}\nدریافت ۲۴ ساعت: {daily}\nکاربران فعال ۲۴ ساعت: {active}\nدر صف حذف: {counts['deletions']}"
            if fa
            else f"Users: {counts['users']}\nBundles: {counts['bundles']}\nFiles: {counts['files']}\nComplete deliveries: {complete}\n24h deliveries: {daily}\n24h active users: {active}\nPending deletions: {counts['deletions']}"
        )
    elif action in ("timer", "users", "welcome", "helptext", "broadcast"):
        ctx.user_data["state"] = action
        prompts = {
            "timer": (
                "زمان حذف به ثانیه (۰ برای خاموش؛ حداکثر ۸۶۴۰۰). زمان فعلی: ",
                "Deletion delay in seconds (0 disables; max 86400). Current: ",
            ),
            "users": (
                "برای جست‌وجو شناسه عددی بفرستید؛ یا ban ID / unban ID",
                "Send a numeric user ID to look up; or ban ID / unban ID",
            ),
            "welcome": (
                "متن شروع زبان فعلی را بفرستید. /reset برای پیش‌فرض",
                "Send the welcome text for your current language. /reset for default",
            ),
            "helptext": (
                "متن راهنمای زبان فعلی را بفرستید. /reset برای پیش‌فرض",
                "Send the help text for your current language. /reset for default",
            ),
            "broadcast": (
                "پیام همگانی را بفرستید؛ ابتدا پیش‌نمایش نمایش داده می‌شود.",
                "Send a broadcast message; a preview will be shown first.",
            ),
        }
        prompt = prompts[action][not fa]
        if action == "timer":
            prompt += str(store.get("delete_seconds", 60))
        await query.message.reply_text(prompt)
    elif action == "channels":
        channels = store.rows("SELECT * FROM channels")
        listing = "\n".join(f"{c['id']} · {c['title']}" for c in channels)
        ctx.user_data["state"] = "channels"
        await query.message.reply_text(
            (
                (
                    "بات را ادمین کانال کنید.\nافزودن: شناسه | لینک عضویت\nمثال: @channel | https://t.me/channel\nخصوصی: -1001234567890 | https://t.me/+INVITE\nحذف: remove شناسه\nحالت: "
                    if fa
                    else "Make the bot a channel admin.\nAdd: ID | join URL\nExample: @channel | https://t.me/channel\nPrivate: -1001234567890 | https://t.me/+INVITE\nRemove: remove ID\nMode: "
                )
                + store.get("join_mode", "all")
                + "\n"
                + listing
            ),
            reply_markup=keyboard(
                [[("همه / All", "a:mode:all"), ("یکی / Any", "a:mode:any")]]
            ),
        )
    elif action.startswith("mode:"):
        store.set("join_mode", action.split(":")[1])
        store.log(action)
        await query.message.reply_text("ذخیره شد / Saved")
    elif action == "backup":
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "filenest-backup.sqlite3"
            store.backup(path)
            with path.open("rb") as file:
                await query.message.reply_document(
                    file,
                    caption="Private database backup — contains user IDs. Keep secure.",
                )
        store.log("database backup")
    elif action == "export":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["telegram_id", "language", "banned", "joined_unix"])
        writer.writerows(
            tuple(row) for row in store.rows("SELECT id,lang,banned,created FROM users")
        )
        await query.message.reply_document(
            io.BytesIO(output.getvalue().encode("utf-8-sig")), filename="users.csv"
        )
        store.log("users export")
    elif action == "audit":
        rows = store.rows("SELECT action,created FROM audit ORDER BY id DESC LIMIT 25")
        await query.message.reply_text(
            "\n".join(
                f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(r['created']))} {r['action']}"
                for r in rows
            )
            or "—"
        )
    elif action == "jobs":
        jobs = store.rows(
            "SELECT id,status,created FROM broadcasts ORDER BY id DESC LIMIT 15"
        )
        buttons = []
        lines = []
        for job in jobs:
            counts = store.rows(
                "SELECT status,COUNT(*) n FROM broadcast_targets WHERE job=? GROUP BY status",
                (job["id"],),
            )
            lines.append(
                f"#{job['id']} {job['status']} · "
                + ", ".join(f"{r['status']}: {r['n']}" for r in counts)
            )
            if job["status"] in ("draft", "queued"):
                buttons.append(
                    [(f"لغو / Cancel #{job['id']}", f"a:cancelcast:{job['id']}")]
                )
        await query.message.reply_text(
            "\n".join(lines) or "—", reply_markup=keyboard(buttons) if buttons else None
        )
    elif action.startswith("send:"):
        job = int(action.split(":")[1])
        changed = store.queue_broadcast(job)
        if changed:
            store.log(f"broadcast queued {job}")
        await query.message.reply_text(
            "در صف ارسال؛ گزارش پایان ارسال خواهد شد. / Queued; completion report will follow."
        )
    elif action.startswith("cancelcast:"):
        store.execute(
            "UPDATE broadcasts SET status='cancelled' WHERE id=? AND status IN ('draft','queued')",
            (int(action.split(":")[1]),),
        )
        await query.message.reply_text("لغو شد / Cancelled")


async def done(update, ctx):
    if not owner(update, ctx):
        return
    code = ctx.user_data.get("upload_code")
    if not code:
        return
    total = db(ctx).rows("SELECT COUNT(*) n FROM files WHERE bundle=?", (code,))[0]["n"]
    if not total:
        await update.effective_message.reply_text(
            "ابتدا فایل بفرستید. / Send a file first."
        )
        return
    db(ctx).execute("UPDATE bundles SET active=1 WHERE code=?", (code,))
    db(ctx).log(f"publish bundle {code} ({total} files)")
    ctx.user_data.pop("upload_code", None)
    ctx.user_data.pop("state", None)
    me = await ctx.bot.get_me()
    await update.effective_message.reply_text(
        f"✅ {total}\nhttps://t.me/{me.username}?start={code}",
        reply_markup=keyboard(
            [
                [
                    ("کپشن لینک / Link caption", "a:caption:" + code),
                    ("مدیریت لینک / Manage link", "a:detail:" + code),
                ]
            ]
        ),
    )


async def cancel(update, ctx):
    ctx.user_data.pop("state", None)
    ctx.user_data.pop("upload_code", None)
    await update.effective_message.reply_text("لغو شد. / Cancelled.")


async def reset(update, ctx):
    if owner(update, ctx) and ctx.user_data.get("state") in ("welcome", "helptext"):
        key = ("welcome_" if ctx.user_data["state"] == "welcome" else "help_") + db(
            ctx
        ).user(update.effective_user.id)["lang"]
        db(ctx).execute("DELETE FROM settings WHERE key=?", (key,))
        ctx.user_data.pop("state", None)
        await update.message.reply_text("بازنشانی شد / Reset")


async def incoming(update, ctx):
    store = db(ctx)
    user = store.user(update.effective_user.id)
    if not owner(update, ctx):
        if not user["banned"]:
            await show_user_menu(update, ctx, user["lang"])
        return
    state = ctx.user_data.get("state")
    message = update.message
    value = (message.text or "").strip()
    fa = user["lang"] == "fa"
    try:
        if state == "title":
            if not value or len(value) > 120:
                raise ValueError("Title must be 1–120 characters")
            code = store.bundle(value)
            store.execute("UPDATE bundles SET active=0 WHERE code=?", (code,))
            ctx.user_data.update(state="upload", upload_code=code)
            await message.reply_text(
                "فایل‌ها را بفرستید؛ در پایان /done را بزنید. /cancel برای خروج."
                if fa
                else "Send files, then /done. Use /cancel to exit.",
                reply_markup=keyboard(
                    [
                        [
                            (
                                "انتشار لینک" if fa else "Publish link",
                                "a:publish:" + code,
                            ),
                            ("لغو" if fa else "Cancel", "a:cancelupload:" + code),
                        ]
                    ]
                ),
            )
            return
        if state == "upload":
            for kind in MEDIA:
                media = getattr(message, kind, None)
                if media:
                    if kind == "photo":
                        media = media[-1]
                    store.execute(
                        "INSERT INTO files(bundle,kind,file_id,caption) VALUES(?,?,?,?)",
                        (
                            ctx.user_data["upload_code"],
                            kind,
                            media.file_id,
                            message.caption,
                        ),
                    )
                    await message.reply_text(
                        "ثبت شد؛ فایل بعدی یا /done"
                        if fa
                        else "Added; send another file or /done"
                    )
                    return
            raise ValueError(
                "Supported: photo, video, document, audio, voice, animation, sticker, video note"
            )
        if state == "timer":
            seconds = int(value)
            if not 0 <= seconds <= 86400:
                raise ValueError("0–86400 seconds")
            store.set("delete_seconds", seconds)
        elif state in ("welcome", "helptext"):
            if not value or len(value) > 3500:
                raise ValueError("Text must be 1–3500 characters")
            store.set(
                ("welcome_" if state == "welcome" else "help_") + user["lang"], value
            )
        elif state and state.startswith("rename:"):
            if not value or len(value) > 120:
                raise ValueError("Title must be 1–120 characters")
            store.execute(
                "UPDATE bundles SET title=? WHERE code=?", (value, state.split(":")[1])
            )
        elif state and state.startswith("caption:"):
            if not value or len(value) > 1024:
                raise ValueError("Caption must be 1–1024 characters")
            code = state.split(":")[1]
            store.execute(
                "UPDATE bundles SET link_caption=? WHERE code=?", (value, code)
            )
        elif state and state.startswith("linktimer:"):
            seconds = None if value.lower() == "default" else int(value)
            if seconds is not None and not 0 <= seconds <= 86400:
                raise ValueError("0–86400")
            store.execute(
                "UPDATE bundles SET delete_seconds=? WHERE code=?",
                (seconds, state.split(":")[1]),
            )
        elif state == "users":
            parts = value.split()
            uid = int(parts[-1])
            found = store.rows("SELECT * FROM users WHERE id=?", (uid,))
            if not found:
                raise ValueError("User not found")
            if len(parts) == 2 and parts[0] in ("ban", "unban"):
                if uid == ctx.application.bot_data["owner"]:
                    raise ValueError("Cannot ban owner")
                store.execute(
                    "UPDATE users SET banned=? WHERE id=?", (parts[0] == "ban", uid)
                )
            else:
                await message.reply_text(str(dict(found[0])))
                return
        elif state == "channels":
            if value.startswith("remove "):
                store.execute(
                    "DELETE FROM channels WHERE id=?", (int(value.split()[1]),)
                )
            else:
                identity, url = (v.strip() for v in value.split("|", 1))
                if not url.startswith("https://t.me/") or len(url) > 300:
                    raise ValueError("Use a https://t.me/ join URL")
                chat = await ctx.bot.get_chat(
                    int(identity) if identity.lstrip("-").isdigit() else identity
                )
                if chat.type != "channel":
                    raise ValueError("Only channels are supported")
                me = await ctx.bot.get_me()
                member = await ctx.bot.get_chat_member(chat.id, me.id)
                if member.status != "administrator":
                    raise ValueError("Make the bot a channel administrator first")
                store.execute(
                    "INSERT OR REPLACE INTO channels VALUES(?,?,?)",
                    (chat.id, url, chat.title),
                )
        elif state == "broadcast":
            result = store.execute(
                "INSERT INTO broadcasts(chat,message,created) VALUES(?,?,?)",
                (message.chat_id, message.message_id, time.time()),
            )
            job = result.lastrowid
            await ctx.bot.copy_message(
                message.chat_id, message.chat_id, message.message_id
            )
            await message.reply_text(
                "ارسال به همهٔ کاربران؟ / Send to all users?",
                reply_markup=keyboard(
                    [
                        [
                            ("تأیید / Confirm", f"a:send:{job}"),
                            ("لغو / Cancel", f"a:cancelcast:{job}"),
                        ]
                    ]
                ),
            )
            ctx.user_data.pop("state", None)
            return
        else:
            await admin(update, ctx)
            return
        store.log("setting/action " + str(state))
        if state not in ("channels", "users"):
            ctx.user_data.pop("state", None)
        await message.reply_text("ذخیره شد / Saved")
    except (ValueError, IndexError):
        await message.reply_text(
            "ورودی نامعتبر؛ قالب راهنما را بررسی کنید یا /cancel بزنید."
            if fa
            else "Invalid input. Check the requested format or use /cancel."
        )
    except TelegramError:
        await message.reply_text(
            "عملیات تلگرام انجام نشد؛ دسترسی بات و ورودی را بررسی کنید."
            if fa
            else "Telegram operation failed. Check permissions and input."
        )


async def deletion_worker(app):
    store = app.bot_data["store"]
    while True:
        try:
            for row in store.rows(
                "SELECT * FROM deletions WHERE due<=? ORDER BY due LIMIT 30",
                (time.time(),),
            ):
                remove = False
                try:
                    remove = await app.bot.delete_message(row["chat"], row["message"])
                    if not remove:
                        raise TelegramError("Deletion not confirmed")
                except RetryAfter as exc:
                    delay = (
                        exc.retry_after.total_seconds()
                        if hasattr(exc.retry_after, "total_seconds")
                        else exc.retry_after
                    )
                    store.execute(
                        "UPDATE deletions SET due=? WHERE chat=? AND message=?",
                        (time.time() + delay + 1, row["chat"], row["message"]),
                    )
                except (Forbidden, BadRequest) as exc:
                    # Telegram cannot delete an inaccessible/already deleted/too-old message.
                    remove = True
                    if "message to delete not found" not in str(exc).casefold():
                        store.log(
                            f"message deletion unavailable ({type(exc).__name__})"
                        )
                except TelegramError:
                    store.execute(
                        "UPDATE deletions SET due=?,attempts=attempts+1 WHERE chat=? AND message=?",
                        (time.time() + 30, row["chat"], row["message"]),
                    )
                if remove:
                    store.execute(
                        "DELETE FROM deletions WHERE chat=? AND message=?",
                        (row["chat"], row["message"]),
                    )
        except Exception as exc:
            log.error("Deletion worker iteration failed (%s)", type(exc).__name__)
        await asyncio.sleep(1)


async def maintenance(app):
    store = app.bot_data["store"]
    while True:
        try:
            jobs = store.rows(
                "SELECT * FROM broadcasts WHERE status='queued' AND next_due<=? ORDER BY id LIMIT 1",
                (time.time(),),
            )
            if jobs:
                job = jobs[0]
                store.execute(
                    "UPDATE broadcast_targets SET status='skipped' WHERE job=? AND status='pending' AND user NOT IN (SELECT id FROM users WHERE banned=0)",
                    (job["id"],),
                )
                targets = store.rows(
                    "SELECT t.user FROM broadcast_targets t JOIN users u ON u.id=t.user WHERE t.job=? AND t.status='pending' AND u.banned=0 LIMIT 10",
                    (job["id"],),
                )
                for target in targets:
                    current = store.rows(
                        "SELECT status FROM broadcasts WHERE id=?", (job["id"],)
                    )
                    if not current or current[0]["status"] != "queued":
                        break
                    claimed = store.execute(
                        """UPDATE broadcast_targets SET status='sending'
                            WHERE job=? AND user=? AND status='pending'
                            AND EXISTS (SELECT 1 FROM users WHERE id=broadcast_targets.user AND banned=0)""",
                        (job["id"], target["user"]),
                    ).rowcount
                    if not claimed:
                        continue
                    try:
                        await app.bot.copy_message(
                            target["user"], job["chat"], job["message"]
                        )
                        status = "sent"
                    except RetryAfter as exc:
                        store.execute(
                            "UPDATE broadcast_targets SET status='pending' WHERE job=? AND user=?",
                            (job["id"], target["user"]),
                        )
                        delay = (
                            exc.retry_after.total_seconds()
                            if hasattr(exc.retry_after, "total_seconds")
                            else exc.retry_after
                        )
                        store.execute(
                            "UPDATE broadcasts SET next_due=? WHERE id=?",
                            (time.time() + delay + 1, job["id"]),
                        )
                        break
                    except (Forbidden, BadRequest):
                        status = "failed"
                    except TelegramError:
                        status = "unknown"
                    store.execute(
                        "UPDATE broadcast_targets SET status=? WHERE job=? AND user=?",
                        (status, job["id"], target["user"]),
                    )
                    await asyncio.sleep(0.08)
                if not targets:
                    store.execute(
                        "UPDATE broadcasts SET status='complete' WHERE id=?",
                        (job["id"],),
                    )
                    report = store.rows(
                        "SELECT status,COUNT(*) n FROM broadcast_targets WHERE job=? GROUP BY status",
                        (job["id"],),
                    )
                    try:
                        await app.bot.send_message(
                            app.bot_data["owner"],
                            "گزارش همگانی / Broadcast report\n"
                            + "\n".join(f"{r['status']}: {r['n']}" for r in report),
                        )
                    except TelegramError:
                        store.log("broadcast completion report unavailable")
        except asyncio.CancelledError:
            raise
        except Exception:
            # Never log requests, token-bearing URLs, user payloads or exception strings.
            log.error("Maintenance iteration failed; retrying")
        await asyncio.sleep(2)


async def post_init(app):
    await app.bot.set_my_commands(
        [
            ("start", "Open FileNest"),
            ("help", "Help"),
            ("language", "فارسی / English"),
            ("privacy", "Privacy"),
            ("delete_me", "Delete account data"),
            ("admin", "Owner panel"),
            ("done", "Finish upload"),
            ("cancel", "Cancel"),
        ]
    )

    app.bot_data["workers"] = [
        asyncio.create_task(deletion_worker(app)),
        asyncio.create_task(maintenance(app)),
    ]


async def post_stop(app):
    tasks = app.bot_data.get("workers", [])
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    app.bot_data["store"].db.close()


async def on_error(update, ctx):
    log.error("Update failed (%s)", type(ctx.error).__name__)


def main():
    load_dotenv()
    token = os.getenv("BOT_TOKEN", "").strip()
    owner_id = os.getenv("OWNER_ID", "")
    if (
        not token
        or token == "replace_with_botfather_token"
        or not owner_id.isdigit()
        or int(owner_id) <= 0
        or owner_id == "123456789"
    ):
        raise SystemExit(
            "Set BOT_TOKEN and your real numeric OWNER_ID in .env. Do not publish .env."
        )
    logging.basicConfig(
        level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s"
    )
    app = (
        Application.builder()
        .token(token)
        .post_init(post_init)
        .post_stop(post_stop)
        .build()
    )
    app.bot_data.update(
        store=Store(os.getenv("DB_PATH", "data/filenest.sqlite3")), owner=int(owner_id)
    )
    for command, handler in [
        ("start", start),
        ("help", help_command),
        ("language", language),
        ("admin", admin),
        ("privacy", privacy),
        ("delete_me", delete_me),
        ("done", done),
        ("cancel", cancel),
        ("reset", reset),
    ]:
        app.add_handler(
            CommandHandler(command, handler, filters=filters.ChatType.PRIVATE)
        )
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(
        MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, incoming)
    )
    app.add_error_handler(on_error)
    app.run_polling(
        allowed_updates=["message", "callback_query"], drop_pending_updates=False
    )


if __name__ == "__main__":
    main()
