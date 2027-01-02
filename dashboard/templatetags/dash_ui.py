"""Presentation helpers for the dashboard templates."""
from django import template

from cms.models import CompanySettings

register = template.Library()


@register.simple_tag
def dash_company():
    """Company settings, read only, so the dashboard shows the current logo."""
    return CompanySettings.load()
