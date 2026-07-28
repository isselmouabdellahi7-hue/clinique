import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "al_ihsan_clinic.settings")

application = get_wsgi_application()
