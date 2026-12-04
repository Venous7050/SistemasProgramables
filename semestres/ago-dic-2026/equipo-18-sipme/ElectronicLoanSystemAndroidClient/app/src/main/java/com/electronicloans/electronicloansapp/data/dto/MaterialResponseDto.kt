package com.electronicloans.electronicloansapp.data.dto

data class MaterialResponseDto(
    val id: Int,
    val materialUid: String,
    val name: String
)

data class MaterialRequest(
    val materialUid: String,
    val name: String
)
