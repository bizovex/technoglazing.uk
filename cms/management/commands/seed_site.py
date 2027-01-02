"""Load the website's original content and pictures into the database, and create the roles.

Safe to run again: it never overwrites content that is already there."""
import json
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.db import transaction

from cms import models as m
from cms.media import create_asset
from cms.roles import ensure_roles

ASSETS = Path(settings.BASE_DIR) / "assets"


class Command(BaseCommand):
    help = "Load the original website content (run once after migrate)."

    def handle(self, *args, **options):
        ensure_roles()
        if m.CompanySettings.objects.exists():
            self.stdout.write("Content already present; nothing changed.")
            return
        with transaction.atomic():
            self.seed(json.loads((Path(__file__).parents[2] / "seed_site.json").read_text(encoding="utf-8")))
        self.stdout.write(self.style.SUCCESS("Original website content loaded."))

    def asset(self, relative, alt=""):
        """The original picture file, copied into the media library byte for byte."""
        if relative not in self.assets:
            path = ASSETS / relative
            upload = SimpleUploadedFile(path.name, path.read_bytes())
            self.assets[relative] = create_asset(upload, title=path.stem, alt=alt)
        return self.assets[relative]

    def room(self, name):
        for ext in ("jpg", "webp", "png", "jpeg"):
            if (ASSETS / "room" / f"{name}.{ext}").exists():
                return self.asset(f"room/{name}.{ext}")
        return None

    def seed(self, site):
        self.assets = {}
        m.CompanySettings.objects.create(
            name=site["brand"], short_name=site["brand"], legal_suffix=site["sub"],
            logo_mark=self.asset("logo/mark.png"), logo_word=self.asset("logo/word.png"),
            address="Leeds", country="England", phone=site["phone"], email=site["email"],
            instagram="https://www.instagram.com/techno_glazing/")
        m.SiteSettings().save()
        m.HeroSettings().save()
        m.FooterSettings(note="Pictures are computer-generated concept visuals.").save()

        for stage in site["stages"]:
            m.HeroStage.objects.create(
                from_frame=stage["from"], rest_frame=stage["rest"], week=stage["week"], name=stage["name"],
                title=stage["title"], text=stage["text"], note=stage.get("note", ""),
                button_text=stage.get("button", ""), button_url="#contact" if stage.get("button") else "")

        home = [
            ("intro", dict(heading="Homes and businesses.")),
            ("residential", dict(heading="Residential", button_url="#residential",
                                 description="Renovations, extensions, kitchens, wardrobes and more",
                                 image=self.room("door-residential"))),
            ("commercial", dict(heading="Commercial", button_url="#commercial",
                                description="Pubs, restaurants, shops, offices and hotels",
                                image=self.room("door-commercial"))),
            ("cta", dict(heading=site["band"]["title"], description=site["band"]["text"], background="light")),
            ("featured", dict(heading="Featured projects.")),
            ("why", dict(heading="Why choose us.")),
            ("testimonials", dict(heading="What our customers say.")),
            ("services", dict(heading="Our services.", enabled=False)),
            ("contact", dict(heading="Get in touch.", button_text="Contact us", button_url="#contact",
                             enabled=False)),
        ]
        for order, (key, fields) in enumerate(home):
            m.HomepageSection.objects.create(key=key, order=order, **fields)

        m.PageContent.objects.create(
            page="residential", heading="For your home.",
            subtitle="From a single feature wall to a full house refurbishment.",
            projects_heading=site["workTitle"],
            projects_note="Concept visuals showing the kind of rooms we can plan with you.")
        m.PageContent.objects.create(
            page="commercial", heading="Commercial fit-outs and refurbishment.",
            subtitle="Planned around how your business runs, from the first layout to the final finish.",
            services_heading="What the work includes.",
            services_intro="Choose a service to see the kind of space it shapes.",
            shutter_enabled=True, shutter_heading="Modern shutters. Maximum protection.",
            shutter_text="Modern architecture deserves protection that matches its design.")

        residential = m.ProjectCategory.objects.create(name="Residential", section="residential")
        m.ProjectCategory.objects.create(name="Commercial", section="commercial", order=1)
        for order, venue in enumerate(site["venues"]):
            m.ProjectCategory.objects.create(
                name=venue["name"], section="commercial", description=venue["text"],
                image=self.room(venue["picture"]), show_card=True, order=order + 2)

        for offset, section in ((0, "residential"), (100, "commercial")):
            category = m.ServiceCategory.objects.create(
                name=section.title(), section=section, order=offset)
            for order, item in enumerate(site[section]):
                service = m.Service.objects.create(
                    name=item["name"], short_description=item["text"], image=self.room(item["picture"]),
                    order=offset + order)
                service.categories.add(category)

        for order, work in enumerate(site["work"]):
            m.Project.objects.create(
                title=work["name"], category=residential, project_type="Concept visual",
                short_description=work["text"], image=self.room(work["file"]), order=order, published=True)

        about = site["about"]
        m.AboutSettings(
            heading=about["title"], introduction=about["text"], image=self.room(about["picture"]),
            steps_heading=site["stepsTitle"], materials_heading=site["materialsTitle"],
            why_heading="Why choose us.", team_heading="Our team.").save()
        for order, (label, value) in enumerate(about["sheet"]):
            m.CompanyStatistic.objects.create(label=label, value=value, order=order)
        for order, step in enumerate(site["steps"]):
            m.ContentBlock.objects.create(
                kind="step", title=step["title"], subtitle=step["time"], text=step["text"], order=order)
        for order, material in enumerate(site["materials"]):
            m.ContentBlock.objects.create(
                kind="material", title=material["name"], text=material["text"],
                image=self.room(material["file"]), order=order)

        visit = site["visit"]
        m.ContactSettings(heading=visit["title"], subtitle=visit["text"], service_label=visit["sizeLabel"]).save()

        header = [("Home", "#home"), ("Residential", "#residential"), ("Commercial", "#commercial"),
                  ("About", "#about"), ("Contact", "#contact"), ("Site visit", "#contact")]
        for order, (label, url) in enumerate(header):
            m.NavigationItem.objects.create(label=label, url=url, order=order, is_button=label == "Site visit")

        seo = {
            "home": ("Techno Glazing Ltd | Home interior design and build in Leeds",
                     "Techno Glazing Ltd: home interior design and build in Leeds. "
                     "Scroll to watch an empty hall become a finished room."),
        }
        for page, _ in m.PAGE_CHOICES:
            title, description = seo.get(page, ("", ""))
            m.SEOSettings.objects.create(page=page, seo_title=title, seo_description=description)
