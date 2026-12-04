# Cliente Android

Aplicación nativa en Kotlin y Jetpack Compose. Usa las cuentas del backend existente.

- Estudiante: catálogo de materiales y consulta de sus préstamos activos/finalizados.
- Administrador: altas y edición de materiales, grupos y estudiantes; registro de préstamos y devoluciones; creación, edición, eliminación y asignación de materiales de cajones.
- Sesión cifrada con Android Keystore, validada al abrir la app. Un 401 elimina la sesión; un fallo de red permite reintentar. El cierre de sesión es local porque la API no expone logout.

## Ejecutar

Abre esta carpeta en Android Studio y sincroniza Gradle. Se requieren el SDK Android 37, JDK 25 (según la configuración existente del proyecto) y acceso a los repositorios de dependencias.

Para el emulador, ejecuta la API en el equipo en el puerto 5189. La URL predeterminada es `http://10.0.2.2:5189/`.

```bash
./gradlew :app:assembleDebug :app:testDebugUnitTest
```

APK: `app/build/outputs/apk/debug/app-debug.apk`.

Para un teléfono físico en la misma red, publica el backend en una interfaz accesible (`dotnet run --urls http://0.0.0.0:5189`) y compila con la IP de tu computadora:

```bash
./gradlew :app:assembleDebug -PapiBaseUrl=http://192.168.1.100:5189/
```

La URL debe terminar en `/`. Las compilaciones release requieren una URL HTTPS mediante `-PapiBaseUrl=https://tu-servidor/`; HTTP solo está habilitado en debug. No incluyas credenciales en la URL.

## Verificación manual

1. Iniciar sesión con una cuenta de cada rol; rotar el dispositivo y volver a abrir la aplicación.
2. Estudiante: revisar materiales, paginación y filtros de préstamos. Confirmar que solo aparecen sus préstamos y no hay botones de administración.
3. Administrador: crear/editar grupos, materiales y estudiantes, incluyendo selección de grupo. La API exige NIP de cuatro caracteres entre 1-9/A-D; su actualización actual no modifica el NIP almacenado.
4. Registrar préstamo seleccionando material y estudiante; intentar prestar de nuevo el mismo material y comprobar el error. Confirmar devolución y filtros de historial.
5. Crear/editar un cajón, agregar/retirar materiales y eliminarlo con confirmación.
6. Desconectar la red: comprobar reintento y conservación del formulario. Comprobar cierre de sesión y un token expirado.

Las pruebas unitarias cubren permisos de módulos, validaciones, paginación, serialización de solicitudes, token Bearer y errores de API. La integración completa requiere un backend, PostgreSQL y cuentas existentes; no se generan cuentas ni datos de prueba automáticamente.

## Validación realizada en este entorno

- Compilación del backend: correcta, cero errores (advertencias existentes de Mapperly y nulabilidad).
- Comprobación adicional de tipos Kotlin con dependencias locales: correcta. No sustituye la compilación Android con el plugin Compose.
- Cuatro pruebas unitarias de permisos, validación de campos y errores de conexión: correctas, ejecutadas con Kotlin/JUnit locales.
- Gradle/APK y pruebas de contratos e instrumentadas: pendientes. El entorno restringe la caché global y la comunicación interna de Gradle (`Could not determine a usable wildcard IP`). Ejecutar los comandos anteriores desde Android Studio o una terminal con acceso normal.
- Prueba completa con cuentas reales: pendiente de backend y base de datos disponibles.

Se corrigió en el backend la transferencia del NIP recibido al servicio de creación de estudiantes, antes de generar su hash. No requiere migración.
