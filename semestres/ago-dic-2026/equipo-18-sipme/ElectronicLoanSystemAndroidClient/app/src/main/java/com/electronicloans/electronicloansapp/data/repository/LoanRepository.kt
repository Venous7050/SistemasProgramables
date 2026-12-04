package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.LoanDto
import com.electronicloans.electronicloansapp.data.dto.LoanRequest
import com.electronicloans.electronicloansapp.data.dto.PagedResponse
import com.electronicloans.electronicloansapp.data.remote.ApiService

class LoanRepository(
    private val apiService: ApiService
) {
    suspend fun getLoans(
        page: Int = 1,
        size: Int = 10,
        status: String? = null
    ): PagedResponse<LoanDto> =
        apiService.loans(page, size, status)

    suspend fun createLoan(materialId: Int, userId: String): LoanDto =
        apiService.createLoan(LoanRequest(materialId = materialId, userId = userId))

    suspend fun returnLoan(id: Int): LoanDto =
        apiService.returnLoan(id)
}
