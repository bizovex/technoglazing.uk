import csv
from datetime import date, timedelta
from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, PasswordChangeView, redirect_to_login
from django.core.cache import cache
from django.core.exceptions import FieldDoesNotExist, PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import models, transaction
from django.db.models import ProtectedError, Q
from django.forms import modelform_factory
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from cms import models as m
from cms.limits import client_key, hit
from cms.media import create_asset, delete_asset
from cms.roles import role_of

from . import forms
from .resources import CONTENT, ENQUIRIES, MENU, RESOURCES, SPECIAL_CAPS, SYSTEM, can

LOGIN_ATTEMPTS = 5
LOGIN_WINDOW = 15 * 60


# ---------------------------------------------------------------- access

def menu_for(user, path):
    groups = []
    for heading, entries in MENU:
        links = []
        for label, key, query in entries:
            cap = SPECIAL_CAPS[key] if key in SPECIAL_CAPS else RESOURCES[key].cap
            if cap and not can(user, cap):
                continue
            url = reverse(f"dashboard:{key}") if key in SPECIAL_CAPS else reverse("dashboard:list", args=[key])
            links.append({"label": label, "url": url + (f"?{query}" if query else ""), "path": url, "query": query})
        if links:
            groups.append({"heading": heading, "links": links,
                           "open": any(path == l["path"] or (l["path"] != reverse("dashboard:overview")
                                       and path.startswith(l["path"])) for l in links)})
    return groups


def _brand():
    company = m.CompanySettings.load()
    return company.short_name or company.name or "Website"


def show(request, template, context):
    context.update({"menu": menu_for(request.user, request.path), "role": role_of(request.user),
                    "company_name": _brand()})
    return render(request, f"dashboard/{template}", context)


def require(cap=None):
    """Signed in, holding at least one dashboard permission, and holding `cap` if given."""
    def wrap(view):
        @never_cache
        @wraps(view)
        def inner(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not (user.has_perm(CONTENT) or user.has_perm(ENQUIRIES) or user.is_superuser):
                raise PermissionDenied
            if cap and not can(user, cap):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return inner
    return wrap


def resource_view(view):
    @require()
    @wraps(view)
    def inner(request, key, *args, **kwargs):
        resource = RESOURCES.get(key)
        if not resource:
            raise Http404
        if not can(request.user, resource.cap):
            raise PermissionDenied
        return view(request, resource, *args, **kwargs)
    return inner


class Login(LoginView):
    template_name = "dashboard/login.html"
    redirect_authenticated_user = False

    def post(self, request, *args, **kwargs):
        key = client_key(request, "login:" + request.POST.get("username", "").lower()[:150])
        if cache.get(key, 0) >= LOGIN_ATTEMPTS:
            form = self.get_form()
            form.errors.clear()
            form.add_error(None, "Too many failed attempts. Try again in 15 minutes.")
            return self.render_to_response(self.get_context_data(form=form), status=429)
        response = super().post(request, *args, **kwargs)
        if response.status_code == 302:
            cache.delete(key)
        else:
            hit(key, LOGIN_WINDOW)
        return response


class ChangePassword(PasswordChangeView):
    template_name = "dashboard/password.html"
    success_url = reverse_lazy("dashboard:overview")

    def form_valid(self, form):
        messages.success(self.request, "Your password was changed.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({"menu": menu_for(self.request.user, self.request.path), "role": role_of(self.request.user),
                        "company_name": m.CompanySettings.load().name})
        return context


# ---------------------------------------------------------------- overview

@require()
def overview(request):
    user = request.user
    context = {"cards": [], "charts": []}
    if can(user, CONTENT):
        projects = m.Project.objects.all()
        section = {s: projects.filter(category__section=s).count() for s in ("residential", "commercial", "general")}
        context["cards"] += [
            ("Total projects", projects.count(), "projects", ""),
            ("Published", projects.filter(published=True).count(), "projects", "published=1"),
            ("Drafts", projects.filter(published=False).count(), "projects", "published=0"),
            ("Residential", section["residential"], "projects", "category__section=residential"),
            ("Commercial", section["commercial"], "projects", "category__section=commercial"),
            ("Testimonials", m.Testimonial.objects.count(), "testimonials", ""),
        ]
        context["recent_projects"] = projects.select_related("category").order_by("-created_at", "-pk")[:6]
        context["charts"].append(("Projects by area", [(k.title(), v) for k, v in section.items()]))
    if can(user, ENQUIRIES):
        enquiries = m.ContactEnquiry.objects.all()
        context["total_enquiries"] = enquiries.count()
        context["new_enquiries"] = enquiries.filter(status="new", archived=False).count()
        context["recent_enquiries"] = enquiries.filter(archived=False)[:6]
        month = timezone.localdate().replace(day=1)
        months = [month]
        for _ in range(5):
            months.insert(0, (months[0] - timedelta(days=1)).replace(day=1))
        counts = _count_months(enquiries, months[0])
        context["charts"].append(("Enquiries, last 6 months", [(d.strftime("%b"), counts.get(d, 0)) for d in months]))
    context["charts"] = [(title, [(label, value, round(100 * value / (max(v for _, v in rows) or 1)))
                                  for label, value in rows]) for title, rows in context["charts"]]
    return show(request, "overview.html", context)


