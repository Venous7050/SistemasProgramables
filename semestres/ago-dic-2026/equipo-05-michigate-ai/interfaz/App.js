// =========================================================================
// Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
// Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
// Objetivo: Aplicación multiplataforma en React Native y Expo para monitoreo de sensores en tiempo real y control remoto de actuadores vía MQTT WebSockets.
// =========================================================================

import { Buffer } from 'buffer';
import process from 'process';
global.Buffer = Buffer;
global.process = process;

import React, { useState, useEffect, useRef } from 'react';
import {
  StyleSheet,
  Text,
  View,
  TouchableOpacity,
  ScrollView,
  SafeAreaView,
  StatusBar,
  Switch,
} from 'react-native';
import mqtt from 'mqtt';

// CAMBIA "TU_IP_AQUI" POR LA DIRECCIÓN IPv4 DE TU PC (ej. ws://192.168.100.18:9001)
const BROKER_URL = 'ws://192.168.1.13:9001';

export default function App() {
  const [client, setClient] = useState(null);
  const [conectado, setConectado] = useState(false);

  // Estados amigables para el usuario final
  const [proximidad, setProximidad] = useState('Sin movimiento');
  const [mascotaEnPuerta, setMascotaEnPuerta] = useState(false);
  const [ultimoAcceso, setUltimoAcceso] = useState('Esperando actividad...');

  // Estados de control
  const [puertaAbierta, setPuertaAbierta] = useState(false);
  const [modoAlerta, setModoAlerta] = useState(false);
  const [luzAmbiente, setLuzAmbiente] = useState('apagar');
  const [historial, setHistorial] = useState([]);

  const ignorarEcoServo = useRef(false);

  const registrarActividad = (titulo, subtitulo) => {
    const hora = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setHistorial((prev) => [{ id: Date.now().toString() + Math.random(), titulo, subtitulo, hora }, ...prev.slice(0, 7)]);
  };

  useEffect(() => {
    const clientId = 'michigate-ios-' + Math.random().toString(16).substring(2, 8);
    const mqttClient = mqtt.connect(BROKER_URL, {
      clientId,
      clean: true,
      reconnectPeriod: 3000,
    });

    mqttClient.on('connect', () => {
      setConectado(true);
      registrarActividad('Sistema en línea', 'Conectado a Mosquitto local');
      mqttClient.subscribe([
        'michigate/ultrason',
        'michigate/rfid',
        'michigate/ir',
        'michigate/ia/decision',
        'michigate/servo/cmd',
      ]);
    });

    mqttClient.on('message', (topic, message) => {
      const payload = message.toString();

      if (topic === 'michigate/ultrason') {
        const dist = parseFloat(payload);
        if (!isNaN(dist)) {
          setProximidad(dist < 30 ? `Cerca (${dist} cm)` : 'Despejado');
        }
      } else if (topic === 'michigate/rfid') {
        setUltimoAcceso('Llave de collar reconocida');
        registrarActividad('Identificación exitosa', `Collar detectado (${payload})`);
      } else if (topic === 'michigate/ir') {
        const detectado = payload === '1';
        setMascotaEnPuerta(detectado);
        if (detectado) {
          registrarActividad('Presencia en el umbral', 'Tu mascota está frente a la puerta');
        }
      } else if (topic === 'michigate/ia/decision') {
        setUltimoAcceso(payload);
        registrarActividad('Visión Inteligente', payload);
      } else if (topic === 'michigate/servo/cmd') {
        const abierta = payload === 'abrir';
        setPuertaAbierta(abierta);
        if (ignorarEcoServo.current) {
          ignorarEcoServo.current = false;
        } else {
          registrarActividad(
            abierta ? 'Puerta abierta por IA' : 'Puerta cerrada por IA',
            'Control automático del sistema'
          );
        }
      }
    });

    mqttClient.on('close', () => setConectado(false));
    setClient(mqttClient);

    return () => {
      if (mqttClient) mqttClient.end();
    };
  }, []);

  const enviarComando = (topico, valor) => {
    if (client && conectado) {
      client.publish(topico, valor);
    }
  };

  const handleTogglePuerta = () => {
    const nuevoEstado = !puertaAbierta;
    ignorarEcoServo.current = true;
    setPuertaAbierta(nuevoEstado);
    enviarComando('michigate/servo/cmd', nuevoEstado ? 'abrir' : 'cerrar');
    registrarActividad(
      nuevoEstado ? 'Puerta desbloqueada' : 'Puerta cerrada',
      'Accionado manualmente desde la app'
    );
  };

  const handleToggleAlerta = (valor) => {
    setModoAlerta(valor);
    enviarComando('michigate/buzzer/cmd', valor ? '1' : '0');
    registrarActividad(
      valor ? 'Aviso sonoro activado' : 'Aviso sonoro silenciado',
      'Control de sonido'
    );
  };

  const handleCambiarLuz = (color, etiqueta) => {
    setLuzAmbiente(color);
    enviarComando('michigate/led/cmd', color);
    registrarActividad(`Luz de estado: ${etiqueta}`, 'Iluminación actualizada');
  };

  const opcionesLuz = [
    { id: 'verde', label: 'Libre', dot: '#34C759' },
    { id: 'azul', label: 'Noche', dot: '#007AFF' },
    { id: 'rojo', label: 'Seguro', dot: '#FF3B30' },
    { id: 'apagar', label: 'Off', dot: '#8E8E93' },
  ];

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar barStyle="dark-content" backgroundColor="#F2F2F7" />
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
        
        {/* Encabezado estilo iOS Large Title */}
        <View style={styles.header}>
          <View>
            <Text style={styles.fechaTexto}>HOGAR INTELIGENTE</Text>
            <Text style={styles.largeTitle}>MichiGate</Text>
          </View>
          <View style={styles.statusPill}>
            <View style={[styles.statusDot, { backgroundColor: conectado ? '#34C759' : '#FF3B30' }]} />
            <Text style={styles.statusText}>{conectado ? 'Conectado' : 'Sin red'}</Text>
          </View>
        </View>

        {/* Tarjeta Principal Hero: Control de Puerta */}
        <View style={styles.heroCard}>
          <View style={styles.heroInfo}>
            <View style={[styles.iconCircle, { backgroundColor: puertaAbierta ? '#E8F8ED' : '#F2F2F7' }]}>
              <Text style={styles.heroEmoji}>{puertaAbierta ? '🔓' : '🔒'}</Text>
            </View>
            <View style={styles.heroTexts}>
              <Text style={styles.heroTitle}>Acceso Principal</Text>
              <Text style={[styles.heroSubtitle, { color: puertaAbierta ? '#34C759' : '#8E8E93' }]}>
                {puertaAbierta ? 'Puerta abierta para tu mascota' : 'Puerta asegurada'}
              </Text>
            </View>
          </View>

          <TouchableOpacity
            activeOpacity={0.8}
            style={[styles.appleButton, puertaAbierta ? styles.appleButtonClose : styles.appleButtonOpen]}
            onPress={handleTogglePuerta}
          >
            <Text style={styles.appleButtonText}>
              {puertaAbierta ? 'Cerrar Puerta' : 'Abrir Puerta'}
            </Text>
          </TouchableOpacity>
        </View>

        {/* Grid de Estado (Widgets estilo Apple Home) */}
        <Text style={styles.sectionHeader}>ESTADO EN TIEMPO REAL</Text>
        <View style={styles.bentoGrid}>
          <View style={styles.bentoCard}>
            <Text style={styles.bentoIcon}>🐾</Text>
            <Text style={styles.bentoLabel}>En el umbral</Text>
            <Text style={styles.bentoValue}>{mascotaEnPuerta ? 'Mascota aquí' : 'Despejado'}</Text>
          </View>

          <View style={styles.bentoCard}>
            <Text style={styles.bentoIcon}>📡</Text>
            <Text style={styles.bentoLabel}>Proximidad</Text>
            <Text style={styles.bentoValue}>{proximidad}</Text>
          </View>
        </View>

        <View style={styles.bannerCard}>
          <Text style={styles.bentoIcon}>✨</Text>
          <View style={{ flex: 1, marginLeft: 12 }}>
            <Text style={styles.bentoLabel}>Última verificación</Text>
            <Text style={styles.bannerValue}>{ultimoAcceso}</Text>
          </View>
        </View>

        {/* Controles agrupados estilo Ajustes de iOS */}
        <Text style={styles.sectionHeader}>AMBIENTE Y SEGURIDAD</Text>
        <View style={styles.iosGroup}>
          <View style={styles.iosRow}>
            <View style={styles.rowLeft}>
              <View style={[styles.miniIcon, { backgroundColor: '#FF9500' }]}>
                <Text style={{ fontSize: 14 }}>🔔</Text>
              </View>
              <View>
                <Text style={styles.rowTitle}>Llamado / Alerta Sonora</Text>
                <Text style={styles.rowSub}>Emitir tono en la puerta</Text>
              </View>
            </View>
            <Switch
              value={modoAlerta}
              onValueChange={handleToggleAlerta}
              trackColor={{ false: '#E5E5EA', true: '#34C759' }}
              thumbColor="#FFFFFF"
            />
          </View>

          <View style={styles.separator} />

          <View style={styles.iosRowColumn}>
            <View style={styles.rowLeft}>
              <View style={[styles.miniIcon, { backgroundColor: '#5856D6' }]}>
                <Text style={{ fontSize: 14 }}>💡</Text>
              </View>
              <Text style={styles.rowTitle}>Luz Indicadora</Text>
            </View>

            <View style={styles.segmentedControl}>
              {opcionesLuz.map((item) => {
                const activo = luzAmbiente === item.id;
                return (
                  <TouchableOpacity
                    key={item.id}
                    style={[styles.segmentItem, activo && styles.segmentItemActive]}
                    onPress={() => handleCambiarLuz(item.id, item.label)}
                  >
                    <View style={[styles.colorDot, { backgroundColor: item.dot }]} />
                    <Text style={[styles.segmentText, activo && styles.segmentTextActive]}>
                      {item.label}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          </View>
        </View>

        {/* Actividad Reciente */}
        <Text style={styles.sectionHeader}>ACTIVIDAD RECIENTE</Text>
        <View style={styles.iosGroup}>
          {historial.length === 0 ? (
            <View style={styles.emptyState}>
              <Text style={styles.emptyText}>Sin actividad registrada hoy</Text>
            </View>
          ) : (
            historial.map((item, idx) => (
              <View key={item.id}>
                <View style={styles.activityRow}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.activityTitle}>{item.titulo}</Text>
                    <Text style={styles.activitySub}>{item.subtitulo}</Text>
                  </View>
                  <Text style={styles.activityTime}>{item.hora}</Text>
                </View>
                {idx < historial.length - 1 && <View style={styles.separator} />}
              </View>
            ))
          )}
        </View>

      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F2F2F7',
  },
  container: {
    padding: 20,
    paddingBottom: 40,
    maxWidth: 540,
    width: '100%',
    alignSelf: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
    marginTop: 10,
    marginBottom: 22,
  },
  fechaTexto: {
    fontSize: 12,
    fontWeight: '700',
    color: '#8E8E93',
    letterSpacing: 0.6,
    marginBottom: 2,
  },
  largeTitle: {
    fontSize: 34,
    fontWeight: '800',
    color: '#000000',
    letterSpacing: -0.5,
  },
  statusPill: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 1,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 6,
  },
  statusText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#3A3A3C',
  },
  heroCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 22,
    padding: 20,
    marginBottom: 24,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.06,
    shadowRadius: 12,
    elevation: 3,
  },
  heroInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 18,
  },
  iconCircle: {
    width: 52,
    height: 52,
    borderRadius: 26,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 14,
  },
  heroEmoji: {
    fontSize: 24,
  },
  heroTexts: {
    flex: 1,
  },
  heroTitle: {
    fontSize: 20,
    fontWeight: '700',
    color: '#000000',
    marginBottom: 2,
  },
  heroSubtitle: {
    fontSize: 14,
    fontWeight: '500',
  },
  appleButton: {
    paddingVertical: 15,
    borderRadius: 14,
    alignItems: 'center',
  },
  appleButtonOpen: {
    backgroundColor: '#007AFF',
  },
  appleButtonClose: {
    backgroundColor: '#FF3B30',
  },
  appleButtonText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
    letterSpacing: -0.2,
  },
  sectionHeader: {
    fontSize: 13,
    fontWeight: '600',
    color: '#6E6E73',
    marginBottom: 8,
    marginLeft: 12,
    letterSpacing: 0.3,
  },
  bentoGrid: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 12,
  },
  bentoCard: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.04,
    shadowRadius: 8,
    elevation: 2,
  },
  bannerCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    padding: 16,
    marginBottom: 24,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.04,
    shadowRadius: 8,
    elevation: 2,
  },
  bentoIcon: {
    fontSize: 22,
    marginBottom: 8,
  },
  bentoLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: '#8E8E93',
    marginBottom: 2,
  },
  bentoValue: {
    fontSize: 17,
    fontWeight: '700',
    color: '#000000',
  },
  bannerValue: {
    fontSize: 15,
    fontWeight: '600',
    color: '#000000',
  },
  iosGroup: {
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    marginBottom: 24,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.04,
    shadowRadius: 8,
    elevation: 2,
  },
  iosRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
  },
  iosRowColumn: {
    padding: 16,
  },
  rowLeft: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  miniIcon: {
    width: 30,
    height: 30,
    borderRadius: 8,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  rowTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#000000',
  },
  rowSub: {
    fontSize: 13,
    color: '#8E8E93',
  },
  separator: {
    height: StyleSheet.hairlineWidth,
    backgroundColor: '#C6C6C8',
    marginLeft: 58,
  },
  segmentedControl: {
    flexDirection: 'row',
    backgroundColor: '#E5E5EA',
    borderRadius: 10,
    padding: 3,
    marginTop: 14,
  },
  segmentItem: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 7,
    borderRadius: 8,
  },
  segmentItemActive: {
    backgroundColor: '#FFFFFF',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.12,
    shadowRadius: 2,
    elevation: 2,
  },
  colorDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 5,
  },
  segmentText: {
    fontSize: 13,
    fontWeight: '500',
    color: '#6E6E73',
  },
  segmentTextActive: {
    color: '#000000',
    fontWeight: '600',
  },
  activityRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 13,
    paddingHorizontal: 16,
  },
  activityTitle: {
    fontSize: 15,
    fontWeight: '600',
    color: '#000000',
    marginBottom: 2,
  },
  activitySub: {
    fontSize: 13,
    color: '#8E8E93',
  },
  activityTime: {
    fontSize: 13,
    fontWeight: '500',
    color: '#8E8E93',
    marginLeft: 10,
  },
  emptyState: {
    padding: 20,
    alignItems: 'center',
  },
  emptyText: {
    color: '#8E8E93',
    fontSize: 14,
  },
});
