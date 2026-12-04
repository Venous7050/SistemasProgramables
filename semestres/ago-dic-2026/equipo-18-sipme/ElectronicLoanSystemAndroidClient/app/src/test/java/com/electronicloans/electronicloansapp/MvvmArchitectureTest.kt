package com.electronicloans.electronicloansapp

import com.electronicloans.electronicloansapp.data.dto.*
import com.electronicloans.electronicloansapp.data.remote.RetrofitClient
import com.electronicloans.electronicloansapp.data.repository.*
import com.electronicloans.electronicloansapp.domain.model.AppModule
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.espnfc.EspNfcProtocol
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

private class InMemoryTokenStore(initial: String? = null) : TokenStore, EspCardStore {
    var stored: String? = initial
    var espCard: EspCardCredentials? = null
    var hceFlag: Boolean = false

    override fun read(): String? = stored
    override fun save(token: String) { stored = token }
    override fun clear() { stored = null }

    override fun readEspCard(): EspCardCredentials? = espCard
    override fun saveEspCard(credentials: EspCardCredentials) { espCard = credentials }
    override fun isHceEnabled(): Boolean = hceFlag
    override fun setHceEnabled(enabled: Boolean) { hceFlag = enabled }
    override fun clearEspCard() {
        espCard = null
        hceFlag = false
    }
}

class MvvmArchitectureTest {

    private lateinit var server: MockWebServer

    @Before
    fun setup() {
        server = MockWebServer()
        server.start()
    }

    @After
    fun teardown() {
        server.shutdown()
    }

    @Test
    fun navigationSectionsMatchWebSidebarPerRole() {
        val adminSections = AppNavigationConfig.visibleSections("Admin")
        assertEquals(listOf("Principal", "Académico", "Inventario", "Operación"), adminSections.map { it.title })

        val studentSections = AppNavigationConfig.visibleSections("Student")
        assertEquals(listOf("Principal", "Inventario", "Operación"), studentSections.map { it.title })
        assertEquals(listOf(AppModule.MATERIALS), studentSections[1].items)
    }

    @Test
    fun userInitialsHandleNamesCorrectly() {
        val user = UserDto("1", "jdoe", "juan", "perez", "j@test.com")
        assertEquals("JP", AppNavigationConfig.userInitials(user))
        assertEquals("SP", AppNavigationConfig.userInitials(null))
    }

    @Test
    fun formValidatorsEnforceDomainRules() {
        assertEquals("test@spe.edu", FormValidators.validEmail(" test@spe.edu "))
        assertThrows(IllegalArgumentException::class.java) { FormValidators.validEmail("invalido") }

        assertEquals("19AD", FormValidators.validPin("19AD"))
        assertThrows(IllegalArgumentException::class.java) { FormValidators.validPin("01AB") }
        assertThrows(IllegalArgumentException::class.java) { FormValidators.validPin("123E") }

        assertNull(FormValidators.validStudentPassword("", isEditing = true))
        assertThrows(IllegalArgumentException::class.java) {
            FormValidators.validStudentPassword("", isEditing = false)
        }
    }

    @Test
    fun authRepositoryLoginVerifyAndLogoutUpdateSessionAndToken() = runBlocking {
        val store = InMemoryTokenStore()
        lateinit var authRepo: AuthRepository
        val api = RetrofitClient.create(server.url("/").toString()) { authRepo.currentToken() }
        authRepo = AuthRepository(store, store) { api }

        server.enqueue(
            MockResponse().setBody(
                """{"user":{"id":"u1","userName":"admin","name":"Ana","lastName":"Lopez","email":"ana@spe.edu"},"role":"Admin","token":"jwt-123"}"""
            )
        )
        val logged = authRepo.login("ana@spe.edu", "password123")
        assertEquals("Admin", logged.role)
        assertEquals("jwt-123", store.stored)
        assertEquals("u1", authRepo.session.value?.user?.id)

        store.saveEspCard(EspCardCredentials("21210001", "12AB"))
        store.setHceEnabled(true)

        authRepo.logout("Sesión cerrada")
        assertNull(store.stored)
        assertNull(store.espCard)
        assertFalse(store.hceFlag)
        assertNull(authRepo.session.value)
        assertEquals("Sesión cerrada", authRepo.sessionExpiredMessage.value)
    }

