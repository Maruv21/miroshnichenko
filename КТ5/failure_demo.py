"""Шаг 4. Моделирование падения серверов сегментов: выборы и переконфигурирование.

Сценарии:
  A. Падение вторичного узла shard-a (60002) — кластер продолжает работать.
  B. Падение PRIMARY shard-a — автоматические выборы нового PRIMARY.
  C. Потеря большинства в shard-b (падают 2 узла из 4) — набор реплик
     теряет PRIMARY, затем ручное переконфигурирование (rs.reconfig)
     с уменьшением набора до 2 узлов для восстановления большинства.
"""
import os
import subprocess
import time
from pymongo import MongoClient


def rs_status(port):
    out = subprocess.run(
        ["mongosh", "--quiet", "--port", str(port), "--eval",
         "JSON.stringify(rs.status().members.map(m => ({n: m.name, s: m.stateStr})))"],
        capture_output=True, text=True)
    return out.stdout.strip()


def find_primary(shard_ports):
    for p in shard_ports:
        try:
            c = MongoClient("mongodb://localhost:" + str(p) + "/", directConnection=True,
                            serverSelectionTimeoutMS=1500)
            if c.admin.command("hello").get("isWritablePrimary"):
                return p
        except Exception:
            pass
    return None


def kill(port):
    subprocess.run(["mongosh", "--quiet", "--port", str(port), "--eval",
                    "db.shutdownServer({force:true})"], capture_output=True)
    print("  узел localhost:" + str(port) + " остановлен.")


def start(port, repl, letter, idx):
    d = os.path.expanduser("~") + "/data"
    subprocess.Popen(["mongod", "--shardsvr", "--replSet", repl,
                      "--dbpath", d + "/" + letter + str(idx),
                      "--port", str(port), "--logpath", d + "/" + letter + str(idx) + ".log",
                      "--fork", "--bind_ip", "localhost"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("  узел localhost:" + str(port) + " запущен заново.")


def mongosh(port, js):
    subprocess.run(["mongosh", "--quiet", "--port", str(port), "--eval", js])



print("=== Сценарий A: падение ВТОРИЧНОГО узла shard-a (60002) ===")
kill(60002)
time.sleep(5)
p = find_primary([60000, 60001, 60003])
print("  Статус набора shard-a после падения вторичного:", rs_status(p))
print("  Запись через mongos по-прежнему работает:",
      MongoClient("mongodb://localhost:20000/")["rebus"]["mycollect"]
      .insert_one({"name": "test-A", "amount": 1}).acknowledged)
start(60002, "shard-a", "a", 2)
time.sleep(8)

print("")
print("=== Сценарий B: падение PRIMARY узла shard-a ===")
p = find_primary([60000, 60001, 60002, 60003])
print("  Текущий PRIMARY shard-a: localhost:" + str(p))
kill(p)
print("  Ждем выборов (10 сек)...")
time.sleep(10)
np_ = find_primary([60000, 60001, 60002, 60003])
print("  Новый PRIMARY после автоматических выборов: localhost:" + str(np_))
print("  Состав набора shard-a:", rs_status(np_))
start(p, "shard-a", "a", p - 60000)
time.sleep(8)

print("")
print("=== Сценарий C: потеря большинства в shard-b (падают 2 узла из 4) ===")
pb = find_primary([50000, 50001, 50002, 50003])
print("  Текущий PRIMARY shard-b: localhost:" + str(pb))
victims = [x for x in (50000, 50001, 50002, 50003) if x != pb][:2]
for v in victims:
    kill(v)
time.sleep(10)
print("  PRIMARY больше нет:", find_primary([50000, 50001, 50002, 50003]) is None)
print("  Запись через mongos:", end=" ")
try:
    MongoClient("mongodb://localhost:20000/")["rebus"]["mycollect"].insert_one({"name": "x"})
    print("успешна (документ пошел в другие сегменты)")
except Exception as e:
    print("ошибка -", type(e).__name__)

# --- Ручное переконфигурирование: уменьшаем набор до живых узлов ---
alive = [x for x in (50000, 50001, 50002, 50003) if x not in victims]
js = ("var cfg = rs.config();"
      "cfg.members = cfg.members.filter(m => [" + str(alive[0]) + "," + str(alive[1]) +
      "].includes(parseInt(m.host.split(':')[1])));"
      "cfg.members.forEach((m, i) => m._id = i);"
      "rs.reconfig(cfg, {force: true});")
mongosh(alive[0], js)
time.sleep(8)
pnew = find_primary(alive)
print("  После rs.reconfig новый PRIMARY: localhost:" + str(pnew))
print("  Состав набора shard-b:", rs_status(pnew))

# возвращаем упавшие узлы обратно
for v in victims:
    start(v, "shard-b", "b", v - 50000)
time.sleep(8)
mongosh(pnew, 'rs.add("localhost:' + str(victims[0]) + '"); rs.add("localhost:' + str(victims[1]) + '");')
time.sleep(8)
print("  Состав набора shard-b после возврата узлов:",
      rs_status(find_primary([50000, 50001, 50002, 50003])))

print("")
print("Итог: автоматические выборы сработали при падении PRIMARY,")
print("ручное переконфигурирование (rs.reconfig) восстановило работу при потере большинства.")
