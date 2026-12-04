package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.data.dto.GroupRequest
import com.electronicloans.electronicloansapp.data.dto.PagedResponse
import com.electronicloans.electronicloansapp.data.remote.ApiService

class GroupRepository(
    private val apiService: ApiService
) {
    suspend fun getGroups(
        page: Int = 1,
        size: Int = 10,
        name: String? = null
    ): PagedResponse<GroupDto> =
        apiService.groups(page, size, name)

    suspend fun getAllGroups(): List<GroupDto> =
        fetchAllPages { page -> apiService.groups(page = page, size = 25) }

    suspend fun createGroup(request: GroupRequest): GroupDto =
        apiService.createGroup(request)

    suspend fun updateGroup(id: Int, request: GroupRequest): GroupDto =
        apiService.updateGroup(id, request)
}
