# DIABLO GLORY WEB PANEL

## Run on Termux / Linux / hosting

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:20000` locally, or your hosting URL.

## Login
Default first-run credentials:
- Username: `admin`
- Password: `diablo123`

**Change these before exposing the panel to the public internet:**

```bash
export DIABLO_ADMIN_USER="your-admin"
export DIABLO_ADMIN_PASS="a-long-unique-password"
export DIABLO_SECRET_KEY="a-long-random-secret"
python app.py
```

On Windows PowerShell use `$env:DIABLO_ADMIN_USER="your-admin"` etc.

## Important
- Upload JSON must be a list of objects with `uid` and `password`.
- The dashboard masks passwords and tokens in its account table.
- Start launches the existing `main.py --autoload` engine. It uses `accounts.json`.
- Do not run multiple copies of the engine at once.
- Keep the panel behind a trusted host / HTTPS and use a strong password.
- `ZXFF_pb2.py`, `ZXTeam_pb2.py`, and related protobuf filenames are internal protocol module names; they are intentionally preserved so the original imports continue working.
