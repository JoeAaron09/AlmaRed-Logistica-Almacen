# Evidencias definitivas y ubicación en el informe

Realizar las capturas **solo después de que el servicio o prueba funciona**. Evitar pantallas incompletas o ejecuciones fallidas como evidencias definitivas.

## Orden del informe

**Carátula UTP:** Universidad Tecnológica de Panamá, Facultad, Redes de Computadoras (8410), tema Logística de Almacén / AlmaRed, docente, cinco integrantes, grupo y fecha. Completar los datos que no se conocen.

### Sección 1. Diseño de red

- **Captura 1 — Topología Packet Tracer:** router, switches, PCs y servidores; bajo el esquema del Avance 1.
- **Captura 2 — VLSM/Interfaces:** tabla de subredes de `ARQUITECTURA.md` y terminal de R1 con interfaces configuradas (`show ip interface brief`).

### Sección 2. Implementación Docker

- **Captura 3 — Contenedores activos:** salida completa y legible de `docker compose ps`; deben aparecer **2 frontend, 2 backend, 1 db, 1 gateway, 1 bastion, 1 ops-server**.
- **Captura 4 — Redes Docker:** `docker network ls` y al menos un `docker network inspect logistica-almacen_datos` donde se observe `192.168.50.128/28`.
- **Captura 5 — DNS interno:** `docker compose exec -T backend getent hosts db` y `docker compose exec -T bastion getent hosts ops-server`.

### Sección 3. Aplicación funcional

- **Captura 6 — Dashboard:** sistema autenticado mostrando indicadores y productos.
- **Captura 7 — Entrada / salida:** formulario llenado y confirmación final de operación exitosa, o dos capturas para antes/después.
- **Captura 8 — Alerta:** producto bajo mínimo en el panel de alertas.
- **Captura 9 — Persistencia:** salir de sesión, reiniciar `docker compose restart` y demostrar que la información continúa; no borrar el volumen.

### Sección 4. Seguridad

- **Captura 10 — Bastión dual-homed:** resultado de `docker inspect "$(docker compose ps -q bastion)" --format '{{range $n,$x := .NetworkSettings.Networks}}{{$n}} {{$x.IPAddress}}{{println}}{{end}}'`.
- **Captura 11 — Acceso SSH por clave:** `ssh -F .secrets/ssh/config almacen-bastion`; mostrar prompt de Linux dentro del bastión sin contraseña de cuenta.
- **Captura 12 — Acceso mediante salto:** `ssh -F .secrets/ssh/config almacen-interno`; `hostname` y `ip addr` en servidor interno.
- **Captura 13 — Puerto privado:** `docker compose ps` muestra que DB y ops-server no tienen puertos publicados. Un `docker compose port ops-server 22` sin resultado también apoya la conclusión.

### Sección 5. Monitoreo, balanceo y pruebas

- **Captura 14 — tcpdump:** una terminal ejecutando `./scripts/monitor.sh` durante un movimiento real; mostrar tramas TCP del puerto 3306.
- **Captura 15 — Réplicas y balanceo:** `docker compose ps frontend backend` y varias respuestas de `curl http://localhost:8080/api/health`. Si no se observan dos hostnames diferentes, mostrar el número de réplicas y revisar el proxy antes de afirmar balanceo verificado.
- **Captura 16 — Prueba de integración:** salida completa de `python3 scripts/smoke_test.py`, solo cuando todos los pasos aparecen como OK.

## Criterio de la entrega del 30 de noviembre

Si se trata de un avance y no del proyecto final, priorizar capturas **3, 4, 5, 6, 7, 11 y 14**, más el esquema del Avance 1. La descripción debe señalar claramente los componentes funcionales y los todavía pendientes. En ningún caso incluir capturas generadas a modo de simulación como prueba de ejecución real.

## Texto de conclusión sugerido

> Se implementó una aplicación de logística de almacén distribuida en contenedores independientes para frontend, backend y MySQL. Las redes fueron segmentadas mediante Docker y ampliaron el VLSM definido en el primer avance. El prototipo permite registrar productos y movimientos, mientras se realizan comprobaciones de DNS, accesos administrativos por bastión y monitoreo de tráfico. Las pruebas de disponibilidad, réplicas y seguridad se documentaron mediante comandos y capturas obtenidas durante la demostración.

Ajustar esta conclusión según las pruebas que el equipo realmente haya ejecutado; no declarar completadas las que no se hayan validado.
