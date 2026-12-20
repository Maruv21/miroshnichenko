#!/bin/bash
# Шаг 1. Подготовка каталогов и запуск всех процессов mongod / mongos
set -e
DATA=~/data
mkdir -p $DATA/{a0,a1,a2,a3,b0,b1,b2,b3,c0,c1,c2,c3,config-0,config-1,config-2}

# --- Сегмент A (shard-a, порты 60000-60003) ---
for i in 0 1 2 3; do
  mongod --shardsvr --replSet shard-a --dbpath $DATA/a$i --port $((60000+i)) \
         --logpath $DATA/a$i.log --fork --bind_ip localhost &
done

# --- Сегмент B (shard-b, порты 50000-50003) ---
for i in 0 1 2 3; do
  mongod --shardsvr --replSet shard-b --dbpath $DATA/b$i --port $((50000+i)) \
         --logpath $DATA/b$i.log --fork --bind_ip localhost &
done

# --- Сегмент C (shard-c, порты 40000-40003) ---
for i in 0 1 2 3; do
  mongod --shardsvr --replSet shard-c --dbpath $DATA/c$i --port $((40000+i)) \
         --logpath $DATA/c$i.log --fork --bind_ip localhost &
done

# --- Конфигурационные серверы (configrs, порты 30000-30002) ---
for i in 0 1 2; do
  mongod --configsvr --replSet configrs --dbpath $DATA/config-$i --port $((30000+i)) \
         --logpath $DATA/config-$i.log --fork --bind_ip localhost &
done
wait
echo "Все 13 серверов mongod запущены."

# --- Маршрутизатор mongos (порт 20000) ---
mongos --configdb configrs/localhost:30000 --port 20000 --bind_ip localhost \
       --logpath $DATA/mongos.log --fork
echo "mongos запущен на порту 20000."
