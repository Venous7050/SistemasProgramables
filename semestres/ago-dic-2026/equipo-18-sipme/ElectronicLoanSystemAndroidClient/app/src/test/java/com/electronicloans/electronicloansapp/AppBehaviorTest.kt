package com.electronicloans.electronicloansapp

import com.electronicloans.electronicloansapp.ui.*
import org.junit.Assert.*
import org.junit.Test

class AppBehaviorTest {
    @Test fun studentOnlyHasReadModules() {
        assertEquals(listOf(Module.HOME, Module.MATERIALS, Module.LOANS), allowedModules("Student"))
        assertEquals(Module.entries.toList(), allowedModules("Admin"))
    }
    @Test fun semesterBoundariesAreValidated() {
        assertEquals(13, number(mapOf("semester" to "13"), "semester", 1, 13))
        for (value in listOf("0", "14", "abc")) {
            assertThrows(IllegalArgumentException::class.java) { number(mapOf("semester" to value), "semester", 1, 13) }
        }
    }
    @Test fun invalidMaterialNamesAreRejected() {
        assertThrows(IllegalArgumentException::class.java) { required(mapOf("name" to "  abc "), "name", 5, 50) }
        assertEquals("Resistencia", required(mapOf("name" to " Resistencia "), "name", 5, 50))
    }
    @Test fun connectionErrorsAreActionable() {
        assertTrue(errorText(java.io.IOException()).contains("conexión"))
    }
}
