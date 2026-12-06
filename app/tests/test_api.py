def add_item(client, order_id, service_id=2, qty=1, parts=0):
    return client.post(f"/orders/{order_id}/items",
                       json={"service_id": service_id, "qty": qty, "parts_cost": parts})


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json == {"status": "ok", "db": "up"}


def test_services_seeded(client):
    r = client.get("/services")
    assert r.status_code == 200
    assert len(r.json) >= 7


def test_client_validation_and_duplicate(client):
    assert client.post("/clients", json={"full_name": "Без телефона"}).status_code == 400
    ok = client.post("/clients", json={"full_name": "А", "phone": "+7700"})
    assert ok.status_code == 201
    dup = client.post("/clients", json={"full_name": "Б", "phone": "+7700"})
    assert dup.status_code == 409


def test_car_with_unknown_client(client):
    r = client.post("/cars", json={"client_id": 999, "plate": "X1", "make": "A",
                                   "model": "B", "year": 2020})
    assert r.status_code == 404


def test_invalid_year_rejected(client, setup):
    r = client.post("/cars", json={"client_id": setup["client"]["id"], "plate": "BAD1",
                                   "make": "A", "model": "B", "year": 1800})
    assert r.status_code == 400


def test_order_cost_calculation(client, setup):
    o = client.post("/orders", json={"car_id": setup["car"]["id"],
                                     "mechanic_id": setup["mech"]["id"]})
    assert o.status_code == 201
    r = add_item(client, o.json["id"], service_id=2)  # диагностика, 1 сағ * 5000
    assert r.status_code == 201
    assert r.json["cost"]["labor"] == 5000.0
    assert r.json["cost"]["total"] == 5600.0  # ҚҚС 12 % -пен


def test_urgent_order_surcharge(client, setup):
    o = client.post("/orders", json={"car_id": setup["car"]["id"],
                                     "mechanic_id": setup["mech"]["id"], "urgent": True})
    r = add_item(client, o.json["id"], service_id=2)
    assert r.json["cost"]["urgent_surcharge"] == 1000.0
    assert r.json["cost"]["total"] == 6720.0  # (5000+1000) * 1.12


def test_default_rate_without_mechanic(client, setup):
    o = client.post("/orders", json={"car_id": setup["car"]["id"]})
    r = add_item(client, o.json["id"], service_id=2)
    assert r.json["cost"]["labor"] == 5000.0  # DEFAULT_HOURLY_RATE


def test_status_flow(client, setup):
    o = client.post("/orders", json={"car_id": setup["car"]["id"]}).json["id"]
    assert client.patch(f"/orders/{o}/status", json={"status": "done"}).status_code == 409
    assert client.patch(f"/orders/{o}/status", json={"status": "in_progress"}).status_code == 200
    assert client.patch(f"/orders/{o}/status", json={"status": "done"}).status_code == 200
    assert client.patch(f"/orders/{o}/status", json={"status": "new"}).status_code == 409
    assert client.patch(f"/orders/{o}/status", json={"status": "???"}).status_code == 400


def test_closed_order_rejects_items(client, setup):
    o = client.post("/orders", json={"car_id": setup["car"]["id"]}).json["id"]
    client.patch(f"/orders/{o}/status", json={"status": "cancelled"})
    assert add_item(client, o).status_code == 409


def test_loyalty_discount_after_five_done_orders(client, setup):
    for _ in range(5):
        o = client.post("/orders", json={"car_id": setup["car"]["id"],
                                         "mechanic_id": setup["mech"]["id"]}).json["id"]
        client.patch(f"/orders/{o}/status", json={"status": "in_progress"})
        client.patch(f"/orders/{o}/status", json={"status": "done"})
    n = client.post("/orders", json={"car_id": setup["car"]["id"],
                                     "mechanic_id": setup["mech"]["id"]}).json["id"]
    r = add_item(client, n, service_id=2)
    assert r.json["client_done_orders"] == 5
    assert r.json["cost"]["discount_rate"] == 0.05
    assert r.json["cost"]["total"] == 5320.0  # (5000 - 250) * 1.12


def test_missing_order_404(client):
    assert client.get("/orders/12345").status_code == 404


def test_dashboard_page(client, setup):
    r = client.get("/")
    assert r.status_code == 200
    assert "Автосервис" in r.get_data(as_text=True)
