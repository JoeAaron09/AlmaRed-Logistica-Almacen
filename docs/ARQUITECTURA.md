# Documento técnico — Arquitectura de AlmaRed

## 1. Contexto y alcance

Tema: **Logística de almacén**. El sistema registra productos, entradas, salidas, precios, existencias y alertas de stock mínimo. Está compuesto por frontend, API y MySQL en servicios Docker distintos, orquestados mediante Docker Compose, además de proxy de entrada, bastión SSH y servidor interno de demostración.

La arquitectura amplía sin eliminar el direccionamiento VLSM del **Avance N.º 1**. El diagrama de Packet Tracer representa la red simulada. Docker reproduce la segmentación en bridges de Linux; **no existe una conexión física automática entre ambos**.

## 2. Esquema lógico

```mermaid
flowchart TB
    U[Usuarios del almacén / navegador] -->|HTTP 8080 o HTTPS 8443 en localhost| G[Gateway Nginx]
    G -->|Nginx /| F1[Frontend réplica 1]
    G -->|Nginx /| F2[Frontend réplica 2]
    G -->|/api| B1[API réplica 1]
    G -->|/api| B2[API réplica 2]
    B1 -->|MySQL TCP 3306| DB[(MySQL persistente)]
    B2 -->|MySQL TCP 3306| DB
    A[Administrador en WSL] -->|SSH 2222 con llave| J[Bastión]
    J -->|SSH TCP 22| M[Servidor interno ops-server]
    T[tcpdump diagnóstico] -.observa tráfico desde el espacio de red de la API.-> DB
```

El frontend no habla directamente con la base de datos. El navegador utiliza el Gateway para hacer llamadas `/api`; las peticiones HTTP de API son balanceadas entre dos réplicas sin estado. Ambas comparten la misma base de datos y el mismo secreto de firma de sesión.

## 3. VLSM original y ampliación para contenedores

Red base: `192.168.50.0/24` (RFC 1918).

| Segmento | Red/CIDR | IP utilizables | Broadcast | Gateway | Propósito |
|---|---|---|---|---|---|
| Almacén (original) | 192.168.50.0/27 | .1–.30 | .31 | .1 | Acceso a la aplicación / gateway |
| Administración y gestión (original) | 192.168.50.32/28 | .33–.46 | .47 | .33 | Acceso administrativo al bastión |
| Servidores (original) | 192.168.50.48/29 | .49–.54 | .55 | .49 | Bastión (segunda interfaz) y servidor interno de demostración |
| Frontend (ampliación) | 192.168.50.64/27 | .65–.94 | .95 | .65 | 2+ instancias frontend y gateway |
| Backend (ampliación) | 192.168.50.96/27 | .97–.126 | .127 | .97 | 2+ instancias API y gateway |
| Datos (ampliación) | 192.168.50.128/28 | .129–.142 | .143 | .129 | MySQL y API; sin acceso público |

Los rangos `.56–.63` y `.144–.255` permanecen sin asignar. Las direcciones `.50` y `.51` eran servidores **simulados** en el Avance 1 y no se asignan de manera fija a MySQL o a la API en Compose: el sistema utiliza DNS de servicios.

**Limitación importante:** cada red Docker bridge usa una IP de gateway y asigna IP adicionales a interfaces de contenedores. Una red de solo `/29` admite pocas interfaces y no es apropiada para colocar en ella todas las réplicas de frontend, backend y DB. Por ello se añadieron tres redes nuevas, utilizando el rango libre de la /24. En Packet Tracer se deben dibujar como extensión lógica, no como si los contenedores fueran PCs del simulador.

**Conflictos potenciales:** si otro dispositivo o la LAN real utiliza `192.168.50.0/24`, se debe modificar el subnetting del laboratorio Docker antes de iniciar y registrar las divergencias respecto al dibujo original. Docker bridge no equivale a un switch físico de Packet Tracer.

## 4. Matriz de conexión entre servicios

| Servicio | Almacén | Admin | Servidores | Frontend | Backend | Datos |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Gateway Nginx | ✓ | — | — | ✓ | ✓ | — |
| Frontend ×2 | — | — | — | ✓ | — | — |
| Backend ×2 | — | — | — | — | ✓ | ✓ |
| MySQL | — | — | — | — | — | ✓ |
| Bastión | — | ✓ | ✓ | — | — | — |
| ops-server | — | — | ✓ | — | — | — |

