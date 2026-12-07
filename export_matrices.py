"""ส่งออกเมทริกซ์ระยะทาง/เวลาเดินทางเป็นไฟล์ Excel (3 ชีต)

ใช้กับ app.py:
    excel_data = generate_styled_matrices_excel(dist_matrix, time_matrix, names=ds["names"])
    st.download_button(..., data=excel_data, ...)

ต้องติดตั้ง openpyxl:  pip install openpyxl
"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

UNREACHABLE_KM = 4999.0   # optimiser แทนเส้นทางที่ไปไม่ถึงด้วย 5000 กม. / 100 ชม.

_HEADER_FILL = PatternFill("solid", fgColor="34495E")
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_ROW_HEADER_FILL = PatternFill("solid", fgColor="ECF0F1")
_DIAG_FILL = PatternFill("solid", fgColor="D5D8DC")
_THIN = Side(style="thin", color="BDC3C7")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _is_unreachable(km):
    return km is None or km != km or km >= UNREACHABLE_KM   # None / NaN / ค่าแทน inf


def _write_matrix_sheet(ws, matrix, names, title, number_format, convert=lambda v: v, dist=None):
    n = len(names)
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=13)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=min(n + 1, 8))

    # หัวตาราง (แถว 3) : มุมซ้ายบน + ชื่อปลายทาง
    ws.cell(row=3, column=1, value="ต้นทาง \\ ปลายทาง")
    for j, name in enumerate(names):
        ws.cell(row=3, column=j + 2, value=f"{j + 1}. {name}")
    for c in range(1, n + 2):
        cell = ws.cell(row=3, column=c)
        cell.fill, cell.font, cell.border = _HEADER_FILL, _HEADER_FONT, _BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[3].height = 62

    for i, name in enumerate(names):
        r = 4 + i
        head = ws.cell(row=r, column=1, value=f"{i + 1}. {name}")
        head.fill, head.font, head.border = _ROW_HEADER_FILL, Font(bold=True), _BORDER
        head.alignment = Alignment(vertical="center", wrap_text=True)
        for j in range(n):
            cell = ws.cell(row=r, column=j + 2)
            cell.border = _BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if i == j:
                cell.value = "-"
                cell.fill = _DIAG_FILL
                continue
            km = dist[i][j] if dist is not None else matrix[i][j]
            if _is_unreachable(km):
                cell.value = "ไปไม่ถึง"
                cell.font = Font(color="C0392B", italic=True)
            else:
                cell.value = round(convert(matrix[i][j]), 2)
                cell.number_format = number_format

    # ไล่สีตามค่า (เขียว = ใกล้, แดง = ไกล) เฉพาะส่วนที่เป็นตัวเลข
    if n > 1:
        rng = f"B4:{get_column_letter(n + 1)}{3 + n}"
        ws.conditional_formatting.add(rng, ColorScaleRule(
            start_type="min", start_color="D5F5E3",
            mid_type="percentile", mid_value=50, mid_color="FCF3CF",
            end_type="max", end_color="F5B7B1"))

    ws.column_dimensions["A"].width = 34
    for j in range(n):
        ws.column_dimensions[get_column_letter(j + 2)].width = 16
    ws.freeze_panes = "B4"


def generate_styled_matrices_excel(dist_matrix, time_matrix, names=None):
    """สร้างไฟล์ Excel (bytes) 3 ชีต
      1) ระยะทาง (กม.)        เมทริกซ์ต้นทาง x ปลายทาง
      2) เวลาเดินทาง (นาที)   เมทริกซ์ต้นทาง x ปลายทาง (แปลงจากชั่วโมง)
      3) รายการเส้นทาง        ตารางแบบแถวต่อคู่ (ต้นทาง, ปลายทาง, กม., นาที) กรอง/เรียงได้
    """
    n = len(dist_matrix)
    if names is None or len(names) != n:
        names = [f"จุดที่ {i + 1}" for i in range(n)]

    wb = Workbook()

    ws1 = wb.active
    ws1.title = "ระยะทาง (กม.)"
    _write_matrix_sheet(ws1, dist_matrix, names, "เมทริกซ์ระยะทาง (กิโลเมตร)", "0.00")

    ws2 = wb.create_sheet("เวลาเดินทาง (นาที)")
    _write_matrix_sheet(ws2, time_matrix, names, "เมทริกซ์เวลาเดินทาง (นาที)", "0.0",
                        convert=lambda h: h * 60.0, dist=dist_matrix)

    ws3 = wb.create_sheet("รายการเส้นทาง")
    headers = ["ต้นทาง", "ปลายทาง", "ระยะทาง (กม.)", "เวลาเดินทาง (นาที)"]
    for c, h in enumerate(headers, start=1):
        cell = ws3.cell(row=1, column=c, value=h)
        cell.fill, cell.font, cell.border = _HEADER_FILL, _HEADER_FONT, _BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")
    row = 2
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            ws3.cell(row=row, column=1, value=names[i])
            ws3.cell(row=row, column=2, value=names[j])
            if _is_unreachable(dist_matrix[i][j]):
                ws3.cell(row=row, column=3, value="ไปไม่ถึง")
                ws3.cell(row=row, column=4, value="ไปไม่ถึง")
            else:
                ws3.cell(row=row, column=3, value=round(dist_matrix[i][j], 2)).number_format = "0.00"
                ws3.cell(row=row, column=4, value=round(time_matrix[i][j] * 60.0, 1)).number_format = "0.0"
            for c in range(1, 5):
                ws3.cell(row=row, column=c).border = _BORDER
            row += 1
    ws3.column_dimensions["A"].width = 38
    ws3.column_dimensions["B"].width = 38
    ws3.column_dimensions["C"].width = 16
    ws3.column_dimensions["D"].width = 20
    ws3.freeze_panes = "A2"
    ws3.auto_filter.ref = f"A1:D{max(row - 1, 1)}"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()