def _count_months(enquiries, since):
    """Counted here, so MySQL does not need its time zone tables loaded."""
    counts = {}
    for created in enquiries.filter(created_at__gte=timezone.make_aware(
            timezone.datetime.combine(since, timezone.datetime.min.time()))).values_list("created_at", flat=True):
        key = timezone.localtime(created).date().replace(day=1)
        counts[key] = counts.get(key, 0) + 1
    return counts


# ---------------------------------------------------------------- generic content screens

def _filters(resource, params):
    """Filter drop-downs worked out from the model fields."""
    out = []
    for path in resource.filters:
        model, field = resource.model, None
        for part in path.split("__"):
            try:
                field = model._meta.get_field(part)
            except FieldDoesNotExist:
                field = None
                break
            model = field.related_model or model
        if field is None:
            continue
        if isinstance(field, models.BooleanField):
            choices = [("1", "Yes"), ("0", "No")]
        elif field.choices:
            choices = field.choices
        else:
            choices = [(str(o.pk), str(o)) for o in field.related_model.objects.all()]
        label = "Area" if path == "category__section" else field.verbose_name.capitalize()
        out.append({"name": path, "label": label, "choices": choices, "value": params.get(path, "")})
    return out


def _cell(obj, attr):
    if attr == "category_names":
        return ", ".join(c.name for c in obj.categories.all()) or "—"
    value = getattr(obj, attr)
    return value() if callable(value) else value


@resource_view
def list_view(request, resource):
    if resource.singleton:
        return _edit(request, resource, None)
    query = resource.model.objects.all()
    if resource.model is m.Project:
        query = query.select_related("category")
    if resource.model is m.Service:
        query = query.prefetch_related("categories")
    q = request.GET.get("q", "").strip()
    if q and resource.search:
        condition = Q()
        for name in resource.search:
            condition |= Q(**{f"{name}__icontains": q})
        query = query.filter(condition)
    filters = _filters(resource, request.GET)
    for item in filters:
        value = item["value"]
        if value and value in {str(k) for k, _ in item["choices"]}:
            if item["choices"][0] == ("1", "Yes"):
                value = value == "1"
            query = query.filter(**{item["name"]: value})
    page = Paginator(query, 25).get_page(request.GET.get("page"))
    rows = [{"obj": o, "cells": [_cell(o, attr) for _, attr in resource.columns],
             "on": getattr(o, resource.toggle, None)} for o in page]
    params = request.GET.copy()
    params.pop("page", None)
    return show(request, "list.html", {
        "resource": resource, "rows": rows, "page": page, "filters": filters, "q": q,
        "querystring": params.urlencode()})


def _object(resource, pk):
    if resource.singleton:
        found = resource.model.objects.filter(**resource.singleton).first()
        return found or resource.model(**resource.singleton)
    return get_object_or_404(resource.model, pk=pk) if pk else resource.model()


