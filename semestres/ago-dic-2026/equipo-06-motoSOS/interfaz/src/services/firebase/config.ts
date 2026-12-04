/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Definir pines GPIO, umbrales, tiempos y tópicos MQTT del firmware.
 */
import { initializeApp, type FirebaseApp } from 'firebase/app'
import { initializeAppCheck, ReCaptchaV3Provider } from 'firebase/app-check'
import {
  browserLocalPersistence,
  inMemoryPersistence,
  connectAuthEmulator,
  getAuth,
  setPersistence,
  type Auth,
} from 'firebase/auth'
import { connectDatabaseEmulator, getDatabase, type Database } from 'firebase/database'
import { connectFunctionsEmulator, getFunctions, type Functions } from 'firebase/functions'
import { connectStorageEmulator, getStorage, type FirebaseStorage } from 'firebase/storage'

type FirebaseServices = {
  app: FirebaseApp
  auth: Auth
  database: Database
  functions: Functions
  storage: FirebaseStorage
}

const required = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  databaseURL: import.meta.env.VITE_FIREBASE_DATABASE_URL,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
}

export const missingFirebaseVariables = Object.entries(required)
  .filter(([, value]) => !value)
  .map(([key]) => key)

export const isFirebaseConfigured = missingFirebaseVariables.length === 0

let services: FirebaseServices | null = null

if (isFirebaseConfigured) {
  const app = initializeApp({
    ...required,
    storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || undefined,
    messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || undefined,
  })
  const auth = getAuth(app)
  const database = getDatabase(app),
    functions = getFunctions(app, import.meta.env.VITE_FIREBASE_FUNCTIONS_REGION || 'us-central1'),
    storage = getStorage(app)
  const emulate = import.meta.env.VITE_USE_EMULATORS === 'true'
  if (emulate) {
    if (!required.projectId?.startsWith('demo-'))
      throw new Error('Las pruebas aisladas requieren un proyecto demo-.')
    const host = import.meta.env.VITE_EMULATOR_HOST || '127.0.0.1'
    connectAuthEmulator(
      auth,
      `http://${host}:${import.meta.env.VITE_AUTH_EMULATOR_PORT || 19099}`,
      { disableWarnings: true },
    )
    connectDatabaseEmulator(
      database,
      host,
      Number(import.meta.env.VITE_DATABASE_EMULATOR_PORT || 19000),
    )
    connectFunctionsEmulator(
      functions,
      host,
      Number(import.meta.env.VITE_FUNCTIONS_EMULATOR_PORT || 15001),
    )
    connectStorageEmulator(
      storage,
      host,
      Number(import.meta.env.VITE_STORAGE_EMULATOR_PORT || 19199),
    )
  }
  void setPersistence(auth, browserLocalPersistence).catch(() =>
    setPersistence(auth, inMemoryPersistence),
  )

  if (import.meta.env.PROD && !emulate && import.meta.env.VITE_FIREBASE_APPCHECK_SITE_KEY) {
    initializeAppCheck(app, {
      provider: new ReCaptchaV3Provider(import.meta.env.VITE_FIREBASE_APPCHECK_SITE_KEY),
      isTokenAutoRefreshEnabled: true,
    })
  }

  services = {
    app,
    auth,
    database,
    functions,
    storage,
  }
}

export function getFirebaseServices(): FirebaseServices {
  if (!services) {
    throw new Error(
      'Firebase no está configurado. Completa las variables VITE_FIREBASE_* requeridas.',
    )
  }
  return services
}
