import tempfile
import time
import unittest
from pathlib import Path

from filenest.store import Store


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.sqlite3"
        self.store = Store(self.path)

    def tearDown(self):
        self.store.db.close()
        self.temp.cleanup()

    def test_deletion_survives_restart_and_disabled_timer_skips_queue(self):
        self.store.schedule(10, 20, 60)
        self.store.schedule(10, 21, 0)
        self.store.db.close()
        self.store = Store(self.path)
        rows = self.store.rows("SELECT * FROM deletions")
        self.assertEqual(len(rows), 1)
        self.assertGreater(rows[0]["due"], time.time())

    def test_backup_includes_latest_wal_writes(self):
        self.store.user(42)
        backup = Path(self.temp.name) / "backup.sqlite3"
        self.store.backup(backup)
        other = Store(backup)
        self.assertEqual(other.rows("SELECT id FROM users")[0]["id"], 42)
        other.db.close()

    def test_unknown_broadcast_delivery_not_replayed_on_restart(self):
        self.store.execute("INSERT INTO broadcast_targets VALUES(1,42,'sending')")
        self.store.db.close()
        self.store = Store(self.path)
        self.assertEqual(
            self.store.rows("SELECT status FROM broadcast_targets")[0]["status"],
            "unknown",
        )

    def test_share_codes_are_unique_and_deep_link_safe(self):
        codes = {self.store.bundle("test") for _ in range(100)}
        self.assertEqual(len(codes), 100)
        self.assertTrue(
            all(
                len(c) <= 64 and c.replace("-", "").replace("_", "").isalnum()
                for c in codes
            )
        )

    def test_ban_and_language_persist(self):
        self.store.user(42)
        self.store.execute("UPDATE users SET banned=1,lang='en' WHERE id=42")
        self.assertEqual(self.store.user(42)["banned"], 1)
        self.assertEqual(self.store.user(42)["lang"], "en")

    def test_setting_zero_is_preserved(self):
        self.store.set("delete_seconds", 0)
        self.assertEqual(self.store.get("delete_seconds", 60), 0)


if __name__ == "__main__":
    unittest.main()
