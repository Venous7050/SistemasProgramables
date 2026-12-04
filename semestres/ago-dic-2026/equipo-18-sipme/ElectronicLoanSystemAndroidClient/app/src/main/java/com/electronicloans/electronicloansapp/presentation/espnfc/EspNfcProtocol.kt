package com.electronicloans.electronicloansapp.presentation.espnfc

import com.electronicloans.electronicloansapp.data.repository.EspCardCredentials

object EspNfcProtocol {

    val AID_BYTES = byteArrayOf(
        0xF0.toByte(),
        0x53,
        0x50,
        0x45,
        0x4C,
        0x4F,
        0x41,
        0x4E
    ) // "F05350454C4F414E" ("SPE_LOAN")

    val SW_OK = byteArrayOf(0x90.toByte(), 0x00)
    val SW_CONDITIONS_NOT_SATISFIED = byteArrayOf(0x69, 0x85.toByte())
    val SW_INS_NOT_SUPPORTED = byteArrayOf(0x6D, 0x00)

    fun isSelectAidApdu(apdu: ByteArray?): Boolean {
        if (apdu == null || apdu.size < 5 + AID_BYTES.size) return false
        val cla = apdu[0].toInt() and 0xFF
        val ins = apdu[1].toInt() and 0xFF
        val p1 = apdu[2].toInt() and 0xFF
        val p2 = apdu[3].toInt() and 0xFF
        val lc = apdu[4].toInt() and 0xFF
        if (cla != 0x00 || ins != 0xA4 || p1 != 0x04 || p2 != 0x00) return false
        if (lc != AID_BYTES.size || apdu.size < 5 + lc) return false
        for (i in AID_BYTES.indices) {
            if (apdu[5 + i] != AID_BYTES[i]) return false
        }
        return true
    }

    fun buildCredentialsPayload(credentials: EspCardCredentials): String =
        "${credentials.controlNumber}|${credentials.nip}"

    fun buildCardResponse(
        commandApdu: ByteArray?,
        credentials: EspCardCredentials?,
        isHceEnabled: Boolean
    ): ByteArray {
        if (!isSelectAidApdu(commandApdu)) return SW_INS_NOT_SUPPORTED
        if (!isHceEnabled || credentials == null) return SW_CONDITIONS_NOT_SATISFIED
        if (credentials.controlNumber.isBlank() || credentials.nip.isBlank()) {
            return SW_CONDITIONS_NOT_SATISFIED
        }
        val payload = buildCredentialsPayload(credentials).toByteArray(Charsets.UTF_8)
        return payload + SW_OK
    }
}
