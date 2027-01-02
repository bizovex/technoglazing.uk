from django.db.models import Prefetch
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.xmlutils import SimplerXMLGenerator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from . import models as m
from .forms import EnquiryForm
from .limits import client_key, hit
from .site_data import frame, main_page, seo, visible_projects


@ensure_csrf_cookie
def page(request, name="home"):
    return render(request, "site/index.html", main_page(request, name))


def _detail(request, template, record, *, title, description, image, **extra):
    context = frame(prefix="/")
    context.update(extra)
    context["contact"] = m.ContactSettings.load()
    context["meta"] = seo(request, context["company"], record,
                          title=f"{title} | {context['company'].full_name}", description=description, image=image)
    return render(request, template, context)


def project(request, slug):
    gallery = Prefetch("gallery", queryset=m.ProjectImage.objects.select_related("image"))
    item = get_object_or_404(visible_projects().select_related("og_image").prefetch_related(gallery), slug=slug)
    related = visible_projects().filter(category=item.category).exclude(pk=item.pk).prefetch_related("gallery__image")
    return _detail(request, "site/project.html", item, title=item.title, description=item.short_description,
                   image=item.cover, project=item, related=related[:3],
                   services=item.services.filter(published=True),
                   testimonials=item.testimonials.filter(published=True).select_related("image"))


def category(request, slug):
    item = get_object_or_404(m.ProjectCategory.objects.select_related("image", "og_image"), slug=slug, published=True)
    projects = visible_projects().prefetch_related("gallery__image")
    # The two top categories list everything in their part of the business.
    if item.section != "general" and item.slug == item.section:
        projects = projects.filter(category__section=item.section)
    else:
        projects = projects.filter(category=item)
    return _detail(request, "site/category.html", item, title=item.name, description=item.description,
                   image=item.image, category=item, projects=projects)


def service(request, slug):
    item = get_object_or_404(m.Service.objects.select_related("image", "og_image"), slug=slug, published=True)
    return _detail(request, "site/service.html", item, title=item.name, description=item.short_description,
                   image=item.image, service=item, gallery=item.gallery.select_related("image"),
                   projects=visible_projects().filter(services=item).prefetch_related("gallery__image")[:6])


@require_POST
def enquiry(request):
    form = EnquiryForm(request.POST)
    if not form.is_valid():
        errors = {field: messages[0] for field, messages in form.errors.items()}
        return JsonResponse({"ok": False, "errors": errors}, status=400)
    contact = m.ContactSettings.load()
    success = JsonResponse({"ok": True, "message": contact.success_message})
    data = form.cleaned_data
    if data["website"]:
        return success  # a bot: answer as usual and store nothing
    if hit(client_key(request, "enquiry"), 3600) > m.SiteSettings.load().enquiries_per_hour:
        return JsonResponse({"ok": False, "message": "Too many requests. Please try again later or call us."},
                            status=429)
    m.ContactEnquiry.objects.create(
        name=data["name"], phone=data["phone"], email=data["email"], subject=data["subject"],
        service_type=data["size"], message=data["note"])
    return success


def robots(request):
    site = m.SiteSettings.load()
    base = site.site_url.rstrip("/") or f"{request.scheme}://{request.get_host()}"
    rules = "Disallow: /dashboard/\n" if site.allow_indexing else "Disallow: /\n"
    return HttpResponse(f"User-agent: *\n{rules}Sitemap: {base}/sitemap.xml\n", content_type="text/plain")


def sitemap(request):
    base = m.SiteSettings.load().site_url.rstrip("/") or f"{request.scheme}://{request.get_host()}"
    entries = [(path, None) for path in ("/", "/residential/", "/commercial/", "/about/", "/contact/")]
    for query in (visible_projects(), m.ProjectCategory.objects.filter(published=True),
                  m.Service.objects.filter(published=True)):
        entries += [(obj.get_absolute_url(), obj.updated_at) for obj in query]
    response = HttpResponse(content_type="application/xml")
    xml = SimplerXMLGenerator(response, "utf-8")
    xml.startDocument()
    xml.startElement("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9"})
    for path, changed in entries:
        xml.startElement("url", {})
        xml.addQuickElement("loc", base + path)
        if changed:
            xml.addQuickElement("lastmod", changed.date().isoformat())
        xml.endElement("url")
    xml.endElement("urlset")
    return response


def not_found(request, exception=None):
    context = frame(prefix="/")
    context["meta"] = {"title": f"Page not found | {context['company'].full_name}", "noindex": True}
    return render(request, "site/404.html", context, status=404)
