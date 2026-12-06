import os

import pytest

os.environ.setdefault(
    "DATABASE_URL", "postgresql://autoservice:autoservice@localhost:5432/autoservice_test")
os.environ["VAT_RATE"] = "0.12"
os.environ["DEFAULT_HOURLY_RATE"] = "5000"

import app as app_module  # noqa: E402


@pytest.fixture()
def client():
    app_module.app.config["TESTING"] = True
    with app_module.connect() as conn:
        conn.execute("TRUNCATE order_items, orders, mechanics, cars, clients "
                     "RESTART IDENTITY CASCADE")
    return app_module.app.test_client()


@pytest.fixture()
def setup(client):
    """Клиент + көлік + шебер (сағат ставкасы 5000 ₸)."""
    c = client.post("/clients", json={"full_name": "Айдос Сейтқали", "phone": "+77011234567"})
    car = client.post("/cars", json={"client_id": c.json["id"], "plate": "123abc02",
                                     "make": "Toyota", "model": "Camry", "year": 2018})
    mech = client.post("/mechanics", json={"full_name": "Ерлан Шебер", "hourly_rate": 5000})
    return {"client": c.json, "car": car.json, "mech": mech.json}
