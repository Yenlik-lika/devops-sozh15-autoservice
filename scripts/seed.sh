#!/usr/bin/env bash
# Демо-деректер: клиенттер, көліктер, шеберлер, тапсырыстар (API арқылы)
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:8080}"
post() { curl -fsS -X POST -H 'Content-Type: application/json' -d "$2" "${BASE_URL}$1"; }
patch() { curl -fsS -X PATCH -H 'Content-Type: application/json' -d "$2" "${BASE_URL}$1"; }

echo "--- шеберлер"
m1="$(post /mechanics '{"full_name":"Ерлан Мәкен","hourly_rate":6000}' | jq .id)"
m2="$(post /mechanics '{"full_name":"Бақыт Сансызбай","hourly_rate":4500}' | jq .id)"
echo "mechanics: ${m1}, ${m2}"

echo "--- клиенттер мен көліктер"
c1="$(post /clients '{"full_name":"Айдос Сейтқали","phone":"+77011112233"}' | jq .id)"
c2="$(post /clients '{"full_name":"Дана Нұрланқызы","phone":"+77025556677"}' | jq .id)"
car1="$(post /cars "{\"client_id\":${c1},\"plate\":\"123ABC02\",\"make\":\"Toyota\",\"model\":\"Camry\",\"year\":2018}" | jq .id)"
car2="$(post /cars "{\"client_id\":${c2},\"plate\":\"777KZA05\",\"make\":\"Hyundai\",\"model\":\"Tucson\",\"year\":2021}" | jq .id)"
echo "clients: ${c1}, ${c2}; cars: ${car1}, ${car2}"

echo "--- тапсырыс 1: мұнай + диагностика (орындалды)"
o1="$(post /orders "{\"car_id\":${car1},\"mechanic_id\":${m1}}" | jq .id)"
post "/orders/${o1}/items" '{"service_id":1,"qty":1,"parts_cost":18000}' >/dev/null
post "/orders/${o1}/items" '{"service_id":2,"qty":1}' >/dev/null
patch "/orders/${o1}/status" '{"status":"in_progress"}' >/dev/null
patch "/orders/${o1}/status" '{"status":"done"}' >/dev/null

echo "--- тапсырыс 2: шұғыл, тежегіш қалыптары (жұмыста)"
o2="$(post /orders "{\"car_id\":${car2},\"mechanic_id\":${m2},\"urgent\":true}" | jq .id)"
post "/orders/${o2}/items" '{"service_id":3,"qty":1,"parts_cost":35000}' >/dev/null
patch "/orders/${o2}/status" '{"status":"in_progress"}' >/dev/null

echo "--- тапсырыс 3: ГРМ белдігі (жаңа)"
o3="$(post /orders "{\"car_id\":${car1},\"mechanic_id\":${m1}}" | jq .id)"
post "/orders/${o3}/items" '{"service_id":4,"qty":1,"parts_cost":42000}' >/dev/null

echo "--- 2-тапсырыс құны (шұғыл үстеме есептелген):"
curl -fsS "${BASE_URL}/orders/${o2}" | jq '{id, status, urgent, mechanic_name, cost}'
