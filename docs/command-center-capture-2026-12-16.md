# Isolated command-center capture — 2026-12-16

## Result

The bounded capture did not reach Chromium. No screenshot was promoted or changed, and no UI score or model claim was made.

## Runtime isolation

- Repository head: `01c0041` (the pushed `browser_bridge.py` SSE fix)
- Database: fresh repository-local SQLite file created for this run
- API port: dynamically reserved loopback port
- Browser scope: command center only; desktop and mobile viewports were not reached

## Exact blocker

The isolated Uvicorn process logged:

```text
INFO:     Started server process [7372]
INFO:     Waiting for application startup.
```

The remaining probe was:

```text
GET /api/v1/health/live
```

It never returned HTTP 200 before the 50-second bounded stop. Because the health endpoint never became available, the browser capture never started and there is no valid console-error, request-failure, or desktop/mobile-overflow result to report. The process was stopped and no server process remains.

## Artifact policy

Existing screenshots were left unchanged. The temporary run directory is retained locally as startup evidence; it contains the fresh partial SQLite database, empty staging/generated directories, and the Uvicorn log. No active process remains.

## Bounded startup diagnosis

The failure was reproduced against a fresh repository-local SQLite database before the fix. A faulthandler trace placed the process in SQLAlchemy's `Base.metadata.create_all()` DDL execution, before the terminal-count query or `seed_database()` call. It was a slow startup path, not an application request deadlock.

Two facts were independently measured on this host:

- A raw one-table SQLite transaction on the repository's E: volume took 11.550 seconds; the same in-memory transaction took 0.000 seconds. This explains why repeated SQLite DDL exceeded the bounded startup window on this filesystem.
- The lifespan performed `Base.metadata.create_all()` and then called `seed_database(reset=True)`, whose reset path dropped and recreated the complete schema a second time. That duplicate DDL was a reproducible application-level performance defect.

The safe fix is now in `apps/api/harborvision/main.py`: API lifespan no longer performs schema DDL or a destructive seed. The documented release sequence remains `alembic upgrade head`, followed by `python -m harborvision.seed`, before serving traffic. Regression coverage is in `tests/test_startup.py`.

After the fix, the same bounded fresh-database trace reached `/api/v1/health/live` with HTTP 200 at 5.4 seconds and logged `Application startup complete`. No browser capture, screenshot update, UI score, or model evidence was produced during this diagnosis.
