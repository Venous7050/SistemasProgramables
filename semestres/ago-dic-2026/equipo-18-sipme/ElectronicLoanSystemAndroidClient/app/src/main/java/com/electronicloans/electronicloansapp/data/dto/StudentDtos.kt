package com.electronicloans.electronicloansapp.data.dto

data class StudentDto(
    val id: Int,
    val controlNumber: String,
    val semester: Int,
    val user: UserDto,
    val group: GroupDto?
)

data class UserRequest(
    val userName: String,
    val name: String,
    val lastName: String,
    val email: String,
    val password: String?
)

data class StudentDetails(
    val controlNumber: String,
    val semester: Int,
    val groupId: Int,
    val pin: String
)

data class StudentRequest(
    val user: UserRequest,
    val student: StudentDetails
)
