package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.PagedResponse
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.data.dto.StudentRequest
import com.electronicloans.electronicloansapp.data.remote.ApiService

class StudentRepository(
    private val apiService: ApiService
) {
    suspend fun getStudents(
        page: Int = 1,
        size: Int = 10,
        name: String? = null
    ): PagedResponse<StudentDto> =
        apiService.students(page, size, name)

    suspend fun getAllStudents(): List<StudentDto> =
        fetchAllPages { page -> apiService.students(page = page, size = 25) }

    suspend fun createStudent(request: StudentRequest): StudentDto =
        apiService.createStudent(request)

    suspend fun updateStudent(id: Int, request: StudentRequest): StudentDto =
        apiService.updateStudent(id, request)
}
