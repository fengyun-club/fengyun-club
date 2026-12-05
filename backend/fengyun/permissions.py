from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsClubAdmin(BasePermission):
    """社长 / 管理员：全站配置与数据权限。"""

    message = "需要社团管理员权限"

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_superuser or u.role == "admin"))


class IsOfficerOrAbove(BasePermission):
    """干事及以上：可录入活动、装备、内容。"""

    message = "需要干事及以上权限"

    def has_permission(self, request, view):
        u = request.user
        return bool(
            u and u.is_authenticated and (u.is_superuser or u.role in ("admin", "officer"))
        )


class IsMemberOrAbove(BasePermission):
    """正式社员及以上：报名、借装备、查看内部资料。"""

    message = "需要社员身份"

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active)


class ReadOnlyOrOfficer(BasePermission):
    """读公开，写需干事及以上。"""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        u = request.user
        return bool(
            u and u.is_authenticated and (u.is_superuser or u.role in ("admin", "officer"))
        )


class IsOwnerOrAdmin(BasePermission):
    """对象级：本人或管理员。"""

    def has_object_permission(self, request, view, obj):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if u.is_superuser or u.role == "admin":
            return True
        owner = getattr(obj, "user", None) or getattr(obj, "applicant", None)
        return owner == u