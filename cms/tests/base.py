import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from cms.roles import set_role

PASSWORD = "Test-pass-93!x"


def picture(name="photo.png", size=(40, 30), fmt="PNG"):
    out = io.BytesIO()
    Image.new("RGB", size, "#557799").save(out, fmt)
    return SimpleUploadedFile(name, out.getvalue())


def user(name, role):
    account = User.objects.create_user(name, password=PASSWORD)
    set_role(account, role)
    return account


class SiteTestCase(TestCase):
    """The seeded website, with uploads and limits kept away from the real folders."""

    @classmethod
    def setUpClass(cls):
        cls.media = tempfile.mkdtemp()
        cls.override = override_settings(
            MEDIA_ROOT=cls.media, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
            CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
        cls.override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.override.disable()
        shutil.rmtree(cls.media, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        call_command("seed_site", stdout=io.StringIO())

    def setUp(self):
        cache.clear()
