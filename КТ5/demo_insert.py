"""Шаг 3. Добавление и чтение информации в сегментированном кластере.

Подключение идет к mongos (порт 20000) — единая точка входа в кластер.
"""
import random
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:20000/")
db = client["rebus"]
coll = db["mycollect"]

# --- Добавление данных ---
names = ["Max", "Anna", "Ivan", "Olga", "Petr"]
coll.delete_many({})  # очистка для повторного запуска
for i in range(50000):
    coll.insert_one({"name": random.choice(names), "amount": random.random() * 100})

# --- Чтение данных ---
print("Количество документов:", coll.count_documents({}))
print("Пример документа:", coll.find_one())
print("Сумма amount:", sum(d["amount"] for d in coll.find({}, {"amount": 1})))

# --- Проверка распределения по сегментам (база config через mongos) ---
config = client["config"]
for shard in ["shard-a", "shard-b", "shard-c"]:
    print("Порций (chunk-ов) в " + shard + ":",
          config["chunks"].count_documents({"shard": shard}))

# --- Проверка распределения документов: подключаемся к каждому PRIMARY сегмента ---
print("")
print("Документов на каждом сегменте (считаем на PRIMARY каждого набора реплик):")
for port in (60000, 50000, 40000):
    c = MongoClient("mongodb://localhost:" + str(port) + "/", directConnection=True)
    print("  localhost:" + str(port) + " ->", c["rebus"]["mycollect"].count_documents({}))
