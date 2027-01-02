"""The three dashboard roles. Super Admin is a Django superuser; the others are groups."""
from django.contrib.auth.models import Group, Permission

SUPER_ADMIN = "Super Admin"
ROLES = {
    "Admin": ["manage_content", "manage_enquiries", "manage_company"],
    "Content Manager": ["manage_content"],
}


def ensure_roles():
    for name, codenames in ROLES.items():
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.set(Permission.objects.filter(content_type__app_label="cms", codename__in=codenames))


def role_of(user):
    if user.is_superuser:
        return SUPER_ADMIN
    group = user.groups.filter(name__in=ROLES).first()
    return group.name if group else "No role"


def set_role(user, role):
    user.is_superuser = role == SUPER_ADMIN
    user.is_staff = True
    user.save()
    user.groups.set(Group.objects.filter(name=role) if role in ROLES else [])
