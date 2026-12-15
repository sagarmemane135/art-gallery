"""WSGI config for Art Gallery."""
import os
import sys
from pathlib import Path

from django.core.wsgi import get_wsgi_application

src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_wsgi_application()
