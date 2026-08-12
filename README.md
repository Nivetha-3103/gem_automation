# gem-automation

Two login flows, deliberately treated differently:

- **`--gra`** — GRA/VA portal login (username + password, no CAPTCHA). Fully automated.
- **`--gem`** — GeM SSO login. **Assisted only**: the script fills the User ID field
  and then stops. It does not read, solve, or submit the CAPTCHA, and it does not
  touch the password field on the next screen — that's on purpose, since defeating
  GeM's CAPTCHA would circumvent a protection the site puts there deliberately and
  would likely violate GeM's terms of use. You finish that part by hand in the
  visible browser window.

## Setup

```bash
cd gem-automation
uv sync
uv run playwright install chromium
cp .env.example .env
# edit .env with real values (GRA_USERNAME/GRA_PASSWORD, GEM_USER_ID, etc.)
```

## Run

```bash
# GeM — assisted, headed only (headless has no human to solve the CAPTCHA)
uv run app.py --gem

# GRA — automated, headed (visible browser, slowed down for debugging)
uv run app.py --gra

# GRA — automated, headless (background, no UI)
uv run app.py --headless --gra
```

Notes:

- `--headless --gem` will log a warning and stop, since there's no way for a
  human to complete the CAPTCHA without a visible window.
- Credentials come only from `.env` (via `python-dotenv`) and are masked in all
  log output — never printed in full, never logged in plaintext.
- Selectors are based on the current GeM/GRA page markup and may need updating
  if either site's layout changes.
