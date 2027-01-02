"""Turns the database into what the public templates and static/app.js need.

Only published content leaves this module."""
import json
from datetime import date

from django.conf import settings
from django.db.models import Prefetch
from django.utils.safestring import mark_safe

from . import models as m


def visible_projects():
    return (m.Project.objects.filter(published=True, category__published=True)
            .select_related("category", "image").order_by("order", "pk"))


def _url(asset):
    return asset.url if asset else ""


def resolve(url, prefix):
    """'#about' stays as it is on the main pages and becomes '/#about' elsewhere."""
    return prefix + url if url.startswith("#") else url


# ---------------------------------------------------------------- shared frame

def theme_css(company):
    rules = []
    if company.primary_color:
        rules.append(f"--page:{company.primary_color};")
    if company.secondary_color:
        rules.append(f"--band-bg:{company.secondary_color};--deep-bg:{company.secondary_color};")
    if company.accent_color:
        rules.append(f"--accent:{company.accent_color};--accent-deep:{company.accent_color};")
    # The values are validated as #rrggbb, so nothing else can reach the stylesheet.
    return mark_safe(":root{%s}" % "".join(rules)) if rules else ""


def _socials(company):
    for label, url in (("Instagram", company.instagram), ("Facebook", company.facebook),
                       ("LinkedIn", company.linkedin), ("YouTube", company.youtube),
                       ("Pinterest", company.pinterest)):
        if url:
            handle = url.rstrip("/").rsplit("/", 1)[-1].lstrip("@")
            yield {"label": f"{label}: {handle}", "url": url}


def frame(prefix=""):
    """Header, footer and branding: what every public page carries."""
    company = (m.CompanySettings.objects.select_related(
        "logo_mark", "logo_word", "light_logo", "dark_logo", "favicon").filter(pk=1).first()
        or m.CompanySettings(name="Website"))
    footer = m.FooterSettings.load()
    items = {"header": [], "footer_quick": [], "footer_service": []}
    for item in m.NavigationItem.objects.filter(enabled=True):
        item.href = resolve(item.url, prefix)
        items[item.location].append(item)
    return {
        "company": company,
        "footer": footer,
        "copyright": footer.copyright_text.replace("{year}", str(date.today().year)),
        "footer_cta": resolve(footer.cta_url, prefix),
        "nav": items,
        "socials": list(_socials(company)),
        "wordmark": company.light_logo or (company.logo_word if company.show_wordmark else None),
        "footer_wordmark": company.dark_logo or (company.logo_word if company.show_wordmark else None),
        "theme_css": theme_css(company),
        "home_href": f"{prefix}#home",
        "prefix": prefix,
        "phone_href": "tel:" + company.phone.replace(" ", ""),
        "phone2_href": "tel:" + company.phone_secondary.replace(" ", ""),
        "whatsapp_href": "https://wa.me/" + "".join(c for c in company.whatsapp if c.isdigit()),
    }


def seo(request, company, record, *, title, description="", image=None):
    """Head tags for one page. `record` is anything with the SEO fields, or None."""
    site = m.SiteSettings.load()
    base = site.site_url.rstrip("/") or f"{request.scheme}://{request.get_host()}"
    absolute = lambda path: path if path.startswith("http") else base + path
    get = lambda name: getattr(record, name, "") if record else ""
    title = get("seo_title") or title
    description = get("seo_description") or description or company.description[:300]
    share = (record.og_image if record and record.og_image_id else None) or image
    data = {
        "title": title,
        "description": description,
        "canonical": get("canonical_url") or base + request.path,
        "social_title": get("social_title") or title,
        "social_description": get("social_description") or description,
        "image": absolute(share.url) if share else "",
        "image_alt": share.alt if share else "",
        "noindex": not site.allow_indexing,
        "base": base,
    }
    business = {
        "@context": "https://schema.org", "@type": "HomeAndConstructionBusiness",
        "name": company.full_name, "url": base + "/", "telephone": company.phone, "email": company.email,
        "address": company.location_line, "foundingDate": str(company.established_year or ""),
        "logo": absolute(company.logo_mark.url) if company.logo_mark else "",
        "sameAs": [s["url"] for s in _socials(company)],
    }
    payload = json.dumps({k: v for k, v in business.items() if v})
    data["json_ld"] = mark_safe(payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))
    return data


# ---------------------------------------------------------------- the five main pages

def _services(section):
    rows = (m.Service.objects.filter(published=True, categories__section=section)
            .select_related("image").distinct().order_by("order", "pk"))
    return rows


def _service_items(rows):
    return [{"name": s.name, "text": s.short_description, "picture": _url(s.image),
             "url": s.get_absolute_url() if s.full_description else ""} for s in rows]


def _project_items(rows):
    return [{"name": p.title, "text": p.short_description or p.location, "picture": _url(p.cover),
             "url": p.get_absolute_url()} for p in rows]


