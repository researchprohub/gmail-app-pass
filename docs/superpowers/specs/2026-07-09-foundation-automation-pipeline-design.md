# Spec: Gmail SMTP Forge Pro — Foundation (Real Automation Pipeline + Persistent Sessions)

**Date:** 2026-07-09
**Status:** Approved (user: "yes but these should not be optional but compulsory")
**Scope:** Subsystem 1 of 5 (decomposed build). Foundation layer everything else builds on.

---

## 1. Goal

Replace the stub automation worker with a real, resumable pipeline that, for **every** account, runs the full sequence:

```
GmailLogin.login()  ->  TwoFactorHandler.handle()  ->  AppPasswordCreator.create()  ->  ProfileEditor.apply_batch()
```

The sequence is **compulsory** — no stage is skipped per account. Within `ProfileEditor`, individual sub-edits (photo/name/signature/reply-to) still honor their per-field toggles, but the profile step is always invoked.

Sessions (cookies + local storage) persist so a logged-in account can be reused later without re-authenticating ("save cookies & storage, reusable anytime without errors"). Browser engine is **auto**: self-hosted CloakBrowser if configured, else local Playwright profile.

---

## 2. Architecture

### 2.1 New module: `core/automation/automation_engine.py`
- `AutomationEngine(settings)` owns the run loop and step orchestration.
- `run(accounts, profile_settings, progress_cb, done_cb)` — async; for each account:
  1. `context, page = await browser.launch_for_account(account)`
  2. `res = await GmailLogin(...).login(page, account.email, account.password, account)`
     - on `2FA_REQUIRED` -> `await TwoFactorHandler(...).handle(page, account)`
     - on `RECOVERY_CONFIRM_REQUIRED` -> attempt recovery auto-fill (already in GmailLogin) or mark needs-manual
  3. once `LOGGED_IN` -> `await AppPasswordCreator(...).create(page)`
  4. `await ProfileEditor(...).apply_batch(page, account, profile_settings)`
  5. record outcome in `SessionVault`
  6. close context; stop remote container if applicable
- Emits `progress(account_index, total, status_dict)` so the UI updates status/results live.
- Honors `max_retries`; on recoverable failure (e.g. wrong password detected transiently) retries, else marks account `status` with the failure reason.

### 2.2 `AppPasswordsTab` wiring
- Replace the inner `_Worker(QThread)` stub with a `QThread` that drives `AutomationEngine.run(...)` via `asyncio.run`/`asyncio.run_coroutine_threadsafe`.
- Pass the real `Account` object (not just email) so `GmailLogin` recovery handling and `TwoFactorHandler` TOTP engage.
- Progress signals update the results table + status bar; completion re-emits `process_done`.

### 2.3 `core/session_vault.py` (new)
- Tracks per-account session state: `email_hash`, `engine` (local|remote), `profile_path` or `container_id`, `logged_in` (bool), `expires_at` (epoch or 0), `last_used`.
- Storage: encrypted on disk next to the license store (reuse `LicenseStore`-style Fernet via hardware_id). Path: `~/.gmailsmtpforge/sessions.enc`.
- API: `mark_logged_in(account, engine, locator)`, `is_warm(account)`, `invalidate(account)`, `load()/save()`.
- The engine consults the vault: if an account is already `warm` and not expired, it can skip `GmailLogin` re-auth (optional fast-path) — but the full chain still executes the other steps.

### 2.4 Session persistence mechanisms
- **Local (Playwright):** `BrowserManager` already uses `launch_persistent_context(user_data_dir=~/.gmailsmtpforge/profiles/<email_hash>)` — cookies/localStorage survive between runs automatically. No extra work beyond ensuring the dir is reused (it is).
- **Remote (CloakBrowser):** the manager persists the container profile; on relaunch the same `container_id`/`profile_id` is reused. The vault stores the `container_id` so re-runs attach to the warm container.
- **Reuse without errors:** before trusting a warm session, the engine navigates to a Google page and checks `is_logged_in`; if the session expired/stale, it falls back to full re-login. This prevents "reuse anytime without errors" breakage.

---

## 3. Data flow

```
AccountsTab.accounts()
   -> AppPasswordsTab.Start All
      -> AutomationEngine.run(accounts, profile_settings)
         for each account:
            browser.launch_for_account(account)   # auto engine, persistent profile
            GmailLogin.login(page, email, pw, account)
               -> recovery confirm (if prompted, uses account.recovery_email)
            TwoFactorHandler.handle(page, account)  # TOTP auto / prompt / SMS wait
            AppPasswordCreator.create(page)         # 16-char app password
            ProfileEditor.apply_batch(page, account, profile_settings)
            SessionVault.mark_logged_in(...)
            export row (email, app_password, status)
```

---

## 4. Error handling

- Each step returns a `status` dict (`{status, detail, page}`). Engine maps to `Account.status`:
  - `LOGGED_IN`, `APP_PASSWORD_CREATED`, `COMPLETE` (success path)
  - `WRONG_PASSWORD`, `ACCOUNT_DISABLED`, `CAPTCHA_DETECTED`, `2FA_FAILED`, `APP_PASSWORD_FAILED`, `REAUTH_REQUIRED`, `RECOVERY_CONFIRM_REQUIRED` (failure paths with reasons)
- Recoverable (CAPTCHA, transient network) honored by `max_retries`; permanent (wrong password, disabled) fails fast.
- Exceptions in any step are caught, recorded on the account, and the run continues to the next account (never aborts the batch).

---

## 5. Testing

- **Unit (offline):** `test_session_vault.py` — encrypt/decrypt round-trip, warm/expired logic, invalidate. `test_automation_engine.py` — step sequencing with faked page objects (mock `GmailLogin`/`TwoFactorHandler`/`AppPasswordCreator`/`ProfileEditor`) asserting the full chain runs in order for every account and never skips a stage.
- **Integration (manual, needs browser + real Google):** run against a small test account list; verify app password extracted, profile applied, session reusable on second run.

---

## 6. Out of scope (later subsystems)

- Mass profile-photo UI (subsystem 2) — engine calls existing `ProfileEditor.change_profile_photo`; the bulk *UI* comes later.
- Unified dashboard with per-row inbox management (subsystem 3).
- Android UA/device spoofing (subsystem 4) — will add a "device profile" setting the engine passes to `BrowserManager` (e.g. Android Gmail UA + GAIA headers) so Google treats the session as the native app and enables Google Prompt. Designed here only as a future hook (`settings["device_profile"]`), not implemented yet.
- Cookie export/import UI (subsystem 5) — vault persistence covers "reuse"; explicit export/import UI comes later.

---

## Self-review notes
- Compulsory chain confirmed per user. Profile sub-edits still respect toggles (sensible; will confirm if user wants forced-apply).
- "Auto (both)" engine already supported by `BrowserManager._resolve_mode`. Vault is the missing piece.
- No contradictions found; scope is single-subsystem and focused.
