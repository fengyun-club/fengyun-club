"""模块化层的权限判定：全站只有三种人——社长团、部门负责人、普通社员。"""


def is_admin(user):
    return bool(
        user and user.is_authenticated
        and (user.is_superuser or getattr(user, "role", "") == "admin")
    )


def is_officer(user):
    return bool(
        user and user.is_authenticated
        and (user.is_superuser or getattr(user, "role", "") in ("admin", "officer"))
    )


def in_department(user, department):
    return bool(
        user and user.is_authenticated and department
        and getattr(user, "department_id", None) == department.id
    )


def is_dept_manager(user, department):
    """部门负责人：管理员，或者该部门的干事。"""
    if is_admin(user):
        return True
    return is_officer(user) and in_department(user, department)


def can_view_module(user, dept_module):
    """能不能看到这个部门装的这个模块。"""
    from .models import DepartmentModule

    if is_admin(user):
        return True
    if not (user and user.is_authenticated):
        return False
    if dept_module.visible_to == DepartmentModule.VISIBLE_ALL:
        return True
    if dept_module.visible_to == DepartmentModule.VISIBLE_LEADER:
        return is_dept_manager(user, dept_module.department)
    return is_dept_manager(user, dept_module.department) or in_department(
        user, dept_module.department
    )


def can_view_schema(user, schema):
    if is_admin(user):
        return True
    if schema.department_id and in_department(user, schema.department):
        return True
    # 部门表默认只给本部门看；管理员之外的人不能跨部门
    return False


def can_edit_schema(user, schema):
    return is_dept_manager(user, schema.department)


def can_edit_record(user, record):
    if is_dept_manager(user, record.schema.department):
        return True
    return record.created_by_id == getattr(user, "id", None)