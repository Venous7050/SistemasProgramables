// ==============================================================
// MasaViva - Cámara (ESP32-CAM o ESP32-S3 CAM)
// Toma fotos del frasco y las manda por MQTT a la página web
// Librería extra: PubSubClient (de Nick O'Leary)
// ==============================================================

// ---------- ELIGE TU PLACA (deja solo UNA línea sin //) ----------
// #define CAMARA_AI_THINKER     // ESP32-CAM normal (placa "AI Thinker ESP32-CAM")
#define CAMARA_ESP32S3_CAM       // ESP32-S3 CAM tipo Freenove / N16R8 (placa "ESP32S3 Dev Module")
// #define CAMARA_XIAO_S3        // Seeed XIAO ESP32S3 Sense (placa "XIAO_ESP32S3")
#include "esp_camera.h"
#include "esp_log.h"
#include "esp_heap_caps.h"
#include <WiFi.h>
#include <PubSubClient.h>

// ---------- Wi-Fi (el mismo hotspot que el ESP32 principal) ----------
const char* WIFI_SSID = "Mateo:)";
const char* WIFI_PASS = "123456788";

// ---------- MQTT (el mismo bróker que el ESP32 principal) ----------
const char* MQTT_BROKER = "test.mosquitto.org";
const int   MQTT_PORT   = 1883;

const char* TOPIC_FOTO       = "masaviva/camara/foto";    // aquí se manda la foto (JPEG)
const char* TOPIC_TOMAR      = "masaviva/camara/tomar";   // la web pide foto: "foto" o "flash"
const char* TOPIC_CAM_ESTADO = "masaviva/camara/estado";  // avisos de la cámara

const unsigned long INTERVALO_FOTO_MS = 15000;  // foto automática cada 15 seg

// ---------- Pines de la cámara según la placa ----------
#if defined(CAMARA_AI_THINKER)
  #define FLASH_LED       4   // el LED blanco grande de la ESP32-CAM
  #define PWDN_GPIO_NUM  32
  #define RESET_GPIO_NUM -1
  #define XCLK_GPIO_NUM   0
  #define SIOD_GPIO_NUM  26
  #define SIOC_GPIO_NUM  27
  #define Y9_GPIO_NUM    35
  #define Y8_GPIO_NUM    34
  #define Y7_GPIO_NUM    39
  #define Y6_GPIO_NUM    36
  #define Y5_GPIO_NUM    21
  #define Y4_GPIO_NUM    19
  #define Y3_GPIO_NUM    18
  #define Y2_GPIO_NUM     5
  #define VSYNC_GPIO_NUM 25
  #define HREF_GPIO_NUM  23
  #define PCLK_GPIO_NUM  22

#elif defined(CAMARA_ESP32S3_CAM)
  #define FLASH_LED      -1   // esta placa no trae flash
  #define PWDN_GPIO_NUM  -1
  #define RESET_GPIO_NUM -1
  #define XCLK_GPIO_NUM  15
  #define SIOD_GPIO_NUM   4
  #define SIOC_GPIO_NUM   5
  #define Y9_GPIO_NUM    16
  #define Y8_GPIO_NUM    17
  #define Y7_GPIO_NUM    18
  #define Y6_GPIO_NUM    12
  #define Y5_GPIO_NUM    10
  #define Y4_GPIO_NUM     8
  #define Y3_GPIO_NUM     9
  #define Y2_GPIO_NUM    11
  #define VSYNC_GPIO_NUM  6
  #define HREF_GPIO_NUM   7
  #define PCLK_GPIO_NUM  13

#elif defined(CAMARA_XIAO_S3)
  #define FLASH_LED      -1   // esta placa no trae flash
  #define PWDN_GPIO_NUM  -1
  #define RESET_GPIO_NUM -1
  #define XCLK_GPIO_NUM  10
  #define SIOD_GPIO_NUM  40
  #define SIOC_GPIO_NUM  39
  #define Y9_GPIO_NUM    48
  #define Y8_GPIO_NUM    11
  #define Y7_GPIO_NUM    12
  #define Y6_GPIO_NUM    14
  #define Y5_GPIO_NUM    16
  #define Y4_GPIO_NUM    18
  #define Y3_GPIO_NUM    17
  #define Y2_GPIO_NUM    15
  #define VSYNC_GPIO_NUM 38
  #define HREF_GPIO_NUM  47
  #define PCLK_GPIO_NUM  13

