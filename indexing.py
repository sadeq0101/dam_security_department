from db import db, managerDB, log


def all_plates_index():
    try:
        db['all_plates'].create_index("car_plate")
    except Exception as e:
        log.error(e)

def entered_exited_index():
    try:
        db['entered_exited_cars'].create_index([('entering_date', 1)])
    except Exception as e:
        log.error(e)

    try:
        db['entered_exited_cars'].create_index([('entering_date', 1), ('driver_name', 1)])
    except Exception as e:
        log.error(e)

    try:
        db['entered_exited_cars'].create_index([('entering_date', 1), ('car_plate', 1)])
    except Exception as e:
        log.error(e)

def passengers_index():
    try:
        db['passengers'].create_index([('name', 1)])
    except Exception as e:
        log.error(e)

def note_book_index():
    try:
        db['note_book'].create_index([('date', 1)])
    except Exception as e:
        log.error(e)

def people_permission_index():
    try:
        db['people_permission'].create_index([('name', 1), ('national_code', 1)], unique=True)
    except Exception as e:
        log.error(e)

def car_permission_index():
    try:
        db['car_permission'].create_index([('car_plate', 1)], unique=True)
    except Exception as e:
        log.error(e)


def managers_index():
    try:
        managerDB['managers'].create_index([('username', 1 )], unique= True)
    except Exception as e:
        log.error(e)

def create_index():
    entered_exited_index()
    all_plates_index()
    passengers_index()
    note_book_index()
    people_permission_index()
    car_permission_index()
    managers_index()
