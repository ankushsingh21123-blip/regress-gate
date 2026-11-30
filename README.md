# Regress Gate

Independent AI-assisted portfolio demo for a QA automation internship, using synthetic test runs only. Not an employer assessment, real CI integration, or proof of unaided work.

## Scope
A release gate that records immutable test attempts, exposes flaky cases rather than hiding them behind retries, and blocks releases with missing or failed required checks. Python standard-library HTTP API, SQLite database, and accessible HTML/CSS/JS frontend.

- Required checks: signup, session isolation, application idempotency, keyboard access.
- Every run stores individual attempts and a frozen required-check manifest.
- A failure followed by a pass is FLAKY and still blocks the run.
- Unknown, duplicated or missing cases cannot silently pass.
- Synthetic seed examples show clean, failed and flaky releases.

## Run
`python server.py` then open http://127.0.0.1:8766 . Set `PORT` and `DB_PATH` for hosting. No dependencies, credentials, payments, real applicant data or external API calls.

## Status
Local implementation and tests in progress. Not deployed, not submitted with an application. No claims of production readiness.

## Local verification, 30 November 2026
- 12 unit tests: clean/failed/flaky/missing gates, malformed attempts, atomic rejects, DB update/delete guards and database reopen.
- 19 HTTP checks: JSON-only writes, malformed UTF-8/body/oversize rejection, status codes, exact full-record persistence after process restart, read-only write rejection, no-store/nosniff headers.
- Chrome browser checks: live API results render; hostile label stays inert; keyboard refresh; no horizontal overflow at320/390/1280px. Screens inspected and a narrow mobile result column fixed.
- Not a real CI connector or append-only security boundary: trusted database owners can alter data. Public mode must use READ_ONLY=1. No authentication, multi-user writes, backups or production service guarantee.

MIT License. Copyright2026 Ankush Singh. Permission is granted, free of charge, to use, copy, modify, merge, publish, distribute, sublicense and sell this software, provided this notice is included. THE SOFTWARE IS PROVIDED AS IS, WITHOUT WARRANTY OF ANY KIND.
