from openpyxl.styles import NamedStyle, Font, Alignment, PatternFill


def register_excel_styles(workbook):

    data_style = NamedStyle(name="data_style")
    data_style.font = Font(name="Mj_Saadi Bold", size=12)
    data_style.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True, readingOrder=2)

    header_style = NamedStyle(name="header_style")
    header_style.font = Font(name="Titr", size=13, bold=True)
    header_style.alignment = Alignment(horizontal="center", vertical="center")

    # header color
    header_style.fill = PatternFill(
        start_color="FFFF00",
        end_color="FFFF00",
        fill_type="solid"
    )

    if "data_style" not in workbook.named_styles:
        workbook.add_named_style(data_style)

    if "header_style" not in workbook.named_styles:
        workbook.add_named_style(header_style)


def apply_styles(ws):
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.style = "data_style"

    for cell in ws[1]:
        cell.style = "header_style"

