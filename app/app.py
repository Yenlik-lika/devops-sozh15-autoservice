"""Автосервис пен техникалық қызмет көрсету жүйесі (оқу прототипі)."""
import logging
import os
import sys
import time
from pathlib import Path

import psycopg
from flask import Flask, g, jsonify, render_template_string, request
from psycopg import errors as pgerr
from psycopg.rows import dict_row

from pricing import calculate_cost

STATUS_FLOW = {
    "new": {"in_progress", "cancelled"},
    "in_progress": {"done", "cancelled"},
    "done": set(),
    "cancelled": set(),
}

logging.basicConfig(
    stream=sys.stdout,
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s level=%(levelname)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("autoservice")

app = Flask(__name__)
app.json.ensure_ascii = False


def dsn() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return "host={h} port={p} dbname={d} user={u} password={w}".format(
        h=os.environ.get("POSTGRES_HOST", "db"),
        p=os.environ.get("POSTGRES_PORT", "5432"),
        d=os.environ.get("POSTGRES_DB", "autoservice"),
        u=os.environ.get("POSTGRES_USER", "autoservice"),
        w=os.environ.get("POSTGRES_PASSWORD", ""),
    )


def connect():
    return psycopg.connect(dsn(), row_factory=dict_row, connect_timeout=3)


def init_db(retries: int = 30, delay: float = 2.0) -> None:
    """Схеманы жасау. ДҚ әлі іске қосылып үлгермесе, күтеді."""
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    for attempt in range(1, retries + 1):
        try:
            with connect() as conn:
                conn.execute("SELECT pg_advisory_xact_lock(42)")
                conn.execute(sql)
            log.info("event=db_ready attempt=%d", attempt)
            return
        except psycopg.OperationalError as exc:
            log.warning("event=db_wait attempt=%d error=%s", attempt, str(exc).strip()[:80])
            time.sleep(delay)
    raise RuntimeError("database is not reachable")


def vat_rate() -> str:
    return os.environ.get("VAT_RATE", "0.12")


def default_rate() -> str:
    return os.environ.get("DEFAULT_HOURLY_RATE", "5000")


def err(message: str, code: int):
    return jsonify({"error": message}), code


def num(row: dict) -> dict:
    """Decimal/datetime мәндерін JSON-ға ыңғайлы түрге келтіру."""
    out = {}
    for key, val in row.items():
        if hasattr(val, "isoformat"):
            out[key] = val.isoformat()
        elif val.__class__.__name__ == "Decimal":
            out[key] = float(val)
        else:
            out[key] = val
    return out


def need(data: dict, *fields):
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        return err("required fields: " + ", ".join(missing), 400)
    return None


@app.before_request
def _start():
    g.t0 = time.perf_counter()


@app.after_request
def _log_request(resp):
    ms = (time.perf_counter() - g.t0) * 1000
    level = logging.WARNING if resp.status_code >= 400 else logging.INFO
    log.log(level, "method=%s path=%s status=%d ms=%.1f",
            request.method, request.path, resp.status_code, ms)
    return resp


@app.errorhandler(psycopg.OperationalError)
def _db_down(exc):
    log.error("event=db_unavailable error=%s", str(exc).strip()[:120])
    return err("database unavailable", 503)


@app.errorhandler(pgerr.UniqueViolation)
def _unique(exc):
    return err("already exists (unique violation)", 409)


@app.errorhandler(pgerr.ForeignKeyViolation)
def _fk(exc):
    return err("related record not found", 404)


@app.errorhandler(pgerr.CheckViolation)
def _check(exc):
    return err("invalid value (check violation)", 400)


@app.errorhandler(Exception)
def _unexpected(exc):
    if hasattr(exc, "code") and isinstance(exc.code, int):  # HTTPException (404, 405 ...)
        return err(getattr(exc, "description", "error"), exc.code)
    log.exception("event=unhandled_exception")
    return err("internal error", 500)


# ---------- денсаулық ----------
@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError as exc:
        log.error("event=health_failed error=%s", str(exc).strip()[:120])
        return jsonify({"status": "degraded", "db": "down"}), 503
    return jsonify({"status": "ok", "db": "up"})


# ---------- анықтамалықтар ----------
@app.get("/services")
def list_services():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM services ORDER BY id").fetchall()
    return jsonify([num(r) for r in rows])


@app.get("/clients")
def list_clients():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM clients ORDER BY id").fetchall()
    return jsonify([num(r) for r in rows])


@app.post("/clients")
def add_client():
    data = request.get_json(silent=True) or {}
    bad = need(data, "full_name", "phone")
    if bad:
        return bad
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO clients (full_name, phone) VALUES (%s, %s) RETURNING *",
            (data["full_name"], data["phone"])).fetchone()
    log.info("event=client_created id=%d", row["id"])
    return jsonify(num(row)), 201