def _edit(request, resource, pk):
    obj = _object(resource, pk)
    creating = obj.pk is None and not resource.singleton
    if creating and not resource.can_add:
        raise PermissionDenied
    form_class = modelform_factory(resource.model, form=resource.form, fields=resource.fields)
    data, files = (request.POST, request.FILES) if request.method == "POST" else (None, None)
    initial = {}
    if creating:
        initial = {k: v for k, v in request.GET.items() if k in resource.fields}
        if "order" in resource.fields:
            last = resource.model.objects.aggregate(top=models.Max("order"))["top"]
            initial.setdefault("order", 0 if last is None else last + 1)
    form = form_class(data, files, instance=obj, initial=initial)
    formset = add_form = None
    if resource.gallery:
        FormSet = forms.gallery_formset(resource.model, resource.gallery)
        # A new singleton has no rows yet, so the formset only needs the posted ones.
        formset = FormSet(data, files, instance=obj, prefix="gallery",
                          queryset=resource.gallery.objects.select_related("image")) if data is None or \
            "gallery-TOTAL_FORMS" in data else None
        add_form = forms.GalleryAddForm(data, files, prefix="add")
    if request.method == "POST":
        valid = [form.is_valid()]
        valid += [f.is_valid() for f in (formset, add_form) if f is not None]
        if all(valid):
            with transaction.atomic():
                obj = form.save()
                if formset is not None:
                    formset.instance = obj
                    formset.save()
                if add_form is not None:
                    add_form.save(obj, resource.gallery)
            messages.success(request, f"Saved “{obj}”.")
            if resource.singleton:
                return redirect("dashboard:list", resource.key)
            if "save_continue" in request.POST:
                return redirect("dashboard:edit", resource.key, obj.pk)
            return redirect("dashboard:list", resource.key)
        messages.error(request, "Nothing was saved. Please correct the fields marked below.")
    groups = [(title, [form[n] for name in names for n in (name, f"{name}__upload") if n in form.fields])
              for title, names in resource.groups]
    public = obj.get_absolute_url() if obj.pk and getattr(obj, "published", False) \
        and hasattr(obj, "get_absolute_url") else ""
    return show(request, "form.html", {
        "resource": resource, "object": obj, "creating": creating, "form": form, "groups": groups,
        "formset": formset, "add_form": add_form, "public_url": public})


@resource_view
def add_view(request, resource):
    if resource.singleton or not resource.can_add:
        raise Http404
    return _edit(request, resource, None)


@resource_view
def edit_view(request, resource, pk):
    if resource.singleton:
        return redirect("dashboard:list", resource.key)
    return _edit(request, resource, pk)


@resource_view
def delete_view(request, resource, pk):
    if not resource.can_delete or resource.singleton:
        raise PermissionDenied
    obj = get_object_or_404(resource.model, pk=pk)
    if request.method == "POST":
        if resource.model.objects.count() <= resource.minimum:
            messages.error(request, f"At least {resource.minimum} must remain.")
        else:
            name = str(obj)
            try:
                obj.delete()
                messages.success(request, f"Deleted “{name}”.")
            except ProtectedError as error:
                used = ", ".join(str(o) for o in list(error.protected_objects)[:5])
                messages.error(request, f"“{name}” is still in use by: {used}. Move or delete those first.")
        return redirect("dashboard:list", resource.key)
    return show(request, "confirm.html", {"resource": resource, "object": obj,
                                          "back": reverse("dashboard:list", args=[resource.key])})


def _back(request, key):
    query = request.POST.get("back", "")
    url = reverse("dashboard:list", args=[key])
    return redirect(f"{url}?{query}" if query else url)


@require_POST
@resource_view
def toggle_view(request, resource, pk):
    if not resource.toggle:
        raise Http404
    obj = get_object_or_404(resource.model, pk=pk)
    setattr(obj, resource.toggle, not getattr(obj, resource.toggle))
    obj.save()
    state = "on" if getattr(obj, resource.toggle) else "off"
    messages.success(request, f"“{obj}”: {resource.toggle} is now {state}.")
    return _back(request, resource.key)


@require_POST
@resource_view
def move_view(request, resource, pk, direction):
    if not resource.sortable:
        raise Http404
    items = list(resource.model.objects.order_by("order", "pk"))
    index = next((i for i, o in enumerate(items) if o.pk == pk), None)
    if index is None:
        raise Http404
    other = index + (-1 if direction == "up" else 1)
    if 0 <= other < len(items):
        items[index], items[other] = items[other], items[index]
        with transaction.atomic():
            for position, item in enumerate(items):
                if item.order != position:
                    resource.model.objects.filter(pk=item.pk).update(order=position, updated_at=timezone.now())
        messages.success(request, "Order updated.")
    return _back(request, resource.key)


# ---------------------------------------------------------------- media library

@require(CONTENT)
def media_list(request):
    upload = forms.MediaUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and upload.is_valid():
        added = 0
        for f in upload.cleaned_data["files"]:
            try:
                create_asset(f)
                added += 1
            except ValidationError as error:
                messages.error(request, f"{f.name}: {error.messages[0]}")
        if added:
            messages.success(request, f"Uploaded {added} file(s).")
        return redirect("dashboard:media")
    query = m.MediaAsset.objects.all()
    q, kind = request.GET.get("q", "").strip(), request.GET.get("kind", "")
    if q:
        query = query.filter(Q(title__icontains=q) | Q(alt__icontains=q) | Q(description__icontains=q)
                             | Q(file__icontains=q))
    if kind:
        query = query.filter(kind=kind)
    page = Paginator(query, 30).get_page(request.GET.get("page"))
    return show(request, "media.html", {
        "upload": upload, "page": page, "q": q, "kind": kind, "kinds": m.MediaAsset.KINDS,
        "querystring": urlencode({"q": q, "kind": kind})})


