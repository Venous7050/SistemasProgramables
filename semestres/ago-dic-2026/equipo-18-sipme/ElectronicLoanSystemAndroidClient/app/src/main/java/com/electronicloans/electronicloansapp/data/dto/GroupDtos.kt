package com.electronicloans.electronicloansapp.data.dto

data class GroupDto(
    val id: Int,
    val name: String,
    val period: String,
    val schedule: String
)

data class GroupRequest(
    val name: String,
    val period: String,
    val schedule: String
)
