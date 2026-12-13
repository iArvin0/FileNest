<div align="center">

![FileNest banner](assets/banner.svg)

# FileNest · فایل‌نست

**Share once. Deliver instantly.**  
**آپلود فایل، ساخت لینک و تحویل خودکار در تلگرام**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/python--telegram--bot-22.8-26A5E4?logo=telegram&logoColor=white)
![Storage](https://img.shields.io/badge/Storage-SQLite-07405E?logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-65d6bd)

[فارسی](#فارسی) · [English](#english) · [Installation](#installation) · [Architecture](#architecture) · [Security](SECURITY.md)

</div>

> **Release status:** Source implementation with automated offline tests. Live Telegram delivery, private-channel membership and Docker deployment require acceptance testing before a public launch. This project does not claim verified production operation.

## فارسی

فایل‌نست یک بات آپلودر تلگرام با پایتون است. مالک فایل‌ها را در گفتگوی خصوصی بات می‌فرستد، لینک اختصاصی می‌گیرد و آن را به اشتراک می‌گذارد. بازکنندهٔ لینک، پس از بررسی عضویت کانال‌ها، فایل‌ها را دریافت می‌کند. فایل‌ها از طریق `file_id` تلگرام دوباره ارسال می‌شوند؛ دانلود روی سرور و `api_id` یا `api_hash` لازم نیست. فقط توکن **BotFather** نیاز است.

### جدول قابلیت‌ها

| بخش | امکانات |
|---|---|
| آپلود | عکس، ویدیو، سند، موزیک، ویس، گیف، استیکر و ویدیو مسیج |
| اشتراک | لینک تصادفی تک‌فایل یا مجموعهٔ چندفایلی؛ حفظ ترتیب ثبت |
| مدیریت لینک | فهرست صفحه‌بندی‌شده، تغییر نام، فعال/غیرفعال و حذف با تأیید |
| حذف خودکار | پیش‌فرض ۶۰ ثانیه؛ قابل تنظیم از ۱ تا ۸۶۴۰۰ ثانیه یا خاموش با ۰ |
| ماندگاری | صف حذف در SQLite ذخیره می‌شود و پس از راه‌اندازی مجدد ادامه دارد |
| تنظیم هر لینک | زمان حذف مستقل یا ارث‌بری از تنظیم عمومی، آمار دریافت موفق |
| عضویت اجباری | چند کانال عمومی/خصوصی؛ انتخاب «همه» یا «حداقل یکی» |
| مدیریت | یک مالک با شناسهٔ عددی؛ پنل فقط در گفتگوی خصوصی |
| کاربران | جست‌وجو با شناسه، مسدودسازی و رفع مسدودی |
| آمار | کاربران، مجموعه‌ها، فایل‌ها، دریافت کامل، دریافت و کاربر فعال ۲۴ ساعت، صف حذف |
| همگانی | کپی متن یا رسانه، پیش‌نمایش و تأیید، صف پایدار و گزارش وضعیت |
| خروجی | پشتیبان سازگار با WAL، CSV کاربران و گزارش اقدامات مدیریتی |
| شخصی‌سازی | فارسی/انگلیسی؛ متن شروع و راهنمای مستقل برای هر زبان |
| حریم خصوصی | فرمان توضیح داده‌ها و حذف اطلاعات حساب با تأیید |

### راه‌اندازی سریع ویندوز

پایتون ۳٫۱۱ یا جدیدتر نصب کنید و در پوشهٔ پروژه اجرا کنید:

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

در `.env` توکن بات و شناسهٔ عددی واقعی مالک را وارد کنید. نام کاربری `@...` قابل استفاده به‌جای شناسهٔ عددی نیست. توکن را در گیت‌هاب، اسکرین‌شات یا چت منتشر نکنید.

```powershell
.\.venv\Scripts\python.exe -m filenest
```

در بات `/start` بزنید، زبان را انتخاب کنید و از `/admin` وارد پنل شوید. «آپلود فایل / مجموعه» را بزنید، عنوان بدهید، فایل‌ها را بفرستید و `/done` را اجرا کنید. حتی برای تک‌فایل هم `/done` لازم است. `/cancel` از فرم خارج می‌شود؛ مجموعهٔ ناتمام غیرفعال می‌ماند و از فهرست فایل‌ها قابل حذف است. نشست آپلود ناتمام پس از ری‌استارت ادامه پیدا نمی‌کند.

پنل مالک پنج بخش دارد و دکمه‌ها در نسخه‌های سازگار تلگرام رنگی‌اند. برای افزودن کپشن، بعد از انتشار «کپشن لینک» را بزنید یا از «فایل‌ها و لینک‌ها» وارد جزئیات لینک شوید. کپشن لینک در پیام جداگانه ارسال می‌شود و تابع زمان حذف همان لینک است.

### عضویت اجباری

۱. بات را ادمین کانال کنید. ۲. در پنل «کانال‌های اجباری»، شناسه و لینک ورود را با `|` جدا کنید:

```text
@publicchannel | https://t.me/publicchannel
-1001234567890 | https://t.me/+YOUR_INVITE
```

برای حذف، `remove -1001234567890` بفرستید. دکمه‌های «همه» و «یکی» سیاست عضویت را مشخص می‌کنند. لینک خصوصی باید واقعاً به همان کانال اشاره کند؛ بات نمی‌تواند درستی مقصد لینک دعوت دلخواه را تضمین کند. درخواست عضویت باید تأیید شده باشد؛ درخواست در انتظار، عضویت محسوب نمی‌شود. اگر نتیجهٔ عضویت به‌خاطر خطای تلگرام نامشخص بماند، فایل ارسال نمی‌شود. مالک از شرط عضویت معاف است.

### نکتهٔ حذف پیام

فایل ارسالی قابل ذخیره و فوروارد است. حذف زمان‌دار فقط پیام فایل در گفتگوی کاربر با بات را حذف می‌کند؛ Saved Messages و نسخه‌های فورواردشده باقی می‌مانند. هر فایل زمان مستقل از لحظهٔ ارسال دارد. تغییر تنظیم، زمان پیام‌های قبلی را عوض نمی‌کند. هنگام خاموشی، حذف انجام نمی‌شود و پس از روشن‌شدن تلاش خواهد شد. حذف تضمینی نیست: محدودیت‌های تلگرام، قطعی شبکه یا از دست رفتن دسترسی ممکن است مانع شوند. پیام هشدار باقی می‌ماند.

## English

FileNest is a self-hosted Telegram uploader and file delivery bot built with **python-telegram-bot**. The owner uploads media, publishes a deep link and shares it. Recipients pass optional channel membership checks and receive the stored files. Telegram stores the media; FileNest stores reusable file IDs and metadata in SQLite.

### Feature matrix

| Area | Included behavior |
|---|---|
| Media | Documents, photos, video, audio, voice, animations, stickers and video notes |
| Sharing | Random links for a single file or ordered multi-file bundle |
| Link management | Paginated listing, rename, enable/disable and confirmed deletion |
| Auto-delete | Default 60 seconds; configurable 1–86400 seconds; 0 disables |
| Restart recovery | Persistent deletion queue and broadcast recipients |
| Per-link controls | Individual deletion delay or global default; completed delivery count |
| Membership | Public/private channels; all-channel or any-channel policy |
| Owner panel | One numeric owner ID, private chat only |
| Moderation | User lookup, ban and unban |
| Analytics | Users, bundles, files, completed deliveries, 24h activity and pending deletions |
| Broadcast | Text/media copy, preview, confirmation and outcome report |
| Operations | SQLite backup, user CSV export and recent administrative audit log |
| Localization | Persian/English menus and customizable welcome/help per language |
| Privacy | Data explanation and confirmed account-data deletion |

### Installation

Requirements: Python **3.11+**, a token from [BotFather](https://t.me/BotFather), your numeric Telegram user ID and outbound HTTPS access to Telegram. **No API ID, API hash, phone login, domain or Local Bot API server is required.** Never share your token.

Linux/macOS:

```bash
cp .env.example .env
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
# Edit .env before starting.
.venv/bin/python -m filenest
```

Windows commands appear in the Persian quick start above. All commands run from the repository root. Replace both sample credentials in `.env`; the sample owner ID is intentionally rejected.

### Configuration

| Environment variable | Required | Meaning |
|---|---|---|
| `BOT_TOKEN` | Yes | BotFather token; never commit it |
| `OWNER_ID` | Yes | Positive numeric Telegram user ID of the sole owner |
| `DB_PATH` | No | SQLite path; default `data/filenest.sqlite3` |

Runtime settings live in SQLite and are edited inside `/admin`. Link details allow a separate deletion delay: send `default` to inherit the global timer or a value from 0 to 86400. The broadcast queue panel lists recent jobs and allows cancellation; one in-flight message may still finish after cancellation. Welcome/help editing applies to the owner's currently selected language; switch with `/language` to edit the other language. `/reset` restores the default text while that form is open.

### Docker / VPS

Copy `.env.example` to `.env`, configure it, then:

```bash
docker compose up -d --build
docker compose logs --tail=100 bot
```

The container runs as a non-root user and stores SQLite in a named volume. Long polling needs no inbound ports. Run **one instance per token and database**. Stop any local instance before starting the VPS copy. Keep the VPS online for delivery and timely deletion.

Update with `git pull` and `docker compose up -d --build`. Back up first. `docker compose down` preserves data; **`docker compose down -v` destroys the database volume**.

### Owner workflow

1. Open `/start`, choose a language and open `/admin`.
2. Choose upload, send a title and upload one or more supported files.
3. Send `/done` to publish the link. Forwarded media can be accepted if Telegram exposes a reusable media file ID; protected content cannot be bypassed.
4. Share `https://t.me/YOUR_BOT?start=RANDOM_CODE`.
5. Manage the link from Files & links. Deleting a bundle removes its share records, not Telegram's media or copies already delivered.

Open **Link caption** after publishing or from the link details to add, change, or clear a caption. Recipients receive this caption as a separate message using the same deletion timer as the files. Original media captions are preserved. The user menu offers file guidance, help, language and privacy. Buttons use native Telegram colors where supported and colored markers in their labels.

Uploads are owner-only. Media albums are stored as separate files and delivered individually. File captions are kept as plain text; caption entities, spoiler flags and original album grouping are not preserved. Polls, contacts, locations and paid media are not supported.

### Command reference

| Command | Scope | Purpose |
|---|---|---|
| `/start [code]` | Everyone | Welcome or receive a shared bundle |
| `/language` | Everyone | Persian / English |
| `/help` | Everyone | User guide |
| `/privacy` | Everyone | Stored data explanation |
| `/delete_me` | Everyone | Confirm account-data deletion |
| `/admin` | Owner | Administrative menu |
| `/done` | Owner | Publish current upload |
| `/cancel` | Everyone | Exit current form |
| `/reset` | Owner | Restore default while editing welcome/help |

User lookup accepts an existing numeric ID. Use `ban 123456789` or `unban 123456789` in the users form. A ban does not retract previously delivered messages. An account deletion preserves a minimal ban marker when applicable, so deletion cannot bypass moderation.

### Architecture

```mermaid
flowchart LR
    O[Owner uploads media] --> T[Telegram]
    U[Recipient opens deep link] --> T
    T <--> B[FileNest / python-telegram-bot]
    B --> M[Channel membership check]
    B <--> D[(SQLite: file IDs, users, queues)]
    B --> R[Resend using Telegram file ID]
    R --> T
    D --> W[Background worker]
    W --> X[Delete due messages / broadcast]
    X --> T
```

The deletion worker checks approximately every two seconds. Each successful media send is queued separately. Broadcasts process small batches, respect Telegram flood waits and continue pending recipients after restart. A recipient whose send outcome is ambiguous is marked `unknown` and is **not automatically replayed**. This avoids blindly duplicating uncertain deliveries; it is not an exactly-once delivery guarantee. Broadcasts are separate from file-link delivery and are not auto-deleted.

### Repository structure

| Path | Responsibility |
|---|---|
| `filenest/__main__.py` | Handlers, owner panel, delivery and background maintenance |
| `filenest/store.py` | SQLite schema, settings, queues and consistent backup |
| `filenest/ui.py` | Persian / English user messages |
| `tests/` | Offline persistence and delivery authorization tests |
| `assets/banner.svg` | Repository banner |
| `.github/workflows/ci.yml` | Windows/Linux test matrix and container build |
| `.env.example` | Placeholder configuration; no real credentials |
| `Dockerfile`, `compose.yaml` | Persistent single-instance deployment |
| `docs/ACCEPTANCE.md` | Manual Telegram verification checklist |

### Limits and operational notes

- File IDs belong to the bot that received them. Changing the token to a different bot may make existing files unusable. They are not portable backups of the media bytes.
- This implementation resends existing Telegram file IDs; it does not download files to the host, fetch arbitrary URLs, or guarantee a particular maximum media size. Telegram applies its current platform and method limits. Photo uploads can be compressed by Telegram; upload as a document when byte preservation matters.
- The 5-second repeat cooldown for the last requested link is in memory and resets on restart. It limits accidental repeated taps, not distributed abuse. No global storage quota is enforced.
- Deletion is best-effort. Telegram generally restricts deletion of older messages; outages longer than its deletion window can leave messages undeleted. An unresolvable deletion is removed from the queue and a generic audit event is recorded.
- There is a small failure window between Telegram accepting a send and SQLite recording it. A process crash in that interval can leave an untracked message.
- Database backup/export contains private user IDs. Backups are delivered through Telegram to the owner; protect that chat and downloaded copies.
- `/delete_me` removes the user profile and delivery history, except the minimal ban marker. Existing deletion jobs remain so scheduled cleanup can still happen. Historical broadcasts and audit records, Telegram copies and external backups are not purged by that command.
- SQLite is not encrypted. Use host access controls and encrypted backups. The owner should publish a privacy policy appropriate to their deployment.
- Draft upload form state is in memory. Completed file records and all persistent queues survive restart; unfinished forms must be started again or their draft deleted.

### Validation

The reviewed version passes **26 offline tests**. See [the build report](docs/BUILD_REPORT.md) for the scope and remaining live checks.

```bash
python -m unittest discover -s tests -v
python -m compileall -q filenest
```

Tests use a temporary SQLite database and mocked Telegram calls; no token or network is required. They cover banned users, inactive links, membership policy, file-ID delivery, deletion persistence, backup consistency, share-code format and ambiguous broadcast recovery. They do not establish real Telegram or Docker behavior. Run the [acceptance checklist](docs/ACCEPTANCE.md) with two accounts before launch. GitHub Actions is configured but its hosted result is only known after pushing.

### Troubleshooting

| Symptom | Check |
|---|---|
| Startup rejects configuration | Replace token and sample owner ID; run from repository root |
| Bot does not answer | Process/container running; outbound Telegram connectivity; valid token |
| Polling conflict | Another process is using the same token |
| Membership cannot be checked | Bot is an admin in every configured channel; ID and join link are correct |
| File unavailable | Original bot token retained; media accessible; Telegram method constraints |
| Files are not deleted on time | Host uptime, network access, pending queue and Telegram deletion limits |

### Publishing on GitHub

Upload the contents of this directory as your repository root. Include the hidden `.github`, `.gitignore`, `.dockerignore` and `.env.example` files. Never include `.env`, `data/`, virtual environments, database backups or real tokens. The banner uses a relative path and works without a hard-coded repository name. Review [SECURITY.md](SECURITY.md), run the tests and perform live acceptance testing before announcing a release.

## License

[MIT](LICENSE) © 2026 iArvin0. Built using [python-telegram-bot](https://python-telegram-bot.org/). This is an independent project and is not affiliated with Telegram.
