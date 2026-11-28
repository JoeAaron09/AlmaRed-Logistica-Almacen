# AlmaRed — Sistema de Logística de Almacén

**Universidad Tecnológica de Panamá · Redes de Computadoras (8410)**  
**Proyecto semestral

Joseph Guerra

Carlos Concepción

Samuel Ojo

Javier Forchiney

Pablo Pimentel

Aplicación web funcional para productos, entradas, salidas, existencias, reportes y alertas de stock mínimo. Se implementa con servicios independientes en Docker y un diseño de red basado en el Avance N.º 1 (`192.168.50.0/24`).

## Funcionalidades

- Inicio y cierre de sesión de administrador, con contraseña generada localmente.
- Alta y edición de productos, SKU único, precios, stock mínimo.
- Entradas y salidas con transacciones, bloqueo de fila y rechazo de stock negativo.
- Historial de movimientos y panel de indicadores.
- Alertas cuando `cantidad <= stock_minimo`.
- Dos contenedores frontend y dos backend; proxy Nginx y DNS interno de Docker.
- Redes de usuarios/almacén, administración, servidores y tres redes internas nuevas (frontend/backend/datos).
- MySQL persistente y sin puerto publicado.
- Bastión SSH dual-homed y servidor interno de prueba, autenticación por claves.
- tcpdump mediante contenedor de diagnóstico temporal.
- Secretos generados fuera de Git y certificados TLS locales (autofirmados).

## Requisitos

- Windows con WSL2 (Ubuntu) y Docker Desktop (backend WSL2), **o** Linux con Docker Engine + Docker Compose v2.
- En WSL: `python3`, `ssh-keygen`, `openssl`, `curl` y Bash. Si faltan: `sudo apt update && sudo apt install -y python3 openssh-client openssl curl`.
- Docker Desktop iniciado y accesible desde WSL. Verificar `docker compose version`.
- Puertos locales libres **8080**, **8443**, **2222**.

> **Aviso:** este laboratorio emplea subredes Docker `192.168.50.0/24` para concordar con el Avance 1. Si esa red ya se utiliza en tu Wi-Fi, VPN o Docker, habrá conflicto de rutas. En ese caso se debe adaptar el direccionamiento Docker y documentar el cambio. Los equipos virtuales de Packet Tracer no se conectan directamente a los contenedores.

## 1. Despliegue desde cero

En el terminal de Ubuntu (WSL), dentro de la carpeta del proyecto:

