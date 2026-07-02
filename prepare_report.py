from io import BytesIO
import pandas as pd
from openpyxl import load_workbook
from db import db
from excel_styles import register_excel_styles, apply_styles


def manager_build_report_query(data):
    date_from = data.get('date_from')
    date_to = data.get('date_to')
    gate_name = data.get('gate_name')

    query = {
        "gate_name": gate_name,

        "$or": [
        {'entering_date': {"$gte": date_from, "$lte": date_to}},
        {"exiting_date": {"$gte": date_from, "$lte": date_to}},
    ]}

    return query


def build_report_query(data):
    date_from = data.get('date_from')
    date_to = data.get('date_to')
    driver_name = data.get('driver_name')
    car_plate = data.get('car_plate')

    query = {"$or": [
        {'entering_date': {"$gte": date_from, "$lte": date_to}},
        {"exiting_date": {"$gte": date_from, "$lte": date_to}},
    ]}


    if driver_name:
        query['driver_name'] = {"$regex": driver_name, "$options": "i"}

    if car_plate:
        query['car_plate'] = {"$regex": car_plate, "$options": "i"}

    return query


def fetch_report_data(query, exclude_id=False):

    return list(db['entered_exited_cars'].find(query, {'_id': 0}))


def create_excel(results):
    # creating excel
    COLUMN_MAP = {
        'driver_name': 'راننده',
        'car_plate': 'پلاک',
        'car_model': 'مدل خودرو',
        'entering_time': 'زمان ورود',
        'entering_date': 'تاریخ ورود',
        'entering_explanation': 'توضیحات ورود',
        'passenger_name': 'سرنشین',
        'is_guest': 'مهمان',
        'entering_guard_name': 'نگهبان ورود',
        'entering_detective_name': 'بازرس ورود',
        'entering_shift_head_name': 'سرشیفت ورود',
        'gate_name': 'نام دروازه',
        'unknown_entry': 'ورود نا معلوم',
        'exiting_date': 'تاریخ خروج',
        'exiting_time': 'زمان خروج',
        'exiting_explanation': 'توضیحات خروج',
        'exiting_guard_name': 'نگهبان خروج',
        'exiting_detective_name': 'بازرس خروج',
        'exiting_shift_head_name': 'سرشیفت خروج',
    }
    df = pd.DataFrame(results)
    df = df.rename(columns=COLUMN_MAP)

    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name="Report")

    output.seek(0)

    wb = load_workbook(output)
    ws = wb["Report"]
    ws.sheet_view.rightToLeft = True

    # set font and style
    register_excel_styles(wb)
    apply_styles(ws)

    # set columns width base on header width
    for cell in ws[1]:
        header_text = str(cell.value) if cell.value else ""
        length = max(len(header_text), 12)  # حداقل عرض

        adjusted_width = (length + 1) * 1.3
        ws.column_dimensions[cell.column_letter].width = adjusted_width

    # مرحله 3: ذخیره‌ی فایل استایل‌شده در یک buffer جدید
    final_output = BytesIO()
    wb.save(final_output)
    final_output.seek(0)


    return final_output
