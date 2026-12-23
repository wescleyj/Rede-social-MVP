from rest_framework.exceptions import PermissionDenied


def can_view(user, author):
    """Private accounts are visible only to themselves, their followers and admins."""
    if not author.is_private:
        return True
    if not user.is_authenticated:
        return False
    return user == author or user.is_superuser or user.following.filter(pk=author.pk).exists()


def require_view(user, author):
    if not can_view(user, author):
        raise PermissionDenied('You are not authorized to access this content.')
