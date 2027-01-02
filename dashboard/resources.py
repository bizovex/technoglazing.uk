"""What the dashboard can edit. One entry here gives a list, form, delete and ordering screen."""
from dataclasses import dataclass, field

from cms import models as m

from .forms import AssetForm, ServiceForm

CONTENT, COMPANY, ENQUIRIES = "cms.manage_content", "cms.manage_company", "cms.manage_enquiries"
SYSTEM = "superuser"

SEO_GROUP = ("Search engines and sharing",
             ["seo_title", "seo_description", "canonical_url", "og_image", "social_title", "social_description"])


@dataclass
class Resource:
    key: str
    model: type
    title: str
    groups: list                       # [(heading, [field, ...])]
    cap: str = CONTENT
    columns: list = field(default_factory=list)   # [(label, attribute)]
    search: list = field(default_factory=list)
    filters: list = field(default_factory=list)
    gallery: type = None
    singleton: dict = None             # lookup for a one-row screen
    can_add: bool = True
    can_delete: bool = True
    toggle: str = ""                   # boolean shown as Publish / Unpublish
    form: type = AssetForm
    note: str = ""
    minimum: int = 0                   # rows that must remain

    @property
    def fields(self):
        return [name for _, names in self.groups for name in names
                if name not in getattr(self.form, "declared_fields", {})]

    @property
    def sortable(self):
        return any(f.name == "order" for f in self.model._meta.fields) and not self.singleton


def page_resource(page, extra=()):
    title = page.title()
    return Resource(
        f"page-{page}", m.PageContent, f"{title} page",
        [("Top of the page", ["heading", "subtitle", "introduction", "banner", "description"]),
         *extra,
         ("Projects", ["projects_heading", "projects_note"]),
         ("Gallery", ["gallery_heading"]),
         ("Call to action", ["cta_heading", "cta_text", "cta_button_text", "cta_button_url"])],
        gallery=m.PageImage, singleton={"page": page},
        note="Empty fields are not shown. Project cards come from Projects; services come from Services.")


