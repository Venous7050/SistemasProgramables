/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento lan check del proyecto MotoSOS.
 */
import { access, readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { X509Certificate } from 'node:crypto'
import { lanConfig, lanInterfaces } from '../server/lan-config.mjs'
const interfaces = lanInterfaces()
console.log('Direcciones de esta PC (no identifican por sí solas la red del casco):')
for (const item of interfaces) console.log(`  ${item.name}: ${item.address}`)
try {
  const config = lanConfig()
  const exists = async (path) =>
    Boolean(path) &&
    (await access(path).then(
      () => true,
      () => false,
    ))
  const built = await readFile(resolve(config.dist, 'lan-build.json'), 'utf8').then(
    (value) => {
      const marker = JSON.parse(value)
      return marker.target === 'lan' && marker.adminApi === 'same-origin'
    },
    () => false,
  )
  let certificateMatches = false
  if (await exists(config.cert)) {
    const cert = new X509Certificate(await readFile(config.cert))
    certificateMatches =
      Boolean(cert.checkIP(config.host)) &&
      Date.parse(cert.validTo) > Date.now() &&
      Date.parse(cert.validFrom) <= Date.now()
  }
  console.log(
    JSON.stringify(
      {
        url: config.origin,
        buildLAN: built,
        certificadoParaEstaIP: certificateMatches,
        archivoClavePresente: await exists(config.key),
        destinoAPILoopbackConfigurado: Boolean(config.target),
        firebaseNecesitaInternet: true,
        confianzaDelCertificadoEnOtrosDispositivos: 'Pendiente de validar en cada dispositivo',
        hardware: 'No comprobado; no se conectó al casco',
      },
      null,
      2,
    ),
  )
  console.log('Este diagnóstico no inicia servidores, modifica Firebase ni envía órdenes.')
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