@require(CONTENT)
def media_edit(request, pk):
    asset = get_object_or_404(m.MediaAsset, pk=pk)
    form = forms.MediaEditForm(request.POST or None, instance=asset)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect("dashboard:media")
    return show(request, "media_edit.html", {"asset": asset, "form": form, "used": asset.used_by()})


@require(CONTENT)
def media_delete(request, pk):
    asset = get_object_or_404(m.MediaAsset, pk=pk)
    if request.method == "POST":
        try:
            delete_asset(asset)
            messages.success(request, "File deleted.")
        except ProtectedError:
            messages.error(request, "This file is still in use and was not deleted.")
        return redirect("dashboard:media")
    return show(request, "confirm.html", {"object": asset, "back": reverse("dashboard:media"),
                                          "used": asset.used_by()})


# ---------------------------------------------------------------- enquiries

def _filtered_enquiries(params):
    query = m.ContactEnquiry.objects.filter(archived=params.get("archived") == "1")
    q = params.get("q", "").strip()
    if q:
        query = query.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
    if params.get("status") in dict(m.ContactEnquiry.STATUSES):
        query = query.filter(status=params["status"])
    for name, lookup in (("from", "created_at__date__gte"), ("to", "created_at__date__lte")):
        try:
            value = parse_date(params.get(name, ""))
        except ValueError:
            value = None
        if value:
            query = query.filter(**{lookup: value})
    return query


@require(ENQUIRIES)
def enquiry_list(request):
    page = Paginator(_filtered_enquiries(request.GET), 25).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return show(request, "enquiries.html", {"page": page, "params": request.GET,
                                            "statuses": m.ContactEnquiry.STATUSES,
                                            "querystring": params.urlencode()})


def _safe_cell(value):
    """Stop spreadsheet programs from running a visitor's text as a formula."""
    value = str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


@require(ENQUIRIES)
def enquiry_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="enquiries-{date.today():%Y-%m-%d}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Received", "Name", "Email", "Phone", "Subject", "Service type", "Message", "Status",
                     "Archived", "Notes"])
    for e in _filtered_enquiries(request.GET).prefetch_related("notes"):
        writer.writerow([_safe_cell(v) for v in (
            timezone.localtime(e.created_at).strftime("%Y-%m-%d %H:%M"), e.name, e.email, e.phone, e.subject,
            e.service_type, e.message, e.get_status_display(), "yes" if e.archived else "no",
            " | ".join(n.text for n in e.notes.all()))])
    return response


@require(ENQUIRIES)
def enquiry_detail(request, pk):
    enquiry = get_object_or_404(m.ContactEnquiry, pk=pk)
    note_posted = request.method == "POST" and "add_note" in request.POST
    form = forms.EnquiryForm(request.POST if request.method == "POST" and not note_posted else None,
                             instance=enquiry)
    note = forms.NoteForm(request.POST if note_posted else None)
    if note_posted and note.is_valid():
        item = note.save(commit=False)
        item.enquiry, item.author = enquiry, request.user
        item.save()
        messages.success(request, "Note added.")
        return redirect("dashboard:enquiry", pk)
    if request.method == "POST" and not note_posted and form.is_valid():
        form.save()
        messages.success(request, "Enquiry updated.")
        return redirect("dashboard:enquiry", pk)
    return show(request, "enquiry.html", {"enquiry": enquiry, "form": form, "note": note,
                                          "notes": enquiry.notes.select_related("author")})


# ---------------------------------------------------------------- users

@require(SYSTEM)
def user_list(request):
    users = [(u, role_of(u)) for u in User.objects.order_by("username")]
    return show(request, "users.html", {"users": users})


@require(SYSTEM)
def user_edit(request, pk=None):
    user = get_object_or_404(User, pk=pk) if pk else User()
    form = forms.UserForm(request.POST or None, instance=user, editor=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        if user.pk == request.user.pk and form.cleaned_data["new_password"]:
            update_session_auth_hash(request, user)
        messages.success(request, f"Saved user “{user.username}”.")
        return redirect("dashboard:users")
    return show(request, "user_form.html", {"form": form, "account": user})


@require(SYSTEM)
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account.")
        return redirect("dashboard:users")
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted.")
        return redirect("dashboard:users")
    return show(request, "confirm.html", {"object": user, "back": reverse("dashboard:users")})
