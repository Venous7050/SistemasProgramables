# Eventos recientes y permisos del administrador

Validación del 1 de noviembre de 2026. Se consultó únicamente la configuración de la cuenta del propietario en Auth y RTDB, sin modificarla: cuenta habilitada, perfil activo con rol `admin`, claims administrativos/lectura/actividad verdaderos, seis permisos explícitos verdaderos y versiones de sesión coincidentes. La marca de migración de vistas no existe todavía.

El error mostrado por “Eventos recientes” procedía de la consulta adicional de fotografías. El historial, GPS e IA ya permitían lectura del contrato legado al administrador vigente mientras se preparaban las vistas; fotografías no tenía esa compatibilidad. Su rechazo se propagaba al bloque completo como una supuesta pérdida de permisos.

`useRealtimeResource.ts` conserva ahora esa compatibilidad también para metadatos de fotografías, exclusivamente para administradores verificados y con consultas acotadas. Los lectores con permiso individual siguen usando sus vistas separadas; el modo obligatorio `projections` no usa el contrato legado. Un índice todavía sin preparar se representa como configuración pendiente, sin atribuirlo a una pérdida de privilegios administrativos.

Pruebas nuevas: cinco casos del hook para reproducir la denegación inicial, conservar eventos/fotos, evitar acceso legado de lectores, respetar revocación/modo de vistas y diferenciar configuración pendiente. Se añade también una prueba de Auth que comprueba que el administrador vigente hereda los seis permisos y que una cuenta inactiva no los conserva.

Antes del cambio fallaban las dos pruebas que reproducían el problema. Después: 8 pruebas de historial/sesión aprobadas; suite completa con 62 aprobadas y 12 de reglas omitidas por no tener emuladores activos. TypeScript, ESLint y build aprobados.

No se cambiaron roles, claims, perfiles, reglas desplegadas, cuentas productivas ni Bridge. No se asignaron privilegios desde el frontend. La migración de vistas y los servicios de backend pendientes conservan sus condiciones de la matriz A01–A30.
