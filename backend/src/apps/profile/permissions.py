from collections.abc import Iterable

from django.contrib.auth.models import AbstractBaseUser, AnonymousUser, User
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.profile.models.profile import Profile

ADMIN_ROLES = frozenset({Profile.Role.ADMIN})
STAFF_ROLES = frozenset({Profile.Role.ADMIN, Profile.Role.EMPLOYEE})


def get_user_role(user: AbstractBaseUser | AnonymousUser | None) -> int:
    """Return the shop role of a user. Django superusers count as admins."""
    if user is None or not user.is_authenticated:
        return Profile.Role.USER
    if getattr(user, "is_superuser", False):
        return Profile.Role.ADMIN
    profile = getattr(user, "profile", None)
    return profile.role if profile else Profile.Role.USER


def signed_in_user(request: Request) -> User:
    """Return the user behind a request that a permission has already let through."""
    if not isinstance(request.user, User):
        raise NotAuthenticated
    return request.user


def is_staff_role(user: AbstractBaseUser | AnonymousUser | None) -> bool:
    return get_user_role(user) in STAFF_ROLES


class RolesAllowed(BasePermission):
    """Allow signed-in users whose role is in the write set, or in the read set.

    Without `read`, the same roles apply to reads and writes.
    """

    def __init__(self, write: Iterable[int], read: Iterable[int] | None = None) -> None:
        self.write_roles = frozenset(write)
        self.read_roles = self.write_roles if read is None else frozenset(read)

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        roles = self.read_roles if request.method in SAFE_METHODS else self.write_roles
        return get_user_role(request.user) in roles


class ReadOnlyOrRoles(BasePermission):
    """Any signed-in user may read. Only the given roles may write."""

    def __init__(self, write: Iterable[int]) -> None:
        self.write_roles = frozenset(write)

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        return (
            request.method in SAFE_METHODS
            or get_user_role(request.user) in self.write_roles
        )


class IsStaffRole(BasePermission):
    """Employees and admins only."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return is_staff_role(request.user)
