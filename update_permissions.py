import logging

import jdatetime
from jdatetime import timedelta
from db import db, log
from datetime import datetime

def people_permission_status():

    # All Permissions
    people_permissions = list(db['people_permission'].find({}).sort('submit_permission_date', -1))

    for permission in people_permissions:

        try:
            record_id = permission.get('_id')
            expire_date = jdatetime.date.fromisoformat(permission.get('people_permission_end_date'))
            warning_threshold = expire_date - timedelta(days=7)
            today = jdatetime.datetime.fromgregorian(datetime=datetime.now()).date()

            if today > expire_date:
                status = "expired"
                db['people_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})
            elif warning_threshold <= today <= expire_date:
                status = "warning"
                db['people_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})
            else:
                status = "valid"
                db['people_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})

        except Exception as e:
            log.error(e)


def car_permission_status():

    # All Permissions
    car_permissions = list(db['car_permission'].find({}).sort('submit_permission_date', -1))

    for permission in car_permissions:
        record_id = permission.get('_id')

        try:
            expire_date = jdatetime.date.fromisoformat(permission.get('car_permission_end_date'))
            warning_threshold = expire_date - timedelta(days=7)
            today = jdatetime.datetime.fromgregorian(datetime=datetime.now()).date()

            if today > expire_date:
                status = "expired"

                try:
                    db['car_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})
                except Exception as e:
                    log.error(e)

            elif warning_threshold <= today <= expire_date:
                status = "warning"

                try:
                    db['car_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})
                except Exception as e:
                    log.error(e)

            else:
                status = "valid"

                try:
                    db['car_permission'].update_one({'_id': record_id}, {'$set': {'status': status}})
                except Exception as e:
                    log.error(e)

        except Exception as e:
            log.error(e)


def remove_old_permissions():

    try:
        car_permissions = list(db['car_permission'].find({}).sort('submit_permission_date', -1))

        for permission in car_permissions:

            try:
                expire_date = jdatetime.date.fromisoformat(permission.get('car_permission_end_date'))
                delete_date = expire_date + timedelta(days=20)
                today = jdatetime.datetime.fromgregorian(datetime=datetime.now()).date()

                if today >= delete_date:
                    try:
                        db['car_permission'].find_one_and_delete({'_id': permission.get('_id')})
                    except Exception as e:
                        logging.error(e)
            except Exception as e:
                log.error(e)

    except Exception as e:
        log.error(e)


    try:
        people_permissions = list(db['people_permission'].find({}).sort('submit_permission_date', -1))

        for permission in people_permissions:

            expire_date = jdatetime.date.fromisoformat(permission.get('people_permission_end_date'))
            delete_date = expire_date + timedelta(days=20)
            today = jdatetime.datetime.fromgregorian(datetime=datetime.now()).date()

            if today >= delete_date:
                try:
                    db['people_permission'].find_one_and_delete({'_id': permission.get('_id')})
                except Exception as e:
                    logging.error(e)

    except Exception as e:
        log.error(e)







