package com.electronicloans.electronicloansapp.presentation.students

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeFormSheet
import com.electronicloans.electronicloansapp.presentation.common.SpeLabeledField
import com.electronicloans.electronicloansapp.presentation.common.SpeSearchSelectField

@Composable
fun StudentFormSheet(
    editing: StudentDto?,
    groups: List<GroupDto>,
    isLoadingGroups: Boolean,
    isSaving: Boolean,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (StudentFormInput) -> Unit
) {
    var userName by remember(editing) { mutableStateOf(editing?.user?.userName.orEmpty()) }
    var name by remember(editing) { mutableStateOf(editing?.user?.name.orEmpty()) }
    var lastName by remember(editing) { mutableStateOf(editing?.user?.lastName.orEmpty()) }
    var email by remember(editing) { mutableStateOf(editing?.user?.email.orEmpty()) }
    var password by remember(editing) { mutableStateOf("") }
    var controlNumber by remember(editing) { mutableStateOf(editing?.controlNumber.orEmpty()) }
    var semester by remember(editing) { mutableStateOf(editing?.semester?.toString() ?: "1") }
    var selectedGroup by remember(editing) { mutableStateOf(editing?.group) }
    var pin by remember(editing) { mutableStateOf("") }

    SpeFormSheet(
        title = if (editing != null) "Editar Estudiante" else "Crear Estudiante",
        subtitle = "Completa la información de usuario y académica.",
        onDismiss = onDismiss
    ) {
        errorMessage?.let { SpeAlertError(message = it) }

        SpeLabeledField(
            label = "Nombre de usuario",
            value = userName,
            onValueChange = { userName = it },
            placeholder = "juan123",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Nombre(s)",
            value = name,
            onValueChange = { name = it },
            placeholder = "Juan Carlos",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Apellidos",
            value = lastName,
            onValueChange = { lastName = it },
            placeholder = "Pérez Gómez",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Correo electrónico",
            value = email,
            onValueChange = { email = it },
            placeholder = "juan@ejemplo.com",
            enabled = !isSaving,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email)
        )

        SpeLabeledField(
            label = if (editing != null) "Contraseña nueva (opcional)" else "Contraseña",
            value = password,
            onValueChange = { password = it },
            placeholder = "••••••••",
            enabled = !isSaving,
            visualTransformation = PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
            helperText = if (editing != null) "Déjala vacía para mantener la actual." else "Mínimo 8 caracteres."
        )

        SpeLabeledField(
            label = "Número de control",
            value = controlNumber,
            onValueChange = { controlNumber = it },
            placeholder = "20201234",
            enabled = !isSaving
        )

        SpeLabeledField(
            label = "Semestre (1 a 13)",
            value = semester,
            onValueChange = { semester = it },
            placeholder = "1",
            enabled = !isSaving,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
        )

        SpeSearchSelectField(
            label = "Grupo",
            selectedText = selectedGroup?.let { "${it.name} · ${it.period}" },
            placeholder = "Seleccionar grupo...",
            items = groups,
            itemTitle = { "${it.name} · ${it.period}" },
            itemSubtitle = { it.schedule },
            enabled = !isSaving,
            isLoading = isLoadingGroups,
            onSelect = { selectedGroup = it }
        )

        SpeLabeledField(
            label = if (editing != null) "NIP para validar" else "NIP",
            value = pin,
            onValueChange = { pin = it.uppercase() },
            placeholder = "12AB",
            enabled = !isSaving,
            visualTransformation = PasswordVisualTransformation(),
            helperText = if (editing != null) {
                "4 caracteres (1-9 o A-D). Requerido por la API al guardar."
            } else {
                "4 caracteres permitidos: dígitos 1-9 o letras A-D."
            }
        )

        Button(
            onClick = {
                onSubmit(
                    StudentFormInput(
                        userName = userName,
                        name = name,
                        lastName = lastName,
                        email = email,
                        password = password,
                        controlNumber = controlNumber,
                        semester = semester,
                        groupId = selectedGroup?.id,
                        pin = pin
                    )
                )
            },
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
