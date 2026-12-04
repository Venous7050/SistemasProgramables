package com.electronicloans.electronicloansapp.presentation.loans

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeFormSheet
import com.electronicloans.electronicloansapp.presentation.common.SpeSearchSelectField

@Composable
fun LoanFormSheet(
    students: List<StudentDto>,
    materials: List<MaterialResponseDto>,
    isLoadingOptions: Boolean,
    isSaving: Boolean,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (materialId: Int?, studentUserId: String?) -> Unit
) {
    var selectedStudent by remember { mutableStateOf<StudentDto?>(null) }
    var selectedMaterial by remember { mutableStateOf<MaterialResponseDto?>(null) }

    SpeFormSheet(
        title = "Registrar Préstamo",
        subtitle = "Selecciona el estudiante y el material a prestar.",
        onDismiss = onDismiss
    ) {
        errorMessage?.let { SpeAlertError(message = it) }

        SpeSearchSelectField(
            label = "Estudiante",
            selectedText = selectedStudent?.let { "${it.user.name} ${it.user.lastName} · ${it.controlNumber}" },
            placeholder = "Seleccionar estudiante...",
            items = students,
            itemTitle = { "${it.user.name} ${it.user.lastName}" },
            itemSubtitle = { "${it.controlNumber} · ${it.user.email}" },
            enabled = !isSaving,
            isLoading = isLoadingOptions,
            onSelect = { selectedStudent = it }
        )

        SpeSearchSelectField(
            label = "Material",
            selectedText = selectedMaterial?.let { "${it.name} · ${it.materialUid}" },
            placeholder = "Seleccionar material...",
            items = materials,
            itemTitle = { it.name },
            itemSubtitle = { it.materialUid },
            enabled = !isSaving,
            isLoading = isLoadingOptions,
            onSelect = { selectedMaterial = it }
        )

        Button(
            onClick = { onSubmit(selectedMaterial?.id, selectedStudent?.user?.id) },
            enabled = !isSaving && !isLoadingOptions,
            shape = RoundedCornerShape(10.dp),
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
        ) {
            if (isSaving) {
                CircularProgressIndicator(
                    modifier = Modifier.size(18.dp),
                    strokeWidth = 2.dp,
                    color = MaterialTheme.colorScheme.onPrimary
                )
                Spacer(Modifier.width(8.dp))
                Text("Guardando...")
            } else {
                Text("Guardar Préstamo")
            }
        }
    }
}
