"""
PythonAnywhere WSGI configuration for Bohari Katoliki.

HOW TO USE
1. In PythonAnywhere open the Web tab -> your web app -> WSGI configuration file.
2. Replace the whole file with this content.
3. Change <USERNAME> below to your PythonAnywhere username.
4. Reload the web app.

All other settings (hosts, secret key, database) come from the project's
.env file, created with the steps in DEPLOY_PYTHONANYWHERE.md.
"""

import os
import sys

# --- EDIT THIS LINE -------------------------------------------------------
project_home = "/home/<USERNAME>/bohari-katoliki"
# --------------------------------------------------------------------------

if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
