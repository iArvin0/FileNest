# Contributing

Open an issue describing the user-visible problem before substantial changes. Keep changes focused and preserve both Persian and English interfaces.

Use Python 3.11 or newer, install `requirements.txt`, and run:

```bash
python -m unittest discover -s tests -v
python -m compileall -q filenest
```

Add behavior tests for authorization, persistence and delivery changes. Never commit credentials or real user data. Describe what changed and which checks ran in pull requests. Schema changes must preserve existing deployments and document migration/backup requirements.
