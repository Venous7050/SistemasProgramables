package com.electronicloans.electronicloansapp.data.remote

import com.google.gson.JsonParser
import retrofit2.HttpException
import java.io.IOException

object ApiErrorParser {

    fun isUnauthorized(error: Throwable): Boolean =
        error is HttpException && error.code() == 401

    fun parse(error: Throwable): String {
        if (error is HttpException) {
            val raw = try {
                error.response()?.errorBody()?.string()
            } catch (_: Exception) {
                null
            }
            if (!raw.isNullOrBlank()) {
                try {
                    val json = JsonParser.parseString(raw).asJsonObject
                    val errors = json.getAsJsonObject("errors")
                    if (errors != null) {
                        val validationMessages = errors.entrySet()
                            .joinToString("\n") { entry ->
                                entry.value.asJsonArray.joinToString(" ") { it.asString }
                            }
                        if (validationMessages.isNotBlank()) return validationMessages
                    }
                    val message = json.get("detail") ?: json.get("title")
                    if (message != null && !message.isJsonNull && message.asString.isNotBlank()) {
                        return message.asString
                    }
                } catch (_: Exception) {
                }
            }
            return when (error.code()) {
                401 -> "La sesión no es válida. Inicia sesión nuevamente."
                403 -> "No tienes permiso para esta operación."
                409 -> "La operación entra en conflicto con el estado actual. Actualiza e inténtalo de nuevo."
                else -> raw?.takeIf { it.length < 300 && !it.contains('<') }
                    ?: "El servidor no pudo completar la operación (${error.code()})."
            }
        }
        return if (error is IOException) {
            "No se pudo conectar al servidor. Comprueba tu conexión y vuelve a intentar."
        } else {
            error.message ?: "No se pudo completar la operación."
        }
    }
}
