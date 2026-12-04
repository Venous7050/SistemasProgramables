package com.electronicloans.electronicloansapp.presentation.groups

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeFormSheet
import com.electronicloans.electronicloansapp.presentation.common.SpeLabeledField

@Composable
fun GroupFormSheet(
    editing: GroupDto?,
    isSaving: Boolean,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (name: String, period: String, schedule: String) -> Unit
) {
    var name by remember(editing) { mutableStateOf(editing?.name.orEmpty()) }
    var period by remember(editing) { mutableStateOf(editing?.period.orEmpty()) }
    var schedule by remember(editing) { mutableStateOf(editing?.schedule.orEmpty()) }

    SpeFormSheet(
        title = if (editing != null) "Editar Grupo" else "Crear Grupo",
        subtitle = "Completa los datos académicos del grupo.",
        onDismiss = onDismiss
    ) {
        errorMessage?.let { SpeAlertError(message = it) }

        SpeLabeledField(
            label = "Nombre",
            value = name,
            onValueChange = { name = it },
            placeholder = "7C",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Periodo",
            value = period,
            onValueChange = { period = it },
            placeholder = "ENERO-JUNIO-2026",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Horario",
            value = schedule,
            onValueChange = { schedule = it },
            placeholder = "10:30-12:15",
            enabled = !isSaving
        )

        Button(
            onClick = { onSubmit(name, period, schedule) },
            enabled = !isSaving,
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
                Text(if (editing != null) "Editar" else "Crear")
            }
        }
    }
}
