# Bohari Katoliki — Django + MySQL

Full-stack version of the original single-file storefront `bohari_katoliki_wauzaji.html`.
The original design, Swahili/English copy, product gallery, cart, discounts, bundles,
teams, newsletter, info modals and WhatsApp checkout are preserved. Product/team/bundle
data and form actions are now backed by Django REST Framework and MySQL.

## Stack

- Python 3.13, Django 6.1, Django REST Framework 3.18
- MySQL 8.4 (bundled portable server in `.mysql/`, port `3307`)
- Token authentication, Django admin
- Frontend: original HTML/CSS/JS, generated as a Django template with DB data injected

## Project layout

```
config/                  Django project (settings, URLConf, WSGI)
shop/                    App: models, serializers, views, admin, migrations
shop/management/commands/seed_shop.py   Import products/teams/bundles + images
templates/index.html     Generated Django template (do not hand-edit)
bohari_katoliki_wauzaji.html            Original source, kept for reference
scripts/build_template.py               Rebuilds templates/index.html
scripts/integration.js / .css           Frontend <-> API glue (auth, cart, orders)
scripts/extract.js                      Extracts legacy JSON from the source HTML
scripts/extracted/                      Extracted products/teams/bundles JSON
scripts/start_mysql.ps1 / stop_mysql.ps1 / run.ps1
media/products/, media/teams/           Seeded image files
```

## Quick start (Windows, no admin required)

```powershell
# 1. Create env + install deps (first time only)
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 2. Copy config and adjust if needed
Copy-Item .env.example .env

# 3. Start MySQL, migrate, seed and run Django
.\scripts\run.ps1
```

Then open <http://127.0.0.1:8000/>.
Dashboard: <http://127.0.0.1:8000/dashboard/> — log in at
<http://127.0.0.1:8000/dashboard/login/> with username `admin`, password `Bohari@2026`
(staff only; change it before deploying). The dashboard manages products, categories,
subcategories, teams, bundles, orders, newsletter, notifications and users without using
Django admin. Django admin at <http://127.0.0.1:8000/admin/> remains available as a fallback.

Manual equivalent:

```powershell
.\scripts\start_mysql.ps1
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_shop
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`seed_shop` is idempotent. Use `python manage.py seed_shop --force` to re-create image files.

## MySQL (portable, port 3307)

- Binaries: `.mysql/mysql-8.4.9-winx64/bin`
- Data: `.mysql/mysql-8.4.9-winx64/data`
- Logs: `.mysql/mysql-8.4.9-winx64/server.err.log`
- Access: `root` with empty password on `127.0.0.1:3307`
- Start/stop: `.\scripts\start_mysql.ps1` / `.\scripts\stop_mysql.ps1`

To use a normal MySQL install instead, edit `.env` (`MYSQL_HOST`, `MYSQL_PORT`,
`MYSQL_USER`, `MYSQL_PASSWORD`) and create the `bohari_katoliki` database.
For a quick SQLite run set `USE_SQLITE=1` in `.env` (migrations + seed still apply).

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/health/` | DB status + product count |
| GET | `/api/products/` | Filters: `category`, `sub`, `type`, `q`, `hidden`, `in_stock`; detail by legacy id e.g. `/api/products/13/` |
| GET | `/api/categories/` | Categories by slug |
| GET | `/api/teams/` | Teams |
| GET | `/api/bundles/` | Bundles with items |
| POST | `/api/newsletter/` | `{email}` |
| POST | `/api/auth/register/` | `{name,email,phone,password,password2}` |
| POST | `/api/auth/login/` | `{login,password}` (email/username/phone) |
| POST | `/api/auth/logout/` | Auth token required |
| GET/PATCH | `/api/auth/profile/` | Auth token required |
| POST | `/api/auth/change-password/` | Auth token required |
| POST | `/api/orders/` | Guest allowed; attaches to user when token sent |
| GET | `/api/orders/` | Current user's orders (staff sees all) |
| GET | `/api/orders/<number>/` | Order detail |

Order totals are computed server-side. Orders with 10+ items get a 10% discount.
Every order creates an in-app `Notification` visible in the admin.

## Rebuilding the template

After editing `bohari_katoliki_wauzaji.html`, `scripts/integration.js` or
`scripts/integration.css`:

```powershell
.\.venv\Scripts\python.exe scripts\build_template.py
```

The build replaces the hardcoded `products`, `TEAMS/TIMG` and `B` arrays with
`{{ products_json|safe }}`, `{{ teams_json|safe }}`, `{{ team_images_json|safe }}`
and `{{ bundles_json|safe }}`, then appends the integration CSS/JS.

## Configuration (`.env`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_DEBUG` | `1` | Debug mode |
| `DJANGO_SECRET_KEY` | dev key | Set a strong secret in production |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated hosts |
| `MYSQL_*` | local MySQL | DB connection |
| `USE_SQLITE` | `0` | `1` to use SQLite |
| `BOHARI_WHATSAPP_NUMBER` | `255714840566` | Checkout WhatsApp number |

## Tests / checks

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Health check: `Invoke-RestMethod http://127.0.0.1:8000/api/health/`

## Production notes

- Set `DJANGO_DEBUG=0`, a real `DJANGO_SECRET_KEY` and correct `DJANGO_ALLOWED_HOSTS`.
- Run with a WSGI server (e.g. `waitress-serve` or `gunicorn`) behind HTTPS.
- Serve `media/` and `staticfiles/` from the web server or object storage.
- Use a dedicated MySQL user/password instead of root.
- Change the seeded admin password and rotate API tokens as needed.
