/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento demo environment del proyecto MotoSOS.
 */
export const demoProject = 'demo-motosos-correcciones'
export const emulatorEnvironment = {
  GCLOUD_PROJECT: demoProject,
  FIREBASE_AUTH_EMULATOR_HOST: '127.0.0.1:19099',
  FIREBASE_DATABASE_EMULATOR_HOST: '127.0.0.1:19000',
  FIREBASE_STORAGE_EMULATOR_HOST: '127.0.0.1:19199',
  FIREBASE_CONFIG: JSON.stringify({
    projectId: demoProject,
    databaseURL: `http://127.0.0.1:19000?ns=${demoProject}`,
    storageBucket: `${demoProject}.appspot.com`,
  }),
}
export const demoWebEnvironment = {
  ...emulatorEnvironment,
  VITE_USE_EMULATORS: 'true',
  VITE_FIREBASE_PROJECT_ID: demoProject,
  VITE_FIREBASE_API_KEY: 'demo-public-key',
  VITE_FIREBASE_AUTH_DOMAIN: `${demoProject}.firebaseapp.com`,
  VITE_FIREBASE_DATABASE_URL: `http://127.0.0.1:19000?ns=${demoProject}`,
  VITE_FIREBASE_APP_ID: '1:123456:web:demo',
  VITE_FIREBASE_STORAGE_BUCKET: `${demoProject}.appspot.com`,
  VITE_FIREBASE_APPCHECK_SITE_KEY: '',
  VITE_ADMIN_API_URL: 'http://127.0.0.1:15002',
  VITE_CAMERA_GATEWAY_URL: '',
  VITE_DATA_MODE: 'projections',
}
