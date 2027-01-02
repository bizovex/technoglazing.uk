import csv
import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from cms import models as m
from cms.media import create_asset
from cms.roles import role_of
from cms.tests.base import PASSWORD, SiteTestCase, picture, user
from dashboard.resources import RESOURCES


def form_data(response):
    """What a browser would send if the screen were saved without touching anything."""
    data = {}
    forms = [response.context["form"]]
    formset = response.context.get("formset")
    if formset is not None:
        forms += [formset.management_form, *formset.forms]
    for form in forms:
        for field in form:
            value = field.value()
            if value is None or value is False or field.widget_type in ("file", "clearablefile"):
                continue
            data[field.html_name] = [getattr(v, "pk", v) for v in value] if isinstance(value, list) else value
    return data


def records():
    """Make sure each list has at least one row to open."""
    m.Testimonial.objects.create(name="T", content="C")
    m.TeamMember.objects.create(name="P")


class AccessTests(SiteTestCase):
    def urls(self):
        names = ["overview", "media", "enquiries", "enquiry-export", "users", "user-add", "password"]
        return [reverse(f"dashboard:{n}") for n in names] + [reverse("dashboard:list", args=[k]) for k in RESOURCES]

    def test_visitors_are_sent_to_the_login_page(self):
        for url in self.urls():
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn("/dashboard/login/", response["Location"])
        project = m.Project.objects.first()
        for name in ("delete", "toggle"):
            self.client.post(reverse(f"dashboard:{name}", args=["projects", project.pk]))
        self.assertTrue(m.Project.objects.get(pk=project.pk).published)

    def test_account_without_a_role_is_refused(self):
        User.objects.create_user("nobody", password=PASSWORD)
        self.client.login(username="nobody", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("dashboard:overview")).status_code, 403)

    def test_each_role_sees_only_its_own_screens(self):
        allowed = {
            "Super Admin": {"company", "general", "users", "enquiries", "projects"},
            "Admin": {"company", "enquiries", "projects"},
            "Content Manager": {"projects"},
        }
        urls = {"company": "/dashboard/company/", "general": "/dashboard/general/", "users": "/dashboard/users/",
                "enquiries": "/dashboard/enquiries/", "projects": "/dashboard/projects/"}
        for index, (role, screens) in enumerate(allowed.items()):
            self.client.force_login(user(f"u{index}", role))
            for key, url in urls.items():
                self.assertEqual(self.client.get(url).status_code, 200 if key in screens else 403, f"{role} {key}")
            overview = self.client.get("/dashboard/")
            self.assertEqual("Recent enquiries" in overview.content.decode(), "enquiries" in screens, role)

    def test_content_manager_cannot_export_or_change_restricted_records(self):
        self.client.force_login(user("cm", "Content Manager"))
        self.assertEqual(self.client.get(reverse("dashboard:enquiry-export")).status_code, 403)
        self.assertEqual(self.client.post("/dashboard/company/", {"name": "Hacked"}).status_code, 403)
        self.assertNotEqual(m.CompanySettings.load().name, "Hacked")

    def test_login_logout_and_lockout(self):
        user("editor", "Admin")
        login = reverse("dashboard:login")
        response = self.client.post(login, {"username": "editor", "password": PASSWORD})
        self.assertRedirects(response, "/dashboard/")
        self.client.post(reverse("dashboard:logout"))
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)
        for _ in range(5):
            self.client.post(login, {"username": "editor", "password": "wrong"})
        blocked = self.client.post(login, {"username": "editor", "password": PASSWORD})
        self.assertEqual(blocked.status_code, 429)

    def test_password_change(self):
        account = user("changer", "Content Manager")
        self.client.force_login(account)
        new = "Another-pass-55!"
        self.client.post(reverse("dashboard:password"),
                         {"old_password": PASSWORD, "new_password1": new, "new_password2": new})
        account.refresh_from_db()
        self.assertTrue(account.check_password(new))