Todas las redes nuevas y `servidores` son `internal: true`, de modo que las interfaces de contenedores no disponen de salida directa a redes externas por esas redes. El gateway es el único acceso web publicado. La red de administración se utiliza como primera interfaz del bastión; su puerto 22 se mapea exclusivamente a `127.0.0.1:2222` del host. Es una simulación local de acceso administrativo restringido.

## 5. Tabla de puertos

| Puerto del host | Puerto contenedor | Servicio | Alcance |
|---|---|---|---|
| 127.0.0.1:8080 TCP | 80 TCP | Gateway web | Solo equipo anfitrión, laboratorio HTTP |
| 127.0.0.1:8443 TCP | 443 TCP | Gateway web | Solo equipo anfitrión, HTTPS con certificado local |
| 127.0.0.1:2222 TCP | 22 TCP | Bastión | Solo equipo anfitrión, SSH por llave |
| No publicado | 80 TCP | Frontends ×2 | Red frontend |
| No publicado | 8000 TCP | Backends ×2 | Red backend |
| No publicado | 3306 TCP | MySQL | Red de datos interna |
| No publicado | 22 TCP | ops-server | Red original servidores, solo por bastión |

El primer avance preveía 80 / 443 para inventario y 3306 privado para BD. Esta implementación usa puertos **8080 y 8443 en localhost** para evitar conflictos con servicios del equipo y permitir la demo. El destino de Nginx sigue escuchando en 80 y 443 dentro del contenedor. En producción habría que publicar 443 con certificado válido y una política perimetral adecuada.

## 6. Justificación de seguridad

- Credenciales de MySQL, contraseña web y clave de firma Flask se generan en `.secrets/`; Git las ignora.
- Compose monta los valores solo en los contenedores que los requieren mediante `/run/secrets/`. El archivo fuente del host no está cifrado automáticamente: requiere protección del sistema anfitrión.
- Login con hash de contraseña (Werkzeug) y cookie HTTPOnly, SameSite=Lax. La firma de sesión es compartida entre ambas réplicas.
- Operaciones SQL parametrizadas, validación del cuerpo JSON y actualización transaccional con bloqueo de fila (`FOR UPDATE`) para evitar stock negativo bajo concurrencia.
- MySQL no tiene `ports` y solo comparte la red `datos` con la API.
- `ops-server` carece de publicación SSH directa. El bastión posee dos conexiones Docker y su servidor SSH no admite contraseñas ni root.
- El bastión restringe el reenvío SSH hacia el destino `ops-server:22`. Para aislar otros equipos reales debe añadirse firewall y una política de acceso más profunda.
- La demo utiliza certificados autofirmados y HTTP local. **No debe publicarse este proyecto tal cual en Internet**.

## 7. Funcionamiento de réplicas y balanceo

Compose define `scale: 2` para `frontend` y `backend`. Nginx tiene un `resolver 127.0.0.11`, el DNS integrado de Docker, y resuelve dinámicamente los nombres de servicio. Se puede comprobar con `docker compose ps` y múltiples peticiones a `/api/health` (retorna el hostname de la instancia procesadora).

No se usa Swarm. El requisito original permite Docker Compose. No se garantiza alta disponibilidad ante caída del host: todas las réplicas comparten el mismo Docker Engine y la misma MySQL.

## 8. Flujo técnico del negocio

1. El usuario se autentica en `POST /api/auth/login`.
2. El navegador obtiene la lista mediante `GET /api/products`.
3. Registra una entrada/salida en `POST /api/movements`.
4. La API abre una transacción MySQL, bloquea el producto, valida el saldo, actualiza cantidades y registra el movimiento.
5. `GET /api/reports/summary` y `/low-stock` reflejan el inventario actualizado.
6. En una terminal separada, tcpdump observa el tráfico TCP hacia el puerto MySQL 3306.

## 9. Consideraciones y limitaciones

- El diseño inicial tenía tres segmentos organizativos; los tres segmentos extra aportan separación por capas exigida por el enunciado final.
- El flujo SSH está implementado mediante un destino administrativo de prueba. No se instala SSH dentro de MySQL ni de las réplicas web.
- El proyecto es desplegable en Docker Desktop/WSL, pero su ejecución real depende del computador del equipo. No se dispone de verificación de ejecución Docker en este entorno de generación.
- Un sistema de producción requiere HTTPS con CA válida, control de roles, registro de auditoría, copias de seguridad, medidas CSRF y protección contra fuerza bruta.
