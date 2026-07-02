import logging
import os
from pymongo import MongoClient
from time_module import shamsi_date
from config import Config


log_filename = f"log {shamsi_date().replace('-', '')}.log"
log_path = os.path.join('logs', log_filename)

logging.basicConfig(
    filename=log_path,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding='utf-8')

log = logging.getLogger(__name__)



def send_note_to_a_system(ip, port, collection_name, payload, database_name):

    destination_client = MongoClient(f"mongodb://{Config.DB_USERNAME}:{Config.DB_PASSWORD}@{ip}:{port}/",
    serverSelectionTimeoutMS=3000,
    connectTimeoutMS=3000,
    socketTimeoutMS=5000)

    database = destination_client[database_name]
    collection = database[collection_name]

    try:

        collection.insert_one(payload)

    except Exception as e:
        log.error(e)

    finally:
        destination_client.close()


def send_permission_to_a_system(ip, port, collection_name, payload, database_name, check_parameters):

    destination_client = MongoClient(f"mongodb://{Config.DB_USERNAME}:{Config.DB_PASSWORD}@{ip}:{port}/",
    serverSelectionTimeoutMS=3000,
    connectTimeoutMS=3000,
    socketTimeoutMS=5000)

    database = destination_client[database_name]
    collection = database[collection_name]

    try:
        collection.find_one_and_update(check_parameters, {'$set': payload}, upsert=True)

    except Exception as e:
        log.error(e)

    finally:
        destination_client.close()


