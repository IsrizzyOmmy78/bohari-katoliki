# Deploy Bohari Katoliki on PythonAnywhere

This deploys the public repo
`https://github.com/IsrizzyOmmy78/bohari-katoliki` to a free PythonAnywhere
account. Replace `<USERNAME>` with your PythonAnywhere username everywhere.

The steps use **SQLite** (simplest on the free tier). You can switch to
PythonAnywhere MySQL later by editing `.env`.

---

## 1. Open a Bash console

PythonAnywhere dashboard -> **Consoles** -> **Bash** (new console), then:

```bash
git clone https://github.com/IsrizzyOmmy78/bohari-katoliki.git
cd bohari-katoliki
```

## 2. Create the virtualenv and install dependencies

```bash
mkvirtualenv --python=/usr/bin/python3.13 bohari-venv
pip install -r requirements.txt
```

If `python3.13` is not available, list versions with `ls /usr/bin/python3*`
and use the newest one (PythonAnywhere shows the same version in the Web tab).
You can re-enter the venv later with `workon bohari-venv`.

## 3. Create the `.env` file

Generate a secret key first:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Then create `.env` (paste the key where shown):

```bash
cat > .env <<'EOF'
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=PASTE_THE_GENERATED_KEY_HERE
DJANGO_ALLOWED_HOSTS=<USERNAME>.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://<USERNAME>.pythonanywhere.com
USE_SQLITE=1
BOHARI_WHATSAPP_NUMBER=255714840566
EOF
```

## 4. Initialise the database, images and static files

```bash
python manage.py migrate
python manage.py seed_shop
python manage.py collectstatic --noinput
python manage.py createsuperuser   # create your dashboard/admin login
```

`seed_shop` writes the product/team images into `media/`.

## 5. Create the web app

PythonAnywhere dashboard -> **Web** -> **Add a new web app** ->
**Manual configuration** -> pick the same Python version as step 2.

Then fill in:

| Field | Value |
|---|---|
| Source code | `/home/<USERNAME>/bohari-katoliki` |
| Working directory | `/home/<USERNAME>/bohari-katoliki` |
| Virtualenv | `/home/<USERNAME>/.virtualenvs/bohari-venv` |

## 6. Point the WSGI file at the project

On the Web tab click the **WSGI configuration file** link and replace the
whole content with the file `deploy/pythonanywhere_wsgi.py` from the repo,
changing `<USERNAME>` to your username. It looks like:

```python
import os
import sys

project_home = "/home/<USERNAME>/bohari-katoliki"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Save.

## 7. Map static and media files

Still on the Web tab, under **Static files**, add two entries:

| URL | Directory |
|---|---|
| `/static/` | `/home/<USERNAME>/bohari-katoliki/staticfiles` |
| `/media/` | `/home/<USERNAME>/bohari-katoliki/media` |

## 8. Reload and open the site

Click the big green **Reload** button. Then open:

- Storefront: `https://<USERNAME>.pythonanywhere.com/`
- Admin dashboard: `https://<USERNAME>.pythonanywhere.com/dashboard/login/`
  (log in with the superuser from step 4)

---

## Updating later

After pushing new commits to GitHub:

```bash
workon bohari-venv
cd ~/bohari-katoliki
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Then click **Reload** on the Web tab.

## Troubleshooting

- **DisallowedHost / CSRF errors**: make sure `DJANGO_ALLOWED_HOSTS` and
  `DJANGO_CSRF_TRUSTED_ORIGINS` in `.env` contain your exact
  `<USERNAME>.pythonanywhere.com` domain, then Reload.
- **No images**: run `python manage.py seed_shop` and confirm the `/media/`
  static mapping exists.
- **Django version not found on pip**: adjust the `Django==...` line in
  `requirements.txt` to a version available for the chosen Python, then
  `pip install -r requirements.txt`.
- **Error log**: Web tab -> **Error log** shows the exact traceback.
