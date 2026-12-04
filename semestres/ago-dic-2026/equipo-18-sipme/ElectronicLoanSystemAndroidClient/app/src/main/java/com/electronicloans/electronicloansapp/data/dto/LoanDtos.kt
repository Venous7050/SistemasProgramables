package com.electronicloans.electronicloansapp.data.dto

data class LoanDto(
    val id: Int,
    val startDate: String,
    val endDate: String?,
    val material: MaterialResponseDto,
    val user: UserDto
)

data class LoanRequest(
    val materialId: Int,
    val userId: String
)
