from bson.errors import InvalidId
from flask.cli import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import json
import os
from json import JSONDecodeError
from urllib.parse import quote
from flask import send_file, make_response, flash, session, Flask, render_template, request, redirect, url_for, jsonify
from bson import ObjectId
from send_note_and_permission import send_permission_to_a_system, send_note_to_a_system
from config import Config
from db import db, managerDB
from indexing import create_index
from decorators import check_shift_existence, admin_required
from prepare_report import build_report_query, fetch_report_data, create_excel, manager_build_report_query
from sync_db import remove_a_document_from_all_systems, add_a_document_to_all_systems
from time_module import shamsi_date, time
import logging
from update_permissions import people_permission_status, car_permission_status, remove_old_permissions


app = Flask(__name__, static_folder='static', template_folder='templates')

load_dotenv()
app.config["SECRET_KEY"] = Config.SECRET_KEY

log_filename = f"log {shamsi_date().replace('-', '')}.log"
log_path = os.path.join('logs', log_filename)

logging.basicConfig(
    filename=log_path,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding='utf-8')

log = logging.getLogger(__name__)


@app.route('/manager_logout', methods=['POST'])
def manager_logout():

    username= session.get('manager_username')

    try:
        if username:
            managerDB['managers'].find_one_and_update({'username': username},
                                                      {'$set': {'login': False}})

            return {'success': True}

    except Exception as e:
        log.error(e)

        return {'success': False}

    finally:
        session.clear()



@app.route('/manager_add_car_permission', methods=['POST', 'GET'])
@admin_required
def manager_add_car_permission():

    if request.method == 'POST':

        data = request.form.to_dict()
        if len(data['car_permission_end_date']) < 10 or len(data['car_permission_start_date']) < 10:

            flash('تاریخ به درستی وارد . نشده است. دوباره تلاش کنید', 'error')
            return redirect(url_for('management'))

        destination_system_name = data["car_permission_for_gate_name"]
        destination_system_data = managerDB['systems'].find_one({'system_name': destination_system_name})

        if not destination_system_data:

            flash('سیستم مورد نظر یافت نشد', 'error')
            return redirect(url_for('management'))

        destination_system_ip = destination_system_data.get('ip')
        destination_system_port = destination_system_data.get('port')

        try:
            writer = session.get('manager_name')

        except Exception as e:
            log.error(e)
            writer = None

        database_name = 'dez_dam'
        collection_name = 'car_permission'

        payload = {'car_permission_end_date': data['car_permission_end_date'],
                   'car_permission_start_date': data['car_permission_start_date'],
                   'submit_permission_date': data['submit_car_permission_date'],
                   'status': 'valid',
                   'permission_applicant_name': data['permission_applicant_name'],
                   'car_plate': data['car_plate'],
                   'car_model': data['car_model'],
                   'writer': writer,
                   'explanation_car': data['explanation_car'],
                   }

        check_parameters = {'car_plate': data['car_plate']}

        try:
            send_permission_to_a_system(destination_system_ip, destination_system_port,
                                        collection_name, payload, database_name, check_parameters)

            flash(f'مجوز به {destination_system_name} ارسال شد', 'success')

        except Exception as e:
            log.error(e)
            flash('در فرایند ارسال مجوز خطایی رخ داده', 'error')

        finally:
            return redirect(url_for('management'))

    else:
        return redirect(url_for('management'))


@app.route('/manager_add_people_permission', methods=['GET', 'POST'])
@admin_required
def manager_add_people_permission():

    if request.method == 'POST':

        data = request.form.to_dict()
        if len(data['people_permission_end_date']) < 10 or len(data['people_permission_start_date']) < 10:

            flash('تاریخ به درستی وارد . نشده است. دوباره تلاش کنید', 'error')
            return redirect(url_for('management'))

        destination_system_name = data["people_permission_for_gate_name"]
        destination_system_data = managerDB['systems'].find_one({'system_name': destination_system_name})

        if not destination_system_data:

            flash('سیستم مورد نظر یافت نشد', 'error')
            return redirect(url_for('management'))

        destination_system_ip = destination_system_data.get('ip')
        destination_system_port = destination_system_data.get('port')

        try:
            writer = session.get('manager_name')

        except Exception as e:
            log.error(e)
            writer = None

        database_name = 'dez_dam'
        collection_name = 'people_permission'

        payload = {'name': data['name'],
                   'national_code': data['national_code'],
                   'writer': writer,
                   'explanation_people': data['explanation_people'],
                   'mobile': data['mobile'],
                   'people_permission_end_date': data['people_permission_end_date'],
                   'people_permission_start_date': data['people_permission_start_date'],
                   'submit_permission_date': data['submit_people_permission_date'],
                   'status': 'valid',
                   }

        check_parameters = {'name': data['name'].strip(),
                            'national_code': data['national_code']}

        try:
            send_permission_to_a_system(destination_system_ip, destination_system_port,
                                        collection_name, payload, database_name, check_parameters)

            flash(f'مجوز به {destination_system_name} افزوده شد', 'success')

        except Exception as e:
            log.error(e)
            flash('در فرایند ارسال مجوز خطایی رخ داده', 'error')

        finally:
            return redirect(url_for('management'))


    return redirect(url_for('management'))


