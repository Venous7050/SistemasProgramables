package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.BucketDto
import com.electronicloans.electronicloansapp.data.dto.BucketRequest
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.dto.MaterialsRequest
import com.electronicloans.electronicloansapp.data.dto.PagedResponse
import com.electronicloans.electronicloansapp.data.remote.ApiService

class BucketRepository(
    private val apiService: ApiService
) {
    suspend fun getBuckets(page: Int = 1, size: Int = 10): PagedResponse<BucketDto> =
        apiService.buckets(page, size)

    suspend fun createBucket(request: BucketRequest): BucketDto =
        apiService.createBucket(request)

    suspend fun updateBucket(id: Int, request: BucketRequest): BucketDto =
        apiService.updateBucket(id, request)

    suspend fun deleteBucket(id: Int) =
        apiService.deleteBucket(id)

    suspend fun getBucketMaterials(
        bucketId: Int,
        page: Int = 1,
        size: Int = 10
    ): PagedResponse<MaterialResponseDto> =
        apiService.bucketMaterials(bucketId, page, size)

    suspend fun addMaterials(bucketId: Int, materialIds: List<Int>) =
        apiService.addMaterials(bucketId, MaterialsRequest(materialIds))

    suspend fun removeMaterials(bucketId: Int, materialIds: List<Int>) =
        apiService.removeMaterials(bucketId, MaterialsRequest(materialIds))
}
