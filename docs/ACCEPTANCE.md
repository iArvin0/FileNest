# Pre-release acceptance checklist

Use a dedicated test bot, an owner account and a separate recipient account. Do not use private production files.

- [ ] Confirm a non-owner cannot use `/admin` or owner callbacks.
- [ ] Choose Persian and English; check user messages and the owner panel.
- [ ] Upload every supported media type; publish single- and multi-file links.
- [ ] Check file order, captions, saving and forwarding.
- [ ] Confirm drafts and disabled/deleted links do not deliver.
- [ ] Set deletion to 60 seconds, verify deletion, then test 0 (disabled).
- [ ] Restart after delivery but before expiry; verify queued deletion resumes.
- [ ] Change timer after delivery; confirm earlier jobs keep their original due times.
- [ ] Add public and private channels with the bot as admin; test all/any policies.
- [ ] Test nonmember, pending join request, accepted member and bot admin removal.
- [ ] Verify banned recipients cannot receive links; verify unban restores access.
- [ ] Send a text and media broadcast; verify preview, cancellation, confirmation and report.
- [ ] Restart during broadcast; verify pending recipients resume and ambiguous sends are not replayed.
- [ ] Export CSV and backup; restore a backup offline and verify records.
- [ ] Test `/delete_me`; confirm a banned user cannot bypass moderation through deletion.
- [ ] Build Docker and run Compose on the target host; restart and verify volume persistence.
- [ ] Review privacy text, repository exclusions and token handling before public release.

Record the date, host, Python version and pass/fail results in your release notes. Automated offline tests do not replace this checklist.
