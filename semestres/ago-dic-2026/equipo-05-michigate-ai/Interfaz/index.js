/*
 * Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
 * Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
 * Objetivo: Punto de entrada principal de la aplicación móvil MichiGate AI en React Native y Expo.
 */
import { registerRootComponent } from 'expo';

import App from './App';

// registerRootComponent calls AppRegistry.registerComponent('main', () => App);
// It also ensures that whether you load the app in Expo Go or in a native build,
// the environment is set up appropriately
registerRootComponent(App);
