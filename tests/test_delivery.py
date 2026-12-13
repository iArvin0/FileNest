import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telegram.error import RetryAfter, TimedOut

from filenest.__main__ import deliver, membership
from filenest.store import Store


class DeliveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db.sqlite3")
        self.message = SimpleNamespace(reply_text=AsyncMock())
        self.update = SimpleNamespace(
            effective_user=SimpleNamespace(id=42), effective_message=self.message
        )
        self.bot = SimpleNamespace(
            send_document=AsyncMock(
                return_value=SimpleNamespace(chat_id=42, message_id=9)
            ),
            get_chat_member=AsyncMock(),
        )
        self.ctx = SimpleNamespace(
            application=SimpleNamespace(bot_data={"store": self.store, "owner": 1}),
            bot=self.bot,
            user_data={},
        )
        self.code = self.store.bundle("test")
        self.store.execute(
            "INSERT INTO files(bundle,kind,file_id) VALUES(?,?,?)",
            (self.code, "document", "file-id"),
        )

    def tearDown(self):
        self.store.db.close()
        self.temp.cleanup()

    async def test_delivery_uses_file_id_allows_saving_and_schedules_deletion(self):
        await deliver(self.update, self.ctx, self.code)
        self.bot.send_document.assert_awaited_once_with(
            chat_id=42, document="file-id", protect_content=False
        )
        self.assertEqual(len(self.store.rows("SELECT * FROM deletions")), 1)
        self.assertEqual(
            self.store.rows("SELECT status FROM deliveries")[0]["status"], "complete"
        )

    async def test_disabled_link_cannot_deliver(self):
        self.store.execute("UPDATE bundles SET active=0")
        await deliver(self.update, self.ctx, self.code)
        self.bot.send_document.assert_not_awaited()

    async def test_banned_user_cannot_deliver(self):
        self.store.user(42)
        self.store.execute("UPDATE users SET banned=1 WHERE id=42")
        await deliver(self.update, self.ctx, self.code)
        self.bot.send_document.assert_not_awaited()

    async def test_membership_all_and_any_modes(self):
        for cid in (1, 2):
            self.store.execute(
                "INSERT INTO channels VALUES(?,?,?)", (cid, "https://t.me/test", "test")
            )
        self.bot.get_chat_member.side_effect = [
            SimpleNamespace(status="member"),
            SimpleNamespace(status="left"),
        ]
        self.assertFalse(await membership(self.ctx, 42))
        self.store.set("join_mode", "any")
        self.bot.get_chat_member.side_effect = [
            SimpleNamespace(status="member"),
            SimpleNamespace(status="left"),
        ]
        self.assertTrue(await membership(self.ctx, 42))

    async def test_nonmember_never_receives_file(self):
        self.store.execute(
            "INSERT INTO channels VALUES(?,?,?)", (1, "https://t.me/test", "test")
        )
        self.bot.get_chat_member.return_value = SimpleNamespace(status="left")
        await deliver(self.update, self.ctx, self.code)
        self.bot.send_document.assert_not_awaited()

    async def test_membership_error_does_not_override_a_decisive_result(self):
        for cid in (1, 2):
            self.store.execute(
                "INSERT INTO channels VALUES(?,?,?)", (cid, "https://t.me/test", "test")
            )
        self.store.set("join_mode", "any")
        self.bot.get_chat_member.side_effect = [
            TimedOut(),
            SimpleNamespace(status="member"),
        ]
        self.assertTrue(await membership(self.ctx, 42))
        self.bot.get_chat_member.side_effect = [
            TimedOut(),
            SimpleNamespace(status="left"),
        ]
        with self.assertRaises(TimedOut):
            await membership(self.ctx, 42)
        self.store.set("join_mode", "all")
        self.bot.get_chat_member.side_effect = [
            TimedOut(),
            SimpleNamespace(status="left"),
        ]
        self.assertFalse(await membership(self.ctx, 42))

    async def test_cooldown_does_not_block_a_different_link(self):
        other = self.store.bundle("other")
        self.store.execute(
            "INSERT INTO files(bundle,kind,file_id) VALUES(?,?,?)",
            (other, "document", "second-file"),
        )
        await deliver(self.update, self.ctx, self.code)
        await deliver(self.update, self.ctx, self.code)
        await deliver(self.update, self.ctx, other)
        self.assertEqual(
            [
                call.kwargs["document"]
                for call in self.bot.send_document.await_args_list
            ],
            ["file-id", "second-file"],
        )

    async def test_short_flood_wait_retries_and_schedules_the_file(self):
        self.bot.send_document.side_effect = [
            RetryAfter(1),
            SimpleNamespace(chat_id=42, message_id=9),
        ]
        with patch("filenest.__main__.asyncio.sleep", new=AsyncMock()):
            await deliver(self.update, self.ctx, self.code)
        self.assertEqual(self.bot.send_document.await_count, 2)
        self.assertEqual(len(self.store.rows("SELECT * FROM deletions")), 1)
