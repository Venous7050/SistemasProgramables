# Materiales y estimación de costos

**Fecha de consulta de precios: 1 de diciembre de 2026.** Los importes son referencias publicadas por tiendas mexicanas y pueden cambiar; no incluyen envío salvo que la tienda lo indique. La mayor parte del material ya pertenecía al equipo, por lo que esta estimación representa un costo de reposición aproximado y no el gasto efectivamente realizado. La base para ESP32 sí se registra con el costo real indicado por el equipo.

| Material | Cantidad | Precio de referencia (MXN) | Nota / fuente consultada |
|---|---:|---:|---|
| ESP32 DevKit (controlador principal) | 1 | $135 | [Sieeg, ESP32 DevKit V1](https://sieeg.com.mx/producto/esp32-devkit-v1-de-30-pines-con-usb-c/) |
| ESP32-WROVER-CAM | 1 | $579 | [Walmart, placa Freenove ESP32-WROVER CAM](https://www.walmart.com.mx/ip/placa-de-desarrollo-freenove-esp32-wrover-cam-con-conexion-inalambrica/00046519538095) |
| Sensor DHT11 | 1 | $46 | [AG Electrónica, DHT11](https://agelectronica.com/detalle?busca=DHT+11) |
| Sensor ultrasónico HC-SR04 | 1 | $45 | [Tienda de Electrónica MX, HC-SR04](https://www.tiendadeelectronica.mx/catalogo/?categoria=ultrasonicos) |
| Fotorresistencia LDR 5 mm | 1 | $3 | [Rantec, LDR 5 mm](https://rantec.mx/tienda/fotorresistencia-ldr-5mm-sensor-de-luz-5516/) |
| Teclado matricial 4×4 | 1 | $29 | [Steren, teclado 4×4](https://www.steren.com.mx/teclado-numerico-matricial-4-x-4.html) |
| Buzzer activo 3.3–5 V | 1 | $9 | [AG Electrónica, buzzer activo](https://agelectronica.com/detalle?busca=OKY0151-5V) |
| Módulo relevador, control 5 V y contactos aptos para 120 V CA | 1 | $21 | [Sieeg, módulo de relevador 5 V / 10 A](https://sieeg.com.mx/producto/modulo-rele-1-canal-a-5v-10a-low-level-relay/). La publicación indica contactos de hasta 250 V CA; se documenta el uso previsto a 120 V CA. |
| Solenoide/cerradura de 12 V | 1 | $189 | [Electrónica Cidea, cerradura solenoide 12 V](https://electronicacidea.com.mx/ESOL-12V?language=es-mx&route=product%2Fproduct) |
| Locker de madera y mecanismo de enganche | 1 | Sin cotización comparable | Es una estructura del prototipo; dimensiones y fabricación no están especificadas para comparar con un mueble comercial. |
| Cargador/fuente de 12 V, 3 A | 1 | $185 | [Orgontec, eliminador 12 V 3 A](https://orgontec.mx/product-page/eliminador-12v-3-5a) |
| Cargador USB de 5 V, 2 A | 1 | $80 | [CiberModa, cargador USB 5 V 2 A](https://cibermoda.mx/tienda/cubo-de-carga-5v-2a-usb) |
| Cable sencillo para electrónica, calibre 22 AWG | 5 m | $20 | Estimado a $4 por metro: [MV Electrónica, cable estañado 22 AWG por metro](https://www.mvelectronica.com/producto/metro-de-cable-estanado-calibre-22-awg-blanco). |
| Base para ESP32 | 1 | $50 | Costo real proporcionado por el equipo. |

El subtotal de los materiales con precio asignado es **$1,391 MXN**. No incluye el locker de madera y mecanismo porque no se cuenta con especificación ni cotización comparable. En el relevador, “120 V” se refiere a la tensión que soportan/conmutan sus contactos; el pin GPIO no debe conectarse a 120 V. Para mantener el firmware actual, se requiere módulo con entrada de control de 5 V y aislamiento/etapa de potencia adecuada. En la integración documentada, los contactos se usan para conmutar la carga de 12 V del solenoide.