class ScreenTests(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.admin = user("boss", "Super Admin")
        self.client.force_login(self.admin)
        records()

    def test_every_list_add_and_edit_screen_opens(self):
        for key, resource in RESOURCES.items():
            self.assertEqual(self.client.get(f"/dashboard/{key}/").status_code, 200, key)
            if resource.singleton:
                continue
            if resource.can_add:
                self.assertEqual(self.client.get(f"/dashboard/{key}/add/").status_code, 200, key)
            first = resource.model.objects.first()
            self.assertEqual(self.client.get(f"/dashboard/{key}/{first.pk}/").status_code, 200, key)

    def test_saving_every_screen_unchanged_works_and_keeps_the_website_the_same(self):
        def snapshot():
            return [self.client.get(u).context["site"] for u in ("/", "/commercial/", "/about/")]

        before = snapshot()
        for key, resource in RESOURCES.items():
            url = f"/dashboard/{key}/" if resource.singleton else \
                f"/dashboard/{key}/{resource.model.objects.first().pk}/"
            response = self.client.post(url, form_data(self.client.get(url)))
            errors = response.context["form"].errors if response.status_code == 200 else None
            self.assertEqual(response.status_code, 302, f"{key}: {errors}")
        self.assertEqual(snapshot(), before)

    def test_project_create_edit_publish_delete(self):
        category = m.ProjectCategory.objects.get(slug="residential")
        response = self.client.post("/dashboard/projects/add/", {
            "title": "Loft room", "category": category.pk, "order": 5, "image__upload": picture("main.png"),
            "gallery-TOTAL_FORMS": 0, "gallery-INITIAL_FORMS": 0,
            "add-uploads": [picture("one.png"), picture("two.png")]})
        self.assertEqual(response.status_code, 302)
        project = m.Project.objects.get(title="Loft room")
        self.assertEqual((project.slug, project.published, project.gallery.count()), ("loft-room", False, 2))
        self.assertIsNotNone(project.image)
        self.client.post(f"/dashboard/projects/{project.pk}/toggle/")
        self.assertContains(self.client.get("/projects/loft-room/"), "Loft room")

        url = f"/dashboard/projects/{project.pk}/"
        data = form_data(self.client.get(url))
        data.update({"title": "Loft suite", "gallery-0-DELETE": "on", "gallery-1-caption": "Window side",
                     "gallery-1-is_featured": "on"})
        self.assertEqual(self.client.post(url, data).status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.title, "Loft suite")
        self.assertEqual([(g.caption, g.is_featured) for g in project.gallery.all()], [("Window side", True)])

        self.assertContains(self.client.get(url + "delete/"), "cannot be undone")
        self.assertTrue(m.Project.objects.filter(pk=project.pk).exists())
        self.client.post(url + "delete/")
        self.assertFalse(m.Project.objects.filter(pk=project.pk).exists())

    def test_search_filter_and_reorder(self):
        page = self.client.get("/dashboard/projects/?q=library")
        self.assertEqual([r["obj"].title for r in page.context["rows"]], ["Library hall"])
        self.assertEqual(len(self.client.get("/dashboard/projects/?published=0").context["rows"]), 0)
        self.assertEqual(len(self.client.get("/dashboard/projects/?category__section=residential&featured=0")
                             .context["rows"]), 3)
        self.assertEqual(self.client.get("/dashboard/projects/?category=abc&published=9").status_code, 200)
        second = m.Project.objects.order_by("order")[1]
        self.client.post(f"/dashboard/projects/{second.pk}/move/up/")
        self.assertEqual(m.Project.objects.order_by("order").first().pk, second.pk)

    def test_category_in_use_cannot_be_deleted(self):
        category = m.ProjectCategory.objects.get(slug="residential")
        self.client.post(f"/dashboard/categories/{category.pk}/delete/")
        self.assertTrue(m.ProjectCategory.objects.filter(pk=category.pk).exists())

    def test_hero_caption_rules(self):
        stage = m.HeroStage.objects.get(from_frame=25)
        url = f"/dashboard/hero/{stage.pk}/"
        data = form_data(self.client.get(url))
        for change in ({"rest_frame": 20}, {"from_frame": 5}, {"rest_frame": 200}, {"rest_frame": 60}):
            self.assertEqual(self.client.post(url, {**data, **change}).status_code, 200, change)
        self.assertEqual(self.client.post(url, {**data, "title": "New words"}).status_code, 302)
        self.assertEqual(m.HeroStage.objects.get(pk=stage.pk).title, "New words")

    def test_service_can_be_assigned_to_projects_and_categories(self):
        project = m.Project.objects.first()
        categories = [c.pk for c in m.ServiceCategory.objects.all()]
        self.client.post("/dashboard/services/add/", {
            "name": "Sliding doors", "order": 1, "categories": categories, "published": "on",
            "related_projects": [project.pk], "gallery-TOTAL_FORMS": 0, "gallery-INITIAL_FORMS": 0})
        service = m.Service.objects.get(slug="sliding-doors")
        self.assertEqual(service.categories.count(), 2)
        self.assertEqual(list(project.services.all()), [service])

    def test_company_logo_upload_and_replacement(self):
        url = "/dashboard/company/"
        data = form_data(self.client.get(url))
        data["logo_mark__upload"] = picture("new-logo.png")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        logo = m.CompanySettings.load().logo_mark
        self.assertIn("new-logo", logo.file.name)
        self.assertContains(self.client.get("/"), logo.url)
        self.assertEqual(self.client.post(f"/dashboard/media/{logo.pk}/delete/").status_code, 302)
        self.assertTrue(m.MediaAsset.objects.filter(pk=logo.pk).exists(), "a file in use must survive")

    def test_user_management(self):
        self.client.post("/dashboard/users/add/", {"username": "writer", "role": "Content Manager",
                                                   "is_active": "on", "new_password": "Writer-pass-71!"})
        account = User.objects.get(username="writer")
        self.assertEqual(role_of(account), "Content Manager")
        weak = self.client.post("/dashboard/users/add/", {"username": "weak", "role": "Admin", "new_password": "123"})
        self.assertEqual(weak.status_code, 200)
        self.client.post(f"/dashboard/users/{self.admin.pk}/", {"username": "boss", "role": "Admin", "is_active": "on"})
        self.assertEqual(role_of(User.objects.get(pk=self.admin.pk)), "Super Admin")
        self.client.post(f"/dashboard/users/{self.admin.pk}/delete/")
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.client.post(f"/dashboard/users/{account.pk}/delete/")
        self.assertFalse(User.objects.filter(pk=account.pk).exists())


class EnquiryScreenTests(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(user("desk", "Admin"))
        self.first = m.ContactEnquiry.objects.create(name="Asha Test", phone="07700 900001", email="a@example.com")
        self.second = m.ContactEnquiry.objects.create(name="=HYPERLINK(1)", phone="07700 900002",
                                                      status="completed")

    def names(self, query):
        return [e.name for e in self.client.get("/dashboard/enquiries/" + query).context["page"]]

    def test_search_and_filters(self):
        self.assertEqual(self.names("?q=a@example"), ["Asha Test"])
        self.assertEqual(self.names("?q=900002"), ["=HYPERLINK(1)"])
        self.assertEqual(self.names("?status=new"), ["Asha Test"])
        self.assertEqual(self.names("?from=2999-01-01"), [])
        self.assertEqual(self.client.get("/dashboard/enquiries/?from=2026-13-45").status_code, 200)

    def test_status_notes_and_archive(self):
        url = f"/dashboard/enquiries/{self.first.pk}/"
        self.client.post(url, {"status": "in_progress"})
        self.client.post(url, {"add_note": "", "text": "Rang, no answer."})
        self.first.refresh_from_db()
        self.assertEqual(self.first.status, "in_progress")
        self.assertEqual(self.first.notes.get().text, "Rang, no answer.")
        self.client.post(url, {"status": "contacted", "archived": "on"})
        self.assertNotIn("Asha Test", self.names(""))
        self.assertEqual(self.names("?archived=1"), ["Asha Test"])

    def test_csv_export_neutralises_formulas(self):
        text = self.client.get("/dashboard/enquiries/export.csv").content.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(len(rows), 3)
        self.assertIn("'=HYPERLINK(1)", [r[1] for r in rows])


class UploadTests(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(user("media", "Content Manager"))

    def upload(self, file):
        before = m.MediaAsset.objects.count()
        self.client.post("/dashboard/media/", {"files": [file]})
        return m.MediaAsset.objects.count() - before

    def test_valid_files_are_accepted(self):
        self.assertEqual(self.upload(picture("a.png")), 1)
        self.assertEqual(self.upload(picture("a.jpg", fmt="JPEG")), 1)
        self.assertEqual(self.upload(picture("a.webp", fmt="WEBP")), 1)
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 4"><path d="M0 0h4v4z"/></svg>'
        self.assertEqual(self.upload(SimpleUploadedFile("icon.svg", svg)), 1)

    def test_unsafe_files_are_rejected(self):
        bad = [
            ("run.php", b"<?php ?>"), ("page.html", b"<script>1</script>"), ("fake.png", b"not a picture"),
            ("x.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'),
            ("x.svg", b'<svg xmlns="http://www.w3.org/2000/svg" onload="a()"/>'),
            ("x.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><use href="http://e.example/a#b"/></svg>'),
            ("x.svg", b'<!DOCTYPE svg [<!ENTITY a "b">]><svg xmlns="http://www.w3.org/2000/svg"/>'),
            ("x.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><rect style="fill:url(http://e.example)"/></svg>'),
            ("fake.mp4", b"MZ not a video at all"),
        ]
        for name, content in bad:
            self.assertEqual(self.upload(SimpleUploadedFile(name, content)), 0, content)
        self.assertEqual(self.upload(picture("png-named.jpg", fmt="PNG")), 0)

    def test_large_pictures_get_web_copies_and_keep_the_original(self):
        source = picture("wide.jpg", size=(2600, 1400), fmt="JPEG")
        original = source.read()
        source.seek(0)
        asset = create_asset(source)
        self.assertEqual(asset.file.read(), original)
        self.assertTrue(asset.web_file and asset.thumb_file)
        self.assertIn("1920w", asset.srcset)

    def test_media_search_metadata_and_delete(self):
        self.upload(picture("findme.png"))
        asset = m.MediaAsset.objects.get(title="findme")
        self.client.post(f"/dashboard/media/{asset.pk}/", {"title": "Renamed", "alt": "Alt words"})
        self.assertEqual([a.title for a in self.client.get("/dashboard/media/?q=alt+words").context["page"]],
                         ["Renamed"])
        self.client.post(f"/dashboard/media/{asset.pk}/delete/")
        self.assertFalse(m.MediaAsset.objects.filter(pk=asset.pk).exists())
