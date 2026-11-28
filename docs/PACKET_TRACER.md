# Integración con Cisco Packet Tracer — Avance N.º 1

## 1. Qué conservar del equipo

La topología entregada muestra un router R1 con enlaces a `SW-Almacen`, `SW-Admin` y `SW-Servidores`. En Almacén están PC0, PC1 y PC2; en Administración PC3, PC4 y SW-Gestion; en Servidores SRV-Inventario y SRV-BD-Reportes. Este archivo explica cómo mantenerla funcionando.

**No se incluye un archivo `.pkt`** porque solo se dispone de capturas. Abrir el proyecto original en Packet Tracer y trabajar sobre él, sin reconstruir innecesariamente todo el diagrama.

## 2. Direcciones ya documentadas

| Equipo | IP | Máscara | Gateway |
|---|---|---|---|
| R1 G0/0 | 192.168.50.1 | 255.255.255.224 | — |
| R1 G0/1 | 192.168.50.33 | 255.255.255.240 | — |
| R1 G0/2 | 192.168.50.49 | 255.255.255.248 | — |
| PC0 | 192.168.50.2 | 255.255.255.224 | 192.168.50.1 |
| PC1 | 192.168.50.3 | 255.255.255.224 | 192.168.50.1 |
| PC2 | 192.168.50.4 | 255.255.255.224 | 192.168.50.1 |
| PC3 | 192.168.50.34 | 255.255.255.240 | 192.168.50.33 |
| PC4 | 192.168.50.35 | 255.255.255.240 | 192.168.50.33 |
| SW-Gestion (administración) | 192.168.50.36 | 255.255.255.240 | 192.168.50.33 |
| SRV-Inventario | 192.168.50.50 | 255.255.255.248 | 192.168.50.49 |
| SRV-BD-Reportes | 192.168.50.51 | 255.255.255.248 | 192.168.50.49 |

**Nota:** verifica físicamente las etiquetas de interfaces de tu modelo de router. Un 2911 puede contar con tres interfaces GigabitEthernet; otros modelos tienen nombres distintos o menos interfaces. Adapta solo los nombres si el modelo es diferente.

## 3. Configuración base del router R1

Ingresar a la CLI del router; **verificar antes que los puertos coincidan con los cables**:

```text
enable
configure terminal
hostname R1
interface gigabitEthernet0/0
 description SUBRED_ALMACEN
 ip address 192.168.50.1 255.255.255.224
 no shutdown
exit
interface gigabitEthernet0/1
 description SUBRED_ADMINISTRACION
 ip address 192.168.50.33 255.255.255.240
 no shutdown
exit
interface gigabitEthernet0/2
 description SUBRED_SERVIDORES
 ip address 192.168.50.49 255.255.255.248
 no shutdown
exit
end
copy running-config startup-config
```

## 4. Pruebas de comunicación sugeridas

En `PC0` > `Desktop` > `Command Prompt`:

```text
ping 192.168.50.1
ping 192.168.50.34
ping 192.168.50.50
```

En `PC3`:

```text
ping 192.168.50.33
ping 192.168.50.50
```

En R1:

```text
show ip interface brief
show ip route
```

Los `ping` deberían funcionar si los enlaces, gateways y dispositivos finales están correctamente configurados. Las primeras solicitudes pueden perderse por ARP; repetir para confirmar.

## 5. Seguridad que se puede simular en Packet Tracer

La ACL siguiente es **opcional** y no reemplaza al bastión real Docker. Restringe el acceso directo desde Almacén hacia la IP simulada de la base de datos, permitiendo la consulta web al servidor de inventario.

```text
enable
configure terminal
ip access-list extended ALMACEN-ACCESO
 permit tcp 192.168.50.0 0.0.0.31 host 192.168.50.50 eq 80
 permit tcp 192.168.50.0 0.0.0.31 host 192.168.50.50 eq 443
 deny ip 192.168.50.0 0.0.0.31 192.168.50.48 0.0.0.7
 permit ip any any
exit
interface gigabitEthernet0/0
 ip access-group ALMACEN-ACCESO in
end
copy running-config startup-config
```

Con esta ACL, un `ping` desde PC0 a 192.168.50.50 dejará de funcionar, porque solo se permite tráfico TCP 80/443 hacia SRV-Inventario. Se debe probar HTTP en su lugar; no tratar ese ping fallido como una avería. Para las pruebas iniciales de conectividad, **no aplicar la ACL todavía**. Aplicarla después si desean incorporar una demostración de control de acceso.

## 6. Cómo representar la implementación real

- Packet Tracer: la red `192.168.50.0/24` y sus tres subredes, router, PCs, switches y servidores **simulados**.
- Docker: tres redes originales (`almacen`, `administracion`, `servidores`) más redes `frontend_net`, `backend_net` y `datos` sobre el espacio libre de la /24, con contenedores reales.
- Agregar un diagrama anexo (se puede usar Mermaid o draw.io) que muestre Gateway, 2 frontend, 2 backend, MySQL, Bastión y ops-server.
- Los `ping` y simulaciones de Packet Tracer **no son tráfico real de los contenedores Docker**. No afirmar que tcpdump captura paquetes de Packet Tracer.

## 7. Capturas definitivas de Packet Tracer

1. Topología general con R1, tres switches principales y todos los equipos.
2. `show ip interface brief` con las tres interfaces en `up/up`.
3. Ping PC0 → PC3, PC0 → SRV-Inventario; si se aplica ACL, capturar aparte el rechazo de acceso a la BD.

Las capturas de Docker, SSH y tcpdump deben obtenerse por separado desde WSL/Docker Desktop.
