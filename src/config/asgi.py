"""ASGI config for Art Gallery."""
import os
import sys
from pathlib import Path

from django.core.asgi import get_asgi_application

src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_asgi_application()
