# Esquema de comunicaciones — MEOWGUARD

## 1. Comunicación MQTT

MEOWGUARD utiliza un broker MQTT local integrado en el ESP32, que permite recibir comandos y publicar información del estado del vehículo.

**Configuración del broker:**

- Dirección IP: 192.168.4.1
- Puerto: 1883
- Protocolo: MQTT 3.1.1
- QoS: 0
- Aplicación cliente: MQTT Dash

### Tópicos MQTT

| Tópico | Dirección | Función |
|---|---|---|
| `meowguard/705e4af9/cmd` | Cliente → ESP32 | Enviar comandos de movimiento |
| `meowguard/705e4af9/power/set` | Cliente → ESP32 | Establecer potencia |
| `meowguard/705e4af9/status` | ESP32 → Cliente | Publicar estado general |
| `meowguard/705e4af9/power` | ESP32 → Cliente | Informar potencia actual |
| `meowguard/705e4af9/front` | ESP32 → Cliente | Publicar distancia frontal |
| `meowguard/705e4af9/battery` | ESP32 → Cliente | Publicar voltaje de batería |

## 2. Comunicación con Firebase

El sistema utiliza Firebase Realtime Database mediante solicitudes HTTPS REST.

La base de datos almacena información de los sensores y permite recibir órdenes para controlar los motores.

### Estructura de la base de datos

- `sensores.json`: almacena la telemetría del vehículo.
- `actuadores/motores.json`: almacena las órdenes de movimiento.

### Datos de sensores

La información disponible incluye:

- Distancia del sensor ultrasónico.
- Estado de lectura del sensor.
- Voltaje y estado de la batería.
- Modo de funcionamiento.
- Potencia del vehículo.
- Estado de los motores.

### Órdenes de movimiento

Las órdenes aceptadas incluyen:

- adelante
- atras
- izquierda
- derecha
- detenido
- manual
- automatico

También se puede enviar la potencia y un identificador para distinguir órdenes nuevas.

## 3. Seguridad

La comunicación con Firebase utiliza HTTPS y verificación de certificados TLS.

El acceso a la base de datos está controlado mediante las reglas de seguridad configuradas en Firebase Realtime Database.

No se deben almacenar contraseñas ni tokens privados en este archivo ni publicarlos en el repositorio.

## 4. Consideraciones

MQTT funciona dentro de la red local del ESP32, mientras que Firebase requiere conexión Wi-Fi con acceso a Internet.

Ambos mecanismos permiten enviar órdenes y consultar información del vehículo, pero trabajan mediante protocolos y conexiones independientes.
