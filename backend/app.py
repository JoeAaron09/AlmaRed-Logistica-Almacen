"""API de logística de almacén. SQL parametrizado y transacciones de inventario."""
import os
import socket
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps

import pymysql
from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash


def read_secret(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read().strip()


app = Flask(__name__)
app.config.update(
    SECRET_KEY=read_secret(os.environ["FLASK_SECRET_FILE"]),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=32 * 1024,
)


def connection():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=read_secret(os.environ["DB_PASSWORD_FILE"]),
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        charset="utf8mb4",
        autocommit=False,
        connect_timeout=5,
        read_timeout=10,
        write_timeout=10,
    )


def error(message, status=400):
    return jsonify({"error": message}), status


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("usuario_id"):
            return error("Debes iniciar sesión", 401)
        return fn(*args, **kwargs)
    return wrapper


def json_data():
    payload = request.get_json(silent=True)
    if not request.is_json or not isinstance(payload, dict):
        raise ValueError("Se requiere un objeto JSON")
    return payload


def required_text(value, name, limit=120):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f"{name}: texto obligatorio de máximo {limit} caracteres")
    return value.strip()


def optional_text(value, name, limit=500):
    if not isinstance(value, str) or len(value.strip()) > limit:
        raise ValueError(f"{name}: texto de máximo {limit} caracteres")
    return value.strip()


def integer(value, name, min_value=0):
    if isinstance(value, bool) or not isinstance(value, int) or value < min_value or value > 2_000_000_000:
        raise ValueError(f"{name}: entero mayor o igual a {min_value}")
    return value


def money(value):
    try:
        if isinstance(value, bool):
            raise InvalidOperation
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0 or amount > Decimal("9999999999.99"):
            raise InvalidOperation
        if amount.as_tuple().exponent < -2:
            raise InvalidOperation
        return amount
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("precio: valor monetario válido con máximo 2 decimales") from None


def validate_product(data, creating):
    allowed = {"sku", "nombre", "descripcion", "cantidad", "stock_minimo", "precio"}
    if set(data) - allowed:
        raise ValueError("El producto contiene campos no permitidos")
    if creating:
        for field in ("sku", "nombre"):
            if field not in data:
                raise ValueError(f"Falta el campo {field}")
    if not creating and "cantidad" in data:
        raise ValueError("Modifica las existencias mediante el módulo Movimientos")
    checked = {}
    if "sku" in data:
        checked["sku"] = required_text(data["sku"], "sku", 40).upper()
    if "nombre" in data:
        checked["nombre"] = required_text(data["nombre"], "nombre")
    if "descripcion" in data:
        checked["descripcion"] = optional_text(data["descripcion"], "descripcion")
    if "cantidad" in data:
        checked["cantidad"] = integer(data["cantidad"], "cantidad")
    if "stock_minimo" in data:
        checked["stock_minimo"] = integer(data["stock_minimo"], "stock_minimo")
    if "precio" in data:
        checked["precio"] = money(data["precio"])
    if not creating and not checked:
        raise ValueError("No hay campos para actualizar")
    return checked


@app.errorhandler(413)
def request_too_large(_):
    return error("El contenido de la solicitud es demasiado grande", 413)


@app.errorhandler(404)
def missing_route(_):
    return error("Ruta no encontrada", 404)


@app.errorhandler(405)
def method_not_allowed(_):
    return error("Método HTTP no permitido", 405)


@app.errorhandler(pymysql.MySQLError)
def database_error(exc):
    app.logger.error("Error MySQL: %s", type(exc).__name__)
    return error("Error de base de datos", 503)


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "instancia": socket.gethostname()})


@app.post("/api/auth/login")
def login():
    try:
        data = json_data()
        username = required_text(data.get("usuario"), "usuario", 60)
        password = data.get("password")
        if not isinstance(password, str) or not password:
            return error("Contraseña obligatoria")
    except ValueError as exc:
        return error(str(exc))
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT id, usuario, rol, password_hash FROM usuarios WHERE usuario = %s", (username,))
            row = cur.fetchone()
    finally:
        db.close()
    if row is None or not check_password_hash(row["password_hash"], password):
        return error("Credenciales incorrectas", 401)
    session.clear()
    session["usuario_id"] = row["id"]
    session["usuario"] = row["usuario"]
    session["rol"] = row["rol"]
    session.permanent = True
    return jsonify({"usuario": row["usuario"], "rol": row["rol"]})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"mensaje": "Sesión finalizada"})


@app.get("/api/auth/me")
def me():
    if not session.get("usuario_id"):
        return jsonify({"autenticado": False})
    return jsonify({"autenticado": True, "usuario": session["usuario"], "rol": session["rol"]})


