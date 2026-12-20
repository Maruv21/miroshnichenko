#!/bin/bash
# Шаг 2. Инициализация наборов реплик и настройка шардирования
set -e

# --- Инициализация набора реплик shard-a ---
mongosh --quiet --port 60000 --eval '
rs.initiate({_id: "shard-a", members: [
  {_id: 0, host: "localhost:60000"},
  {_id: 1, host: "localhost:60001"},
  {_id: 2, host: "localhost:60002"},
  {_id: 3, host: "localhost:60003"}]})'

# --- Инициализация набора реплик shard-b ---
mongosh --quiet --port 50000 --eval '
rs.initiate({_id: "shard-b", members: [
  {_id: 0, host: "localhost:50000"},
  {_id: 1, host: "localhost:50001"},
  {_id: 2, host: "localhost:50002"},
  {_id: 3, host: "localhost:50003"}]})'

# --- Инициализация набора реплик shard-c ---
mongosh --quiet --port 40000 --eval '
rs.initiate({_id: "shard-c", members: [
  {_id: 0, host: "localhost:40000"},
  {_id: 1, host: "localhost:40001"},
  {_id: 2, host: "localhost:40002"},
  {_id: 3, host: "localhost:40003"}]})'

# --- Инициализация конфигурационного набора реплик configrs ---
mongosh --quiet --port 30000 --eval '
rs.initiate({_id: "configrs", members: [
  {_id: 0, host: "localhost:30000"},
  {_id: 1, host: "localhost:30001"},
  {_id: 2, host: "localhost:30002"}]})'

echo "Ожидание выборов PRIMARY во всех наборах реплик..."
sleep 15

# --- Настройка шардирования через mongos (порт 20000) ---
mongosh --quiet --port 20000 --eval '
sh.addShard("shard-a/localhost:60000");
sh.addShard("shard-b/localhost:50000");
sh.addShard("shard-c/localhost:40000");
sh.enableSharding("rebus");
sh.shardCollection("rebus.mycollect", {"_id": "hashed"});
sh.status();'
