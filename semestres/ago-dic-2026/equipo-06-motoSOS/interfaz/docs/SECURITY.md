# Modelo de seguridad

## Fronteras de confianza

Las correcciones propuestas y probadas localmente están en [la matriz A01–A30](../README.md). Su cierre productivo requiere aplicar reglas/backend/vistas; no se ha desplegado esta transición.

1. El navegador no es confiable para asignar roles, crear usuarios, publicar órdenes MQTT, escribir solicitudes de comandos ni auditoría. Solicita admisión a un backend.
2. El núcleo común HTTP/callable valida Auth actual, perfil, rol, claims, versión de sesión, permisos y entrada antes de usar Admin SDK. La cuota transaccional y el TTL se aplican antes de encolar.
3. `MotoSOS_Bridge` usa Admin SDK en un entorno privado y omite reglas RTDB. Sus credenciales no pertenecen a este repositorio.
4. Realtime Database y Storage niegan por defecto a clientes.
5. El consumidor Python valida nuevamente Auth, perfil, permisos y vigencia antes de publicar. Confirma recepción del broker, no ejecución física. Puede conservar RTDB con backend HTTP propio o callable; no hay bypass de admisión en el cliente.
6. Las vistas separan GPS, telemetría, emergencias, IA y fotos. Las evidencias se entregan por gateway con comprobación de permisos actual y sin caché; las reglas propuestas deniegan descarga directa del bucket.

## Controles implementados

- Custom Claims para privilegios principales.
- Perfil RTDB activo y permisos explícitos como comprobación adicional.
- Revocación de refresh tokens al cambiar acceso.
- Rate limiting persistente por UID y operación.
- Idempotencia de comandos con UUID.
- Auditoría backend sin contraseñas ni tokens.
- Evidencias leídas como blobs temporales, sin caché PWA persistente.
- Errores comprensibles en cliente y detalles reducidos en auditoría.

## Antes de producción

- Activar `enforceAppCheck` después de registrar y probar App Check.
- Probar reglas en Emulator Suite y revisar el efecto sobre el bridge.
- Restringir dominios y APIs de la configuración web Firebase.
- Adoptar broker MQTT privado con TLS y autenticación por dispositivo.
- Definir retención y acceso para fotografías, coordenadas y perfiles.
- Configurar alertas de presupuesto y observabilidad de Functions.
- Rotar cualquier secreto que haya sido expuesto previamente.
