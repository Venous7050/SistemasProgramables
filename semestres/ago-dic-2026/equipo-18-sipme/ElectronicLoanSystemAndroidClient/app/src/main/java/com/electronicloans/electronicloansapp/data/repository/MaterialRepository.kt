package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.MaterialRequest
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.dto.PagedResponse
import com.electronicloans.electronicloansapp.data.remote.ApiService

class MaterialRepository(
    private val apiService: ApiService
) {
    suspend fun getMaterials(
        page: Int = 1,
        size: Int = 10,
        name: String? = null,
        withoutBucket: Boolean = false
    ): PagedResponse<MaterialResponseDto> =
        apiService.getMaterials(page, size, name, withoutBucket)

    suspend fun getAllMaterials(
        name: String? = null,
        withoutBucket: Boolean = false
    ): List<MaterialResponseDto> =
        fetchAllPages { page -> apiService.getMaterials(page = page, size = 25, name = name, withoutBucket = withoutBucket) }

    suspend fun getMaterial(id: Int): MaterialResponseDto =
        apiService.getMaterial(id)

    suspend fun createMaterial(request: MaterialRequest): MaterialResponseDto =
        apiService.createMaterial(request)

    suspend fun updateMaterial(id: Int, request: MaterialRequest): MaterialResponseDto =
        apiService.updateMaterial(id, request)
}
