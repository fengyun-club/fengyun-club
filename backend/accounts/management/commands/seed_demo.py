"""初始化峰云社演示数据：python manage.py seed_demo"""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Department, JoinApplication, User
from activities.models import Activity, Registration, Route, TrainingLog
from content.models import Album, Article, Blessing
from gear.models import Gear, GearLoan


class Command(BaseCommand):
    help = "写入峰云社演示数据（部门、社员、线路、活动、装备、文章）"

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()

        # ---------- 部门 ----------
        dept_data = [
            ("外联部", "WL", "对外联络兄弟社团、拉取赞助与活动资源", 1),
            ("后勤部", "HQ", "装备管理、物资采购、活动后勤保障", 2),
            ("宣传部", "XC", "海报设计、公众号运营、影像记录", 3),
            ("训练部", "XL", "冬训计划、体能训练、线路踩点与安全评估", 4),
            ("技术部", "JS", "网站与系统维护、数据统计", 5),
        ]
        depts = {}
        for name, code, duty, order in dept_data:
            d, _ = Department.objects.get_or_create(
                name=name, defaults={"code": code, "duty": duty, "order": order}
            )
            depts[name] = d

        # ---------- 账号 ----------
        if not User.objects.filter(username="admin").exists():
            admin = User.objects.create_superuser(
                username="admin", password="Fengyun@2026", email="fengyun@cau.edu.cn",
                real_name="社长", role=User.ROLE_ADMIN, position="社长",
                department=depts["外联部"], join_date=timezone.localdate(),
                student_id="2020000001", college="资源与环境学院", grade="2020级",
            )
            self.stdout.write(self.style.SUCCESS("已创建管理员 admin / Fengyun@2026"))
        else:
            admin = User.objects.get(username="admin")

        demo_members = [
            ("officer01", "李明", "后勤部长", "officer", "后勤部", "20220101"),
            ("officer02", "王雪", "宣传部长", "officer", "宣传部", "20220102"),
            ("member01", "陈屿", "社员", "member", "训练部", "20230101"),
            ("member02", "赵可", "社员", "member", "外联部", "20230102"),
            ("member03", "孙浩然", "社员", "member", "后勤部", "20230103"),
        ]
        for username, real, position, role, dept, sid in demo_members:
            if not User.objects.filter(username=username).exists():
                u = User(
                    username=username, real_name=real, position=position, role=role,
                    department=depts[dept], student_id=sid, college="信息与电气工程学院",
                    grade="2023级", join_date=today - timedelta(days=300), points=35,
                    is_formal_member=True,
                )
                u.set_password("Fengyun@2026")
                u.save()

        # ---------- 线路 ----------
        route_data = [
            ("黄草梁—灵山穿越", "北京·门头沟", 22.5, 1200, 2303, 2, 3, "medium",
             "京西经典穿越线，秋季金黄草甸，夜间温差大。"),
            ("箭扣长城", "北京·怀柔", 9.0, 700, 900, 1, 4, "high",
             "野长城段，部分路段需手脚并用，禁止雨雪天前往。"),
            ("海坨山露营", "北京·延庆", 14.0, 1000, 2241, 2, 3, "medium",
             "京北高山草甸，营地无水源，需背水上山。"),
            ("香山—植物园环线", "北京·海淀", 8.0, 350, 557, 1, 1, "low",
             "适合新生的入门线路，交通方便，随时可撤退。"),
        ]
        routes = []
        for name, region, km, asc, alt, days, diff, risk, intro in route_data:
            r, _ = Route.objects.get_or_create(
                name=name,
                defaults=dict(region=region, distance_km=km, ascent_m=asc,
                              max_altitude_m=alt, days=days, difficulty=diff,
                              risk_level=risk, intro=intro, season="春秋"),
            )
            routes.append(r)

        # ---------- 活动 ----------
        act_data = [
            ("2026 冬季训练营（第一期）", "winter", routes[3], 3, "东校区操场",
             "东校区操场", 40, 2, "low", "published", True,
             "每周三次晨跑 + 负重爬升，冬训是登山的底气。"),
            ("周末黄草梁穿越", "hiking", routes[0], 10, "门头沟黄草梁",
             "东校区南门", 24, 4, "medium", "published", True,
             "经典穿越，全程 22 公里，需自备午餐与 2L 饮水。"),
            ("峰云社 23 周年社庆", "anniversary", None, None, "东校区报告厅",
             "东校区报告厅", 200, 1, "low", "published", True,
             "老社员回家，兄弟社团祝福，一起看这二十三年走过的山。"),
            ("海坨山两日露营", "camping", routes[2], 20, "延庆海坨山",
             "东校区南门", 18, 3, "medium", "published", False,
             "重装露营，需自带帐篷睡袋，后勤部可借装备。"),
            ("攀岩体验课", "climbing", None, 6, "校内攀岩墙",
             "体育馆西侧", 20, 2, "low", "closed", False,
             "零基础体验，装备由社团提供。"),
        ]
        try:
            anniversary_day = timezone.datetime.fromisoformat(settings.ANNIVERSARY_DATE)
            anniversary_day = timezone.make_aware(anniversary_day, timezone.get_current_timezone())
            anniversary_day = anniversary_day.replace(hour=14, minute=0)
        except ValueError:
            anniversary_day = now + timedelta(days=15)

        for title, cat, route, days_ahead, loc, gather, cap, diff, risk, status, feat, summary in act_data:
            start = anniversary_day if days_ahead is None else now + timedelta(days=days_ahead)
            Activity.objects.update_or_create(
                title=title,
                defaults=dict(
                    category=cat, route=route, start_time=start,
                    end_time=start + timedelta(hours=6), location=loc, gathering=gather,
                    capacity=cap, signup_deadline=start - timedelta(days=1),
                    difficulty=diff, risk_level=risk, status=status, is_featured=feat,
                    summary=summary,
                    gear_required="登山鞋、冲锋衣、头灯、2L 饮水" if cat != "anniversary" else "无",
                    risk_note="户外活动存在滑坠、失温等风险，请如实评估自身体能。",
                    content=f"<p>{summary}</p><p>报名后请留意群内通知，出发前统一检查装备。</p>",
                    created_by=admin,
                ),
            )

        act = Activity.objects.filter(title="周末黄草梁穿越").first()
        if act:
            for u in User.objects.exclude(username="admin")[:3]:
                Registration.objects.get_or_create(
                    activity=act, user=u,
                    defaults=dict(status="approved", waiver_signed=True,
                                  emergency_contact="家人", emergency_phone="13800000000"),
                )

        # ---------- 装备 ----------
        gear_data = [
            ("三季帐篷（双人）", "tent", "牧高笛", "冷山 2", 6, "后勤仓库 A 架"),
            ("羽绒睡袋 -10℃", "sleeping", "黑冰", "B700", 8, "后勤仓库 B 架"),
            ("50L 登山包", "pack", "Osprey", "Kestrel 48", 5, "后勤仓库 C 架"),
            ("登山杖（对）", "pole", "Black Diamond", "Trail", 12, "后勤仓库 A 架"),
            ("冰爪", "crampon", "Kahtoola", "MICROspikes", 10, "冬训专柜"),
            ("攀岩头盔", "helmet", "Petzl", "Borea", 8, "攀岩墙器材柜"),
        ]
        for name, cat, brand, model, qty, loc in gear_data:
            Gear.objects.get_or_create(
                name=name,
                defaults=dict(category=cat, brand=brand, model=model,
                              quantity_total=qty, quantity_available=qty,
                              location=loc, keeper="后勤部", status="normal"),
            )

        # ---------- 文章 ----------
        article_data = [
            ("2026 秋季招新｜在山野里遇见更好的自己", "notice", True,
             "峰云社秋季招新正式开始，欢迎热爱山野的你。"),
            ("冬训动员：为什么要在大风里跑步", "news", False,
             "冬训不是折磨，是为春天上山做的准备。"),
            ("23 周年社庆公告：老社员回家", "anniversary", True,
             "12 月 20 日，东校区报告厅，等你们回来。"),
            ("户外安全须知（必读）", "safety", False,
             "出发前请务必阅读：失温、滑坠、迷路的预防与处置。"),
        ]
        for title, cat, pinned, summary in article_data:
            Article.objects.get_or_create(
                title=title,
                defaults=dict(category=cat, summary=summary, is_pinned=pinned,
                              content=f"<p>{summary}</p><p>详情请关注社团公众号与群公告。</p>",
                              author=admin, author_name="峰云社宣传部",
                              published_at=now - timedelta(days=3)),
            )

        Album.objects.get_or_create(
            title="2026 秋 · 黄草梁穿越",
            defaults=dict(taken_on=today - timedelta(days=20),
                          intro="两天一夜，二十公里，风很大，天很蓝。"),
        )

        Blessing.objects.get_or_create(
            name="中国农业大学互联网协会", org="兄弟社团",
            defaults=dict(content="祝峰云社二十三岁生日快乐，山高路远，我们顶峰相见！",
                          status="approved"),
        )

        JoinApplication.objects.get_or_create(
            student_id="2025010001",
            defaults=dict(name="周新", college="农学院", grade="2025级",
                          phone="13900000001", email="zhou@cau.edu.cn",
                          department_pref=depts["训练部"],
                          outdoor_exp="跑过半马，走过武功山",
                          reason="想系统学习户外技能，认识一群能一起上山的人。"),
        )

        TrainingLog.objects.get_or_create(
            user=User.objects.filter(username="member01").first() or admin,
            date=today - timedelta(days=2),
            content="操场 5 公里 + 负重 10kg 爬楼 20 层",
            defaults=dict(kind="winter", distance_km=5, ascent_m=60, duration_min=45),
        )

        self.stdout.write(self.style.SUCCESS("峰云社演示数据写入完成"))