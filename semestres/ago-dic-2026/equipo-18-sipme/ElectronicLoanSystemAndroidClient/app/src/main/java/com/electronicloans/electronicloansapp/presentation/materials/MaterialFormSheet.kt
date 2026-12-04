package com.electronicloans.electronicloansapp.presentation.materials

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
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeFormSheet
import com.electronicloans.electronicloansapp.presentation.common.SpeLabeledField

@Composable
fun MaterialFormSheet(
    editing: MaterialResponseDto?,
    isSaving: Boolean,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (name: String, materialUid: String) -> Unit
) {
    var name by remember(editing) { mutableStateOf(editing?.name.orEmpty()) }
    var uid by remember(editing) { mutableStateOf(editing?.materialUid.orEmpty()) }

    SpeFormSheet(
        title = if (editing != null) "Editar Material" else "Crear Material",
        subtitle = "Ingresa el nombre (5 a 50 caracteres) y su identificador único.",
        onDismiss = onDismiss
    ) {
        errorMessage?.let { SpeAlertError(message = it) }

        SpeLabeledField(
            label = "Nombre",
            value = name,
            onValueChange = { name = it },
            placeholder = "Sensor de humedad",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Identificador",
            value = uid,
            onValueChange = { uid = it },
            placeholder = "1254ac",
            enabled = !isSaving
        )

        Button(
            onClick = { onSubmit(name, uid) },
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
