"""All website content. Images are always a MediaAsset, so any upload can be reused
and an image that is still in use cannot be deleted (on_delete=PROTECT)."""
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .validators import validate_link

FILM_FRAMES = 91  # matches "count" in static/assets/film/manifest.json

PAGE_CHOICES = [
    ("home", "Homepage"), ("residential", "Residential"), ("commercial", "Commercial"),
    ("about", "About Us"), ("contact", "Contact Us"),
]
SECTION_CHOICES = [("residential", "Residential"), ("commercial", "Commercial"), ("general", "General")]

colour = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Enter a colour such as #1a2b3c.")


def media_fk(related="+", **kwargs):
    kwargs.setdefault("blank", True)
    return models.ForeignKey("cms.MediaAsset", models.PROTECT, null=True, related_name=related, **kwargs)


def link(label="", **kwargs):
    return models.CharField(label or None, max_length=300, blank=True, validators=[validate_link], **kwargs)


def unique_slug(instance, source):
    base = slugify(source)[:180] or "item"
    slug, n = base, 2
    others = type(instance)._default_manager.exclude(pk=instance.pk)
    while others.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Singleton(Timestamped):
    """A settings table with exactly one row."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Settings cannot be deleted.")

    @classmethod
    def load(cls):
        return cls.objects.filter(pk=1).first() or cls(pk=1)


class SEOFields(models.Model):
    seo_title = models.CharField("SEO title", max_length=200, blank=True)
    seo_description = models.CharField("Meta description", max_length=320, blank=True)
    canonical_url = models.URLField("Canonical URL", blank=True, help_text="Leave empty to use the page's own address.")
    og_image = media_fk(verbose_name="Social sharing image")
    social_title = models.CharField("Social sharing title", max_length=200, blank=True)
    social_description = models.CharField("Social sharing description", max_length=320, blank=True)

    class Meta:
        abstract = True


class Ordered(Timestamped):
    order = models.PositiveIntegerField("Display order", default=0, db_index=True)

    class Meta:
        abstract = True
        ordering = ["order", "pk"]


# ---------------------------------------------------------------- media

class MediaAsset(Timestamped):
    KINDS = [("image", "Image"), ("svg", "SVG"), ("video", "Video")]

    file = models.FileField(upload_to="library/%Y/%m")
    web_file = models.FileField(upload_to="library/web", blank=True)
    thumb_file = models.FileField(upload_to="library/thumb", blank=True)
    kind = models.CharField(max_length=10, choices=KINDS, default="image", db_index=True)
    title = models.CharField(max_length=200, blank=True)
    alt = models.CharField("Alt text", max_length=250, blank=True)
    description = models.TextField(blank=True)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    size = models.PositiveIntegerField("Size in bytes", default=0)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.title or self.file.name.rsplit("/", 1)[-1]

    @property
    def url(self):
        """The web version when one was made, otherwise the original."""
        return (self.web_file or self.file).url

    @property
    def thumb(self):
        return (self.thumb_file or self.web_file or self.file).url

    @property
    def srcset(self):
        if not (self.thumb_file and self.width):
            return ""
        return f"{self.thumb_file.url} {min(self.width, 640)}w, {self.url} {min(self.width, 1920)}w"

    def used_by(self):
        """Names of the records that use this asset."""
        found = []
        for rel in self._meta.get_fields(include_hidden=True):
            if not (rel.auto_created and rel.one_to_many):
                continue
            for obj in rel.related_model._default_manager.filter(**{rel.field.name: self})[:5]:
                found.append(f"{rel.related_model._meta.verbose_name}: {obj}")
        return found


# ---------------------------------------------------------------- settings

class CompanySettings(Singleton):
    name = models.CharField("Company name", max_length=120)
    short_name = models.CharField("Short company name", max_length=60, blank=True)
    legal_suffix = models.CharField("Name suffix", max_length=20, blank=True, help_text="For example: Ltd")
    logo_mark = media_fk(verbose_name="Main logo (symbol)")
    logo_word = media_fk(verbose_name="Main logo (wordmark)")
    show_wordmark = models.BooleanField(
        "Show the wordmark image", default=True,
        help_text="Turn off to show the company name as text instead, for example after renaming.")
    light_logo = media_fk(verbose_name="Light logo", help_text="Wordmark for the dark header. Optional.")
    dark_logo = media_fk(verbose_name="Dark logo", help_text="Wordmark for the light footer. Optional.")
    favicon = media_fk(verbose_name="Favicon")
    tagline = models.CharField("Company tagline", max_length=200, blank=True)
    primary_color = models.CharField("Brand primary colour", max_length=7, blank=True, validators=[colour],
                                     help_text="Page background. Empty keeps the design's own colour.")
    secondary_color = models.CharField("Brand secondary colour", max_length=7, blank=True, validators=[colour],
                                       help_text="Light sections and footer. Empty keeps the design's own colour.")
    accent_color = models.CharField("Accent colour", max_length=7, blank=True, validators=[colour],
                                    help_text="Buttons and numbers. Empty keeps the design's own colour.")
    description = models.TextField("Company description", blank=True)
    established_year = models.PositiveIntegerField(
        "Established year", null=True, blank=True, validators=[MinValueValidator(1700), MaxValueValidator(2200)])
    registration_details = models.CharField("Company registration details", max_length=300, blank=True)
    address = models.TextField("Business address", blank=True)
    country = models.CharField(max_length=80, blank=True)
    postcode = models.CharField(max_length=20, blank=True)
    map_url = models.URLField("Google Maps location link", max_length=1000, blank=True)
    phone = models.CharField("Primary phone", max_length=40, blank=True)
    phone_secondary = models.CharField("Secondary phone", max_length=40, blank=True)
    email = models.EmailField("Email address", blank=True)
    whatsapp = models.CharField("WhatsApp number", max_length=40, blank=True,
                                help_text="With country code, for example +44 7700 900000.")
    business_hours = models.TextField("Business hours", blank=True)
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    youtube = models.URLField("YouTube", blank=True)
    pinterest = models.URLField(blank=True)

    class Meta:
        verbose_name = verbose_name_plural = "company settings"
        permissions = [
            ("manage_content", "Can manage website content"),
            ("manage_enquiries", "Can manage enquiries"),
            ("manage_company", "Can manage company settings"),
        ]

    def __str__(self):
        return self.name

    @property
    def full_name(self):
        return f"{self.name} {self.legal_suffix}".strip()

    @property
    def location_line(self):
        parts = [line.strip(" ,") for line in self.address.splitlines()]
        return ", ".join(p for p in [*parts, self.postcode.strip(), self.country.strip()] if p)


class SiteSettings(Singleton):
    site_url = models.URLField("Website address", blank=True,
                               help_text="For example https://www.example.co.uk. Used for canonical links and the sitemap.")
    allow_indexing = models.BooleanField("Let search engines list the site", default=True)
    enquiries_per_hour = models.PositiveIntegerField(
        "Enquiries allowed per visitor per hour", default=5, validators=[MinValueValidator(1), MaxValueValidator(100)])

    class Meta:
        verbose_name = verbose_name_plural = "general settings"

    def __str__(self):
        return "General settings"


class FooterSettings(Singleton):
    description = models.TextField("Company description", blank=True)
    note = models.CharField("Small print", max_length=300, blank=True)
    copyright_text = models.CharField("Copyright text", max_length=200, blank=True,
                                      help_text="{year} is replaced with the current year.")
    cta_text = models.CharField("Footer button text", max_length=60, blank=True)
    cta_url = link("Footer button link")
    show_logo = models.BooleanField("Show the logo", default=True)

    class Meta:
        verbose_name = verbose_name_plural = "footer"

    def __str__(self):
        return "Footer"


class NavigationItem(Ordered):
    LOCATIONS = [("header", "Header menu"), ("footer_quick", "Footer quick links"),
                 ("footer_service", "Footer service links")]
    location = models.CharField(max_length=20, choices=LOCATIONS, default="header", db_index=True)
    label = models.CharField(max_length=60)
    url = models.CharField("Link", max_length=300, validators=[validate_link],
                           help_text="A page section (#about), a site path (/projects/) or a full web address.")
    is_button = models.BooleanField("Show as a button", default=False)
    new_tab = models.BooleanField("Open in a new tab", default=False)
    enabled = models.BooleanField(default=True)

    class Meta(Ordered.Meta):
        verbose_name = "menu item"

    def __str__(self):
        return self.label


class SEOSettings(Timestamped, SEOFields):
    page = models.CharField(max_length=20, choices=PAGE_CHOICES, unique=True)

    class Meta:
        verbose_name = verbose_name_plural = "SEO settings"
        ordering = ["pk"]

    def __str__(self):
        return self.get_page_display()


# ---------------------------------------------------------------- homepage

class HeroSettings(Singleton):
    enabled = models.BooleanField("Show the hero section", default=True)
    animate = models.BooleanField("Play the scroll animation", default=True,
                                  help_text="Off shows a still picture or video instead.")
    show_content = models.BooleanField("Show the captions", default=True)
    image = media_fk(verbose_name="Replacement picture", help_text="Used only when the animation is off.")
    video = media_fk(verbose_name="Replacement video", help_text="Used only when the animation is off.")

    class Meta:
        verbose_name = verbose_name_plural = "hero settings"

    def __str__(self):
        return "Hero"


class HeroStage(Timestamped):
    from_frame = models.PositiveIntegerField(
        "First frame", validators=[MinValueValidator(1), MaxValueValidator(FILM_FRAMES)],
        help_text=f"The caption appears from this film frame (1 to {FILM_FRAMES}).")
    rest_frame = models.PositiveIntegerField(
        "Resting frame", validators=[MinValueValidator(1), MaxValueValidator(FILM_FRAMES)],
        help_text="The frame the film pauses on. It must fall inside this step.")
    week = models.CharField("Step label", max_length=30)
    name = models.CharField("Step name", max_length=60)
    title = models.CharField("Heading", max_length=160)
    text = models.TextField("Description", blank=True)
    note = models.CharField("Extra line", max_length=160, blank=True)
    button_text = models.CharField(max_length=60, blank=True)
    button_url = link("Button link")
    button2_text = models.CharField("Second button text", max_length=60, blank=True)
    button2_url = link("Second button link")

    class Meta:
        ordering = ["from_frame", "pk"]
        verbose_name = "hero caption"

    def __str__(self):
        return f"{self.week}: {self.name}"

    def clean(self):
        errors = {}
        if self.from_frame and self.rest_frame:
            if self.rest_frame < self.from_frame:
                errors["rest_frame"] = "The resting frame cannot be before the first frame."
            others = HeroStage.objects.exclude(pk=self.pk)
            if others.filter(from_frame=self.from_frame).exists():
                errors["from_frame"] = "Another caption already starts on this frame."
            following = others.filter(from_frame__gt=self.from_frame).first()
            if following and self.rest_frame >= following.from_frame:
                errors["rest_frame"] = f"Must be before frame {following.from_frame}, where the next caption starts."
            previous = others.filter(from_frame__lt=self.from_frame).last()
            if previous and previous.rest_frame >= self.from_frame:
                errors["from_frame"] = f"Must be after frame {previous.rest_frame}, where the previous caption rests."
        if errors:
            raise ValidationError(errors)


class HomepageSection(Ordered):
    KEYS = [
        ("intro", "Introduction"), ("residential", "Residential card"), ("commercial", "Commercial card"),
        ("cta", "Call to action"), ("services", "Services"), ("why", "Why choose us"),
        ("featured", "Featured projects"), ("testimonials", "Testimonials"), ("contact", "Contact"),
    ]
    BACKGROUNDS = [("dark", "Dark (page colour)"), ("light", "Light")]
    key = models.CharField("Section", max_length=20, choices=KEYS, unique=True)
    heading = models.CharField(max_length=200, blank=True)
    subheading = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    image = media_fk()
    button_text = models.CharField(max_length=60, blank=True)
    button_url = link("Button link")
    background = models.CharField(max_length=10, choices=BACKGROUNDS, default="dark")
    enabled = models.BooleanField(default=True)
    published = models.BooleanField(default=True, help_text="Off keeps it as a draft.")

    class Meta(Ordered.Meta):
        verbose_name = "homepage section"

    def __str__(self):
        return self.get_key_display()


# ---------------------------------------------------------------- residential / commercial

class PageContent(Timestamped):
    page = models.CharField(max_length=20, choices=PAGE_CHOICES[1:3], unique=True)
    heading = models.CharField("Page heading", max_length=200)
    subtitle = models.CharField("Page subtitle", max_length=300, blank=True)
    introduction = models.TextField(blank=True)
    description = models.TextField(blank=True)
    banner = media_fk(verbose_name="Main banner image")
    services_heading = models.CharField(max_length=200, blank=True)
    services_intro = models.CharField("Services introduction", max_length=300, blank=True)
    projects_heading = models.CharField(max_length=200, blank=True)
    projects_note = models.CharField(max_length=300, blank=True)
    gallery_heading = models.CharField(max_length=200, blank=True)
    cta_heading = models.CharField("Call to action heading", max_length=200, blank=True)
    cta_text = models.TextField("Call to action text", blank=True)
    cta_button_text = models.CharField("Call to action button", max_length=60, blank=True)
    cta_button_url = link("Call to action link")
    shutter_enabled = models.BooleanField("Show the shutter section", default=False)
    shutter_heading = models.CharField(max_length=200, blank=True)
    shutter_text = models.CharField(max_length=300, blank=True)

    class Meta:
        verbose_name = "page"
        ordering = ["pk"]

    def __str__(self):
        return self.get_page_display()


class GalleryImage(Ordered):
    image = media_fk(related="+", blank=False)
    caption = models.CharField(max_length=200, blank=True)
    alt = models.CharField("Alt text", max_length=250, blank=True)
    is_featured = models.BooleanField("Featured", default=False)

    class Meta(Ordered.Meta):
        abstract = True

    def __str__(self):
        return self.caption or str(self.image)

    @property
    def alt_text(self):
        return self.alt or self.image.alt or self.caption


class PageImage(GalleryImage):
    parent = models.ForeignKey(PageContent, models.CASCADE, related_name="gallery")


# ---------------------------------------------------------------- about

class AboutSettings(Singleton):
    heading = models.CharField("Main heading", max_length=200)
    subtitle = models.CharField(max_length=200, blank=True)
    introduction = models.TextField("Company introduction", blank=True)
    story = models.TextField("Company story", blank=True)
    history = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    vision = models.TextField(blank=True)
    values = models.TextField("Company values", blank=True)
    image = media_fk(verbose_name="Main image")
    why_heading = models.CharField("Why choose us heading", max_length=200, blank=True)
    steps_heading = models.CharField("Process heading", max_length=200, blank=True)
    materials_heading = models.CharField(max_length=200, blank=True)
    team_heading = models.CharField(max_length=200, blank=True)
    show_team = models.BooleanField("Show team members", default=False)

    class Meta:
        verbose_name = verbose_name_plural = "About page"

    def __str__(self):
        return "About page"


class AboutImage(GalleryImage):
    parent = models.ForeignKey(AboutSettings, models.CASCADE, related_name="gallery")


class ContentBlock(Ordered):
    KINDS = [("why", "Why choose us"), ("step", "How it goes (step)"), ("material", "Material")]
    kind = models.CharField("Type", max_length=10, choices=KINDS, db_index=True)
    title = models.CharField("Heading", max_length=120)
    subtitle = models.CharField("Small line", max_length=80, blank=True, help_text="Steps show this under the heading.")
    text = models.TextField("Description", blank=True)
    image = media_fk(verbose_name="Image or icon")
    published = models.BooleanField("Enabled", default=True)

    class Meta(Ordered.Meta):
        verbose_name = "content item"

    def __str__(self):
        return self.title


class TeamMember(Ordered):
    name = models.CharField(max_length=120)
    designation = models.CharField(max_length=120, blank=True)
    image = media_fk(verbose_name="Profile image")
    description = models.CharField("Short description", max_length=300, blank=True)
    published = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class CompanyStatistic(Ordered):
    label = models.CharField(max_length=120)
    value = models.CharField(max_length=60)
    published = models.BooleanField(default=True)

    class Meta(Ordered.Meta):
        verbose_name = "statistic"

    def __str__(self):
        return f"{self.label}: {self.value}"


# ---------------------------------------------------------------- projects and services

class ProjectCategory(Ordered, SEOFields):
    name = models.CharField("Category name", max_length=120)
    slug = models.SlugField(max_length=191, unique=True, blank=True)
    section = models.CharField("Belongs to", max_length=20, choices=SECTION_CHOICES, default="general", db_index=True)
    description = models.TextField(blank=True)
    image = media_fk(verbose_name="Featured image")
    show_card = models.BooleanField("Show as a card on the Commercial page", default=False)
    published = models.BooleanField(default=True, db_index=True)

    class Meta(Ordered.Meta):
        verbose_name = "project category"
        verbose_name_plural = "project categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("category", args=[self.slug])


class ServiceCategory(Ordered):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=191, unique=True, blank=True)
    section = models.CharField("Shown on", max_length=20, choices=SECTION_CHOICES, default="general")

    class Meta(Ordered.Meta):
        verbose_name = "service category"
        verbose_name_plural = "service categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)


class Service(Ordered, SEOFields):
    name = models.CharField("Service name", max_length=160)
    slug = models.SlugField(max_length=191, unique=True, blank=True)
    categories = models.ManyToManyField(ServiceCategory, blank=True, related_name="services")
    short_description = models.CharField(max_length=300, blank=True)
    full_description = models.TextField(blank=True, help_text="Filling this in adds a 'Read more' link.")
    image = media_fk(verbose_name="Main image")
    icon = media_fk(verbose_name="Icon")
    published = models.BooleanField(default=True, db_index=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("service", args=[self.slug])


class ServiceImage(GalleryImage):
    parent = models.ForeignKey(Service, models.CASCADE, related_name="gallery")


class Project(Ordered, SEOFields):
    title = models.CharField("Project title", max_length=200)
    slug = models.SlugField("URL slug", max_length=191, unique=True, blank=True,
                            help_text="Leave empty to generate it from the title.")
    category = models.ForeignKey(ProjectCategory, models.PROTECT, related_name="projects")
    project_type = models.CharField(max_length=120, blank=True)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField("Full description", blank=True)
    image = media_fk(verbose_name="Main featured image")
    location = models.CharField(max_length=160, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    client = models.CharField(max_length=160, blank=True)
    services = models.ManyToManyField(Service, blank=True, related_name="projects", verbose_name="Project services")
    featured = models.BooleanField(default=False, db_index=True)
    published = models.BooleanField(default=False, db_index=True, help_text="Off keeps it as a draft.")

    class Meta(Ordered.Meta):
        indexes = [models.Index(fields=["published", "featured"])]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("project", args=[self.slug])

    @property
    def cover(self):
        if self.image_id:
            return self.image
        items = list(self.gallery.all())
        best = next((g for g in items if g.is_featured), items[0] if items else None)
        return best.image if best else None


class ProjectImage(GalleryImage):
    parent = models.ForeignKey(Project, models.CASCADE, related_name="gallery")


class Testimonial(Ordered):
    name = models.CharField("Customer name", max_length=120)
    designation = models.CharField("Customer designation", max_length=120, blank=True)
    company = models.CharField("Customer company", max_length=120, blank=True)
    content = models.TextField("Testimonial")
    image = media_fk(verbose_name="Customer image")
    rating = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)])
    project = models.ForeignKey(Project, models.SET_NULL, null=True, blank=True, related_name="testimonials",
                                verbose_name="Project reference")
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=False, db_index=True)

    def __str__(self):
        return self.name


# ---------------------------------------------------------------- contact

class ContactSettings(Singleton):
    heading = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    image = media_fk(verbose_name="Contact page image")
    map_embed_url = models.URLField("Google Maps embed URL", max_length=1000, blank=True,
                                    help_text="In Google Maps: Share, Embed a map, copy the address inside src.")
    service_label = models.CharField("Service type question", max_length=80, default="What do you need?")
    show_email = models.BooleanField("Ask for an email address", default=True)
    show_subject = models.BooleanField("Ask for a subject", default=True)
    show_address = models.BooleanField("Show the business address on this page", default=False)
    button_text = models.CharField(max_length=60, default="Request a site visit")
    success_message = models.CharField(
        max_length=300, default="Thank you. Your request has been sent and we will be in touch.")

    class Meta:
        verbose_name = verbose_name_plural = "Contact page"

    def __str__(self):
        return "Contact page"

    def clean(self):
        url = self.map_embed_url
        if url and not url.startswith(("https://www.google.com/maps/", "https://maps.google.com/")):
            raise ValidationError({"map_embed_url": "Use a Google Maps embed address."})


class ContactEnquiry(Timestamped):
    STATUSES = [("new", "New"), ("in_progress", "In progress"), ("contacted", "Contacted"), ("completed", "Completed")]
    name = models.CharField("Full name", max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField("Phone number", max_length=40)
    subject = models.CharField(max_length=200, blank=True)
    service_type = models.CharField(max_length=160, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUSES, default="new", db_index=True)
    archived = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "enquiry"
        verbose_name_plural = "enquiries"
        indexes = [models.Index(fields=["created_at"])]

    def __str__(self):
        return f"{self.name} ({self.created_at:%d %b %Y})" if self.created_at else self.name


class EnquiryNote(Timestamped):
    enquiry = models.ForeignKey(ContactEnquiry, models.CASCADE, related_name="notes")
    author = models.ForeignKey("auth.User", models.SET_NULL, null=True, related_name="+")
    text = models.TextField("Note")

    class Meta:
        ordering = ["created_at", "pk"]
