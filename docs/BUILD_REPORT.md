# Local verification

- Python: 3.13.12 on Windows.
- python-telegram-bot: 22.8.
- Offline unit tests: **26 passed**.
- Ruff lint and formatting checks: passed.
- Python source compilation: passed.
- No BotFather token was requested or used during development.
- Live Telegram delivery, actual media size limits, channel permissions and scheduled deletion against Telegram have not been verified.
- Docker is not installed in the development environment; image build and Compose runtime have not been verified locally. CI includes a container build job.

Async tests required execution outside the restricted runner because Python's event loop initializes local sockets. All Telegram operations in these tests are mocked; no Telegram request is made.

See [ACCEPTANCE.md](ACCEPTANCE.md) before production launch.

## Review fixes and additions

- Broadcast flood waits now persist a due time instead of sleeping inside the deletion worker.
- Broadcast confirmation and recipient creation use one transaction; repeated confirmation is idempotent.
- A cancelled broadcast is checked before sending each remaining recipient.
- Banned/deleted recipients are marked skipped rather than left pending forever.
- GIF uploads are recognized before their document fallback field.
- Switching owner panels clears the previous input mode and upload session.
- Per-link deletion settings can inherit the global delay or override it, including disabling deletion.
- Link details display completed deliveries; broadcast queue lists recent jobs and cancellation controls.
- Database indexes support file lookup and queue scans; existing schemas migrate automatically.
- Incomplete delivery records are marked partial after restart.
