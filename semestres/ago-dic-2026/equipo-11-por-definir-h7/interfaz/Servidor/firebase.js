// NAUTILUS-V6 | ENCABEZADO ACADEMICO
// Institucion: Tecnologico Nacional de Mexico, Campus Leon
// Materia: Sistemas Programables
// Periodo: Agosto - Diciembre 2026
// Proyecto: NAUTILUS-V6
// Equipo: 11
// Integrantes:
//   Gonzalez Valderrama Carla Navil
//   Torres Juarez Fabian
//   Campos Govea Johan Yohed
// Archivo: interfaz/Servidor/firebase.js

export function parseFirebaseGps(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const { latitud, longitud } = value;
  if (typeof latitud !== "number" || !Number.isFinite(latitud) || latitud < -90 || latitud > 90) return null;
  if (typeof longitud !== "number" || !Number.isFinite(longitud) || longitud < -180 || longitud > 180) return null;
  return { latitudDeg: latitud, longitudDeg: longitud };
}

let databasePromise;
export function getFirebaseDatabase() {
  if (!databasePromise) databasePromise = openDatabase();
  return databasePromise;
}

async function openDatabase() {
  const databaseURL = process.env.NAUTILUS_FIREBASE_DATABASE_URL;
  if (!databaseURL) return null;
  const [{ initializeApp, applicationDefault }, { getDatabase }] = await Promise.all([
    import("firebase-admin/app"),
    import("firebase-admin/database")
  ]);
  const app = initializeApp({ credential: applicationDefault(), databaseURL });
  return getDatabase(app);
}

export async function listenFirebaseGps(onChange) {
  const database = await getFirebaseDatabase();
  if (!database) return;
  const reference = database.ref("/nautilus/sensores/gps_neo6m");
  reference.on("value", (snapshot) => {
    const gps = parseFirebaseGps(snapshot.val());
    onChange({ conectado: true, gps });
    console.log(gps ? "GPS guardado leído de Firebase" : "Firebase conectado; sin coordenadas GPS válidas");
  }, (error) => {
    onChange({ conectado: false, gps: null });
    console.error("No se pudo leer el GPS de Firebase:", error.message);
  });
}
