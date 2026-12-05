"""装备超期扫描：标记超期状态 + 通知借用人。

每天由 systemd timer（deploy/fengyun-overdue.timer）触发：

    python manage.py check_overdue            # 标记并通知
    python manage.py check_overdue --dry-run  # 只看不通知
    python manage.py check_overdue --no-mail  # 只推群汇总，不发邮件
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from fengyun.notify import notify_overdue_loans
from gear.models import GearLoan


class Command(BaseCommand):
    help = "扫描超期未还的装备借用记录，标记状态并发送提醒"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="仅统计，不写库不通知")
        parser.add_argument("--no-mail", action="store_true", help="跳过邮件，仅推群汇总")
        parser.add_argument("--mark", action="store_true", default=True,
                            help="把状态改为 overdue（默认开启）")

    def handle(self, *args, **options):
        today = timezone.localdate()
        qs = (
            GearLoan.objects.select_related("gear", "user")
            .filter(status="borrowed", due_date__lt=today)
            .order_by("due_date")
        )
        loans = list(qs)

        if not loans:
            self.stdout.write("没有超期装备，一切正常。")
            return

        if options["dry_run"]:
            self.stdout.write(f"[dry-run] 超期 {len(loans)} 单：")
            for loan in loans:
                self.stdout.write(
                    f"  {loan.user.display_name} {loan.gear.name}×{loan.quantity}"
                    f" 应还 {loan.due_date}（超期 {(today - loan.due_date).days} 天）"
                )
            return

        if options["mark"]:
            updated = qs.update(status="overdue")
            self.stdout.write(f"已标记 {updated} 条记录为「已超期」")

        if options["no_mail"]:
            from fengyun.notify import push_webhook

            push_webhook(
                f"装备超期提醒（{len(loans)} 单）",
                [f"{l.user.display_name}：{l.gear.name}×{l.quantity}" for l in loans[:8]],
                level="warning",
            )
        else:
            notify_overdue_loans(loans)

        self.stdout.write(self.style.SUCCESS(f"超期提醒处理完成，共 {len(loans)} 单"))