package com.electronicloans.electronicloansapp.domain.model

import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

object FormValidators {

    private val EMAIL_REGEX = Regex("^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$")
    private val PIN_REGEX = Regex("^[1-9A-D]{4}$")
    private val DATE_FORMATTER = DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")

    fun requiredText(
        raw: String?,
        fieldLabel: String,
        minLength: Int = 1,
        maxLength: Int = Int.MAX_VALUE
    ): String {
        val trimmed = raw.orEmpty().trim()
        require(trimmed.length in minLength..maxLength) {
            "Revisa el campo $fieldLabel (longitud mínima $minLength${if (maxLength < Int.MAX_VALUE) ", máxima $maxLength" else ""})."
        }
        return trimmed
    }

    fun numberInRange(
        raw: String?,
        fieldLabel: String,
        min: Int = 1,
        max: Int = Int.MAX_VALUE
    ): Int {
        val parsed = raw?.trim()?.toIntOrNull()
        require(parsed != null && parsed in min..max) {
            "Revisa el campo $fieldLabel: debe ser un número entre $min y $max."
        }
        return parsed
    }

    fun validEmail(raw: String?): String {
        val trimmed = requiredText(raw, "Correo")
        require(EMAIL_REGEX.matches(trimmed)) {
            "El correo no es válido."
        }
        return trimmed
    }

    fun validLoginPassword(raw: String?): String {
        val value = raw.orEmpty()
        require(value.length in 8..50) {
            "Ingresa una contraseña de 8 a 50 caracteres."
        }
        return value
    }

    fun validStudentPassword(raw: String?, isEditing: Boolean): String? {
        val value = raw.orEmpty().ifBlank { null }
        require((value != null || isEditing) && (value == null || value.length in 8..100)) {
            "La contraseña debe tener entre 8 y 100 caracteres."
        }
        return value
    }

    fun validPin(raw: String?): String {
        val trimmed = requiredText(raw, "NIP")
        require(PIN_REGEX.matches(trimmed)) {
            "El NIP debe tener 4 caracteres de 1-9 o A-D."
        }
        return trimmed
    }

    fun formatIsoDate(raw: String): String = try {
        val normalized = if (raw.endsWith("Z") || raw.contains('+')) raw else "${raw}Z"
        val instant = Instant.parse(normalized)
        DATE_FORMATTER.withZone(ZoneId.systemDefault()).format(instant)
    } catch (_: Exception) {
        raw
    }
}
