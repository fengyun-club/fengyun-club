"""模块注册表：系统里有哪些模块、分别属于哪类、跳去哪。

新增一个业务模块只需要在这里加一行，部门就能在"模块市场"里装它，
前端不需要改导航——导航由部门配置生成。
"""

CATEGORY_CORE = "core"
CATEGORY_OUTDOOR = "outdoor"
CATEGORY_ADMIN = "admin"
CATEGORY_CONTENT = "content"

CATEGORY_LABELS = {
    CATEGORY_CORE: "基础",
    CATEGORY_OUTDOOR: "户外业务",
    CATEGORY_ADMIN: "社务",
    CATEGORY_CONTENT: "内容",
}

# scope: all=全社通用（装给哪个部门都一样）；dept=部门专属
MODULES = [
    {
        "key": "activities",
        "name": "活动与报名",
        "icon": "flag",
        "category": CATEGORY_OUTDOOR,
        "desc": "发布活动、名额与候补、报名审核、名单卡",
        "url": "/admin/activities",
        "scope": "dept",
        "default_roles": ["admin", "officer"],
        "default_on": ["活动部", "训练部"],
    },
    {
        "key": "routes",
        "name": "线路库",
        "icon": "environment",
        "category": CATEGORY_OUTDOOR,
        "desc": "里程、爬升、难度、下撤点，一条线走过几次",
        "url": "/admin/activities",
        "scope": "dept",
        "default_roles": ["admin", "officer"],
        "default_on": ["活动部"],
    },
    {
        "key": "gear",
        "name": "装备借还",
        "icon": "tool",
        "category": CATEGORY_OUTDOOR,
        "desc": "台账、借出、归还、超期提醒、安检",
        "url": "/admin/gear",
        "scope": "dept",
        "default_roles": ["admin", "officer"],
        "default_on": ["装备部", "后勤部"],
    },
    {
        "key": "training",
        "name": "训练与冬训",
        "icon": "thunderbolt",
        "category": CATEGORY_OUTDOOR,
        "desc": "打卡、出勤率、累计爬升、体能曲线",
        "url": "/admin/members",
        "scope": "dept",
        "default_roles": ["admin", "officer"],
        "default_on": ["训练部"],
    },
    {
        "key": "members",
        "name": "社员档案",
        "icon": "team",
        "category": CATEGORY_CORE,
        "desc": "社员名册、部门、角色、资质与任期",
        "url": "/admin/members",
        "scope": "all",
        "default_roles": ["admin", "officer"],
        "default_on": [],
    },
    {
        "key": "applications",
        "name": "入社审批",
        "icon": "user-add",
        "category": CATEGORY_ADMIN,
        "desc": "入社申请、面试安排、审批建号",
        "url": "/admin/applications",
        "scope": "all",
        "default_roles": ["admin"],
        "default_on": ["秘书处", "办公室"],
    },
    {
        "key": "content",
        "name": "内容与社庆",
        "icon": "file-text",
        "category": CATEGORY_CONTENT,
        "desc": "新闻、相册、社庆专题的稿件与审核",
        "url": "/admin/articles",
        "scope": "dept",
        "default_roles": ["admin", "officer"],
        "default_on": ["宣传部", "技术部"],
    },
]

MODULE_MAP = {m["key"]: m for m in MODULES}

# 允许部门"自己建表"的模块键（自建记录表的容器）
CUSTOM_KEY = "custom"

FIELD_TYPES = [
    ("text", "单行文本"),
    ("textarea", "多行文本"),
    ("number", "数字"),
    ("date", "日期"),
    ("select", "单选"),
    ("multiselect", "多选"),
    ("member", "社员"),
    ("boolean", "是/否"),
]
FIELD_TYPE_KEYS = {k for k, _ in FIELD_TYPES}


def module_meta(key):
    """返回模块元信息；自建记录表统一走 custom。"""
    if key == CUSTOM_KEY:
        return {
            "key": CUSTOM_KEY,
            "name": "自建记录",
            "icon": "table",
            "category": CATEGORY_ADMIN,
            "desc": "部门自己建表：字段、状态、视图都由部门定",
            "url": "/admin/records",
            "scope": "dept",
        }
    return MODULE_MAP.get(key, {
        "key": key, "name": key, "icon": "appstore", "category": CATEGORY_ADMIN,
        "desc": "", "url": "", "scope": "dept",
    })


def public_catalog():
    """给前端"模块市场"用的清单（不含内部字段）。"""
    items = []
    for m in MODULES:
        items.append({
            "key": m["key"],
            "name": m["name"],
            "icon": m["icon"],
            "category": m["category"],
            "category_label": CATEGORY_LABELS.get(m["category"], "其他"),
            "desc": m["desc"],
            "url": m["url"],
            "scope": m["scope"],
            "ready": bool(m["url"]),
        })
    return items