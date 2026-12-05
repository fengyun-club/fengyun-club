"""统一的 Excel 导出工具（openpyxl）。"""
from urllib.parse import quote

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def build_xlsx(headers, rows, filename, sheet_title="数据"):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31] or "数据"

    ws.append(list(headers))
    header_fill = PatternFill("solid", fgColor="00873C")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF", size=11)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in rows:
        ws.append(["" if v is None else v for v in row])

    for idx, header in enumerate(headers, start=1):
        width = max(len(str(header)) * 2.2, 12)
        for row in rows:
            try:
                width = max(width, min(len(str(row[idx - 1])) * 1.6 + 4, 50))
            except (IndexError, TypeError):
                pass
        ws.column_dimensions[get_column_letter(idx)].width = width

    ws.freeze_panes = "A2"

    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(filename)}"
    wb.save(resp)
    return resp