def home_blocks():
    """Homepage sections after the hero, in the order set in the dashboard."""
    sections = {s.key: s for s in m.HomepageSection.objects.select_related("image")}
    live = {k: s for k, s in sections.items() if s.enabled and s.published}
    blocks = []
    for key, s in sections.items():
        # The Introduction heading and its two cards are one block, placed where the Introduction is.
        if key in ("residential", "commercial"):
            continue
        if key == "intro":
            cards = [live[k] for k in ("residential", "commercial") if k in live]
            if cards or "intro" in live:
                blocks.append({"type": "doors", "section": live.get("intro"), "cards": cards})
            continue
        if key not in live:
            continue
        block = {"type": key, "section": s}
        if key == "services":
            block["items"] = list(m.Service.objects.filter(published=True).select_related("image"))
        elif key == "why":
            block["items"] = list(m.ContentBlock.objects.filter(kind="why", published=True).select_related("image"))
        elif key == "featured":
            block["items"] = list(visible_projects().filter(featured=True).prefetch_related("gallery__image")[:6])
        elif key == "testimonials":
            block["items"] = list(m.Testimonial.objects.filter(published=True)
                                  .select_related("image", "project").order_by("-featured", "order", "pk")[:6])
        # A section with nothing to show stays off the page.
        if key in ("services", "why", "featured", "testimonials") and not block["items"]:
            continue
        blocks.append(block)
    return blocks


def main_page(request, page):
    context = frame()
    company = context["company"]
    hero = m.HeroSettings.objects.select_related("image", "video").filter(pk=1).first() or m.HeroSettings()
    stages = list(m.HeroStage.objects.all())
    pages = {p.page: p for p in m.PageContent.objects.select_related("banner").prefetch_related(
        Prefetch("gallery", queryset=m.PageImage.objects.select_related("image")))}
    about = m.AboutSettings.objects.select_related("image").prefetch_related(
        Prefetch("gallery", queryset=m.AboutImage.objects.select_related("image"))).filter(pk=1).first()
    contact = m.ContactSettings.objects.select_related("image").filter(pk=1).first() or m.ContactSettings()
    residential = pages.get("residential") or m.PageContent(page="residential")
    commercial = pages.get("commercial") or m.PageContent(page="commercial")

    projects = list(visible_projects().prefetch_related("gallery__image"))
    by_section = lambda section: [p for p in projects if p.category.section == section]
    venues = list(m.ProjectCategory.objects.filter(section="commercial", show_card=True, published=True)
                  .select_related("image"))
    with_projects = {p.category_id for p in projects}
    res_services, com_services = _services("residential"), _services("commercial")
    blocks = {}
    for b in m.ContentBlock.objects.filter(published=True).select_related("image"):
        blocks.setdefault(b.kind, []).append(b)
    band = m.HomepageSection.objects.filter(key="cta").first()

    groups = [["Residential", [s.name for s in res_services]], ["Commercial", [s.name for s in com_services]]]
    if commercial.shutter_enabled:
        groups.append(["Also", ["Modern shutters"]])

    home_seo = m.SEOSettings.objects.select_related("og_image").filter(page=page).first()
    headings = {"home": company.full_name, "residential": f"Residential | {company.full_name}",
                "commercial": f"Commercial | {company.full_name}", "about": f"About Us | {company.full_name}",
                "contact": f"Contact Us | {company.full_name}"}
    leads = {"residential": residential.subtitle, "commercial": commercial.subtitle,
             "about": about.introduction if about else "", "contact": contact.subtitle}
    images = {"residential": residential.banner, "commercial": commercial.banner,
              "about": about.image if about else None, "contact": contact.image}
    meta = seo(request, company, home_seo, title=headings[page], description=leads.get(page, ""),
               image=images.get(page))

    site = {
        "title": meta["title"],
        "assets": settings.STATIC_URL + "assets/",
        "start": page,
        "phone": company.phone,
        "email": company.email,
        "hero": {"animate": hero.animate and hero.enabled},
        "stages": [{
            "from": s.from_frame, "rest": s.rest_frame, "week": s.week, "name": s.name, "title": s.title,
            "text": s.text, "note": s.note, "button": s.button_text, "buttonUrl": s.button_url,
            "button2": s.button2_text, "button2Url": s.button2_url,
        } for s in stages],
        "about": {
            "title": about.heading if about else "", "text": about.introduction if about else "",
            "picture": _url(about.image) if about else "",
            "sheet": [[s.label, s.value] for s in m.CompanyStatistic.objects.filter(published=True)],
        },
        "band": {"title": band.heading if band else "", "text": band.description if band else ""},
        "residential": _service_items(res_services),
        "commercial": _service_items(com_services),
        "venues": [{"name": v.name, "text": v.description, "picture": _url(v.image),
                    "url": v.get_absolute_url() if v.pk in with_projects else ""} for v in venues],
        "materialsTitle": about.materials_heading if about else "",
        "materials": [{"picture": _url(b.image), "name": b.title, "text": b.text} for b in blocks.get("material", [])],
        "stepsTitle": about.steps_heading if about else "",
        "steps": [{"title": b.title, "time": b.subtitle, "text": b.text} for b in blocks.get("step", [])],
        "work": _project_items(by_section("residential")),
        "commercialWork": _project_items(by_section("commercial")),
        "visit": {"title": contact.heading, "text": contact.subtitle, "sizeLabel": contact.service_label,
                  "groups": groups},
    }

    testimonials = list(m.Testimonial.objects.filter(published=True, featured=True)
                        .select_related("image", "project")[:3])
    context.update({
        "page": page, "meta": meta, "film_url": settings.STATIC_URL + "assets/film/", "site": site, "hero": hero,
        "home_blocks": home_blocks(),
        "residential": residential, "commercial": commercial, "about": about, "contact": contact,
        "why_items": blocks.get("why", []),
        "team": list(m.TeamMember.objects.filter(published=True).select_related("image"))
        if about and about.show_team else [],
        "testimonials": testimonials,
    })
    return context
