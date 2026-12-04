// MEOWGUARD — Sistemas Programables
// Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
// Archivo: vision/esp32_cam/esp32_cam.ino
// Objetivo: Configurar la cámara AI-Thinker y servir capturas JPEG por Wi-Fi.

#include <WiFi.h>
#include <esp_camera.h>
#include <esp_http_server.h>
#include "wifi.local.h"

// AI-Thinker ESP32-CAM con OV2640.
static camera_config_t cameraConfig() {
  camera_config_t config = {};
  config.pin_pwdn = 32;
  config.pin_reset = -1;
  config.pin_xclk = 0;
  config.pin_sccb_sda = 26;
  config.pin_sccb_scl = 27;
  config.pin_d0 = 5;
  config.pin_d1 = 18;
  config.pin_d2 = 19;
  config.pin_d3 = 21;
  config.pin_d4 = 36;
  config.pin_d5 = 39;
  config.pin_d6 = 34;
  config.pin_d7 = 35;
  config.pin_vsync = 25;
  config.pin_href = 23;
  config.pin_pclk = 22;
  config.xclk_freq_hz = 20000000;
  config.ledc_timer = LEDC_TIMER_0;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.pixel_format = PIXFORMAT_JPEG;
  const bool hasPsram = psramFound();
  config.frame_size = hasPsram ? FRAMESIZE_VGA : FRAMESIZE_QVGA;
  config.jpeg_quality = 12;
  config.fb_count = hasPsram ? 2 : 1;
  config.fb_location = hasPsram ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  config.grab_mode = hasPsram ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;
  return config;
}

static esp_err_t capture(httpd_req_t *request) {
  camera_fb_t *frame = esp_camera_fb_get();
  if (!frame) {
    return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, "Fallo de captura");
  }
  httpd_resp_set_type(request, "image/jpeg");
  httpd_resp_set_hdr(request, "Cache-Control", "no-store");
  esp_err_t result = httpd_resp_send(request, reinterpret_cast<const char *>(frame->buf), frame->len);
  esp_camera_fb_return(frame);
  return result;
}

static httpd_handle_t server = nullptr;

void setup() {
  Serial.begin(115200);
  camera_config_t config = cameraConfig();
  esp_err_t result = esp_camera_init(&config);
  if (result != ESP_OK) {
    Serial.printf("Fallo al iniciar cámara: 0x%x\n", result);
    return;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

void loop() {
  if (WiFi.status() == WL_CONNECTED && server == nullptr) {
    httpd_config_t settings = HTTPD_DEFAULT_CONFIG();
    settings.send_wait_timeout = 3;
    httpd_uri_t endpoint = {};
    endpoint.uri = "/capture";
    endpoint.method = HTTP_GET;
    endpoint.handler = capture;
    if (httpd_start(&server, &settings) == ESP_OK) {
      if (httpd_register_uri_handler(server, &endpoint) == ESP_OK) {
        Serial.printf("http://%s/capture\n", WiFi.localIP().toString().c_str());
      } else {
        httpd_stop(server);
        server = nullptr;
      }
    }
  }
  if (WiFi.status() != WL_CONNECTED && server != nullptr) {
    httpd_stop(server);
    server = nullptr;
  }
  delay(1000);
}
