package com.electronicloans.electronicloansapp.data.dto

data class BucketDto(
    val id: Int,
    val bucketNumber: Int,
    val name: String
)

data class BucketRequest(
    val bucketNumber: Int,
    val name: String,
    val materialIds: List<Int> = emptyList()
)

data class MaterialsRequest(
    val materialIds: List<Int>
)
