"""Forms for the dashboard. Every picture field is "choose from the library or upload"."""
from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from cms import models as m
from cms.media import create_asset
from cms.roles import ROLES, SUPER_ADMIN, role_of, set_role
from cms.validators import inspect_upload

VIDEO_FIELDS = {"video"}


class AssetSelect(forms.Select):
    """A library picker that shows a preview of the chosen picture."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        asset = getattr(value, "instance", None)
        if asset and asset.kind != "video":
            option["attrs"]["data-thumb"] = asset.thumb
        return option


def allowed_kinds(field_name):
    return ["video"] if field_name in VIDEO_FIELDS else ["image", "svg"]


def check_upload(upload, field_name):
    kind = inspect_upload(upload)[0]
    if kind not in allowed_kinds(field_name):
        raise ValidationError("Upload a video." if field_name in VIDEO_FIELDS else "Upload a picture.")


class AssetForm(forms.ModelForm):
    """ModelForm that adds an upload box beside every MediaAsset field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.asset_fields = []
        for name, field in list(self.fields.items()):
            if not (isinstance(field, forms.ModelChoiceField) and field.queryset.model is m.MediaAsset):
                continue
            self.asset_fields.append(name)
            field.queryset = m.MediaAsset.objects.filter(kind__in=allowed_kinds(name))
            field.widget = AssetSelect(attrs={"data-asset": "1"})
            field.widget.choices = field.choices
            field.empty_label = "None"
            self.fields[f"{name}__upload"] = forms.FileField(required=False, label=f"Or upload a new {field.label.lower()}")
        self.order_fields([n for name in self.fields if not name.endswith("__upload")
                           for n in (name, f"{name}__upload") if n in self.fields])
        for name, field in self.fields.items():
            if isinstance(field, forms.DateField):
                field.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
            if name.endswith("_color"):
                field.widget.attrs.update(placeholder="#1a2b3c", **{"data-colour": "1"})
            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs["rows"] = 4

    def clean(self):
        data = super().clean()
        for name in self.asset_fields:
            upload = data.get(f"{name}__upload")
            if upload:
                try:
                    check_upload(upload, name)
                except ValidationError as error:
                    self.add_error(f"{name}__upload", error)
        return data

    def save(self, commit=True):
        for name in self.asset_fields:
            upload = self.cleaned_data.get(f"{name}__upload")
            if upload:
                setattr(self.instance, name, create_asset(upload))
        return super().save(commit)


class ServiceForm(AssetForm):
    related_projects = forms.ModelMultipleChoiceField(
        m.Project.objects.all(), required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["related_projects"] = self.instance.projects.all()

    def _save_m2m(self):
        super()._save_m2m()
        self.instance.projects.set(self.cleaned_data["related_projects"])


def gallery_formset(parent_model, child_model):
    class RowForm(forms.ModelForm):
        class Meta:
            model = child_model
            fields = ["image", "caption", "alt", "order", "is_featured"]
            widgets = {"image": forms.HiddenInput, "order": forms.HiddenInput(attrs={"data-order": "1"})}

    return forms.inlineformset_factory(parent_model, child_model, form=RowForm, extra=0, can_delete=True)


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp,.svg", "data-preview": "1"})

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        return [super(MultipleFileField, self).clean(f, initial) for f in files if f]


class GalleryAddForm(forms.Form):
    uploads = MultipleFileField(required=False, label="Upload pictures")
    existing = forms.ModelMultipleChoiceField(
        m.MediaAsset.objects.filter(kind__in=["image", "svg"]), required=False, label="Add from the media library")

    def clean_uploads(self):
        files = self.cleaned_data["uploads"]
        for f in files:
            check_upload(f, "image")
        return files

    def save(self, parent, child_model):
        order = max((g.order for g in child_model.objects.filter(parent=parent)), default=-1)
        assets = [create_asset(f) for f in self.cleaned_data["uploads"]] + list(self.cleaned_data["existing"])
        for asset in assets:
            order += 1
            child_model.objects.create(parent=parent, image=asset, order=order)


# ---------------------------------------------------------------- media, enquiries, users

class MediaUploadForm(forms.Form):
    files = MultipleFileField(label="Files", widget=MultipleFileInput(
        attrs={"accept": ".jpg,.jpeg,.png,.webp,.svg,.mp4,.webm", "data-preview": "1"}))


class MediaEditForm(forms.ModelForm):
    class Meta:
        model = m.MediaAsset
        fields = ["title", "alt", "description"]


class EnquiryForm(forms.ModelForm):
    class Meta:
        model = m.ContactEnquiry
        fields = ["status", "archived"]


class NoteForm(forms.ModelForm):
    class Meta:
        model = m.EnquiryNote
        fields = ["text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 3})}


class UserForm(forms.ModelForm):
    role = forms.ChoiceField(choices=[(r, r) for r in [SUPER_ADMIN, *ROLES]])
    new_password = forms.CharField(required=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                                   help_text="Leave empty to keep the current password.")

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]

    def __init__(self, *args, editor, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor
        if self.instance.pk:
            self.initial["role"] = role_of(self.instance)
        else:
            self.fields["new_password"].required = True
            self.fields["new_password"].help_text = ""

    def clean(self):
        data = super().clean()
        if self.instance.pk == self.editor.pk and (not data.get("is_active") or data.get("role") != SUPER_ADMIN):
            raise ValidationError("You cannot deactivate yourself or remove your own Super Admin role.")
        password = data.get("new_password")
        if password:
            try:
                password_validation.validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error("new_password", error)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data["new_password"]:
            user.set_password(self.cleaned_data["new_password"])
        set_role(user, self.cleaned_data["role"])
        return user
