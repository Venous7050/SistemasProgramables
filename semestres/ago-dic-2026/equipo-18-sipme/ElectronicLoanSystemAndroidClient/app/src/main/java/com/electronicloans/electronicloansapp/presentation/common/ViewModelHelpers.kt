package com.electronicloans.electronicloansapp.presentation.common

import com.electronicloans.electronicloansapp.data.remote.ApiErrorParser
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import kotlinx.coroutines.CancellationException

internal suspend inline fun executeRepoCall(
    authRepository: AuthRepository,
    crossinline onError: (String) -> Unit,
    crossinline block: suspend () -> Unit
) {
    try {
        block()
    } catch (e: CancellationException) {
        throw e
    } catch (e: Throwable) {
        if (ApiErrorParser.isUnauthorized(e)) {
            authRepository.logout("La sesión no es válida. Inicia sesión nuevamente.")
        } else {
            onError(ApiErrorParser.parse(e))
        }
    }
}
