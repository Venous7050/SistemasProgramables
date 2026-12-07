# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: servidor/vision_bridge.py

"""Puente de vision NAUTILUS: webcam/HTTP -> YOLO -> pantalla y registro IA opcional.

IMPORTANTE: no publica ordenes de motores ni recoleccion.
"""
import argparse
import os
from pathlib import Path
import sys
import time
from datetime import datetime

from nautilus_server.application.adapters.vision.detection import FiltroTemporal

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = Path(__file__).resolve().parent / "modelos" / "aceite_v4_best.pt"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Vision NAUTILUS YOLO11n (sin accionar motores)")
    parser.add_argument("--source", default="0", help="Indice USB, p.ej. 0, o URL HTTP MJPEG")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--conf", type=float, default=0.45)
    parser.add_argument("--device", default="auto", help="auto, cpu o indice CUDA (0)")
    parser.add_argument("--confirmaciones", type=int, default=3)
    parser.add_argument("--registrar-ia", action="store_true", help="Guardar eventos mediante Node/Firebase existente")
    parser.add_argument("--stream-web", action="store_true", help="Publicar video procesado en localhost:8090 para Node.js")
    parser.add_argument("--stream-port", type=int, default=8090)
    parser.add_argument("--sim-autonomia", action="store_true", help="Solo calcula acciones simuladas; nunca publica MQTT")
    parser.add_argument("--sim-obstaculos-libres", action="store_true", help="Simula sensor sin obstáculos (NO lectura real)")
    parser.add_argument("--sim-proximidad", action="store_true", help="Simula proximidad suficiente para recoger (NO lectura real)")
    parser.add_argument("--sim-mqtt", action="store_true", help="Publicar exclusivamente en MQTT de simulacion; requiere --sim-autonomia")
    parser.add_argument("--sim-mqtt-host", default="127.0.0.1", help="Broker LOCAL de simulacion")
    parser.add_argument("--sin-ventana", action="store_true", help="No abrir ventana de OpenCV")
    return parser.parse_args(argv)


def construir_registro():
    # Se reutiliza el cliente YA existente en Interfaz SP/Servidor.
    ruta = ROOT / "Interfaz SP" / "Servidor"
    if not (ruta / "ia_firebase.py").is_file():
        raise FileNotFoundError("No se encontró el cliente original: " + str(ruta / "ia_firebase.py"))
    sys.path.insert(0, str(ruta))
    from ia_firebase import RegistroIA
    return RegistroIA()