@app.route('/manager_add_note', methods=['GET', 'POST'])
@admin_required
def manager_add_note():

    if request.method == 'POST':

        data = request.form.to_dict()
        if len(data['note_date']) < 10:

            flash('تاریخ به درستی وارد . نشده است. دوباره تلاش کنید', 'error')
            return redirect(url_for('management'))

        destination_system_name= data['new_note_for_gate_name']

        destination_system_data = managerDB['systems'].find_one({'system_name': destination_system_name})

        if not destination_system_data:
            flash("سیستم مورد نظر پیدا نشد!", 'error')
            return redirect(url_for('management'))


        destination_system_ip = destination_system_data.get('ip')
        destination_system_port = destination_system_data.get('port')

        try:
            writer = session.get('manager_name')

        except Exception as e:
            log.error(e)
            writer = None

        database_name = 'dez_dam'
        collection_name = 'note_book'

        payload = {'text': data['note_text'],
                   'date': data['note_date'],
                   'time': data['note_time'],
                   'writer':writer}

        try:
            send_note_to_a_system(destination_system_ip,
                                  destination_system_port,
                                  collection_name,
                                  payload,
                                  database_name)

            flash(f'یادداشت به {destination_system_name} ارسال شد', 'success')

        except Exception as e:
            log.error(e)

            flash('در ارسال یادداشت خطایی رخ داده','error')

        finally:
            return redirect(url_for('management'))


    return redirect(url_for('management'))


@app.route('/remove_a_system', methods=['POST'])
@admin_required
def remove_a_system():

    try:
        system_data = request.get_json()

        if not system_data:
            return {
                'success': False,
                'message': 'اطلاعات سیستم ارسال نشده است',
                'category': 'error'}

    except Exception as e:
        log.error(e)
        return {
            'success': False,
            'message': 'دریافت اطلاعات سیستم با خطا مواجه شد',
            'category': 'error'}


    system_id = ObjectId(system_data.get('system_id'))
    system_data = managerDB['systems'].find_one({'_id': system_id})
    system_ip = system_data.get('ip')
    system_port = system_data.get('port')

    if not system_ip or not system_id or not system_port:
        return {
            'success': False,
            'message': 'اطلاعات سیستم دارای نقص است',
            'category': 'error'
        }


    # cant use id - destination system may have different id in destination db
    # so we use port and ip
    filter_data = {'ip': system_ip, 'port': system_port}


    try:
        # remove system in local system
        result = managerDB['systems'].find_one_and_delete({'_id': system_id})

    except Exception as e:
        log.error(e)

        return {'success': False,
                'message': 'سیستم حذف نشد. خطایی رخ داده',
                'category': 'error'}


    if not result:

        return {
            'success': False,
            'message': 'سیستم یافت نشد',
            'category': 'error'}

    try:
        remove_a_document_from_all_systems(collection='systems',
                                           filter_data=filter_data,
                                           destination_db='managing')

        return {'success': True,
                'message': 'سیستم با موفقیت حذف شد',
                'category': 'success'}


    except Exception as e:
        log.error(e)

        return {'success': True,
                'message': 'به دلیل خطا در اتصال به شبکه، سیستم انتخابی فقط از روی دیتابیس خودتان حذف شد. نسبت به حذف دستی از دیتابیس سایر رایانه ها اقدام نمایید',
                'category': 'warning'}



@app.route('/add_system', methods=['POST'])
@admin_required
def add_system():

    try:
        system_data = request.get_json()

    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'دریافت اطلاعات با خطا مواجه شد',
                'category': 'error'
                }

    ip = system_data.get('ip')
    port = system_data.get('port')
    system_name = system_data.get('system_name')

    if system_data.get('system_use') == 'سیستم مدیریت':
        managing_system = True
    else:
        managing_system = False

    if not ip or not port or not system_name:
        return {
            'success': False,
            'message': 'اطلاعات سیستم دارای نقص است',
            'category': 'error'
        }

    data_to_store = {'ip': ip.strip(), 'port': port.strip(),
                     'system_name': system_name.strip(),
                     'managing_system': managing_system}

    filter_data = {'ip': ip.strip(), 'port': port.strip()}

    try:
        managerDB['systems'].find_one_and_update(filter_data,
                                                          {'$set': data_to_store}, upsert=True)
        try:
            add_a_document_to_all_systems(filter_data=filter_data,
                                          destination_db='managing',
                                          collection='systems',
                                          data_to_store=data_to_store)

            return {'success': True,
                    'message': f'.سیستم "{system_name}" اضافه شد',
                    'category': 'success'}

        except Exception as e:
            log.error(e)

            return {'success': True,
                    'message': 'به دلیل خطا در اتصال به شبکه، سیستم انتخابی فقط به دیتابیس خودتان اضافه شد نسبت به افزودن دستی به دیتابیس سایر رایانه ها اقدام نمایید',
                    'category': 'warning'}


    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'در ثبت سیستم خطایی رخ داده!',
                'category': 'error'}


