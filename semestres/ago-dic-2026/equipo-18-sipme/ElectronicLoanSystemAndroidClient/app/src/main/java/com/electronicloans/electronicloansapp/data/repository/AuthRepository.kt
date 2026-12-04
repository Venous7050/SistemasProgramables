package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.AuthDto
import com.electronicloans.electronicloansapp.data.dto.LoginEspRequest
import com.electronicloans.electronicloansapp.data.dto.LoginRequest
import com.electronicloans.electronicloansapp.data.remote.ApiService
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.HttpException

interface TokenStore {
    fun read(): String?
    fun save(token: String)
    fun clear()
}

class AuthRepository(
    private val tokenStore: TokenStore,
    private val espCardStore: EspCardStore? = null,
    private val apiProvider: () -> ApiService
) {
    private var currentToken: String? = tokenStore.read()

    private val _session = MutableStateFlow<AuthDto?>(null)
    val session: StateFlow<AuthDto?> = _session.asStateFlow()

    private val _sessionExpiredMessage = MutableStateFlow<String?>(null)
    val sessionExpiredMessage: StateFlow<String?> = _sessionExpiredMessage.asStateFlow()

    fun currentToken(): String? = currentToken

    fun hasSavedSession(): Boolean = currentToken != null

    suspend fun verifySession(): AuthDto {
        val result = apiProvider().verify()
        validateRole(result.role)
        _session.value = result
        _sessionExpiredMessage.value = null
        return result
    }

    suspend fun login(email: String, password: String): AuthDto {
        val result = apiProvider().login(LoginRequest(email.trim(), password))
        return persistSession(result)
    }

    suspend fun verifyAndSaveEspCard(controlNumber: String, nip: String): EspCardCredentials {
        val trimmedControl = controlNumber.trim()
        val trimmedNip = nip.trim()
        val result = apiProvider().loginEsp(
            LoginEspRequest(controlNumber = trimmedControl, nip = trimmedNip)
        )
        val activeUserId = _session.value?.user?.id
        if (activeUserId != null) {
            require(result.user.id == activeUserId) {
                "El número de control no corresponde a la cuenta con sesión iniciada."
            }
        }
        val credentials = EspCardCredentials(controlNumber = trimmedControl, nip = trimmedNip)
        espCardStore?.saveEspCard(credentials)
        espCardStore?.setHceEnabled(true)
        return credentials
    }

    fun getEspCard(): EspCardCredentials? = espCardStore?.readEspCard()

    fun isHceEnabled(): Boolean = espCardStore?.isHceEnabled() == true

    fun setHceEnabled(enabled: Boolean) {
        espCardStore?.setHceEnabled(enabled)
    }

    fun clearEspCard() {
        espCardStore?.clearEspCard()
    }

    suspend fun getFaceIdStatus(): Boolean? {
        return try {
            apiProvider().getFaceEmbeddingStatus().registered
        } catch (e: HttpException) {
            if (e.code() == 404 || e.code() == 405) null else throw e
        }
    }

    suspend fun registerFaceEmbedding(imageBytes: ByteArray, fileName: String = "face.jpg") {
        require(imageBytes.isNotEmpty()) { "La imagen del rostro está vacía." }
        val requestBody = imageBytes.toRequestBody("image/jpeg".toMediaType())
        val part = MultipartBody.Part.createFormData("file", fileName, requestBody)
        apiProvider().uploadFaceEmbedding(part)
    }

    suspend fun removeFaceEmbedding() {
        apiProvider().deleteFaceEmbedding()
    }

    fun logout(message: String? = null) {
        currentToken = null
        tokenStore.clear()
        espCardStore?.clearEspCard()
        _session.value = null
        _sessionExpiredMessage.value = message
    }

    fun clearExpiredMessage() {
        _sessionExpiredMessage.value = null
    }

    private fun persistSession(result: AuthDto): AuthDto {
        val newToken = result.token
        require(!newToken.isNullOrBlank()) { "El servidor no devolvió una sesión válida." }
        validateRole(result.role)
        tokenStore.save(newToken)
        currentToken = newToken
        _session.value = result
        _sessionExpiredMessage.value = null
        return result
    }

    private fun validateRole(role: String) {
        require(role in listOf("Admin", "Student")) {
            "El rol no tiene acceso a esta aplicación."
        }
    }
}