@app.get("/cars")
def list_cars():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM cars ORDER BY id").fetchall()
    return jsonify([num(r) for r in rows])


@app.post("/cars")
def add_car():
    data = request.get_json(silent=True) or {}
    bad = need(data, "client_id", "plate", "make", "model", "year")
    if bad:
        return bad
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO cars (client_id, plate, make, model, year) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING *",
            (data["client_id"], data["plate"].upper(), data["make"],
             data["model"], data["year"])).fetchone()
    log.info("event=car_created id=%d", row["id"])
    return jsonify(num(row)), 201


@app.get("/mechanics")
def list_mechanics():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM mechanics ORDER BY id").fetchall()
    return jsonify([num(r) for r in rows])


@app.post("/mechanics")
def add_mechanic():
    data = request.get_json(silent=True) or {}
    bad = need(data, "full_name", "hourly_rate")
    if bad:
        return bad
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO mechanics (full_name, hourly_rate) VALUES (%s, %s) RETURNING *",
            (data["full_name"], data["hourly_rate"])).fetchone()
    log.info("event=mechanic_created id=%d", row["id"])
    return jsonify(num(row)), 201


# ---------- жөндеу тапсырыстары ----------
def order_details(conn, order_id: int):
    order = conn.execute(
        "SELECT o.*, c.plate, c.client_id, m.full_name AS mechanic_name, m.hourly_rate "
        "FROM orders o JOIN cars c ON c.id = o.car_id "
        "LEFT JOIN mechanics m ON m.id = o.mechanic_id WHERE o.id = %s",
        (order_id,)).fetchone()
    if not order:
        return None
    items = conn.execute(
        "SELECT i.id, i.service_id, s.name, s.norm_hours, i.qty, i.parts_cost "
        "FROM order_items i JOIN services s ON s.id = i.service_id "
        "WHERE i.order_id = %s ORDER BY i.id", (order_id,)).fetchall()
    done = conn.execute(
        "SELECT count(*) AS n FROM orders o JOIN cars c ON c.id = o.car_id "
        "WHERE c.client_id = %s AND o.status = 'done' AND o.id <> %s",
        (order["client_id"], order_id)).fetchone()["n"]
    rate = order["hourly_rate"] if order["hourly_rate"] is not None else default_rate()
    cost = calculate_cost(items, rate, urgent=order["urgent"],
                          done_orders=done, vat_rate=vat_rate())
    result = num(order)
    result["items"] = [num(i) for i in items]
    result["client_done_orders"] = done
    result["cost"] = cost
    return result


@app.post("/orders")
def add_order():
    data = request.get_json(silent=True) or {}
    bad = need(data, "car_id")
    if bad:
        return bad
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO orders (car_id, mechanic_id, urgent) VALUES (%s, %s, %s) RETURNING id",
            (data["car_id"], data.get("mechanic_id"), bool(data.get("urgent", False)))).fetchone()
        result = order_details(conn, row["id"])
    log.info("event=order_created id=%d", row["id"])
    return jsonify(result), 201


@app.get("/orders")
def list_orders():
    with connect() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM orders ORDER BY id").fetchall()]
        result = [order_details(conn, i) for i in ids]
    return jsonify(result)


@app.get("/orders/<int:order_id>")
def get_order(order_id):
    with connect() as conn:
        result = order_details(conn, order_id)
    if result is None:
        return err("order not found", 404)
    return jsonify(result)


@app.post("/orders/<int:order_id>/items")
def add_item(order_id):
    data = request.get_json(silent=True) or {}
    bad = need(data, "service_id")
    if bad:
        return bad
    with connect() as conn:
        order = conn.execute("SELECT status FROM orders WHERE id = %s", (order_id,)).fetchone()
        if not order:
            return err("order not found", 404)
        if order["status"] in ("done", "cancelled"):
            return err("order is closed", 409)
        conn.execute(
            "INSERT INTO order_items (order_id, service_id, qty, parts_cost) "
            "VALUES (%s, %s, %s, %s)",
            (order_id, data["service_id"], data.get("qty", 1), data.get("parts_cost", 0)))
        result = order_details(conn, order_id)
    return jsonify(result), 201


