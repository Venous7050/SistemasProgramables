package com.electronicloans.electronicloansapp.presentation.espnfc

import android.nfc.FormatException
import android.nfc.NdefMessage
import android.nfc.NdefRecord
import android.nfc.Tag
import android.nfc.tech.MifareClassic
import android.nfc.tech.Ndef
import android.nfc.tech.NdefFormatable
import com.electronicloans.electronicloansapp.data.repository.EspCardCredentials
import java.io.IOException

sealed interface NfcWriteResult {
    data class Success(val message: String) : NfcWriteResult
    data class Error(val message: String) : NfcWriteResult
}

object NfcTagWriter {

    fun createCredentialsNdefMessage(credentials: EspCardCredentials): NdefMessage {
        val payload = EspNfcProtocol.buildCredentialsPayload(credentials)
        return NdefMessage(arrayOf(NdefRecord.createTextRecord("es", payload)))
    }

    internal fun padBlock16(text: String): ByteArray {
        val raw = text.toByteArray(Charsets.UTF_8)
        require(raw.size <= 16) { "El texto excede el tamaño de un bloque MIFARE Classic (16 bytes)." }
        return ByteArray(16).also { raw.copyInto(it) }
    }

    fun writeCredentialsToTag(tag: Tag, credentials: EspCardCredentials): NfcWriteResult {
        if (credentials.controlNumber.isBlank() || credentials.nip.isBlank()) {
            return NfcWriteResult.Error("Las credenciales de la tarjeta están incompletas.")
        }

        val message = createCredentialsNdefMessage(credentials)
        val messageSize = message.toByteArray().size

        Ndef.get(tag)?.let { ndef ->
            return writeNdef(ndef, message, messageSize)
        }

        NdefFormatable.get(tag)?.let { formatable ->
            return formatAndWriteNdef(formatable, message)
        }

        MifareClassic.get(tag)?.let { mifare ->
            return writeMifareClassicBlocks(mifare, credentials)
        }

        return NfcWriteResult.Error(
            "Este tipo de tarjeta no soporta escritura NDEF ni MIFARE Classic en este teléfono. Usa un tag NTAG213/215/216."
        )
    }

    private fun writeNdef(ndef: Ndef, message: NdefMessage, messageSize: Int): NfcWriteResult {
        return try {
            ndef.connect()
            if (!ndef.isWritable) {
                return NfcWriteResult.Error("El tag NFC está protegido contra escritura.")
            }
            if (ndef.maxSize < messageSize) {
                return NfcWriteResult.Error(
                    "Capacidad insuficiente en el tag (${ndef.maxSize} B disponibles, se requieren $messageSize B)."
                )
            }
            ndef.writeNdefMessage(message)
            NfcWriteResult.Success("Tag NFC grabado correctamente. Ya puedes acercarlo al ESP32.")
        } catch (e: FormatException) {
            NfcWriteResult.Error("Formato NDEF inválido: ${e.message ?: "error desconocido"}")
        } catch (e: IOException) {
            NfcWriteResult.Error("Se perdió la conexión con el tag. Mantenlo quieto e inténtalo de nuevo.")
        } catch (e: Exception) {
            NfcWriteResult.Error("No se pudo grabar el tag NFC: ${e.message ?: "error desconocido"}")
        } finally {
            runCatching { ndef.close() }
        }
    }

    private fun formatAndWriteNdef(formatable: NdefFormatable, message: NdefMessage): NfcWriteResult {
        return try {
            formatable.connect()
            formatable.format(message)
            NfcWriteResult.Success("Tarjeta formateada y grabada correctamente. Ya puedes acercarla al ESP32.")
        } catch (e: IOException) {
            NfcWriteResult.Error("Se perdió la conexión al formatear la tarjeta. Inténtalo de nuevo.")
        } catch (e: Exception) {
            NfcWriteResult.Error("No se pudo formatear la tarjeta como NDEF: ${e.message ?: "error desconocido"}")
        } finally {
            runCatching { formatable.close() }
        }
    }

    private fun writeMifareClassicBlocks(
        mifare: MifareClassic,
        credentials: EspCardCredentials
    ): NfcWriteResult {
        return try {
            val controlBlock = padBlock16(credentials.controlNumber)
            val pinBlock = padBlock16(credentials.nip)
            mifare.connect()
            val authed = mifare.authenticateSectorWithKeyA(1, MifareClassic.KEY_DEFAULT)
            if (!authed) {
                return NfcWriteResult.Error("No se pudo autenticar la tarjeta MIFARE Classic con la llave por defecto.")
            }
            mifare.writeBlock(4, controlBlock)
            mifare.writeBlock(5, pinBlock)
            NfcWriteResult.Success("Tarjeta MIFARE Classic grabada correctamente. Ya puedes acercarla al ESP32.")
        } catch (e: IllegalArgumentException) {
            NfcWriteResult.Error(e.message ?: "Los datos exceden el tamaño permitido.")
        } catch (e: IOException) {
            NfcWriteResult.Error("Se perdió la conexión con la tarjeta MIFARE. Mantenla quieta e inténtalo de nuevo.")
        } catch (e: Exception) {
            NfcWriteResult.Error("Error al grabar tarjeta MIFARE Classic: ${e.message ?: "error desconocido"}")
        } finally {
            runCatching { mifare.close() }
        }
    }
}
