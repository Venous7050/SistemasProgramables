package com.electronicloans.electronicloansapp.data.dto

data class PagedResponse<T>(
    val items: List<T>,
    val currentPage: Int,
    val pageSize: Int,
    val totalCount: Int,
    val totalPages: Int,
    val hasPrevious: Boolean,
    val hasNext: Boolean
)
