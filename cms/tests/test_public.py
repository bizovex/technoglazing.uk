import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from cms import models as m

from .base import SiteTestCase, picture


class PublicSiteTests(SiteTestCase):
    def data(self, url="/"):
        html = self.client.get(url).content.decode()
        return json.loads(re.search(r'<script id="site-data" type="application/json">(.*?)</script>', html, re.S)[1])

    def test_main_pages_load_with_the_original_content(self):
        for url in ("/", "/residential/", "/commercial/", "/about/", "/contact/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
        data = self.data()
        self.assertEqual(len(data["stages"]), 6)
        self.assertEqual(len(data["residential"]), 12)
        self.assertEqual(len(data["commercial"]), 10)
        self.assertEqual(len(data["venues"]), 5)
        self.assertEqual([s["title"] for s in data["steps"]][0], "We visit and measure")
        self.assertEqual(data["about"]["sheet"][0], ["Kitchens, wardrobes, extensions", "Homes"])
        self.assertContains(self.client.get("/"), "Homes and businesses.")

    def test_seed_does_not_overwrite_edits(self):
        m.CompanySettings.objects.update(name="Changed")
        call_command("seed_site", stdout=__import__("io").StringIO())
        self.assertEqual(m.CompanySettings.load().name, "Changed")
        self.assertEqual(m.Project.objects.count(), 3)

    def test_seeded_pictures_are_byte_identical_to_the_originals(self):
        asset = m.MediaAsset.objects.get(title="about")
        original = Path(settings.BASE_DIR) / "assets" / "room" / "about.jpg"
        self.assertEqual(asset.file.read(), original.read_bytes())
        self.assertEqual(asset.url, asset.file.url)

    def test_company_changes_reach_header_footer_and_metadata(self):
        company = m.CompanySettings.load()
        company.name, company.phone, company.show_wordmark = "Northern Panes", "+44 1132 000000", False
        company.primary_color = "#101820"
        company.save()
        for url in ("/", "/about/", "/projects/sea-view-lounge/"):
            response = self.client.get(url)
            self.assertContains(response, "Northern Panes")
            self.assertContains(response, "+44 1132 000000")
            self.assertContains(response, ":root{--page:#101820;}")
            self.assertNotContains(response, "332436")

    def test_no_theme_override_by_default(self):
        self.assertNotContains(self.client.get("/"), "<style>")

    def test_drafts_and_hidden_categories_are_not_public(self):
        category = m.ProjectCategory.objects.get(slug="residential")
        draft = m.Project.objects.create(title="Secret draft", category=category)
        self.assertNotContains(self.client.get("/residential/"), "Secret draft")
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get("/sitemap.xml"), "secret-draft")
        category.published = False
        category.save()
        self.assertEqual(self.client.get("/projects/sea-view-lounge/").status_code, 404)
        self.assertEqual(self.data()["work"], [])

    def test_published_projects_follow_the_chosen_order(self):
        venue = m.ProjectCategory.objects.get(name="Pubs and bars")
        m.Project.objects.create(title="Second", category=venue, published=True, order=2)
        m.Project.objects.create(title="First", category=venue, published=True, order=1)
        data = self.data("/commercial/")
        self.assertEqual([p["name"] for p in data["commercialWork"]], ["First", "Second"])
        card = next(v for v in data["venues"] if v["name"] == "Pubs and bars")
        self.assertEqual(card["url"], venue.get_absolute_url())
        self.assertContains(self.client.get(venue.get_absolute_url()), "First")

    def test_new_commercial_category_and_service_appear(self):
        m.ProjectCategory.objects.create(name="Gyms", section="commercial", show_card=True, order=20)
        service = m.Service.objects.create(name="Glass balustrades", order=99, full_description="Detail.")
        service.categories.add(m.ServiceCategory.objects.get(slug="commercial"))
        data = self.data("/commercial/")
        self.assertIn("Gyms", [v["name"] for v in data["venues"]])
        item = next(s for s in data["commercial"] if s["name"] == "Glass balustrades")
        self.assertEqual(item["url"], "/services/glass-balustrades/")
        self.assertIn("Glass balustrades", data["visit"]["groups"][1][1])
        self.assertContains(self.client.get(item["url"]), "Detail.")

    def test_testimonials_only_show_when_published(self):
        self.assertNotContains(self.client.get("/"), "What our customers say.")
        item = m.Testimonial.objects.create(name="Test Person", content="Words for a test.", rating=4)
        self.assertNotContains(self.client.get("/"), "Words for a test.")
        item.published = True
        item.save()
        self.assertContains(self.client.get("/"), "Words for a test.")
        self.assertContains(self.client.get("/"), "★★★★☆")

    def test_about_page_updates_and_optional_parts_stay_hidden(self):
        self.assertNotContains(self.client.get("/about/"), "Our story")
        about = m.AboutSettings.load()
        about.heading, about.story = "A new heading", "How we began."
        about.save()
        m.TeamMember.objects.create(name="Hidden Person", published=True)
        page = self.client.get("/about/")
        self.assertContains(page, "How we began.")
        self.assertNotContains(page, "Hidden Person")
        self.assertEqual(self.data("/about/")["about"]["title"], "A new heading")

    def test_homepage_sections_can_be_disabled_and_reordered(self):
        m.HomepageSection.objects.filter(key="cta").update(order=0)
        m.HomepageSection.objects.filter(key="intro").update(order=1)
        html = self.client.get("/").content.decode()
        self.assertLess(html.index('class="band'), html.index('class="doors"'))
        m.HomepageSection.objects.filter(key="commercial").update(enabled=False)
        self.assertNotContains(self.client.get("/"), 'class="door-card" href="#commercial"')

    def test_navigation_and_footer_are_editable(self):
        m.NavigationItem.objects.create(location="footer_quick", label="Our guarantee", url="#about", order=0)
        m.NavigationItem.objects.filter(label="About").update(enabled=False)
        m.FooterSettings.objects.update(copyright_text="© {year} Us")
        home = self.client.get("/")
        self.assertContains(home, "Our guarantee")
        self.assertNotContains(home, '>About</a>\n      <a href="#contact">')
        self.assertContains(self.client.get("/projects/sea-view-lounge/"), 'href="/#about"')

    def test_seo_sitemap_robots_and_404(self):
        m.SiteSettings.objects.update(site_url="https://example.co.uk")
        m.SEOSettings.objects.filter(page="about").update(seo_title="About title", seo_description="About words")
        page = self.client.get("/about/")
        self.assertContains(page, "<title>About title</title>")
        self.assertContains(page, '<link rel="canonical" href="https://example.co.uk/about/">')
        self.assertContains(page, "application/ld+json")
        sitemap = self.client.get("/sitemap.xml")
        self.assertContains(sitemap, "https://example.co.uk/projects/sea-view-lounge/")
        self.assertContains(self.client.get("/robots.txt"), "Disallow: /dashboard/")
        self.assertContains(self.client.get("/no-such-page/"), "Page not found", status_code=404)

    def test_text_from_the_dashboard_cannot_inject_markup(self):
        m.HeroStage.objects.filter(from_frame=1).update(title="</script><script>alert(1)</script>")
        m.CompanySettings.objects.update(name='"><script>alert(2)</script>')
        html = self.client.get("/").content.decode()
        self.assertNotIn("<script>alert", html)

    def test_link_fields_refuse_script_addresses(self):
        from django.core.exceptions import ValidationError
        for bad in ("javascript:alert(1)", "data:text/html,x", "//evil.example", "/\\evil.example"):
            with self.assertRaises(ValidationError, msg=bad):
                m.NavigationItem(label="x", url=bad).full_clean()


