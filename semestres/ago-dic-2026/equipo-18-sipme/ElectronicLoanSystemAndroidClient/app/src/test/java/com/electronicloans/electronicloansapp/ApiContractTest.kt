package com.electronicloans.electronicloansapp

import com.electronicloans.electronicloansapp.data.remote.RetrofitClient
import com.electronicloans.electronicloansapp.data.dto.*
import com.electronicloans.electronicloansapp.ui.errorText
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.Assert.*
import org.junit.After
import org.junit.Before
import org.junit.Test
import retrofit2.HttpException

class ApiContractTest {
    private lateinit var server: MockWebServer
    @Before fun setup() { server = MockWebServer(); server.start() }
    @After fun teardown() { server.shutdown() }
    private fun api() = RetrofitClient.create(server.url("/").toString()) { "test-token" }
    @Test fun paginatedMaterialsUseBearerAndFilters() = runBlocking {
        server.enqueue(MockResponse().setBody("""{"items":[{"id":4,"name":"Sensor","materialUid":"ABC"}],"currentPage":2,"pageSize":10,"totalCount":11,"totalPages":2,"hasPrevious":true,"hasNext":false}"""))
        val result = api().getMaterials(2, name = "Sensor", withoutBucket = true)
        assertEquals("Sensor", result.items.single().name)
        assertFalse(result.hasNext)
        val request = server.takeRequest()
        assertEquals("Bearer test-token", request.getHeader("Authorization"))
        assertEquals("2", request.requestUrl!!.queryParameter("page"))
        assertEquals("true", request.requestUrl!!.queryParameter("withoutBucket"))
    }
    @Test fun loanRequestUsesUserIdAndMaterialId() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(409).setBody("""{"detail":"Material ocupado"}"""))
        try { api().createLoan(LoanRequest(8, "student-id")); fail("Expected conflict") }
        catch (e: HttpException) { assertEquals("Material ocupado", errorText(e)) }
        val request = server.takeRequest()
        assertEquals("/api/loans", request.path)
        val body = request.body.readUtf8()
        assertTrue(body.contains("\"userId\":\"student-id\""))
        assertTrue(body.contains("\"materialId\":8"))
    }
    @Test fun forbiddenIsReported() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(403))
        try { api().groups(); fail("Expected forbidden") }
        catch (e: HttpException) { assertTrue(errorText(e).contains("permiso")) }
    }
}
