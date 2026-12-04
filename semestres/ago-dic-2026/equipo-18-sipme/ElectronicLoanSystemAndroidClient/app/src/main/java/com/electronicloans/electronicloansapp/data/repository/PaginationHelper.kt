package com.electronicloans.electronicloansapp.data.repository

import com.electronicloans.electronicloansapp.data.dto.PagedResponse

internal suspend fun <T> fetchAllPages(
    fetch: suspend (page: Int) -> PagedResponse<T>
): List<T> {
    val result = mutableListOf<T>()
    var nextPage = 1
    do {
        val response = fetch(nextPage)
        result.addAll(response.items)
        nextPage++
    } while (response.hasNext)
    return result
}
