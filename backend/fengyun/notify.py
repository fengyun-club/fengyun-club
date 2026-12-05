"""站内通知出口：邮件 + 企业微信群机器人。

设计原则：任何通知失败都不能影响主业务流程，统一 try/except 记日志后返回 False。
开发环境默认走 console 邮件后端，邮件直接打印在 runserver 控制台，方便验收。
"""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_mail_safe(subject: str, body: str, recipients) -> bool:
    """发送纯文本邮件，recipients 支持单个字符串或列表。"""
    if isinstance(recipients, str):
        recipients = [recipients]
    targets = [r.strip() for r in (recipients or []) if r and r.strip()]
    if not targets:
        logger.info("邮件跳过（无收件人）：%s", subject)
        return False

    try:
        send_mail(
            subject,
            body,
            getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@fengyun.local"),
            targets,
            fail_silently=False,
        )
        logger.info("邮件已发送：%s -> %s", subject, targets)
        return True
    except Exception as exc:  # noqa: BLE001  通知失败不影响业务
        logger.warning("邮件发送失败：%s（%s）", subject, exc)
        return False


def push_webhook(title: str, lines, level: str = "info") -> bool:
    """推送企业微信 / 钉钉群机器人 markdown 消息。未配置 webhook 时静默跳过。"""
    url = getattr(settings, "NOTIFY_WEBHOOK_URL", "") or ""
    if not url:
        return False

    color = {"info": "info", "warning": "warning", "success": "info"}.get(level, "info")
    content = f"**{title}**\n" + "\n".join(f"> {line}" for line in lines if line)
    if url.startswith("https://oapi.dingtalk.com"):
        payload = {"msgtype": "markdown", "markdown": {"title": title, "text": content}}
    else:
        payload = {"msgtype": "markdown", "markdown": {"content": content}, "msgtype_hint": color}

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            resp.read()
        return True
    except (urllib.error.URLError, OSError, ValueError) as exc:
        logger.warning("Webhook 推送失败：%s", exc)
        return False


# ---------- 业务场景 ----------

def notify_join_approved(application, username: str, password: str) -> None:
    """入社审批通过：把账号密码发给申请人，并同步一条群通知。"""
    site = getattr(settings, "SITE_NAME", "峰云社")
    login_url = getattr(settings, "SITE_LOGIN_URL", "")

    body = (
        f"{application.name} 同学：\n\n"
        f"欢迎加入{site}！你的入社申请已通过。\n\n"
        f"登录账号：{username}\n"
        f"初始密码：{password}\n"
        f"登录后请第一件事就是修改密码。\n"
    )
    if login_url:
        body += f"\n登录入口：{login_url}\n"
    body += "\n—— 峰云社招新组"

    send_mail_safe(f"【{site}】入社申请已通过，请查收账号", body, application.email)

    push_webhook(
        "新社员已入社",
        [
            f"姓名：{application.name}（{application.student_id}）",
            f"部门：{application.department_pref.name if application.department_pref else '待分配'}",
            f"账号：{username}",
        ],
        level="success",
    )


def notify_new_application(application) -> None:
    """有新入社申请：提醒管理员尽快审批。"""
    push_webhook(
        "收到新的入社申请",
        [
            f"姓名：{application.name}（{application.student_id}）",
            f"学院：{application.college or '未填写'}　年级：{application.grade or '未填写'}",
            f"意向部门：{application.department_pref.name if application.department_pref else '未填写'}",
            "请登录后台「入社审批」处理。",
        ],
        level="info",
    )


def notify_overdue_loans(loans) -> int:
    """装备超期：给借用人发提醒邮件，并推一条汇总到群里。返回处理的借还单数。"""
    from collections import defaultdict

    from django.utils import timezone

    today = timezone.localdate()
    grouped = defaultdict(list)
    for loan in loans:
        grouped[loan.user].append(loan)

    for user, items in grouped.items():
        detail = "\n".join(
            f"· {l.gear.name} ×{l.quantity}，应还日期 {l.due_date:%Y-%m-%d}"
            f"，已超期 {(today - l.due_date).days} 天"
            for l in items
        )
        body = (
            f"{user.display_name} 同学：\n\n"
            f"以下社团装备已超过应还日期，请尽快归还到装备库：\n\n{detail}\n\n"
            "如已归还请忽略；装备损坏请主动联系后勤部登记赔付。\n\n—— 峰云社后勤部"
        )
        send_mail_safe("【峰云社】装备归还提醒", body, user.email)

    if grouped:
        push_webhook(
            f"装备超期提醒（{len(loans)} 单 / {len(grouped)} 人）",
            [
                f"{u.display_name}：" + "、".join(f"{l.gear.name}×{l.quantity}" for l in items[:3])
                for u, items in list(grouped.items())[:8]
            ],
            level="warning",
        )
    return len(loans)


def notify_activity_waitlist_promoted(activity, registration) -> None:
    """候补转正时提醒本人：名额释放了，记得按时出发。"""
    send_mail_safe(
        f"【峰云社】你已转正：{activity.title}",
        (
            f"{registration.user.display_name} 同学：\n\n"
            f"你报名的活动《{activity.title}》已由候补转为正式名额。\n"
            f"时间：{activity.start_time:%Y-%m-%d %H:%M}\n"
            f"集合：{activity.gathering or activity.location or '以群通知为准'}\n\n"
            "请关注行前会通知，出发前完成装备清点。\n\n—— 峰云社活动组"
        ),
        registration.user.email,
    )