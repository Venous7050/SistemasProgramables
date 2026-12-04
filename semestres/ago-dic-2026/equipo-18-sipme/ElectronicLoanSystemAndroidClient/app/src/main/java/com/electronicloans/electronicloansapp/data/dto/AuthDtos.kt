package com.electronicloans.electronicloansapp.data.dto

data class UserDto(
    val id: String,
    val userName: String,
    val name: String,
    val lastName: String,
    val email: String
)

data class AuthDto(
    val user: UserDto,
    val role: String,
    val token: String? = null
)

data class LoginRequest(
    val email: String,
    val password: String
)

data class LoginEspRequest(
    val controlNumber: String,
    val nip: String
)

data class FaceEmbeddingStatusDto(
    val registered: Boolean
)
