# Changelog

## 0.1.4 — Delivery and access fixes

- Evaluate channel rules even if a separate channel check fails.
- Let users open different file links back to back and show feedback on repeat taps.
- Retry a short Telegram rate limit once without replaying files already sent.
- Recheck account eligibility before claiming each broadcast recipient.

## 0.1.3 — User menu and button colors

- Add a bilingual user menu with file guidance, help, language and privacy.
- Add blue, green and red markers alongside native Telegram button styles.

## 0.1.2 — Owner dashboard and delivery fixes

- Add colored buttons, grouped owner menus and upload controls.
- Add editable link captions and schedule their deletion with the delivered files.
- Prevent a bare start or language change from replaying earlier links.
- Process scheduled deletions independently of the broadcast queue.

## 0.1.1 — Review improvements

- Fix GIF classification, stale owner input modes and broadcast/deletion worker interference.
- Make broadcast enqueue atomic and recheck cancellation between recipients.
- Add per-link deletion overrides, per-link delivery counts and broadcast queue controls.
- Expand offline regression coverage to 19 tests; add queue/lookup indexes and automatic schema migration.

## 0.1.0 — Initial source release

- Single-file and multi-file Telegram deep links.
- Bilingual owner panel, membership checks, moderation and runtime settings.
- Persistent best-effort deletion queue and confirmed broadcast workflow.
- SQLite backup, CSV export, audit log and account-data deletion.
- Docker deployment, offline tests and GitHub Actions configuration.

Live Telegram and deployment acceptance remain required before production launch.
