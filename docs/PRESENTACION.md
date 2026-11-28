# Guion para exposición oral (10–12 minutos)

## Lámina 1 — Portada (40 s)

- Universidad Tecnológica de Panamá, Facultad, asignatura, integrantes, tema.
- Objetivo: control de stock sobre una infraestructura de red segmentada y segura.

## Lámina 2 — Problema y alcance (60 s)

- Almacén: inventario, entradas/salidas, reportes y alertas de mínimo.
- Valor de separar aplicación y redes: administración, aislamiento, mantenimiento.

## Lámina 3 — Avance 1: Packet Tracer (70 s)

- Mostrar las tres redes originales: `/27`, `/28` y `/29`, con sus gateways.
- Explicar router R1 y equipos PC0–PC4 / servidores simulados.

## Lámina 4 — Implementación Docker (80 s)

- Nginx gateway; frontend ×2; API ×2; MySQL persistente.
- Redes `almacen`, `administracion`, `servidores`, `frontend_net`, `backend_net`, `datos`.
- Servicios internos sin puerto publicado.

## Lámina 5 — Demo funcional (120 s)

- Abrir la aplicación y autenticarse.
- Mostrar los productos; entrada y salida de existencias.
- Mostrar bloqueo de stock negativo y alerta de bajo inventario.

## Lámina 6 — Redes, DNS y réplicas (90 s)

- `docker compose ps`, `getent hosts db`, `docker network inspect`.
- `curl .../api/health` repetido, comprobando identificadores de instancia.

## Lámina 7 — SSH y bastión (100 s)

- Explicar dual-homed y autenticación por llave.
- Ejecutar conexión al bastión y luego `ssh -F ... almacen-interno`.
- Confirmar que MySQL y destino interno no publican puertos.

## Lámina 8 — tcpdump y conclusiones (90 s)

- Captura del puerto 3306 al registrar un movimiento.
- Resumir desafíos: direccionamiento, separación de servicios, persistencia, seguridad, integración.
- Próximos pasos: HTTPS válido, firewall, auditoría y backups.

**Distribución sugerida:** un integrante por cada componente de desarrollo (frontend, backend, BD/redes, seguridad, orquestación) y una demostración coordinada. Hacer pruebas en el mismo equipo donde se expondrá, usando una carpeta WSL y sin compartir `.secrets`.
