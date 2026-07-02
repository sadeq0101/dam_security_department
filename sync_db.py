from pymongo import MongoClient
from db import log, managerDB


def remove_a_document_from_all_systems(filter_data, collection, destination_db):

    systems = list(managerDB['systems'].find())

    if systems:

        for system in systems:

            ip = system.get('ip')
            port = system.get('port')

            destination_client = MongoClient(f"mongodb://{ip}:{port}/")
            destination_db = destination_client[destination_db]

            try:
                destination_db[collection].find_one_and_delete(filter_data)

            except Exception as e:
                log.error(e)

            finally:
                destination_client.close()


def add_a_document_to_all_systems(filter_data, collection, destination_db, data_to_store):

    systems = list(managerDB['systems'].find())

    if systems:

        for system in systems:

            ip = system.get('ip')
            port = system.get('port')

            destination_client = MongoClient(f"mongodb://{ip}:{port}/")
            destination_db = destination_client[destination_db]

            try:
                destination_db[collection].find_one_and_update(filter_data,
                                                               {'$set':data_to_store}, upsert=True)

            except Exception as e:
                log.error(e)

            finally:
                destination_client.close()