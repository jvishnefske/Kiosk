# Kiosk
A kiosk to automate cash payments and other stuff

# Hardware
* NCR 5965-1014-9090 Touchscreen Monitor
* Dell Optiplex 755 Desktop
* Coinco Mag50B Bill Acceptor
* CH926 Coin Acceptor
* Arduino Nano

# Server
The member web app lives in `software/server` (Flask).

## Configuration
* `SECRET_KEY` (required): a random value of at least 32 characters. It signs
  session cookies and CSRF tokens, so keep it private and never commit it. The
  server refuses to start without it. Generate one with
  `python3 -c 'import secrets; print(secrets.token_hex(32))'`.
* `KIOSK_DATABASE_URI` (optional): SQLAlchemy database URL, default
  `sqlite:///site.db` (created in `software/server/instance/` on first start).
* `FLASK_DEBUG=1` (optional, development only) turns on Flask's debugger.

## Running
```sh
cd software/server
python3 -m pip install --require-hashes -r requirements.txt
export SECRET_KEY=...   # see above
python3 run.py
```
For local development, `./dev.sh` makes up a throwaway `SECRET_KEY` for that
run when none is set.

## Tests and fuzzing
```sh
cd software/server
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m pytest
```
`fuzz/README.md` describes the fuzz target. CI (`.github/workflows`) runs the
tests and a short fuzz run on every pull request, and a longer fuzz run daily.
