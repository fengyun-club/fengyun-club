# -*- coding: utf-8 -*-
"""生成《关于峰云社社务管理系统部署至学校服务器的申请》Word 文档（事务版式）。"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

OUT = Path(
    r"C:\Users\zz\Doubao\chats\2026-12-05\new-chat-1"
    r"\峰云社社务管理系统部署申请.docx"
)

FS_BODY = "仿宋"
FS_TITLE = "方正小标宋简体"
FS_HEI = "黑体"
FS_SONG = "宋体"


def set_run_font(run, east_asia, size_pt, bold=False, ascii_font="Times New Roman"):
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.name = ascii_font
    run.font.color.rgb = RGBColor(0, 0, 0)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east_asia)
    rfonts.set(qn("w:cs"), ascii_font)


def body(doc, text, indent_chars=2, size_pt=16, font=FS_BODY, bold=False,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=None, before=0, after=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(28.8)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.alignment = align
    if indent_chars:
        pf.first_line_indent = Pt(size_pt * indent_chars)
    if first_line is not None:
        pf.first_line_indent = Pt(first_line)
    run = p.add_run(text)
    set_run_font(run, font, size_pt, bold=bold)
    return p


def heading1(doc, text):
    return body(doc, text, font=FS_HEI, size_pt=16, bold=False)


def shade(cell, hex_color="F2F2F2"):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    pf.first_line_indent = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.alignment = align
    run = p.add_run(text)
    set_run_font(run, FS_SONG, 10.5, bold=bold)


def mark_header_row(row):
    trpr = row._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader")
    hdr.set(qn("w:val"), "true")
    trpr.append(hdr)


def no_split(row):
    trpr = row._tr.get_or_add_trPr()
    cs = OxmlElement("w:cantSplit")
    cs.set(qn("w:val"), "true")
    trpr.append(cs)


def make_table(doc, caption, header, rows, widths_cm):
    cap = doc.add_paragraph()
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    r = cap.add_run(caption)
    set_run_font(r, FS_HEI, 12, bold=False)

    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    hdr = table.rows[0]
    mark_header_row(hdr)
    no_split(hdr)
    for i, txt in enumerate(header):
        cell_text(hdr.cells[i], txt, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        shade(hdr.cells[i])
    for data in rows:
        row = table.add_row()
        no_split(row)
        for i, txt in enumerate(data):
            align = WD_ALIGN_PARAGRAPH.CENTER if i == 0 and len(txt) <= 6 else WD_ALIGN_PARAGRAPH.LEFT
            cell_text(row.cells[i], txt, align=align)
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
    return table


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    run1 = p.add_run("— ")
    set_run_font(run1, FS_SONG, 14)
    run_f = p.add_run()
    set_run_font(run_f, FS_SONG, 14)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_f._r.append(fld_begin)
    run_f._r.append(instr)
    run_f._r.append(fld_end)
    run2 = p.add_run(" —")
    set_run_font(run2, FS_SONG, 14)


def build():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(16)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), FS_BODY)

    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(37)
    sec.bottom_margin = Mm(35)
    sec.left_margin = Mm(28)
    sec.right_margin = Mm(26)
    add_page_number_footer(sec)

    # 标题
    t1 = doc.add_paragraph()
    t1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t1.paragraph_format.first_line_indent = Pt(0)
    t1.paragraph_format.space_before = Pt(0)
    t1.paragraph_format.space_after = Pt(0)
    t1.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    t1.paragraph_format.line_spacing = Pt(34)
    r1 = t1.add_run("关于中国农业大学峰云社社务管理系统")
    set_run_font(r1, FS_TITLE, 22)

    t2 = doc.add_paragraph()
    t2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t2.paragraph_format.first_line_indent = Pt(0)
    t2.paragraph_format.space_before = Pt(0)
    t2.paragraph_format.space_after = Pt(0)
    t2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    t2.paragraph_format.line_spacing = Pt(34)
    r2 = t2.add_run("部署至学校服务器的申请")
    set_run_font(r2, FS_TITLE, 22)

    # 主送
    body(doc, "中国农业大学【待补：受理部门全称】：", indent_chars=0, before=18)

    body(doc, "中国农业大学峰云社成立于2003年，是以户外运动与自然探索为特色的学生社团，"
              "现有注册社员【待补：人数】人，每年组织登山、徒步、骑行、攀岩、公益实践等活动"
              "【待补：场次】场。长期以来，社团的招新报名、活动组织、装备借还、训练考勤和档案"
              "留存依靠微信群、共享表格与纸质台账分散进行，存在数据重复、记录丢失、责任难以"
              "追溯等问题。为此，社团自2026年【待补：起始月份】月起自主开发了“峰云社社务管理"
              "系统”，目前已完成功能开发与内部测试，具备上线条件。现申请将系统部署至学校"
              "服务器并接入校园网络，有关情况报告如下。")

    heading1(doc, "一、申请事项")
    body(doc, "（一）申请分配虚拟服务器一台，规格为2核vCPU、4GB内存、系统盘40GB、数据盘50GB，"
              "操作系统为Ubuntu 22.04 LTS，用于部署本系统的应用服务、数据库与上传文件存储。")
    body(doc, "（二）申请分配校内二级域名一个，建议为fengyun.cau.edu.cn，并提供与之匹配的"
              "HTTPS证书或允许社团使用学校统一证书服务。")
    body(doc, "（三）申请开放443端口对外提供访问，80端口仅用于跳转至HTTPS；如学校对公网访问"
              "另有管理要求，社团接受仅限校内网络访问的部署方式。")
    body(doc, "（四）申请将本系统纳入学校信息化运维与安全管理的常规范围，接受统一的安全检查、"
              "漏洞通报与整改要求。")

    heading1(doc, "二、系统概况")
    body(doc, "（一）功能构成。系统面向普通社员、部门干事和社团负责人三类使用者，已实现"
              "社员注册与入社申请审核、活动发布与在线报名（含名额候补）、装备借还与超期提醒、"
              "训练打卡与考勤统计、社庆与专题内容发布、相册与图文上传、站内消息与邮件通知、"
              "后台数据看板与Excel导出等功能，覆盖社团日常社务的主要环节。")
    body(doc, "（二）技术架构。后端采用Django 5.2与Django REST Framework，前端采用React 18"
              "与Ant Design 5，数据库为PostgreSQL（开发阶段使用SQLite），生产环境以Nginx作为"
              "反向代理、Gunicorn承载应用进程、systemd托管服务，静态资源由Nginx直接响应。"
              "系统不使用Django自带的后台管理模块，管理功能全部由自研前端实现，界面按"
              "多终端自适应设计，主题色与校徽标识取自学校视觉规范。")
    body(doc, "（三）当前状态。系统已在本地完成开发与联调，自动化测试用例38项全部通过，"
              "主要页面在桌面端与移动端均完成适配验证，具备部署上线的技术条件。系统的安装"
              "说明、环境变量清单、Nginx与systemd配置样例、运维手册均已成文，可按文档在"
              "学校服务器上一次完成部署。")

    heading1(doc, "三、上线部署的必要性")
    body(doc, "（一）集中留存社团数据。社团已运行二十余年，历届活动记录、装备台账和社员信息"
              "多以个人设备保存，人员毕业即面临资料流失。系统上线后可将这些数据归集到学校"
              "管理的服务器上，形成可持续交接的社团档案。")
    body(doc, "（二）支撑活动安全管理。户外活动对报名名单、紧急联系人、装备状态和保险信息的"
              "准确性要求较高。系统将报名、审核、装备领用与归还串成可追溯的记录链，出现"
              "情况时能够快速定位责任环节。")
    body(doc, "（三）提高社务效率。招新、社庆、日常训练等集中场景产生大量重复登记与统计工作，"
              "系统以在线报名和自动汇总替代人工誊抄，可按需导出Excel交指导单位备案。")
    body(doc, "（四）符合社团规范化建设方向。以自建系统沉淀组织流程，有利于社团在指导单位"
              "指导下规范运行，也为其他学生社团提供可复用的参考。")

    heading1(doc, "四、资源需求与技术方案")
    body(doc, "系统部署所需资源见表1。")
    make_table(
        doc,
        "表1  服务器与网络资源需求",
        ["项目", "规格或要求", "用途说明"],
        [
            ["应用服务器", "2核vCPU、4GB内存", "运行Nginx、Gunicorn与后台任务"],
            ["系统盘", "40GB", "操作系统与运行环境"],
            ["数据盘", "50GB", "PostgreSQL数据与上传文件"],
            ["操作系统", "Ubuntu 22.04 LTS", "可按学校标准镜像调整"],
            ["运行环境", "Python 3.11及以上", "后端运行；前端构建在本地完成"],
            ["数据库", "PostgreSQL 14及以上", "如暂不提供，可用SQLite过渡"],
            ["网络端口", "443（必需）、80（跳转）", "校内访问；公网开放另议"],
            ["域名", "【待定】.cau.edu.cn", "建议fengyun.cau.edu.cn"],
            ["HTTPS证书", "学校统一证书或等价方案", "保障传输加密"],
        ],
        [3.2, 5.4, 7.0],
    )
    body(doc, "部署方式上，数据库仅监听本地回环地址并独立建库、独立账号授权，上传文件存放于"
              "数据盘指定目录且不提供公网直链，应用进程以非root账号运行并由systemd托管，"
              "配置与密钥通过环境变量注入，不写入代码仓库。按现有社团规模测算，日常并发"
              "访问低于20，招新与社庆峰值预计不超过200，上述配置可以满足需要。", before=8)

    heading1(doc, "五、安全保障措施")
    body(doc, "（一）账号与权限。系统设置社团负责人、部门干事、普通社员三级角色，按角色分配"
              "功能与数据范围；所有管理操作留痕，敏感操作需二次确认。")
    body(doc, "（二）身份认证。用户密码以PBKDF2算法加盐哈希存储，登录环节启用图形验证码，"
              "连续失败达到阈值锁定账号，登录令牌有效期为8小时；入社申请接口按来源IP限流，"
              "防止恶意提交。")
    body(doc, "（三）数据安全。数据库每日全量备份，保留30天，备份文件与源数据分离存放；"
              "系统仅采集社务管理必需的信息，不收集身份证号、银行卡号等敏感个人信息，"
              "紧急联系人信息仅对活动负责人可见。")
    body(doc, "（四）运行安全。全站强制HTTPS并启用HSTS，配置内容安全与点击劫持防护，"
              "上传文件校验类型与大小，访问日志留存不少于6个月，供安全审计与事件追溯使用。")
    body(doc, "（五）内容管理。社团发布的活动与图文内容由负责人审核后上线，后台保留操作"
              "记录，发现不当内容可即时下架。")

    heading1(doc, "六、运维责任与应急处置")
    body(doc, "社团设系统技术负责人1名、运维干事2名，负责日常巡检、版本发布、数据备份核查和"
              "用户支持。一般故障在2小时内响应、24小时内处置；发生安全事件时，30分钟内报告"
              "受理部门并先行隔离处置，配合学校完成取证与整改。重大版本变更提前向受理部门"
              "报备，每学期末提交一次系统运行情况说明。社团换届时，服务器账号与运维职责按"
              "书面交接清单移交，并同步告知受理部门。")

    heading1(doc, "七、实施计划")
    body(doc, "获得批准后，系统按表2安排推进。")
    make_table(
        doc,
        "表2  实施计划",
        ["阶段", "时间安排", "主要工作"],
        [
            ["代码托管", "【待定】", "建立代码仓库，确定协作与评审规范"],
            ["测试验收", "【待定】", "功能回归、性能测试与安全自查"],
            ["部署上线", "【待定】", "环境准备、数据库初始化、试运行发布"],
            ["试运行", "上线后1个月", "以招新和日常活动报名实测，收集问题"],
            ["常态运行", "试运行结束后", "纳入社团常规运维，按学期提交运行说明"],
        ],
        [3.0, 4.0, 8.6],
    )

    heading1(doc, "八、承诺")
    body(doc, "社团承诺：本系统仅用于社团内部社务管理，不从事任何经营性活动，不发布与社团"
              "宗旨无关的内容；严格遵守《中华人民共和国网络安全法》《数据安全法》《个人信息"
              "保护法》及学校网络与信息安全管理的各项规定；服从学校的统一管理、安全检查和"
              "整改要求，学校认为必要时可随时暂停或关停服务；社团解散或系统停止使用时，"
              "按学校要求移交或彻底删除全部数据，并出具书面确认。")

    body(doc, "以上申请，请予审核批准。")

    body(doc, "联系人：【待补：姓名】；联系电话：【待补】；电子邮箱：【待补】。", before=6)

    # 落款
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.right_indent = Pt(32)
    p.paragraph_format.space_before = Pt(39)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(28.8)
    r = p.add_run("中国农业大学峰云社")
    set_run_font(r, FS_BODY, 16)

    p2 = doc.add_paragraph()
    p2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.paragraph_format.first_line_indent = Pt(0)
    p2.paragraph_format.right_indent = Pt(64)
    p2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p2.paragraph_format.line_spacing = Pt(28.8)
    r = p2.add_run("【待补：成文日期】")
    set_run_font(r, FS_BODY, 16)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print("saved:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    build()