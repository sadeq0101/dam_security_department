from db import db, managerDB
from functools import wraps
from flask import session, redirect, url_for, flash
import datetime
from datetime import timedelta


def check_shift_existence(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        shift = db['temporary_current_shift_data'].find_one()

        if not shift:
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


def admin_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):

        username = session.get('manager_username')

        if not username:
            return redirect(url_for('login'))

        manager = managerDB['managers'].find_one({'username': username})

        # اگر مدیر در دیتابیس نبود یا اکانتش غیرفعال شده بود
        if not manager or not manager.get('login', True):
            session.clear()
            return redirect(url_for('login'))


        # ۱. بررسی Timeout (مثلا ۳۰ دقیقه)
        last_active = manager.get('last_active')
        if last_active:

            timeout_limit = datetime.datetime.now() - timedelta(minutes=30)

            if last_active < timeout_limit:
                managerDB['managers'].update_one(
                    {'username': username},
                    {'$set': {'login': False}}
                )

                session.clear()

                flash('به دلیل کار نکردن بیش از حد با سیستم، باید دوباره وارد شوید', 'info')
                return redirect(url_for('login'))


        # ۲. آپدیت زمان آخرین فعالیت (در هر درخواستِ موفق)
        managerDB['managers'].update_one(
            {'username': username},
            {'$set': {'last_active': datetime.datetime.now()}}
        )

        return f(*args, **kwargs)

    return decorated_function