class EnquiryTests(SiteTestCase):
    good = {"name": "Test Visitor", "phone": "07700 900123", "email": "visitor@example.com",
            "subject": "Kitchen", "size": "Home extensions", "note": "Hello"}

    def post(self, client=None, **changes):
        return (client or self.client).post(reverse("enquiry"), {**self.good, **changes})

    def test_valid_enquiry_is_stored(self):
        response = self.post()
        self.assertTrue(response.json()["ok"])
        saved = m.ContactEnquiry.objects.get()
        self.assertEqual((saved.name, saved.service_type, saved.message, saved.status),
                         ("Test Visitor", "Home extensions", "Hello", "new"))

    def test_backend_validation(self):
        response = self.post(name="", phone="12", email="nope")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["errors"]), {"name", "phone", "email"})
        self.assertFalse(m.ContactEnquiry.objects.exists())

    def test_honeypot_stores_nothing(self):
        self.assertEqual(self.post(website="http://spam").status_code, 200)
        self.assertFalse(m.ContactEnquiry.objects.exists())

    def test_rate_limit(self):
        codes = [self.post().status_code for _ in range(7)]
        self.assertEqual(codes, [200] * 5 + [429] * 2)
        self.assertEqual(m.ContactEnquiry.objects.count(), 5)

    def test_csrf_is_required(self):
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(self.post(strict).status_code, 403)
        strict.get("/contact/")
        token = strict.cookies["csrftoken"].value
        self.assertEqual(self.post(strict, csrfmiddlewaretoken=token).status_code, 200)

    def test_get_is_not_allowed_and_nothing_is_public(self):
        self.post()
        self.assertEqual(self.client.get(reverse("enquiry")).status_code, 405)
        for url in ("/", "/contact/", "/sitemap.xml"):
            self.assertNotContains(self.client.get(url), "visitor@example.com")