@app.get("/api/products")
@require_auth
def list_products():
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT id, sku, nombre, descripcion, cantidad, stock_minimo, precio,
                       (cantidad <= stock_minimo) AS alerta
                FROM productos ORDER BY nombre, id
            """)
            rows = cur.fetchall()
        return jsonify({"productos": rows})
    finally:
        db.close()


@app.post("/api/products")
@require_auth
def add_product():
    try:
        data = validate_product(json_data(), creating=True)
    except ValueError as exc:
        return error(str(exc))
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO productos(sku,nombre,descripcion,cantidad,stock_minimo,precio)
                VALUES(%s,%s,%s,%s,%s,%s)
            """, (
                data["sku"], data["nombre"], data.get("descripcion", ""),
                data.get("cantidad", 0), data.get("stock_minimo", 5), data.get("precio", Decimal("0")),
            ))
            new_id = cur.lastrowid
        db.commit()
        return jsonify({"mensaje": "Producto registrado", "id": new_id}), 201
    except pymysql.err.IntegrityError:
        db.rollback()
        return error("Ya existe un producto con ese SKU", 409)
    finally:
        db.close()


@app.put("/api/products/<int:product_id>")
@require_auth
def edit_product(product_id):
    try:
        data = validate_product(json_data(), creating=False)
    except ValueError as exc:
        return error(str(exc))
    db = connection()
    try:
        columns = ", ".join(f"{key} = %s" for key in data)
        values = list(data.values()) + [product_id]
        with db.cursor() as cur:
            cur.execute(f"UPDATE productos SET {columns} WHERE id = %s", values)
            changed = cur.rowcount
        db.commit()
        # MySQL devuelve 0 si los valores son iguales a los existentes.
        if changed == 0:
            with db.cursor() as cur:
                cur.execute("SELECT 1 AS existe FROM productos WHERE id=%s", (product_id,))
                if not cur.fetchone():
                    return error("Producto no encontrado", 404)
        return jsonify({"mensaje": "Producto actualizado"})
    except pymysql.err.IntegrityError:
        db.rollback()
        return error("Ya existe otro producto con ese SKU", 409)
    finally:
        db.close()


@app.get("/api/movements")
@require_auth
def list_movements():
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT m.id, p.sku, p.nombre AS producto, u.usuario, m.tipo, m.cantidad,
                       m.existencia_anterior, m.existencia_nueva, m.observacion, m.creado_en
                FROM movimientos m
                JOIN productos p ON p.id = m.producto_id
                JOIN usuarios u ON u.id = m.usuario_id
                ORDER BY m.id DESC LIMIT 100
            """)
            rows = cur.fetchall()
        return jsonify({"movimientos": rows})
    finally:
        db.close()


@app.post("/api/movements")
@require_auth
def add_movement():
    try:
        data = json_data()
        if set(data) - {"producto_id", "tipo", "cantidad", "observacion"}:
            raise ValueError("El movimiento contiene campos no permitidos")
        pid = integer(data.get("producto_id"), "producto_id", 1)
        quantity = integer(data.get("cantidad"), "cantidad", 1)
        movement_type = data.get("tipo")
        if movement_type not in ("entrada", "salida"):
            raise ValueError("tipo debe ser 'entrada' o 'salida'")
        note = optional_text(data.get("observacion", ""), "observacion", 300)
    except ValueError as exc:
        return error(str(exc))
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT id, cantidad FROM productos WHERE id=%s FOR UPDATE", (pid,))
            product = cur.fetchone()
            if not product:
                db.rollback()
                return error("Producto no encontrado", 404)
            before = product["cantidad"]
            after = before + quantity if movement_type == "entrada" else before - quantity
            if after < 0:
                db.rollback()
                return error("Existencias insuficientes para la salida", 409)
            if after > 2_000_000_000:
                db.rollback()
                return error("Cantidad máxima excedida")
            cur.execute("UPDATE productos SET cantidad=%s WHERE id=%s", (after, pid))
            cur.execute("""
                INSERT INTO movimientos(producto_id,usuario_id,tipo,cantidad,
                                        existencia_anterior,existencia_nueva,observacion)
                VALUES(%s,%s,%s,%s,%s,%s,%s)
            """, (pid, session["usuario_id"], movement_type, quantity, before, after, note))
            movement_id = cur.lastrowid
        db.commit()
        return jsonify({"mensaje": "Movimiento registrado", "id": movement_id, "anterior": before, "actual": after}), 201
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@app.get("/api/reports/summary")
@require_auth
def summary():
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS productos, COALESCE(SUM(cantidad),0) AS unidades,
                       COALESCE(SUM(cantidad <= stock_minimo),0) AS alertas,
                       COALESCE(SUM(cantidad * precio),0) AS valor_inventario
                FROM productos
            """)
            report = cur.fetchone()
            cur.execute("SELECT COUNT(*) AS movimientos FROM movimientos")
            report.update(cur.fetchone())
        return jsonify(report)
    finally:
        db.close()


@app.get("/api/reports/low-stock")
@require_auth
def low_stock():
    db = connection()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT id,sku,nombre,cantidad,stock_minimo
                FROM productos WHERE cantidad <= stock_minimo ORDER BY cantidad ASC, nombre
            """)
            rows = cur.fetchall()
        return jsonify({"alertas": rows})
    finally:
        db.close()
