from django.db.utils import OperationalError, ProgrammingError

from .models import StoreProfileSettings


def store_settings(request):
    """Expose configurable store identity and WhatsApp support link to all templates."""
    try:
        profile = StoreProfileSettings.get_solo()
        whatsapp_url = profile.whatsapp_support_url()
    except (OperationalError, ProgrammingError):
        profile = None
        whatsapp_url = ""
    return {
        "store_profile": profile,
        "whatsapp_support_url": whatsapp_url,
    }
