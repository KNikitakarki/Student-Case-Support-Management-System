# 5. Deployment guide

This guide explains how to run the app safely: first on your own computer, then on a real server for the support service.

## 5.1 On your own computer

Follow **Run it on your computer** in the [README](../README.md). It uses the development settings: debug mode is on, cookies work without HTTPS, and `flask seed-demo` adds the invented demo data. Never use these settings on a real server.

## 5.2 The settings file (`.env`)

The app reads its settings from a file called `.env` in the project folder. Copy `.env.example` to `.env` and fill it in.

| Setting | What it is | Live server |
|---|---|---|
| `APP_CONFIG` | `development`, `testing` or `production` | `production` |
| `SECRET_KEY` | Signs the session cookie, so nobody can fake a login | A new random key |
| `FERNET_KEY` | Encrypts case text, messages and staff notes | A new random key |
| `USERS_DATABASE_URL` | Where the user accounts are kept | `sqlite:///users.db` (inside `instance/`) |
| `CASES_DATABASE_URL` | Where the cases are kept | `sqlite:///cases.db` (inside `instance/`) |

Make the two keys with these commands, and paste each result into `.env`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Rules for the keys:
- **Never put `.env` in git.** `.gitignore` already leaves it out.
- **Use different keys** on your computer and on the live server.
- **Only the app may read `.env`** on the server: `chmod 600 .env`.
- **Keep a safe copy of `FERNET_KEY`** in the university's password manager, away from the backups. Without it, the encrypted text can never be read again. If the key and a backup are stolen together, the encryption doesn't help.
- The app **refuses to start** if `SECRET_KEY` or `FERNET_KEY` is missing.

## 5.3 On a real server

```mermaid
flowchart LR
    browser["Browser"] -- "HTTPS (port 443)" --> nginx["nginx<br/>HTTPS certificate"]
    nginx -- "port 8000, inside the server only" --> gunicorn["gunicorn<br/>runs the Flask app"]
    gunicorn --> users[("users.db")]
    gunicorn --> cases[("cases.db")]
    env[[".env keys"]] -.-> gunicorn
```

- **nginx** is the web server that faces the internet. It handles HTTPS, so everything sent between the browser and the server is encrypted.
- **gunicorn** runs the Flask app. Flask's own server (`flask run`) is only for development.
- Only nginx can reach gunicorn, because gunicorn listens inside the server only (`127.0.0.1`).

### Steps

These steps are for an Ubuntu Linux server. `support.example.ac.uk` stands for the real web address.

**1. Prepare the server.** Install updates and turn on automatic security updates. Allow only ports 22 (SSH, with key login only), 80 and 443 through the firewall. Install Python 3.12, nginx and git.

**2. Make a user just for the app,** so a problem in the app can't reach the rest of the server:

```bash
sudo adduser --system --group --home /srv/student-support support
```

**3. Get the code and the libraries.** Run steps 3 – 5 as the `support` user (`sudo -u support bash`). Install only `requirements.txt`: the test tools aren't needed on a live server.

```bash
cd /srv/student-support
git clone https://github.com/KNikitakarki/Student-Case-Support-Management-System.git app-code
cd app-code
git checkout v1.0.0
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**4. Create `.env`** as in 5.2, with `APP_CONFIG=production` and two new keys. Then lock it down: `chmod 600 .env`.

**5. Create the databases and the first admin.** `create-admin` asks for a name, an email and a password. The password is typed twice and never shown. Don't run `seed-demo`: the demo password is public, so the app refuses to add demo data in production.

```bash
.venv/bin/flask --app wsgi init-db
.venv/bin/flask --app wsgi create-admin
chmod 700 instance
chmod 600 instance/*.db
```

The admin then creates every other account from the **Users** page.

**6. Run the app with gunicorn,** as a service that starts again by itself after a crash or a restart. Save this as `/etc/systemd/system/student-support.service`:

```ini
[Unit]
Description=Student Support app
After=network.target

[Service]
User=support
WorkingDirectory=/srv/student-support/app-code
ExecStart=/srv/student-support/app-code/.venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Then start it: `sudo systemctl enable --now student-support`.

**7. Put nginx in front, with HTTPS.** Get a free certificate with `sudo certbot --nginx -d support.example.ac.uk` (Let's Encrypt). The nginx site should look like this:

```nginx
server {
    listen 80;
    server_name support.example.ac.uk;
    # send everyone to HTTPS
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name support.example.ac.uk;
    ssl_certificate     /etc/letsencrypt/live/support.example.ac.uk/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/support.example.ac.uk/privkey.pem;

    # the app refuses anything bigger than 64 KB, so nginx does too
    client_max_body_size 64k;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

nginx passes on each visitor's real address (`X-Forwarded-For`). In production the app reads it, so the login limit counts each visitor separately. Each of the 2 gunicorn workers keeps its own count, so one visitor can get up to 20 login tries a minute (see the evaluation).

**8. Check it.** Open `https://support.example.ac.uk`, log in as the admin, and check:
- the padlock shows in the browser;
- `http://` sends you to `https://`;
- a page that doesn't exist shows the friendly error page, with no error details.

## 5.4 What production changes

`APP_CONFIG=production` turns these on (see `app/config.py`):

| Setting | What it does |
|---|---|
| Debug off | Error pages never show code or internal details |
| `SESSION_COOKIE_SECURE` | The login cookie is only sent over HTTPS |
| `Strict-Transport-Security` header | The browser always uses HTTPS for this site |
| Demo data blocked | `flask seed-demo` refuses to run |
| Real visitor address | The login limit counts each visitor, not nginx (each gunicorn worker counts on its own) |

These stay on everywhere: HttpOnly and SameSite cookies, the 30-minute session timeout, CSRF tokens, the Content Security Policy and other security headers, and the 64 KB request limit.

## 5.5 Backups

Losing the databases would stop the service, so back them up every night.

- **Copy safely while the app runs:** `sqlite3 instance/cases.db ".backup /srv/backups/cases-$(date +%F).db"`, and the same for `users.db`.
- **Encrypt the backups** before they leave the server (for example with `gpg`), and keep them somewhere else, such as the university's backup storage.
- **Keep `FERNET_KEY` apart** from the backups (see 5.2).
- **Delete old backups** in line with the university's retention policy (see ER5 in the requirements).
- **Test a restore** every month: copy a backup into a test server's `instance/` folder and log in.

## 5.6 Keeping it up to date

- **Libraries:** every month, run `pip-audit -r requirements.txt`. If a library has a known problem, update its version in `requirements.txt`, run all the tests, then release.
- **Our code:** run `bandit -r app` and all the tests before every release.
- **Releases:** each release is a tagged version on GitHub (for example `v1.0.0`). To update the server: `git fetch --tags`, `git checkout <new tag>`, `.venv/bin/pip install -r requirements.txt`, `sudo systemctl restart student-support`.
- **Watch the audit log** for many failed logins or locked accounts.
- **New keys:** if a key may have leaked, make a new `SECRET_KEY` straight away (everyone is logged out). A new `FERNET_KEY` also means encrypting all the saved text again with the new key, so plan that carefully.

## 5.7 Containers (optional)

The app could also run in a Docker container. We didn't add one, because the steps above are simpler for one small server. If the service grows, a container would make the server set-up repeatable.