@app.route('/add_manager', methods=['POST'])
@admin_required
def add_manager():

    new_manager = request.get_json()

    username = new_manager.get('username')
    password = generate_password_hash(new_manager.get('password'))
    name = new_manager.get('name')
    data_to_store = {'username': username, 'password': password, 'name': name}
    filter_data = {'username': username, 'managing_system':True}

    check_username  = managerDB['managers'].find_one({'username': username})

    if check_username:
        return {'success': False,
                'message': 'نام کاربری تکراری است',
                'category': 'error'}

    else:

        try:
            managerDB['managers'].insert_one(data_to_store)

        except Exception as e:
            log.error(e)

            return {
                'success': False,
                'message': 'افزودن مدیر با خطا مواجه شد!',
                'category': 'error'
            }

        try:
            add_a_document_to_all_systems(filter_data=filter_data,
                                          destination_db='managing',
                                          collection='managers',
                                          data_to_store=data_to_store)
            return {'success': True,
                    'message': 'مدیر جدید افزوده شد.',
                    'category': 'success'}

        except Exception as e:
            log.error(e)

            return {'success': True,
                    'message': f'به دلیل خطا در اتصال به شبکه، مدیر انتخابی فقط به دیتابیس خودتان اضافه شد. نسبت به افزودن دستی به دیتابیس سایر رایانه ها اقدام نمایید',
                    'category': 'warning'}



@app.route('/remove_a_manager', methods=['POST'])
@admin_required
def remove_manager():

    try:
        data = request.get_json()

    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'دریافت اطلاعات با خطا مواجه شد',
                'category': 'error'}


    try:
        manager_id = ObjectId(data.get('manager_id'))

    except (InvalidId, TypeError):
        return {'success': False,
                'message': 'شناسه مدیر معتبر نیست',
                'category': 'error'}

    try:
        manager_data = managerDB['managers'].find_one({'_id': manager_id})

    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'اطلاعات مدیر مورد نظر یافت نشد',
                'category': 'error'}


    if manager_data is None:
        return {'success': False,
                'message': 'مدیر مورد نظر یافت نشد',
                'category': 'error'}

    manager_username = manager_data.get('username')
    if manager_username is None:
        return {'success': False,
                'message': 'مدیر مورد نظر یافت نشد',
                'category': 'error'}

    try:
        managerDB['managers'].find_one_and_delete({'_id': manager_id})

    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'در فرایند حذف مدیر مشکلی رخ داد',
                'category': 'error'}


    try:
        remove_a_document_from_all_systems(collection='managers',
                                           destination_db='managing',
                                           filter_data={'username': manager_username})

        return {'success': True,
                'message': 'مدیر مورد نظر حذف شد',
                'category': 'success'}

    except Exception as e:
        log.error(e)

        return {'success': True,
                'message': 'به دلیل خطا در اتصال به شبکه، مدیر انتخابی فقط از روی دیتابیس خودتان حذف شد. نسبت به حذف دستی از دیتابیس سایر رایانه ها اقدام نمایید',
                'category': 'warning'}



@app.route('/management', methods=['GET', 'POST'])
@admin_required
def management():

    try:
        systems = list(managerDB['systems'].find())

        if len(systems) == 0:
            flash('سیستمی ثبت نشده است. برای ادامه، اقدام به ثبت سیستم ها کنید', 'warning')

    except Exception as e:
        log.error(e)
        flash('در بارگزاری سیستم های ثبت شده خطایی رخ داده', 'error')
        systems = []

    return render_template('management.html',
                           systems=systems, date_shamsi=shamsi_date(), time_24=time())


@app.route('/manager_login', methods=['GET', 'POST'])
def manager_login():

    if request.method == 'POST':

        try:
            user_pass = request.form

        except Exception as e:
            log.error(e)
            flash('دریافت اطلاعات با خطا مواجه شد', 'error')
            return redirect(url_for('login'))

        username = user_pass.get('username')
        password = user_pass.get('password')

        requested_manager = list(managerDB['managers'].find({'username': username}))

        hashed_password = requested_manager[0].get('password')


        # if the requested admin if found
        if requested_manager and check_password_hash(hashed_password, password):

            session['manager_username'] = username
            session['manager_name'] = requested_manager[0]['name']
            session['manager_id'] = str(requested_manager[0].get('_id'))

            manager_name = session.get('manager_name')
            manager_id = ObjectId(session.get('manager_id'))

            try:
                managerDB['managers'].find_one_and_update({'_id': manager_id},
                                                      {'$set': {'login': True, "last_active": datetime.datetime.now()}})

                flash(f' {manager_name} خوش آمدید', 'success')
                return redirect(url_for('management'))

            except Exception as e:
                log.error(e)
                flash('در ورود شما خطایی رخ داده', 'warning')
                return redirect(url_for('login'))


        else:
            flash('نام کاربری یا گذرواژه درست نبود', 'warning')
            return redirect(url_for('login'))


    else:
        return redirect(url_for('login'))