    @Test
    fun bucketRepositoryAddsAndRemovesMaterials() = runBlocking {
        val api = RetrofitClient.create(server.url("/").toString()) { "tok" }
        val repo = BucketRepository(api)

        server.enqueue(MockResponse().setResponseCode(200))
        server.enqueue(MockResponse().setResponseCode(200))

        repo.addMaterials(5, listOf(10, 11))
        val addReq = server.takeRequest()
        assertEquals("/api/bucket/5/materials/add", addReq.path)
        assertTrue(addReq.body.readUtf8().contains("[10,11]"))

        repo.removeMaterials(5, listOf(10))
        val removeReq = server.takeRequest()
        assertEquals("/api/bucket/5/materials/remove", removeReq.path)
        assertTrue(removeReq.body.readUtf8().contains("[10]"))
    }

    @Test
    fun hceProtocolRespondsWithStudentCredentialsOnlyWhenActive() {
        val selectApdu = byteArrayOf(0x00, 0xA4.toByte(), 0x04, 0x00, 0x08) +
            EspNfcProtocol.AID_BYTES + byteArrayOf(0x00)
        val creds = EspCardCredentials("21210001", "12AB")

        val activeResp = EspNfcProtocol.buildCardResponse(selectApdu, creds, isHceEnabled = true)
        assertArrayEquals("21210001|12AB".toByteArray(Charsets.UTF_8) + EspNfcProtocol.SW_OK, activeResp)

        val pausedResp = EspNfcProtocol.buildCardResponse(selectApdu, creds, isHceEnabled = false)
        assertArrayEquals(EspNfcProtocol.SW_CONDITIONS_NOT_SATISFIED, pausedResp)

        val unknownApdu = byteArrayOf(0x00, 0xB0.toByte(), 0x00, 0x00, 0x04)
        assertArrayEquals(EspNfcProtocol.SW_INS_NOT_SUPPORTED, EspNfcProtocol.buildCardResponse(unknownApdu, creds, true))
    }

    @Test
    fun verifyAndSaveEspCardValidatesAgainstEspEndpoint() = runBlocking {
        val store = InMemoryTokenStore()
        lateinit var authRepo: AuthRepository
        val api = RetrofitClient.create(server.url("/").toString()) { authRepo.currentToken() }
        authRepo = AuthRepository(store, store) { api }

        server.enqueue(
            MockResponse().setBody(
                """{"user":{"id":"s1","userName":"juan","name":"Juan","lastName":"Perez","email":"juan@spe.edu"},"role":"Student","token":"jwt-student"}"""
            )
        )
        authRepo.login("juan@spe.edu", "password123")

        server.enqueue(
            MockResponse().setBody(
                """{"user":{"id":"s1","userName":"juan","name":"Juan","lastName":"Perez","email":"juan@spe.edu"},"role":"Student","token":"esp-jwt"}"""
            )
        )
        val saved = authRepo.verifyAndSaveEspCard(" 21210001 ", " 12AB ")
        assertEquals("21210001", saved.controlNumber)
        assertEquals("12AB", saved.nip)
        assertTrue(store.isHceEnabled())

        server.takeRequest() // login
        val espReq = server.takeRequest()
        assertEquals("/api/auth/login/esp", espReq.path)
        val body = espReq.body.readUtf8()
        assertTrue(body.contains("\"controlNumber\":\"21210001\""))
        assertTrue(body.contains("\"nip\":\"12AB\""))
    }
}
