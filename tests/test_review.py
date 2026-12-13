import asyncio
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telegram.error import RetryAfter, TimedOut

from filenest.__main__ import (
    callback,
    incoming,
    maintenance,
    deliver,
    deletion_worker,
    start,
    admin_menu,
)
from filenest.store import Store


class ReviewTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db.sqlite3")
        self.bot = SimpleNamespace(
            delete_message=AsyncMock(),
            copy_message=AsyncMock(),
            send_message=AsyncMock(),
            send_document=AsyncMock(
                return_value=SimpleNamespace(chat_id=42, message_id=10)
            ),
        )
        self.app = SimpleNamespace(
            bot_data={"store": self.store, "owner": 1}, bot=self.bot
        )
        self.message = SimpleNamespace(
            reply_text=AsyncMock(), text="", caption=None, animation=None, document=None
        )
        self.update = SimpleNamespace(
            effective_user=SimpleNamespace(id=1),
            effective_chat=SimpleNamespace(type="private"),
            effective_message=self.message,
            message=self.message,
        )
        self.ctx = SimpleNamespace(application=self.app, bot=self.bot, user_data={})

    def tearDown(self):
        self.store.db.close()
        self.temp.cleanup()

    async def tick(self, worker=maintenance):
        with patch(
            "filenest.__main__.asyncio.sleep",
            new=AsyncMock(side_effect=asyncio.CancelledError),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await worker(self.app)

    async def test_due_message_deleted_and_queue_removed(self):
        self.store.schedule(42, 9, -1)
        await self.tick(deletion_worker)
        self.bot.delete_message.assert_awaited_once_with(42, 9)
        self.assertFalse(self.store.rows("SELECT * FROM deletions"))

    async def test_transient_delete_failure_keeps_job(self):
        self.store.schedule(42, 9, -1)
        self.bot.delete_message.side_effect = TimedOut()
        await self.tick(deletion_worker)
        job = self.store.rows("SELECT * FROM deletions")[0]
        self.assertEqual(job["attempts"], 1)
        self.assertGreater(job["due"], time.time())

    async def test_broadcast_floodwait_is_persisted_without_blocking_worker(self):
        self.store.user(42)
        job = self.store.execute(
            "INSERT INTO broadcasts(chat,message,created) VALUES(1,2,?)", (time.time(),)
        ).lastrowid
        self.store.queue_broadcast(job)
        self.bot.copy_message.side_effect = RetryAfter(120)
        await self.tick()
        self.assertGreater(
            self.store.rows("SELECT next_due FROM broadcasts")[0]["next_due"],
            time.time() + 100,
        )
        self.assertEqual(
            self.store.rows("SELECT status FROM broadcast_targets")[0]["status"],
            "pending",
        )

    async def test_nonowner_callback_cannot_change_settings(self):
        self.update.effective_user.id = 42
        self.update.callback_query = SimpleNamespace(
            answer=AsyncMock(), data="a:mode:any", message=self.message
        )
        await callback(self.update, self.ctx)
        self.assertEqual(self.store.get("join_mode", "all"), "all")

    async def test_animation_not_misclassified_as_document(self):
        code = self.store.bundle("GIF")
        self.ctx.user_data.update(state="upload", upload_code=code)
        self.message.animation = SimpleNamespace(file_id="animation-id")
        self.message.document = SimpleNamespace(file_id="document-id")
        await incoming(self.update, self.ctx)
        self.assertEqual(
            self.store.rows("SELECT kind FROM files")[0]["kind"], "animation"
        )

    async def test_per_link_timer_can_disable_global_deletion(self):
        self.update.effective_user.id = 42
        code = self.store.bundle("test")
        self.store.execute("UPDATE bundles SET delete_seconds=0 WHERE code=?", (code,))
        self.store.execute(
            "INSERT INTO files(bundle,kind,file_id) VALUES(?,?,?)",
            (code, "document", "id"),
        )
        await deliver(self.update, self.ctx, code)
        self.bot.send_document.assert_awaited_once()
        self.assertFalse(self.store.rows("SELECT * FROM deletions"))

    async def test_repeated_confirmation_does_not_duplicate_recipients(self):
        self.store.user(42)
        job = self.store.execute(
            "INSERT INTO broadcasts(chat,message,created) VALUES(1,2,?)", (time.time(),)
        ).lastrowid
        self.assertTrue(self.store.queue_broadcast(job))
        self.assertFalse(self.store.queue_broadcast(job))
        self.assertEqual(len(self.store.rows("SELECT * FROM broadcast_targets")), 1)

    async def test_opening_other_panel_exits_upload_form(self):
        self.ctx.user_data.update(state="upload", upload_code="old")
        self.update.callback_query = SimpleNamespace(
            answer=AsyncMock(), data="a:stats", message=self.message
        )
        await callback(self.update, self.ctx)
        self.assertNotIn("state", self.ctx.user_data)
        self.assertNotIn("upload_code", self.ctx.user_data)

    async def test_empty_start_and_language_change_do_not_replay_file(self):
        self.update.effective_user.id = 42
        self.ctx.args = []
        self.ctx.user_data["pending"] = "old-code"
        with patch("filenest.__main__.deliver", new=AsyncMock()) as deliver_mock:
            await start(self.update, self.ctx)
            self.update.callback_query = SimpleNamespace(
                answer=AsyncMock(), data="lang:en", message=self.message
            )
            await callback(self.update, self.ctx)
            deliver_mock.assert_not_awaited()
        self.assertNotIn("pending", self.ctx.user_data)
        self.assertEqual(self.store.user(42)["lang"], "en")

    async def test_link_caption_and_file_are_both_scheduled(self):
        self.update.effective_user.id = 42
        code = self.store.bundle("example")
        self.store.execute(
            "UPDATE bundles SET link_caption=? WHERE code=?", ("Link caption", code)
        )
        self.store.execute(
            "INSERT INTO files(bundle,kind,file_id,caption) VALUES(?,?,?,?)",
            (code, "document", "id", "Original caption"),
        )
        self.bot.send_message.return_value = SimpleNamespace(chat_id=42, message_id=8)
        await deliver(self.update, self.ctx, code)
        self.bot.send_message.assert_awaited_once_with(
            chat_id=42, text="Link caption", protect_content=False
        )
        self.assertEqual(
            self.bot.send_document.await_args.kwargs["caption"], "Original caption"
        )
        self.assertEqual(
            {row["message"] for row in self.store.rows("SELECT * FROM deletions")},
            {8, 10},
        )

    def test_dashboard_sends_telegram_button_styles(self):
        markup = admin_menu("fa", "library").to_dict()
        styles = [
            button["style"] for row in markup["inline_keyboard"] for button in row
        ]
        self.assertEqual(styles, ["success", "primary", "primary"])

    async def test_user_menu_and_privacy_buttons_have_colors(self):
        self.update.effective_user.id = 42
        self.ctx.args = []
        await start(self.update, self.ctx)
        markup = self.message.reply_text.await_args.kwargs["reply_markup"].to_dict()
        buttons = {
            b["callback_data"]: b for row in markup["inline_keyboard"] for b in row
        }
        self.assertEqual(buttons["u:receive"]["style"], "success")
        self.assertTrue(buttons["u:receive"]["text"].startswith("🟢 "))
        self.assertEqual(buttons["u:privacy"]["style"], "primary")
        self.assertNotIn("a:home", buttons)
        self.update.callback_query = SimpleNamespace(
            answer=AsyncMock(), data="u:privacy", message=self.message
        )
        await callback(self.update, self.ctx)
        markup = self.message.reply_text.await_args.kwargs["reply_markup"].to_dict()
        delete = markup["inline_keyboard"][0][0]
        self.assertEqual(delete["style"], "danger")
        self.assertTrue(delete["text"].startswith("🔴 "))