```bash
chmod +x scripts/*.sh backend/start.sh infra/ssh/entrypoint.sh
./scripts/setup.sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

El script crea los archivos secretos, una clave SSH y un certificado HTTPS local **sin incluirlos en el repositorio**. No distribuyas la carpeta `.secrets`.

### URLs y credenciales locales

- Web: <http://localhost:8080>
- Web con TLS local: <https://localhost:8443> (el navegador advertirá que el certificado autofirmado no es de una CA de confianza).
- API salud: <http://localhost:8080/api/health>
- Usuario web: `admin`
- Contraseña generada: `cat .secrets/admin_password`
- SSH bastión: `127.0.0.1:2222` (solo escucha en localhost).

**Nota:** `SESSION_COOKIE_SECURE=false` está fijado exclusivamente para que el laboratorio funcione también por HTTP localhost. Para uso real externo se debe emplear HTTPS confiable, restringir el acceso web y cambiar esa variable a `true`.

## 2. Prueba funcional (interfaz)

1. Inicia sesión con la contraseña local.
2. En *Productos*, crea un producto (p. ej. `ALM-004`, `Cajas pequeñas`, cantidad `10`, mínimo `5`).
3. En *Movimientos*, registra una entrada de `4` unidades; debe quedar en `14`.
4. Registra una salida de `11`; debe quedar en `3`.
5. En *Alertas*, aparece el producto porque `3 <= 5`.
6. Intenta sacar `10` unidades: debe rechazarse con un error de inventario insuficiente.

Pruebas automáticas de integración (agregan un producto de prueba, no se ejecutan al iniciar):

```bash
python3 scripts/smoke_test.py
```

## 3. Comprobar redes, DNS y réplicas

```bash
./scripts/check.sh
docker compose ps
docker compose exec -T backend getent hosts db
docker compose exec -T bastion getent hosts ops-server
docker network inspect logistica-almacen_datos
```

Las redes Docker y las IP de los contenedores se asignan automáticamente dentro de cada subred. El DNS embebido de Docker permite resolver los servicios por sus nombres `frontend`, `backend` y `db`.

Comprobar las réplicas:

```bash
docker compose ps frontend backend
for i in $(seq 1 12); do curl -s http://localhost:8080/api/health; echo; done
```

En respuestas consecutivas `instancia` puede mostrar los identificadores de diferentes réplicas. En el informe, comprobar también el número de contenedores con `docker compose ps`.

## 4. SSH y servidor bastión

El contenedor `bastion` tiene **dos interfaces de red**: `administracion (192.168.50.32/28)` y `servidores (192.168.50.48/29)`. El servidor de prueba `ops-server` solamente se conecta a `servidores` y **no publica SSH al host**.

Desde WSL Ubuntu:

```bash
ssh -F .secrets/ssh/config almacen-bastion
```

Ya dentro del bastión, escribe `exit`. Para acceder directamente al destino *a través* del bastión (ProxyJump):

```bash
ssh -F .secrets/ssh/config almacen-interno
```

Al entrar, ejecutar `hostname` y `ip addr` para demostrar el servidor interno. En ambas conexiones puede aparecer la pregunta de verificación de huella de host la primera vez, pero **no se solicita la contraseña de cuenta SSH**. El archivo de claves privadas permanece en el WSL del estudiante.

Comprobación de aislamiento: el siguiente comando debe dar error porque `ops-server` no tiene puerto publicado:

```bash
docker compose port ops-server 22
```

Para evidenciar las dos interfaces:

```bash
docker inspect "$(docker compose ps -q bastion)" --format '{{range $name,$net := .NetworkSettings.Networks}}{{$name}} -> {{$net.IPAddress}}{{println}}{{end}}'
```

> Este bastión controla el **acceso de administración SSH** a un servidor interno de laboratorio. No actúa como cortafuegos global de todos los contenedores. Las redes Docker y la ausencia de publicación directa protegen los servicios internos. Para producción hacen falta políticas de firewall, auditoría y gestión corporativa de claves.

## 5. tcpdump y monitoreo

Terminal A:

```bash
./scripts/monitor.sh
```

Terminal B: desde el navegador realiza una entrada o salida de productos. En la terminal A deben aparecer paquetes TCP del puerto `3306` entre backend y MySQL. Detén con **Ctrl+C**. Se utiliza `nicolaka/netshoot` como contenedor efímero con permisos de captura, sin instalar tcpdump en el backend de producción.

La imagen de diagnóstico se obtiene de Docker Hub y no requiere exponer la base de datos.

## 6. Detener y reiniciar

```bash
docker compose down              # conserva volumen MySQL
docker compose up -d            # restaura servicios con datos anteriores
docker compose down -v           # BORRA el contenido de MySQL y las claves host persistidas
```

Si se cambia manualmente `.secrets/mysql_app_password` o la contraseña root luego de que MySQL inicializó su volumen, el servidor **no cambia automáticamente su usuario**. No regeneres secretos durante un proyecto con datos ya cargados.

## 7. Estructura

```text
compose.yaml             Orquestación, redes, réplicas, secretos
backend/                 API Flask, autenticación, inventario
frontend/                HTML, CSS, JS y Nginx de interfaz
db/init.sql              Tablas, relaciones y productos semilla
infra/nginx/             Proxy inverso y TLS
infra/ssh/               Imagen OpenSSH para bastión y destino
scripts/                 Preparación, pruebas, monitoreo
docs/                    Arquitectura, Packet Tracer, avance, entregables
.secrets/                Generado localmente, NO subir a Git
```

## 8. Pendientes antes de exposición pública real

Este repositorio es un **laboratorio académico**, no un producto endurecido para producción: falta incorporar HTTPS con certificado válido, proxy perimetral, medidas anti-fuerza-bruta, cuentas por usuario y roles, protección CSRF adicional, backups automáticos, rotación de secretos, métricas centralizadas y monitoreo continuo. Los secretos de Compose basados en archivo **no están cifrados en reposo por sí solos**. Ningún servicio de datos publica puertos al host.

## 9. Documentación para el docente

- [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md): redes, servicios, decisiones, puertos y flujos.
- [`docs/PACKET_TRACER.md`](docs/PACKET_TRACER.md): conexión con el avance 1 y comandos de R1.
- [`docs/EVIDENCIAS.md`](docs/EVIDENCIAS.md): capturas definitivas con lugar específico en el informe.
- [`docs/PRESENTACION.md`](docs/PRESENTACION.md): guion de exposición y demo.

**No se incluye un `.pkt` original**, porque Packet Tracer utiliza un formato propietario y solo contamos con las capturas del Avance 1. Se debe usar el archivo creado por el equipo e introducir las ampliaciones documentadas.
