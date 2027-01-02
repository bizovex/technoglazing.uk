#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    # Local commands run in debug mode. Production sets DJANGO_DEBUG=0 (see deploy/).
    if len(sys.argv) > 1 and sys.argv[1] in ("runserver", "test", "makemigrations", "migrate",
                                              "seed_site", "createsuperuser", "shell", "check"):
        os.environ.setdefault("DJANGO_DEBUG", "1")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
