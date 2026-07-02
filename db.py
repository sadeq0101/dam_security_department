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


client = MongoClient(Config.get_mongo_uri())

db = client[Config.USER_DB_NAME]
managerDB = client[Config.MANAGER_DB_NAME]

try:
    client.server_info()
    print("Successfully connected to MongoDB!")
except Exception as e:
    print(f"Could not connect to MongoDB: {e}")





