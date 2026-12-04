package com.electronicloans.electronicloansapp

import com.electronicloans.electronicloansapp.data.dto.AuthDto
import com.electronicloans.electronicloansapp.data.dto.LoginEspRequest
import com.electronicloans.electronicloansapp.data.dto.LoginRequest
import com.electronicloans.electronicloansapp.data.dto.UserDto
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.EspCardCredentials
import com.electronicloans.electronicloansapp.data.repository.EspCardStore
import com.electronicloans.electronicloansapp.data.repository.TokenStore
import com.electronicloans.electronicloansapp.presentation.espnfc.EspNfcProtocol
import com.electronicloans.electronicloansapp.presentation.espnfc.EspNfcViewModel
import com.electronicloans.electronicloansapp.presentation.espnfc.NfcTagWriter
import com.electronicloans.electronicloansapp.presentation.espnfc.NfcWriteResult
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EspNfcTest {

    @Test
    fun hceProtocolBuildsValidSelectResponse() {
        val creds = EspCardCredentials(controlNumber = "21210001", nip = "1234")
        val selectApdu = byteArrayOf(
            0x00, 0xA4.toByte(), 0x04, 0x00, 0x08,
            0xF0.toByte(), 0x53, 0x50, 0x45, 0x4C, 0x4F, 0x41, 0x4E, 0x00
        )
        val response = EspNfcProtocol.buildCardResponse(selectApdu, creds, isHceEnabled = true)
        assertEquals("21210001|1234", String(response.copyOfRange(0, response.size - 2), Charsets.UTF_8))
        assertEquals(0x90.toByte(), response[response.size - 2])
        assertEquals(0x00.toByte(), response[response.size - 1])
    }

    @Test
    fun padBlock16PadsWithZerosAndRejectsOverflow() {
        val block = NfcTagWriter.padBlock16("21210001")
        assertEquals(16, block.size)
        val expected = "21210001".toByteArray(Charsets.UTF_8) + ByteArray(8)
        assertArrayEquals(expected, block)

        var threw = false
        try {
            NfcTagWriter.padBlock16("12345678901234567")
        } catch (_: IllegalArgumentException) {
            threw = true
        }
        assertTrue(threw)
    }

    @Test
    fun viewModelManagesTagWriteStateTransitions() {
        val fakeTokenStore = object : TokenStore {
            override fun read(): String? = null
            override fun save(token: String) = Unit
            override fun clear() = Unit
        }
        val fakeCardStore = object : EspCardStore {
            var card: EspCardCredentials? = EspCardCredentials("21210001", "1234")
            var enabled = true
            override fun readEspCard(): EspCardCredentials? = card
            override fun saveEspCard(credentials: EspCardCredentials) { card = credentials }
            override fun isHceEnabled(): Boolean = enabled
            override fun setHceEnabled(enabled: Boolean) { this.enabled = enabled }
            override fun clearEspCard() { card = null; enabled = false }
        }
        val repo = AuthRepository(fakeTokenStore, fakeCardStore) {
            error("Not needed in this test")
        }
        val vm = EspNfcViewModel(repo)

        assertFalse(vm.uiState.value.isWritingTag)
        vm.startWritingTag()
        assertTrue(vm.uiState.value.isWritingTag)

        vm.onTagWriteResult(NfcWriteResult.Success("Grabado"))
        assertFalse(vm.uiState.value.isWritingTag)
        assertEquals("Grabado", vm.uiState.value.successMessage)

        vm.startWritingTag()
        assertTrue(vm.uiState.value.isWritingTag)
        vm.cancelWritingTag()
        assertFalse(vm.uiState.value.isWritingTag)

        vm.startWritingTag()
        vm.onTagWriteResult(NfcWriteResult.Error("Error NFC"))
        assertFalse(vm.uiState.value.isWritingTag)
        assertEquals("Error NFC", vm.uiState.value.errorMessage)
    }
}
