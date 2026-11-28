"""Prueba de integración real. Inserta un producto QA y movimientos en MySQL."""
import http.cookiejar
import json
from pathlib import Path
from time import time
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://localhost:8080/api"
opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(method, endpoint, body=None):
    headers = {"Content-Type": "application/json"} if body is not None else {}
    request = Request(BASE + endpoint, data=json.dumps(body).encode() if body is not None else None,
                      headers=headers, method=method)
    try:
        with opener.open(request, timeout=12) as response:
            return response.status, json.loads(response.read())
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())


if __name__ == "__main__":
    password = (ROOT / ".secrets/admin_password").read_text().strip()
    code, data = call("GET", "/health")
    assert code == 200 and data["status"] == "ok", (code, data)
    print("OK 1/6: API operativa, instancia", data["instancia"])
    code, data = call("POST", "/auth/login", {"usuario": "admin", "password": password})
    assert code == 200, (code, data)
    print("OK 2/6: autenticación")
    sku = "QA-" + str(int(time()))
    code, data = call("POST", "/products", {"sku": sku, "nombre": "Producto de prueba",
                                                   "cantidad": 5, "stock_minimo": 3, "precio": 9.99})
    assert code == 201, (code, data)
    product_id = data["id"]
    print("OK 3/6: producto creado", sku)
    code, data = call("POST", "/movements", {"producto_id": product_id, "tipo": "entrada", "cantidad": 4})
    assert code == 201 and data["actual"] == 9, (code, data)
    print("OK 4/6: entrada 5 → 9")
    code, data = call("POST", "/movements", {"producto_id": product_id, "tipo": "salida", "cantidad": 7})
    assert code == 201 and data["actual"] == 2, (code, data)
    print("OK 5/6: salida 9 → 2")
    code, data = call("POST", "/movements", {"producto_id": product_id, "tipo": "salida", "cantidad": 9})
    assert code == 409, (code, data)
    print("OK 6/6: bloqueada la salida por inventario insuficiente")
    code, data = call("GET", "/reports/low-stock")
    assert code == 200 and any(x["id"] == product_id for x in data["alertas"])
    print("OK adicional: alerta de stock bajo y persistencia visible")
    print("Pruebas de integración terminadas. Se creó un producto de prueba en la base de datos.")
