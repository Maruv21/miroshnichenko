#!/bin/bash
# Остановка всех процессов кластера
pkill -f "mongod --shardsvr" || true
pkill -f "mongod --configsvr" || true
pkill mongos || true
echo "Кластер остановлен."