@app.patch("/orders/<int:order_id>/status")
def set_status(order_id):
    data = request.get_json(silent=True) or {}
    new = data.get("status")
    if new not in STATUS_FLOW:
        return err("status must be one of: " + ", ".join(STATUS_FLOW), 400)
    with connect() as conn:
        order = conn.execute("SELECT status FROM orders WHERE id = %s", (order_id,)).fetchone()
        if not order:
            return err("order not found", 404)
        if new not in STATUS_FLOW[order["status"]]:
            return err(f"transition {order['status']} -> {new} is not allowed", 409)
        conn.execute(
            "UPDATE orders SET status = %s, closed_at = CASE WHEN %s IN ('done','cancelled') "
            "THEN now() ELSE NULL END WHERE id = %s", (new, new, order_id))
        result = order_details(conn, order_id)
    log.info("event=order_status id=%d status=%s", order_id, new)
    return jsonify(result)


# ---------- веб-бет ----------
PAGE = """<!doctype html><html lang="kk"><head><meta charset="utf-8">
<title>Автосервис</title>
<style>
body{font-family:Segoe UI,Arial,sans-serif;margin:32px;background:#f4f6fa;color:#1c2833}
h1{margin:0 0 4px}.sub{color:#5d6d7e;margin-bottom:20px}
.cards{display:flex;gap:16px;margin-bottom:24px}
.card{background:#fff;border-radius:10px;padding:16px 24px;box-shadow:0 1px 4px #0002}
.card b{display:block;font-size:30px;color:#1f3a5f}
table{border-collapse:collapse;background:#fff;box-shadow:0 1px 4px #0002;width:100%}
th,td{padding:8px 12px;border-bottom:1px solid #e5e8ec;text-align:left}
th{background:#1f3a5f;color:#fff}.st{padding:2px 8px;border-radius:8px;font-size:13px}
.new{background:#d6eaf8}.in_progress{background:#fcf3cf}.done{background:#d5f5e3}
.cancelled{background:#f5b7b1}
</style></head><body>
<h1>Автосервис және техникалық қызмет көрсету жүйесі</h1>
<div class="sub">СӨЖ №15 • DevOps • вариант 22 • /health: {{ health }}</div>
<div class="cards">
{% for title, val in counts %}<div class="card"><b>{{ val }}</b>{{ title }}</div>{% endfor %}
</div>
<table><tr><th>№</th><th>Көлік</th><th>Шебер</th><th>Мәртебе</th><th>Шұғыл</th>
<th>Жұмыс</th><th>Бөлшек</th><th>Жеңілдік</th><th>ҚҚС</th><th>Барлығы, ₸</th></tr>
{% for o in orders %}<tr><td>{{ o.id }}</td><td>{{ o.plate }}</td>
<td>{{ o.mechanic_name or "—" }}</td>
<td><span class="st {{ o.status }}">{{ o.status }}</span></td>
<td>{{ "иә" if o.urgent else "жоқ" }}</td>
<td>{{ "%.2f"|format(o.cost.labor) }}</td><td>{{ "%.2f"|format(o.cost.parts) }}</td>
<td>{{ "%.2f"|format(o.cost.discount) }}</td><td>{{ "%.2f"|format(o.cost.vat) }}</td>
<td><b>{{ "%.2f"|format(o.cost.total) }}</b></td></tr>
{% else %}<tr><td colspan="10">Тапсырыс жоқ</td></tr>{% endfor %}
</table></body></html>"""


class Obj(dict):
    __getattr__ = dict.get


@app.get("/")
def index():
    try:
        with connect() as conn:
            counts = []
            for title, table in (("Клиент", "clients"), ("Көлік", "cars"),
                                 ("Шебер", "mechanics"), ("Тапсырыс", "orders")):
                n = conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]
                counts.append((title, n))
            ids = [r["id"] for r in conn.execute(
                "SELECT id FROM orders ORDER BY id DESC LIMIT 15").fetchall()]
            orders = []
            for i in ids:
                d = order_details(conn, i)
                d["cost"] = Obj(d["cost"])
                orders.append(Obj(d))
    except psycopg.OperationalError:
        log.error("event=db_unavailable path=/")
        return "База данных недоступна", 503
    return render_template_string(PAGE, counts=counts, orders=orders, health="ok")


if os.environ.get("SKIP_DB_INIT") != "1":
    init_db()
