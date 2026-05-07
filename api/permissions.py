from rest_framework.permissions import BasePermission
from django.conf import settings


# Custom permission for users in group 'coach_group'.
class IsCoach(BasePermission):
    """
    Allows access only to "coach_group" group.
    """
    def has_permission(self, request, view):
        return request.user and request.user.groups.filter(name=settings.GROUP_NAME['COACH']).exists()

# Custom permission for users in group 'member_group'.
class IsMember(BasePermission):
    """
    Allows access only to "member_group" group.
    """
    def has_permission(self, request, view):
        return request.user and request.user.groups.filter(name=settings.GROUP_NAME['MEMBER']).exists()

# Custom permission for users in group 'member_group' and 'coach_group'.
class IsCoachMember(BasePermission):
    """
    Allows access only to "member_group", "coach_group" group.
    """
    def has_permission(self, request, view):
        return request.user and request.user.groups.filter(name__in=[settings.GROUP_NAME['COACH'], settings.GROUP_NAME['MEMBER']]).exists()