@app.route('/manager_configuration', methods=['GET', 'POST'])
@admin_required
def manager_configuration():

    try:
        systems_data = list(managerDB['systems'].find())

        if len(systems_data) == 0:
            flash('سیستمی ثبت نشده است. برای ثبت اولین سیستم اقدام نمایید', 'warning')

    except Exception as e:
        log.error(e)
        flash('در بارگزاری سیستم های ثبت شده خطایی رخ داده', 'error')
        systems_data = []


    try:
        managers = list(managerDB['managers'].find())

    except Exception as e:
        log.error(e)
        managers = []

    return render_template('manager_configuration.html', systems=systems_data, managers=managers)


@app.route('/manager_report_printable', methods=['POST'])
@admin_required
def manager_report_printable():

    if request.method != 'POST':
        return redirect(url_for('management'))

    data = request.form

    if not data:
        flash('دریافت گزارش با خطا مواجه شد', 'error')
        return redirect(url_for('management'))

    try:
        query = manager_build_report_query(data)
        results = fetch_report_data(query)

    except Exception as e:
        log.error(e)
        flash('دریافت گزارش با خطا مواجه شد', 'error')
        return redirect(url_for('management'))

    return render_template('report_html.html', results=results)


@app.route('/manager_report_excel', methods=['POST'])
@admin_required
def manager_report_excel():

    data = request.form
    if not data:

        flash('دریافت گزارش با خطا مواجه شد!', 'error')
        return redirect(url_for('management'))

    query = manager_build_report_query(data)
    results = fetch_report_data(query)

    final_output = create_excel(results)

    date_from = data.get('date_from')
    year, month, day = date_from.split('-')
    new_date_from = f'{day}-{month}-{year}'

    date_to = data.get('date_to')
    year, month, day = date_to.split('-')
    new_date_to = f'{day}-{month}-{year}'

    gate_name = data.get('gate_name').strip()

    return send_file(
        final_output,
        download_name=f"{gate_name} از {new_date_from} تا {new_date_to}.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route('/manager_report_show', methods=['POST', "GET"])
@admin_required
def manager_report_show():

    if request.method != 'POST':
        return redirect(url_for('management'))

    data = request.form
    if not data:
        flash('دریافت گزارش با خطا مواجه شد', 'error')
        return redirect(url_for('management'))

    try:
        query = manager_build_report_query(data)
        results = fetch_report_data(query, exclude_id=True)

    except Exception as e:
        log.error(e)

        flash('دریافت گزارش با خطا مواجه شد', 'error')
        return redirect(url_for('management'))

    if len(results) == 0:

        flash('موردی برای نمایش وجود ندارد!', 'warning')
        return redirect(url_for('management'))


    report_data = {'date_from': data.get('date_from').replace('-', '/'),
                   'date_to': data.get('date_to').replace('-', '/'),
                   'gate_name':data.get('gate_name')}

    return render_template('manager_report_show.html', results=results, report_data=report_data)


@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():

    shift_existence = db['temporary_current_shift_data'].find_one({}, {'_id': 1})
    if shift_existence:

        return redirect(url_for("traffic_form"))

    if request.method == 'POST':

        shift_data = request.form
        # data of shift
        detective_name = shift_data.get('detective_name')
        guard_name = shift_data.get('guard_name')
        shift_head_name= shift_data.get('shift_head_name')
        shift_start_time= shift_data.get('shift_start_time')
        shift_start_date = shift_data.get('shift_start_date')
        gate_name = shift_data.get('gate_name')
        shift_type = shift_data.get('shift_type')

        # data of shift in a dictionary
        current_shift_data = {'detective_name': detective_name.strip(),
                              'guard_name': guard_name.strip(),
                              'shift_type': shift_type.strip(),
                              'shift_head_name': shift_head_name.strip(),
                              'shift_start_time': shift_start_time.strip(),
                              'shift_start_date': shift_start_date.strip(),
                              'gate_name': gate_name}

        for key, value in current_shift_data.items():
            if value.strip() is None or value.strip() == '':

                flash('اطلاعات را درست و کامل وارد کنید.', 'warning')
                return redirect(url_for('login'))

        try:
            # delete data if exists from before. cuz maybe user closed app accidentally and wants to log in again
            db['temporary_current_shift_data'].delete_many({})
            # inserting # data of shift to database
            db['temporary_current_shift_data'].insert_one(current_shift_data)

            # logging in to traffic form
            return redirect(url_for("traffic_form"))

        except Exception as e:
            log.error(e)

    try:
        systems = list(managerDB['systems'].find())

        if len(systems) == 0:
            flash('سیستمی برای انتخاب تعریف نشده است. از بخش مدیریت نسبت به تعریف سیستم اقدام نمایید', 'warning')

    except Exception as e:
        log.error(e)
        systems = []

    # opening login page as user requested
    return render_template('login.html', date_shamsi=shamsi_date(), time_24=time(), systems=systems)


@app.route('/traffic_form', methods=['GET', 'POST'])
@check_shift_existence
def traffic_form():

    if request.method == 'POST':

        # data of entering car in a dictionary
        all_data = request.form.to_dict()

        passengers_json = all_data.get('passenger_name_hidden', '[]')
        try:
            passengers_list = json.loads(passengers_json)
        except JSONDecodeError:
            passengers_list = []

        passenger_name = '-'.join(passengers_list)


        # data of entering car
        driver_name = all_data.get('driver_name').strip()
        car_plate = all_data.get('car_plate').strip()
        car_model = all_data.get('car_model').strip()
        entering_time = all_data.get('entering_time')
        entering_date = all_data.get('entering_date')
        entering_explanation = all_data.get('entering_explanation').strip()
        is_guest = all_data.get('is_guest')

        if is_guest is None:
            is_guest = 'خیر'
        else:
            is_guest = 'بله'

        # current shift data like shift-head name
        shift_data = list(db['temporary_current_shift_data'].find({}, {'_id': 0}))

        # check if car has already entered
        check_entry = db['temporary_entered_cars'].find_one({'car_plate': car_plate})
        if check_entry is not None:
            flash('این خودرو قبلا ورود کرده است.', 'warning')
            return redirect(url_for('traffic_form'))

        # if car has not entered yet
        else:
            check_car_permission = db['car_permission'].find_one({'car_plate': car_plate})
            # if there is a permission and it is expired
            if check_car_permission is not None and check_car_permission['status'] == 'expired':
                flash('مجوز ورود این خودرو منقضی شده و امکان ثبت آن میسر نیست!', 'danger')
                return redirect(url_for('traffic_form'))

            # if there is a permission
            elif check_car_permission is not None:

                # permission is warning or valid - car can still get it
                if check_car_permission['status'] == 'warning' or check_car_permission['status'] == 'valid':

                    # all data to store . shift data and entering data
                    to_db= {
                        'driver_name': driver_name,
                        'car_plate': car_plate,
                        'car_model': car_model,
                        'entering_time': entering_time,
                        'entering_date': entering_date,
                        'passenger_name': passenger_name,
                        'entering_explanation': entering_explanation,
                        'is_guest': is_guest,
                        'entering_detective_name': shift_data[0].get('detective_name'),
                        'entering_guard_name': shift_data[0].get('guard_name'),
                        'entering_shift_head_name': shift_data[0].get('shift_head_name'),
                        'gate_name': shift_data[0].get('gate_name'),
                        'unknown_entry': False
                        }

                    try:
                        # inserting all data of entering car into db - without exiting data
                        db['temporary_entered_cars'].insert_one(to_db)

                    except Exception as e:
                        log.error(e)

                        with open('not saved on database.txt', 'a', encoding="utf-8") as f:
                            for key, value in to_db.items():
                                t = f'{key} : {value}\n'
                                f.write(t)
                            f.write('\n ***   ***   ***\n')

                    # if there is at least one passenger
                    if passenger_name != '':
                        passenger_names_list = passenger_name.split('-')
                        for p in passenger_names_list:
                            name = p.strip()
                            try:
                                db['passengers'].update_one({'name': name},
                                                            {"$setOnInsert": {"name": name}}, upsert=True)
                            except Exception as e:
                                log.error(e)

                    try:
                        plate_to_store = {'driver_name': driver_name, 'car_plate': car_plate, 'car_model': car_model}
                        db['all_plates'].update_one(plate_to_store,
                                                    {"$setOnInsert": plate_to_store}, upsert=True)
                    except Exception as e:
                        log.error(e)

                    # if permission is warning
                    if check_car_permission['status'] == 'warning':
                        flash('مجوز ورود این خودرو به زودی پایان می یابد. در صورت لزوم جهت تمدید آن اقدام نمایید.', 'warning')
                        flash('ورود با موفقیت ثبت شد.', 'success')
                        return redirect(url_for('traffic_form'))


                    # permission is valid - car entered
                    if check_car_permission['status'] == 'valid':
                        flash('ورود با موفقیت ثبت شد.', 'success')
                        return redirect(url_for('traffic_form'))

            # there is no condition for this car. no status for permission is defined
            # it's a regular car
            else:

                to_db= {
                    'driver_name': driver_name,
                    'car_plate': car_plate,
                    'car_model': car_model,
                    'entering_time': entering_time,
                    'entering_date': entering_date,
                    'passenger_name': passenger_name,
                    'entering_explanation': entering_explanation,
                    'is_guest': is_guest,
                    'entering_detective_name': shift_data[0].get('detective_name'),
                    'entering_guard_name': shift_data[0].get('guard_name'),
                    'entering_shift_head_name': shift_data[0].get('shift_head_name'),
                    'gate_name': shift_data[0].get('gate_name'),
                    'unknown_entry': False
                }

                try:
                    # inserting all data of entering car into db - without exiting data
                    db['temporary_entered_cars'].insert_one(to_db)

                except Exception as e:
                    log.error(e)

                    with open('not saved on database.txt', 'a', encoding="utf-8") as f:
                        for key, value in to_db.items():
                            t = f'{key} : {value}\n'
                            f.write(t)
                        f.write('\n ***   ***   ***\n')

                # there is at least one passenger
                if passenger_name != '':
                    passenger_names_list = passenger_name.split('-')
                    for p in passenger_names_list:
                        name = p.strip()

                        try:
                            db['passengers'].update_one({'name': name},
                                                        {"$setOnInsert": {"name": name}}, upsert=True)
                        except Exception as e:
                            log.error(e)

                try:
                    plate_to_store = {'driver_name': driver_name, 'car_plate': car_plate, 'car_model': car_model}
                    db['all_plates'].update_one(plate_to_store,
                                                {"$setOnInsert": plate_to_store}, upsert=True)
                except Exception as e:
                    log.error(e)

                # car entered any way
                flash('ورود با موفقیت ثبت شد.', 'success')
                return redirect(url_for('traffic_form'))

        return redirect(url_for('traffic_form'))



    entered_cars = list(db['temporary_entered_cars'].find({}))

    # opening traffic form as user requested
    return render_template("traffic_form.html", date_shamsi=shamsi_date(),
                           time_24=time(), entered_cars = entered_cars)


@app.route("/permission", methods=['GET', 'POST'])
@check_shift_existence
def permission():

    form_type = request.form.get('form_type')

    # shift data
    shift_data = list(db['temporary_current_shift_data'].find({}))
    detective_name = shift_data[0].get('detective_name')
    shift_date = shift_data[0].get('shift_start_date')

    if form_type == 'people_permission_submit':

        # data of entering car in a dictionaty
        all_data = request.form.to_dict()

        name = all_data.get('name').strip()
        national_code = all_data.get('national_code').strip()
        mobile = all_data.get('mobile').strip()
        people_permission_start_date = all_data.get('people_permission_start_date')
        people_permission_end_date = all_data.get('people_permission_end_date')
        explanation_people = all_data.get('explanation_people').strip()
        status = 'valid'

        to_db = {
            'name': name,
            'national_code': national_code,
            'mobile': mobile,
            'submit_permission_date': shift_date,
            'people_permission_start_date': people_permission_start_date,
            'people_permission_end_date': people_permission_end_date,
            'explanation_people': explanation_people,
            'writer': detective_name,
            'status' : status
        }


        db['people_permission'].find_one_and_update({'name': name, 'national_code': national_code},
                                                    {'$set': to_db},
                                                    upsert=True)

        return redirect(url_for('permission'))


    elif form_type == 'car_permission_submit':

        # data of entering car in a dictionaty
        all_data = request.form.to_dict()

        car_plate = all_data.get('car_plate').strip()
        car_model = all_data.get('car_model').strip()
        permission_applicant_name = all_data.get('permission_applicant_name').strip()
        car_permission_start_date = all_data.get('car_permission_start_date')
        car_permission_end_date = all_data.get('car_permission_end_date')
        explanation_car = all_data.get('explanation_car').strip()
        status = 'valid'

        to_db = {'car_plate': car_plate,
                 'car_model': car_model,
                 'submit_permission_date': shift_date,
                 'permission_applicant_name': permission_applicant_name,
                 'car_permission_start_date': car_permission_start_date,
                 'car_permission_end_date': car_permission_end_date,
                 'explanation_car': explanation_car,
                 'writer': detective_name,
                 'status' : status
                 }

        db['car_permission'].find_one_and_update({'car_plate': car_plate},
                                                 {"$set": to_db},
                                                 upsert=True)

        return redirect(url_for('permission'))


    # Update status of permissions
    people_permission_status()
    car_permission_status()
    remove_old_permissions()

    try:
        people_permission = list(db['people_permission'].find({}, {'_id': 0}).sort('submit_permission_date', -1))
    except Exception as e:
        log.error(e)
        people_permission = []
        flash('در بارگزاری مجوز افراد خطایی رخ داده','error')

    try:
        car_permission = list(db['car_permission'].find({}, {'_id': 0}).sort('submit_permission_date', -1))
    except Exception as e:
        log.error(e)
        car_permission = []
        flash('در بارگزاری مجوز خودرو ها خطایی رخ داده','error')


    return render_template("permission.html", people_permission=people_permission, car_permission=car_permission )


@app.route("/note_book", methods=['GET', 'POST'])
@check_shift_existence
def note_book():

    try:
        notes = list(db['note_book'].find({}).sort('date', -1).limit(20))
        notes_count = len(notes)

    except Exception as e:
        log.error(e)
        flash('دریافت یادداشت ها با خطا مواجه شد', 'error')
        notes = []
        notes_count = 0

    return render_template('note_book.html',
                           notes=notes, date_shamsi=shamsi_date(), notes_count=notes_count)

@app.route("/add_new_note", methods=['POST'])
@check_shift_existence
def add_new_note():

    note_data = request.get_json()
    note_date = note_data.get('note_date')
    note_time = note_data.get('note_time')
    note_text = note_data.get('note_text')

    try:
        shift_data = list(db['temporary_current_shift_data'].find({}, {'_id': 0}))
        writer= shift_data[0].get('detective_name')

    except Exception as e:
        log.error(e)
        writer = None

    new_note = {'text': note_text,
                'date': note_date,
                'time': note_time,
                'writer': writer,
                }

    try:
        db['note_book'].insert_one(new_note)

        return {'success': True,
                'message': 'یادداشت با موفقیت ثبت شد.',
                'category': 'success',
                }

    except Exception as e:
        log.error(e)
        return {'success': False,
                'message': 'خطایی رخ داده، یادداشت ثبت نشد.',
                'category': 'error'
                }


@app.route("/load_more_notes", methods=['GET'])
@check_shift_existence
def load_more_notes():

    page = int(request.args.get('page', 1))

    skip_count = (page - 1) * 20

    try:
        notes_cursor = db['note_book'].find({}).sort('date', -1).skip(skip_count).limit(20)

        notes_list = []
        for note in notes_cursor:
            note['_id'] = str(note['_id'])
            notes_list.append(note)

        return jsonify(notes_list)


    except Exception as e:
        log.error(e)
        flash('در بارگزاری نتایج بیشتر مشکلی رخ داده', 'error')
        return redirect(url_for('note_book'))


@app.route("/autocomplete_plate")
@check_shift_existence
def autocomplete_plate():

    q = request.args.get("q", "").strip()

    try:
        cars = list(db['all_plates'].find({"car_plate": {"$regex": "^" + q}}, {"_id": 0}).limit(10))

    except Exception as e:
        log.error(e)
        cars = []

    return jsonify(cars)


@app.route("/autocomplete_passengers")
@check_shift_existence
def autocomplete_passengers():

    q = request.args.get("q", "").strip()

    try:
        names = list(db['passengers'].find({"name": {"$regex": "^" + q}}, {"_id": 0}).limit(10))

    except Exception as e:
        log.error(e)
        names = []

    return jsonify(names)


@app.route("/recent_traffic", methods=['GET', 'POST'])
@check_shift_existence
def recent_traffic():

    traffic = list(db['entered_exited_cars'].find({}).sort('_id', -1).limit(250))

    return render_template('recent_traffic.html', traffic=traffic)


@app.route('/remove_a_traffic', methods=['POST'])
@check_shift_existence
def remove_a_traffic():

    exiting_data = request.get_json()

    if not exiting_data:
        flash('دریافت اطلاعات خروج با مشکل مواجه شد', 'error')
        return redirect(url_for('traffic_form'))

    shift_data = list(db['temporary_current_shift_data'].find({}, {'_id': 0}))

    exiting_detective_name = shift_data[0].get('detective_name')
    exiting_guard_name = shift_data[0].get('guard_name')
    exiting_shift_head_name = shift_data[0].get('shift_head_name')
    gate_name = shift_data[0].get('gate_name')

    traffic_id = ObjectId(exiting_data.get("traffic_id"))
    exiting_date = exiting_data.get("exit_date")
    exiting_time = exiting_data.get("exit_time")
    exiting_explanation = exiting_data.get("exit_exp")


    entering_data = db['temporary_entered_cars'].find_one({'_id': traffic_id})

    if not entering_data:
        return {"success": False,
                "message": "ثبت خروج ناموفق بود. دوباره تلاش کنید.",
                "category": 'error'
                }, 404

    entering_data.update({'exiting_date': exiting_date,
                          'exiting_time': exiting_time,
                          'gate_name': gate_name,
                          'exiting_explanation': exiting_explanation,
                          'exiting_guard_name': exiting_guard_name,
                          'exiting_detective_name': exiting_detective_name,
                          'exiting_shift_head_name': exiting_shift_head_name,})
    entering_data.pop('_id')
    full_data = entering_data

    db['entered_exited_cars'].insert_one(full_data)
    db['temporary_entered_cars'].delete_one({"_id": traffic_id})

    return {
        "success": True,
        "message": "خروج با موفقیت ثبت گردید.",
        "category": "success"
    }


@app.route('/finish_current_shift', methods=['POST'])
@check_shift_existence
def finish_current_shift():

    data = request.get_json()
    if not data:
        flash('در دریافت اطلاعات خطایی رخ داده', 'error')
        return redirect(url_for('traffic_form'))

    try:
        shift_finish_time = data.get('shift_finish_time')
        shift_finish_date = data.get('shift_finish_date')
        shift_finish_explanation = data.get('shift_finish_explanation')

        shift_data = list(db['temporary_current_shift_data'].find({}))
        shift_data[0]['shift_finish_time'] = shift_finish_time
        shift_data[0]['shift_finish_date'] = shift_finish_date
        shift_data[0]['shift_finish_explanation'] = shift_finish_explanation

        db['shifts'].insert_one(shift_data[0])
        db['temporary_current_shift_data'].delete_one({"_id": shift_data[0]['_id']})

        return {"success": True,
                "category": "success"
                }

    except Exception as e:
        log.error(e)

        return {
            "success": False,
            'message': 'خطایی رخ داده است. دوباره تلاش کنید.',
            'category': 'error',
        }, 404


@app.route('/only_exit', methods=['POST'])
@check_shift_existence
def only_exit():

    try:
        exiting_data = request.get_json()

        driver_name = exiting_data['driver_name']
        car_plate = exiting_data['car_plate']
        car_model = exiting_data['car_model']
        exiting_date = exiting_data['exiting_date']
        exiting_time = exiting_data['exiting_time']
        exiting_explanation = exiting_data['exiting_explanation']

        shift_data = list(db['temporary_current_shift_data'].find({}))

        detective_name = shift_data[0].get('detective_name')
        guard_name = shift_data[0].get('guard_name')
        shift_head_name = shift_data[0].get('shift_head_name')
        gate_name = shift_data[0].get('gate_name')

        traffic_data = {'driver_name': driver_name,
                        'car_plate': car_plate,
                        'car_model': car_model,
                        'exiting_date': exiting_date,
                        'exiting_time': exiting_time,
                        'exiting_explanation': exiting_explanation,
                        'exiting_guard_name': guard_name,
                        'exiting_detective_name': detective_name,
                        'exiting_shift_head_name': shift_head_name,
                        'gate_name': gate_name,
                        'entering_time': None,
                        'entering_date': None,
                        'passenger_name':None,
                        'entering_explanation':None,
                        'is_guest': None,
                        'entering_detective_name':None,
                        'entering_guard_name':None,
                        'entering_shift_head_name':None,
                        'unknown_entry': True}

        db['entered_exited_cars'].insert_one(traffic_data)

        if not exiting_data:
            return {"success": False,
                    'message': 'اطلاعات خروج دریافت نشد',
                    'category': 'error'
                    }, 404

        return {'success': True,
                'message': 'خروج با موفقیت ثبت شد.',
                'category': 'success'
                }

    except Exception as e:
        log.error(e)

        return {"success": False,
                'message': 'ثبت خروج موفق نبود!',
                'category': 'error'
                }, 404


@app.route('/get_report', methods=['GET', 'POST'])
@check_shift_existence
def get_report():

    return render_template('get_report.html')


@app.route('/report_process', methods=['POST'])
@check_shift_existence
def report_process():

    data = request.form

    if not data:

        flash('دریافت گزارش با خطا مواجه شد!', 'error')
        return redirect(url_for('get_report'))

    query = build_report_query(data)
    results = fetch_report_data(query)

    return render_template('get_report.html', results=results)


@app.route('/report_excel', methods=['POST'])
@check_shift_existence
def report_excel():

    data = request.form
    if not data:
        flash('دریافت گزارش با خطا مواجه شد!', 'error')
        return redirect(url_for('get_report'))

    query = build_report_query(data)
    results = fetch_report_data(query)

    final_output = create_excel(results)

    date_from = data.get('date_from')
    year, month, day = date_from.split('-')
    new_date_from = f'{day}-{month}-{year}'

    date_to = data.get('date_to')
    year, month, day = date_to.split('-')
    new_date_to = f'{day}-{month}-{year}'

    return send_file(
        final_output,
        download_name= f"از {new_date_from} تا {new_date_to}.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route('/report_html', methods=['POST'])
@check_shift_existence
def report_html():

    data = request.form
    if not data:

        flash('دریافت گزارش با خطا مواجه شد!', 'error')
        return redirect(url_for('get_report'))

    results = []
    try:
        query = build_report_query(data)
        results = fetch_report_data(query, exclude_id=True)
    except Exception as e:
        log.error(e)

    try:
        shift_data = list(db['temporary_current_shift_data'].find({}))
        gate_name = shift_data[0].get('gate_name')

    except Exception as e:
        log.error(e)
        gate_name = '......'

    date_from = data.get('date_from')
    year, month, day = date_from.split('-')
    new_date_from = f'{day}-{month}-{year}'

    date_to = data.get('date_to')
    year, month, day = date_to.split('-')
    new_date_to = f'{day}-{month}-{year}'

    report_name = f'از {new_date_from} تا {new_date_to}.html'

    html = render_template(
        'report_html.html',
        results=results,
        data = [{'date_to': date_to.replace('-', '/'),
                 'date_from': date_from.replace('-', '/'),
                 'gate_name': gate_name
                 }],
    )

    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'

    safe_filename = quote(report_name)
    response.headers['Content-Disposition'] = f"attachment; filename*=UTF-8''{safe_filename}"
    return response



if __name__ == '__main__':

    if not os.path.exists('logs'):
        os.mkdir('logs')

    create_index()

    app.run(debug=True)

