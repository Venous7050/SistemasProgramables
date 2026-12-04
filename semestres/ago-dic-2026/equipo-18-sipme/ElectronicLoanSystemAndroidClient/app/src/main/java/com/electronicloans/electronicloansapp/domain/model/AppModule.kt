package com.electronicloans.electronicloansapp.domain.model

import com.electronicloans.electronicloansapp.data.dto.UserDto

enum class AppModule(
    val title: String,
    val subtitle: String,
    val sectionTitle: String,
    val allowedRoles: Set<String>
) {
    HOME(
        title = "Inicio",
        subtitle = "Resumen del sistema SPE",
        sectionTitle = "Principal",
        allowedRoles = setOf("Admin", "Student")
    ),
    STUDENTS(
        title = "Estudiantes",
        subtitle = "Alta y edición de alumnos",
        sectionTitle = "Académico",
        allowedRoles = setOf("Admin")
    ),
    GROUPS(
        title = "Grupos",
        subtitle = "Periodos y horarios académicos",
        sectionTitle = "Académico",
        allowedRoles = setOf("Admin")
    ),
    MATERIALS(
        title = "Materiales",
        subtitle = "Catálogo de equipo de laboratorio",
        sectionTitle = "Inventario",
        allowedRoles = setOf("Admin", "Student")
    ),
    BUCKETS(
        title = "Cajones",
        subtitle = "Organización y asignación de materiales",
        sectionTitle = "Inventario",
        allowedRoles = setOf("Admin")
    ),
    LOANS(
        title = "Préstamos",
        subtitle = "Control de préstamos y devoluciones",
        sectionTitle = "Operación",
        allowedRoles = setOf("Admin", "Student")
    )
}

data class NavSection(
    val title: String,
    val items: List<AppModule>
)

object AppNavigationConfig {
    private val sectionOrder = listOf("Principal", "Académico", "Inventario", "Operación")

    fun allowedModules(role: String): List<AppModule> =
        AppModule.entries.filter { role in it.allowedRoles }

    fun visibleSections(role: String): List<NavSection> {
        val allowed = allowedModules(role).groupBy { it.sectionTitle }
        return sectionOrder.mapNotNull { title ->
            allowed[title]?.takeIf { it.isNotEmpty() }?.let { NavSection(title = title, items = it) }
        }
    }

    fun userInitials(user: UserDto?): String {
        if (user == null) return "SP"
        val first = user.name.trim().firstOrNull()?.uppercaseChar() ?: 'S'
        val last = user.lastName.trim().firstOrNull()?.uppercaseChar() ?: 'P'
        return "$first$last"
    }
}