RESOURCES = {r.key: r for r in [
    Resource("company", m.CompanySettings, "Company settings", [
        ("Branding", ["name", "short_name", "legal_suffix", "logo_mark", "logo_word", "show_wordmark",
                      "light_logo", "dark_logo", "favicon", "tagline", "primary_color", "secondary_color",
                      "accent_color"]),
        ("Company information", ["description", "established_year", "registration_details", "address",
                                 "country", "postcode", "map_url"]),
        ("Contact", ["phone", "phone_secondary", "email", "whatsapp", "business_hours"]),
        ("Social media", ["facebook", "instagram", "linkedin", "youtube", "pinterest"]),
    ], cap=COMPANY, singleton={"pk": 1}),

    Resource("sections", m.HomepageSection, "Homepage sections", [
        ("Section", ["enabled", "published", "order", "heading", "subheading", "description", "image",
                     "button_text", "button_url", "background"]),
    ], columns=[("Section", "get_key_display"), ("Heading", "heading"), ("Order", "order"),
                ("Enabled", "enabled")], can_add=False, can_delete=False, toggle="published",
        note="The Introduction heading and the Residential and Commercial cards move together. "
             "Sections with nothing to show are left off the page."),
    Resource("hero-settings", m.HeroSettings, "Hero settings", [
        ("Animation", ["enabled", "animate", "show_content", "image", "video"]),
    ], singleton={"pk": 1}, note="The 4K film files are never changed by the dashboard."),
    Resource("hero", m.HeroStage, "Hero captions", [
        ("Timing", ["from_frame", "rest_frame", "week", "name"]),
        ("Words", ["title", "text", "note", "button_text", "button_url", "button2_text", "button2_url"]),
    ], columns=[("Step", "week"), ("Name", "name"), ("Heading", "title"), ("From frame", "from_frame"),
                ("Rests on", "rest_frame")], minimum=2),

    Resource("projects", m.Project, "Projects", [
        ("Project", ["title", "slug", "category", "project_type", "short_description", "description",
                     "image", "location", "completion_date", "client", "services"]),
        ("Publishing", ["published", "featured", "order"]),
        SEO_GROUP,
    ], columns=[("Title", "title"), ("Category", "category"), ("Featured", "featured"), ("Order", "order"),
                ("Published", "published")],
        search=["title", "location", "client"], filters=["published", "featured", "category", "category__section"],
        gallery=m.ProjectImage, toggle="published"),
    Resource("categories", m.ProjectCategory, "Project categories", [
        ("Category", ["name", "slug", "section", "description", "image", "show_card", "order", "published"]),
        SEO_GROUP,
    ], columns=[("Name", "name"), ("Belongs to", "get_section_display"), ("Card", "show_card"),
                ("Order", "order"), ("Published", "published")],
        search=["name"], filters=["section", "published"], toggle="published"),

    page_resource("residential"),
    page_resource("commercial", extra=[
        ("Services block", ["services_heading", "services_intro"]),
        ("Shutter section", ["shutter_enabled", "shutter_heading", "shutter_text"])]),

    Resource("services", m.Service, "Services", [
        ("Service", ["name", "slug", "categories", "short_description", "full_description", "image", "icon",
                     "order", "published", "related_projects"]),
        SEO_GROUP,
    ], columns=[("Name", "name"), ("Categories", "category_names"), ("Order", "order"), ("Published", "published")],
        search=["name", "short_description"], filters=["categories", "published"],
        gallery=m.ServiceImage, toggle="published", form=ServiceForm),
    Resource("service-categories", m.ServiceCategory, "Service categories", [
        ("Category", ["name", "slug", "section", "order"]),
    ], columns=[("Name", "name"), ("Shown on", "get_section_display"), ("Order", "order")], filters=["section"]),

    Resource("about", m.AboutSettings, "About page", [
        ("Introduction", ["heading", "subtitle", "introduction", "image"]),
        ("Story", ["story", "history", "mission", "vision", "values"]),
        ("Section headings", ["why_heading", "steps_heading", "materials_heading", "team_heading", "show_team"]),
    ], singleton={"pk": 1}, gallery=m.AboutImage),
    Resource("statistics", m.CompanyStatistic, "Statistics", [
        ("Statistic", ["label", "value", "order", "published"]),
    ], columns=[("Label", "label"), ("Value", "value"), ("Order", "order"), ("Published", "published")],
        toggle="published"),
    Resource("blocks", m.ContentBlock, "Why choose us, steps and materials", [
        ("Item", ["kind", "title", "subtitle", "text", "image", "order", "published"]),
    ], columns=[("Type", "get_kind_display"), ("Heading", "title"), ("Order", "order"), ("Enabled", "published")],
        search=["title", "text"], filters=["kind", "published"], toggle="published"),
    Resource("team", m.TeamMember, "Team members", [
        ("Person", ["name", "designation", "image", "description", "order", "published"]),
    ], columns=[("Name", "name"), ("Designation", "designation"), ("Order", "order"), ("Published", "published")],
        search=["name"], toggle="published", note="Turn on “Show team members” on the About page."),

    Resource("testimonials", m.Testimonial, "Testimonials", [
        ("Testimonial", ["name", "designation", "company", "content", "image", "rating", "project"]),
        ("Publishing", ["published", "featured", "order"]),
    ], columns=[("Customer", "name"), ("Rating", "rating"), ("Featured", "featured"), ("Order", "order"),
                ("Published", "published")],
        search=["name", "company", "content"], filters=["published", "featured"], toggle="published",
        note="Only publish words a real customer has given you."),

    Resource("contact-page", m.ContactSettings, "Contact page", [
        ("Page", ["heading", "subtitle", "description", "image", "map_embed_url", "show_address"]),
        ("Form", ["service_label", "show_email", "show_subject", "button_text", "success_message"]),
    ], singleton={"pk": 1},
        note="Phone, email, address, hours and WhatsApp come from Company settings and update everywhere."),

    Resource("navigation", m.NavigationItem, "Menu and footer links", [
        ("Link", ["location", "label", "url", "is_button", "new_tab", "order", "enabled"]),
    ], columns=[("Label", "label"), ("Where", "get_location_display"), ("Link", "url"), ("Order", "order"),
                ("Enabled", "enabled")], filters=["location", "enabled"], toggle="enabled"),
    Resource("footer", m.FooterSettings, "Footer", [
        ("Footer", ["show_logo", "description", "note", "copyright_text", "cta_text", "cta_url"]),
    ], singleton={"pk": 1}, note="Logo, contact details and social links come from Company settings."),

    Resource("seo", m.SEOSettings, "SEO settings", [SEO_GROUP],
             columns=[("Page", "get_page_display"), ("Title", "seo_title"), ("Description", "seo_description")],
             can_add=False, can_delete=False,
             note="Projects, categories and services have their own SEO fields on their edit screens."),
    Resource("general", m.SiteSettings, "General settings", [
        ("Website", ["site_url", "allow_indexing", "enquiries_per_hour"]),
    ], cap=SYSTEM, singleton={"pk": 1}),
]}


def can(user, cap):
    return user.is_superuser if cap == SYSTEM else user.has_perm(cap)


# (menu heading, [(label, resource key or url name, query string)])
MENU = [
    ("Dashboard", [("Overview", "overview", "")]),
    ("Company Settings", [("Company", "company", "")]),
    ("Homepage Builder", [("Sections", "sections", ""), ("Hero", "hero-settings", ""),
                          ("Hero captions", "hero", "")]),
    ("Projects", [("All projects", "projects", ""), ("Categories", "categories", "")]),
    ("Residential", [("Page", "page-residential", ""), ("Projects", "projects", "category__section=residential")]),
    ("Commercial", [("Page", "page-commercial", ""), ("Categories", "categories", "section=commercial"),
                    ("Projects", "projects", "category__section=commercial")]),
    ("About Us", [("Page", "about", ""), ("Statistics", "statistics", ""), ("Content items", "blocks", ""),
                  ("Team", "team", "")]),
    ("Testimonials", [("Testimonials", "testimonials", "")]),
    ("Contact Us", [("Enquiries", "enquiries", ""), ("Page", "contact-page", "")]),
    ("Services", [("Services", "services", ""), ("Service categories", "service-categories", "")]),
    ("Media Library", [("Media", "media", "")]),
    ("Navigation & Footer", [("Links", "navigation", ""), ("Footer", "footer", "")]),
    ("SEO Settings", [("Pages", "seo", "")]),
    ("User Management", [("Users", "users", "")]),
    ("General Settings", [("General", "general", "")]),
]
SPECIAL_CAPS = {"overview": None, "enquiries": ENQUIRIES, "media": CONTENT, "users": SYSTEM}
