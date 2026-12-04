package com.electronicloans.electronicloansapp

import com.electronicloans.electronicloansapp.data.remote.RetrofitClient
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.TokenStore
import com.electronicloans.electronicloansapp.presentation.faceid.FaceIdViewModel
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class SimpleTokenStore(private var token: String? = "student-jwt") : TokenStore {
    override fun read(): String? = token
    override fun save(token: String) {
        this.token = token
    }

    override fun clear() {
        token = null
    }
}

class FaceIdTest {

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
    fun getFaceIdStatusReadsRegisteredFlagAndFallsBackOnNotFound(): Unit = runBlocking {
        val store = SimpleTokenStore()
        lateinit var authRepo: AuthRepository
        val api = RetrofitClient.create(server.url("/").toString()) { authRepo.currentToken() }
        authRepo = AuthRepository(store) { api }

        server.enqueue(MockResponse().setBody("""{"registered":true}"""))
        assertEquals(true, authRepo.getFaceIdStatus())
        val firstReq = server.takeRequest()
        assertEquals("GET", firstReq.method)
        assertEquals("/api/auth/embedding", firstReq.path)
        assertEquals("Bearer student-jwt", firstReq.getHeader("Authorization"))

        server.enqueue(MockResponse().setBody("""{"registered":false}"""))
        assertEquals(false, authRepo.getFaceIdStatus())
        server.takeRequest()

        server.enqueue(MockResponse().setResponseCode(404))
        assertNull(authRepo.getFaceIdStatus())
        server.takeRequest()
    }

    @Test
    fun registerFaceEmbeddingSendsMultipartImageWithBearerToken(): Unit = runBlocking {
        val store = SimpleTokenStore()
        lateinit var authRepo: AuthRepository
        val api = RetrofitClient.create(server.url("/").toString()) { authRepo.currentToken() }
        authRepo = AuthRepository(store) { api }

        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { authRepo.registerFaceEmbedding(ByteArray(0)) }
        }

        server.enqueue(MockResponse().setResponseCode(204))
        val fakeJpeg = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 0xFF.toByte(), 0xD9.toByte())
        authRepo.registerFaceEmbedding(fakeJpeg, "rostro.jpg")

        val req = server.takeRequest()
        assertEquals("POST", req.method)
        assertEquals("/api/auth/embedding", req.path)
        assertEquals("Bearer student-jwt", req.getHeader("Authorization"))
        val contentType = req.getHeader("Content-Type").orEmpty()
        assertTrue(contentType.startsWith("multipart/form-data"))
        val bodyText = req.body.readUtf8()
        assertTrue(bodyText.contains("name=\"file\""))
        assertTrue(bodyText.contains("filename=\"rostro.jpg\""))
        assertTrue(bodyText.contains("Content-Type: image/jpeg"))
    }

    @Test
    fun removeFaceEmbeddingCallsDeleteEndpoint(): Unit = runBlocking {
        val store = SimpleTokenStore()
        lateinit var authRepo: AuthRepository
        val api = RetrofitClient.create(server.url("/").toString()) { authRepo.currentToken() }
        authRepo = AuthRepository(store) { api }

        server.enqueue(MockResponse().setResponseCode(204))
        authRepo.removeFaceEmbedding()

        val req = server.takeRequest()
        assertEquals("DELETE", req.method)
        assertEquals("/api/auth/embedding", req.path)
        assertEquals("Bearer student-jwt", req.getHeader("Authorization"))
    }

    @Test
    fun viewModelManagesCaptureAndDeleteDialogTransitions() {
        val repo = AuthRepository(SimpleTokenStore()) {
            error("Not needed in this test")
        }
        val vm = FaceIdViewModel(repo)

        assertFalse(vm.uiState.value.isCaptureMode)
        vm.startCapture()
        assertTrue(vm.uiState.value.isCaptureMode)
        assertNull(vm.uiState.value.capturedPhoto)

        // Cannot cancel capture when face is not yet registered
        vm.cancelCapture()
        assertTrue(vm.uiState.value.isCaptureMode)

        vm.onPhotoCaptured(byteArrayOf(1, 2, 3))
        assertNotNull(vm.uiState.value.capturedPhoto)

        vm.retakePhoto()
        assertNull(vm.uiState.value.capturedPhoto)
        assertTrue(vm.uiState.value.isCaptureMode)

        vm.onCaptureError("Error de cámara")
        assertEquals("Error de cámara", vm.uiState.value.errorMessage)
        vm.dismissError()
        assertNull(vm.uiState.value.errorMessage)

        vm.requestDelete()
        assertTrue(vm.uiState.value.showDeleteConfirm)
        vm.dismissDelete()
        assertFalse(vm.uiState.value.showDeleteConfirm)
    }
}
