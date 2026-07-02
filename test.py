# from pymongo import MongoClient
# #
# client = MongoClient("mongodb://localhost:27017/")
# db = client["admin"]
#
# db.command(
#     "createUser",
#     "mainAdmin",
#     pwd="123456",
#     roles=[
#         {"role": "readWrite", "db": "dez_dam"},
#           {"role": "readWrite", "db": "managing"}
#     ]
# )

links = open('C:\\Users\\SZ\\Downloads\\ready_links.txt','a')

with open('C:\\Users\\SZ\\Downloads\\result.txt', 'r', encoding='utf-8') as f:
    for line in f:
        if '1080' in line:
            links.writelines(line)
        elif '720' in line:
            links.writelines(line)





