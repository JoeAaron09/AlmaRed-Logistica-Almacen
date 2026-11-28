CREATE DATABASE IF NOT EXISTS almacen CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE almacen;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(60) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('admin','operador') NOT NULL DEFAULT 'admin',
    creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS productos (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(40) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    descripcion VARCHAR(500) NOT NULL DEFAULT '',
    cantidad INT UNSIGNED NOT NULL DEFAULT 0,
    stock_minimo INT UNSIGNED NOT NULL DEFAULT 5,
    precio DECIMAL(12,2) NOT NULL DEFAULT 0,
    creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_precio CHECK (precio >= 0)
);

CREATE TABLE IF NOT EXISTS movimientos (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    producto_id INT UNSIGNED NOT NULL,
    usuario_id INT UNSIGNED NOT NULL,
    tipo ENUM('entrada','salida') NOT NULL,
    cantidad INT UNSIGNED NOT NULL,
    existencia_anterior INT UNSIGNED NOT NULL,
    existencia_nueva INT UNSIGNED NOT NULL,
    observacion VARCHAR(300) NOT NULL DEFAULT '',
    creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_movimiento CHECK (cantidad > 0),
    CONSTRAINT fk_mov_prod FOREIGN KEY (producto_id) REFERENCES productos(id),
    CONSTRAINT fk_mov_user FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

INSERT INTO productos (sku, nombre, descripcion, cantidad, stock_minimo, precio) VALUES
('ALM-001', 'Caja de cartón mediana', 'Empaque para envíos', 35, 10, 1.50),
('ALM-002', 'Cinta adhesiva', 'Rollo de cinta para embalaje', 6, 8, 2.75),
('ALM-003', 'Etiqueta de inventario', 'Paquete de etiquetas', 80, 20, 4.90);