def main(argv=None):
    args = parse_args(argv)
    if args.sim_mqtt and not args.sim_autonomia:
        raise SystemExit("--sim-mqtt requiere --sim-autonomia (nunca publica MQTT real)")
    if not args.model.is_file():
        raise SystemExit("No existe el modelo: " + str(args.model) + "\nCopia el best.pt a servidor/modelos/aceite_v4_best.pt")
    try:
        import cv2
        import torch
        from nautilus_server.application.adapters.vision.yolo_detector import DetectorAceite
    except ImportError as exc:
        raise SystemExit("Faltan dependencias de vision: " + str(exc)) from exc

    if args.device == "auto":
        device = 0 if torch.cuda.is_available() else "cpu"
    elif args.device.isdigit():
        device = int(args.device)
    else:
        device = args.device

    print("NAUTILUS Vision: fuente=", args.source, "modelo=", args.model)
    print("GPU/CPU:", device, "confianza=", args.conf)
    detector = DetectorAceite(args.model, args.conf, device=device)
    fuente = int(args.source) if args.source.isdecimal() else args.source
    camara = cv2.VideoCapture(fuente)
    if not camara.isOpened():
        raise SystemExit("No se pudo abrir la cámara o el flujo: " + str(args.source))
    filtro = FiltroTemporal(args.confirmaciones)
    simulador = None
    if args.sim_autonomia:
        from nautilus_server.application.adapters.vision.autonomia_simulada import AutonomiaSimulada
        simulador = AutonomiaSimulada(confirmaciones=args.confirmaciones)
        print("SIMULACIÓN ACTIVA: las decisiones NO se envían por MQTT ni accionan componentes.")
    mqtt_sim = None
    sim_seq = 0
    sim_ultimo = 0.0
    if args.sim_mqtt:
        from nautilus_server.application.adapters.vision.mqtt_simulado import construir_cliente
        mqtt_sim = construir_cliente('nautilus-vision-SIM')
        try:
            mqtt_sim.connect(args.sim_mqtt_host, 1883, keepalive=15)
            mqtt_sim.loop_start()
        except OSError as exc:
            camara.release()
            raise SystemExit('No se pudo conectar al broker MQTT de simulacion: ' + str(exc)) from exc
        print('MQTT de SIMULACION ACTIVO: canal nautilus/simulacion/v1/nautilus-01/intencion')
    registro = construir_registro() if args.registrar_ia else None
    stream = None
    if args.stream_web:
        from nautilus_server.application.adapters.vision.mjpeg_output import VisionStream
        stream = VisionStream(args.stream_port)
        try:
            stream.start()
        except OSError as exc:
            camara.release()
            raise SystemExit(f"No se pudo abrir puerto de video {args.stream_port}: {exc}") from exc
        print(f"Video procesado activo en http://127.0.0.1:{args.stream_port}/stream (solo lectura)")
    siguiente_intento = 0.0
    ultimo_aviso = 0.0
    ruta_evidencia = Path(__file__).parent / "evidencias_vision"
    print("Q=salir | C=guardar captura (solo con ventana). Los motores NO se controlan.")
    try:
        while True:
            ok, frame = camara.read()
            if not ok:
                print("Se perdió el flujo de video. Se detiene el módulo de visión.")
                break
            manchas = detector.detectar(frame)
            decision_sim = None
            if simulador:
                decision_sim = simulador.actualizar(manchas, frame.shape[1], frame.shape[0],
                    obstaculos_libres=args.sim_obstaculos_libres,
                    proximidad_simulada=args.sim_proximidad)
            if mqtt_sim and (time.monotonic() - sim_ultimo >= 0.25):
                from nautilus_server.application.adapters.vision.mqtt_simulado import TOPIC_INTENCION, paquete_intencion
                import json
                sim_seq += 1
                payload = paquete_intencion(decision_sim.accion if decision_sim else 'DETENER', sim_seq)
                mqtt_sim.publish(TOPIC_INTENCION, json.dumps(payload), qos=0, retain=False)
                sim_ultimo = time.monotonic()
            estado_nuevo = filtro.actualizar(bool(manchas))
            ahora = time.monotonic()
            if estado_nuevo is not None:
                mejor = manchas[0] if manchas else None
                evento = "mancha_detectada" if estado_nuevo else "mancha_no_detectada"
                motivo = (f"{len(manchas)} regiones visibles, zona {mejor.posicion}" if mejor else
                          "Sin detecciones confirmadas durante la ventana temporal")
                print(f"[{datetime.now().isoformat(timespec='seconds')}] {evento}: {motivo}")
                if registro:
                    registro.registrar(accion=evento, motivo=motivo, modelo="NAUTILUS-YOLO11n-V4",
                                     severidad="advertencia" if estado_nuevo else "info",
                                     confianza=mejor.confianza if mejor else None)
            if registro and ahora >= siguiente_intento:
                try:
                    registro.reenviar_pendientes()
                except Exception as exc:
                    if ahora - ultimo_aviso >= 20:
                        print("Aviso: no se pudo confirmar el evento en Node/Firebase:", exc)
                        ultimo_aviso = ahora
                siguiente_intento = ahora + 5

            if stream or not args.sin_ventana:
                for mancha in manchas:
                    cv2.rectangle(frame, (mancha.x1, mancha.y1), (mancha.x2, mancha.y2), (255, 100, 0), 2)
                    cv2.putText(frame, f"aceite {mancha.confianza:.2f} {mancha.posicion}",
                                (mancha.x1, max(18, mancha.y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                                0.53, (255, 100, 0), 2)
                if decision_sim:
                    cv2.putText(frame, f"SIMULACION: {decision_sim.estado} / {decision_sim.accion}",
                                (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)
                cv2.putText(frame, "NAUTILUS | SOLO MONITOREO | conf %.2f" % args.conf,
                            (10, max(24, frame.shape[0] - 12)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (0, 220, 255), 2)
                if stream:
                    ok_jpeg, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 72])
                    if ok_jpeg:
                        stream.publish(buffer.tobytes(), len(manchas), manchas[0].confianza if manchas else None,
                            decision_sim.json() if decision_sim else None)
            if not args.sin_ventana:
                cv2.imshow("NAUTILUS - Vision integrada", frame)
                tecla = cv2.waitKey(1) & 0xFF
                if tecla == ord('q') or tecla == ord('Q'):
                    break
                if tecla == ord('c') or tecla == ord('C'):
                    ruta_evidencia.mkdir(exist_ok=True)
                    ruta = ruta_evidencia / (datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".jpg")
                    cv2.imwrite(str(ruta), frame)
                    print("Captura guardada:", ruta)
    except KeyboardInterrupt:
        print("Detenido por usuario")
    finally:
        if mqtt_sim:
            from nautilus_server.application.adapters.vision.mqtt_simulado import TOPIC_INTENCION, paquete_intencion
            import json
            sim_seq += 1
            mqtt_sim.publish(TOPIC_INTENCION, json.dumps(paquete_intencion('DETENER', sim_seq)), qos=0, retain=False)
            time.sleep(0.15)
            mqtt_sim.loop_stop()
            mqtt_sim.disconnect()
        camara.release()
        if stream:
            stream.close()
        if not args.sin_ventana:
            cv2.destroyAllWindows()
        if registro:
            registro.close()


if __name__ == "__main__":
    main()