#else
  #error "Elige tu placa arriba (CAMARA_AI_THINKER, CAMARA_ESP32S3_CAM o CAMARA_XIAO_S3)"
#endif

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

unsigned long ultimaFoto = 0;
bool pedirFoto = false;
bool pedirFlash = false;


// ---------------- Cámara ----------------
// Truco (igual que el ejemplo oficial de Espressif): la cámara se inicia con un
// tamaño GRANDE para que el espacio de la foto quede amplio, y luego se le baja
// la resolución a QVGA. Así la foto siempre cabe y no sale "FB-OVF".
bool iniciarCamara() {
  camera_config_t config = {};   // todo en cero para que no quede basura
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0       = Y2_GPIO_NUM;
  config.pin_d1       = Y3_GPIO_NUM;
  config.pin_d2       = Y4_GPIO_NUM;
  config.pin_d3       = Y5_GPIO_NUM;
  config.pin_d4       = Y6_GPIO_NUM;
  config.pin_d5       = Y7_GPIO_NUM;
  config.pin_d6       = Y8_GPIO_NUM;
  config.pin_d7       = Y9_GPIO_NUM;
  config.pin_xclk     = XCLK_GPIO_NUM;
  config.pin_pclk     = PCLK_GPIO_NUM;
  config.pin_vsync    = VSYNC_GPIO_NUM;
  config.pin_href     = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn     = PWDN_GPIO_NUM;
  config.pin_reset    = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.jpeg_quality = 12;   // 10 = mejor calidad, 63 = más ligera

  bool hayPsram = psramFound();
  if (hayPsram) {
    config.fb_count    = 2;
    config.grab_mode   = CAMERA_GRAB_LATEST;
    config.fb_location = CAMERA_FB_IN_PSRAM;
  } else {
    config.fb_count    = 1;
    config.grab_mode   = CAMERA_GRAB_WHEN_EMPTY;
    config.fb_location = CAMERA_FB_IN_DRAM;
  }

  // Tamaños para iniciar (el espacio de la foto depende de este tamaño)
  framesize_t tamanos[] = { FRAMESIZE_SVGA, FRAMESIZE_VGA, FRAMESIZE_CIF, FRAMESIZE_QVGA };
  const char* nombres[] = { "SVGA 800x600", "VGA 640x480", "CIF 400x296", "QVGA 320x240" };
  esp_err_t err = ESP_FAIL;
  for (int i = 0; i < 4; i++) {
    config.frame_size = tamanos[i];
    Serial.printf("Iniciando con %s | RAM libre: %u | bloque mas grande: %u\n",
                  nombres[i], ESP.getFreeHeap(),
                  heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    err = esp_camera_init(&config);
    if (err == ESP_OK) {
      Serial.printf("Camara iniciada con espacio de %s\n", nombres[i]);
      break;
    }
    Serial.printf("Fallo (0x%x), probando mas chico...\n", err);
    esp_camera_deinit();
    delay(300);
  }
  if (err != ESP_OK) {
    Serial.printf("Error iniciando la camara: 0x%x\n", err);
    return false;
  }

  // Ya iniciada, bajamos la resolución a QVGA para que la foto pese poco
  sensor_t* s = esp_camera_sensor_get();
  if (s) {
    s->set_framesize(s, FRAMESIZE_QVGA);
    s->set_quality(s, 12);
    Serial.printf("Sensor detectado PID: 0x%x\n", s->id.PID);
  }

  // Callar el aviso "FB-OVF" (ya no debería salir, pero por si acaso)
  esp_log_level_set("cam_hal", ESP_LOG_ERROR);

  Serial.printf("Camara lista (PSRAM: %s)\n", hayPsram ? "SI" : "NO");
  return true;
}


// Manda la foto por MQTT en pedacitos (así no se llena el buffer)
bool enviarFoto(bool conFlash) {
  if (FLASH_LED < 0) conFlash = false;   // placas sin flash
  if (conFlash) {
    digitalWrite(FLASH_LED, HIGH);
    delay(150);
  }
  // Tiramos la foto que estaba guardada (es vieja) para mandar una recién tomada
  camera_fb_t* viejo = esp_camera_fb_get();
  if (viejo) esp_camera_fb_return(viejo);

  // Hasta 3 intentos por si la primera captura sale mal
  camera_fb_t* fb = NULL;
  for (int intento = 1; intento <= 3 && !fb; intento++) {
    fb = esp_camera_fb_get();
    if (!fb) {
      Serial.printf("Intento %d: no salio la foto, reintentando...\n", intento);
      delay(200);
    }
  }
  if (conFlash) digitalWrite(FLASH_LED, LOW);

  if (!fb) {
    Serial.println("No se pudo tomar la foto");
    mqtt.publish(TOPIC_CAM_ESTADO, "ERROR: no se pudo tomar la foto");
    return false;
  }

  bool ok = mqtt.beginPublish(TOPIC_FOTO, fb->len, false);
  if (ok) {
    size_t enviado = 0;
    const size_t TROZO = 1024;
    while (enviado < fb->len) {
      size_t n = fb->len - enviado;
      if (n > TROZO) n = TROZO;
      size_t escrito = mqtt.write(fb->buf + enviado, n);
      if (escrito == 0) { ok = false; break; }   // se cortó la conexión
      enviado += escrito;
    }
    ok = mqtt.endPublish() && ok;
  }

  Serial.printf("Foto enviada: %u bytes -> %s\n", fb->len, ok ? "OK" : "FALLO");
  esp_camera_fb_return(fb);
  return ok;
}


// ---------------- Wi-Fi y MQTT ----------------
void conectarWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.print("Conectando a Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  int intentos = 0;
  while (WiFi.status() != WL_CONNECTED && intentos < 40) {
    delay(500);
    Serial.print(".");
    intentos++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\nWi-Fi conectado, IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nNo se pudo conectar al Wi-Fi");
  }
}

void alRecibirMqtt(char* topico, byte* payload, unsigned int largo) {
  String msg;
  for (unsigned int i = 0; i < largo; i++) msg += (char)payload[i];
  msg.trim();
  msg.toLowerCase();
  Serial.printf("Comando: %s -> %s\n", topico, msg.c_str());

  if (String(topico) == TOPIC_TOMAR) {
    pedirFoto = true;
    pedirFlash = (msg == "flash");
  }
}

void conectarMqtt() {
  while (!mqtt.connected()) {
    conectarWifi();
    String id = "masaviva-cam-" + String((uint32_t)ESP.getEfuseMac(), HEX);
    Serial.print("Conectando a MQTT... ");
    if (mqtt.connect(id.c_str())) {
      Serial.println("OK");
      mqtt.subscribe(TOPIC_TOMAR);
      mqtt.publish(TOPIC_CAM_ESTADO, "CAMARA EN LINEA");
    } else {
      Serial.printf("fallo (rc=%d), reintento en 3 seg\n", mqtt.state());
      delay(3000);
    }
  }
}


// ---------------- Programa principal ----------------
void setup() {
  Serial.begin(115200);
  delay(2000);   // tiempo para abrir el Monitor Serie
  Serial.println();
  Serial.println("=== MasaViva CAM arrancando ===");
  Serial.printf("PSRAM detectada: %s (%u bytes)\n", psramFound() ? "SI" : "NO", ESP.getPsramSize());
  Serial.println("Iniciando camara...");
  if (FLASH_LED >= 0) {
    pinMode(FLASH_LED, OUTPUT);
    digitalWrite(FLASH_LED, LOW);
  }

  if (!iniciarCamara()) {
    Serial.println("No se pudo iniciar la camara. Revisa PSRAM en Herramientas o el cable plano");
    delay(5000);
    ESP.restart();
  }

  conectarWifi();
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt.setCallback(alRecibirMqtt);
  mqtt.setKeepAlive(60);
  conectarMqtt();
}

void loop() {
  if (!mqtt.connected()) conectarMqtt();
  mqtt.loop();

  unsigned long ahora = millis();
  if (pedirFoto || ahora - ultimaFoto >= INTERVALO_FOTO_MS) {
    enviarFoto(pedirFlash);
    ultimaFoto = ahora;
    pedirFoto = false;
    pedirFlash = false;
  }
}