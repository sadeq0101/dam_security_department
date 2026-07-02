import jdatetime
from datetime import datetime



def shamsi_date():
    now = datetime.now()
    jnow = jdatetime.datetime.fromgregorian(datetime=now)
    date_shamsi = jnow.strftime("%Y-%m-%d")
    return date_shamsi


def time():
    now = datetime.now()
    time_24 = now.strftime("%H:%M")
    return time_24
