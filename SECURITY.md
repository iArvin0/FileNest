# Security and privacy

Do not open a public issue containing tokens, database files, user IDs, private invite links or logs with credentials. For a suspected vulnerability, contact the repository owner privately using the contact method on their GitHub profile.

Keep `.env`, SQLite files and backups private. Rotate a leaked token with BotFather, restart the single bot instance and review host access. Restoring with a different bot identity may invalidate stored file IDs.

Only `OWNER_ID` may administer this bot. Configuration is local and the administrative interface is restricted to private chats. Random deep links grant access to anyone who possesses them and meets channel requirements; they are not passwords. Disable or delete a leaked share link.

SQLite stores numeric user IDs, language, moderation flags, delivery metadata, captions, file IDs, channel configuration and administrative events without encryption. Deploy only on a trusted host. Account deletion retains minimum moderation markers and pending cleanup tasks; external backups and Telegram copies need separate handling.

Media may be copied and forwarded by design. Automatic deletion is best-effort and does not retract saved copies. No end-to-end encryption or guaranteed content erasure is claimed.
