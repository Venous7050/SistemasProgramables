package com.electronicloans.electronicloansapp.presentation.buckets

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.BucketDto
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun BucketFormSheet(
    editing: BucketDto?,
    pendingMaterials: List<MaterialResponseDto>,
    availableMaterials: List<MaterialResponseDto>,
    isLoadingMaterials: Boolean,
    isSaving: Boolean,
    errorMessage: String?,
    onAddMaterial: (MaterialResponseDto) -> Unit,
    onRemoveMaterial: (Int) -> Unit,
    onClearMaterials: () -> Unit,
    onDismiss: () -> Unit,
    onSubmit: (bucketNumber: String, name: String) -> Unit
) {
    val spe = SpeTheme.colors
    var bucketNumber by remember(editing) { mutableStateOf(editing?.bucketNumber?.toString().orEmpty()) }
    var name by remember(editing) { mutableStateOf(editing?.name.orEmpty()) }

    SpeFormSheet(
        title = if (editing != null) "Editar Cajón" else "Crear Cajón",
        subtitle = if (editing != null) {
            "Modifica los datos del cajón seleccionado."
        } else {
            "Registra un nuevo cajón y asigna materiales en un solo paso."
        },
        onDismiss = onDismiss
    ) {
        errorMessage?.let { SpeAlertError(message = it) }

        SpeLabeledField(
            label = "Número de Cajón",
            value = bucketNumber,
            onValueChange = { bucketNumber = it },
            placeholder = "1",
            enabled = !isSaving,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
        )

        SpeLabeledField(
            label = "Nombre del Cajón",
            value = name,
            onValueChange = { name = it },
            placeholder = "Caja de Resistencias",
            enabled = !isSaving
        )

        if (editing == null) {
            HorizontalDivider(color = spe.divider)
            Text(
                text = "Materiales Iniciales",
                style = MaterialTheme.typography.labelMedium,
                color = spe.mutedText
            )

            SpeSearchSelectField(
                label = "Buscar y añadir material",
                selectedText = null,
                placeholder = "Seleccionar material disponible...",
                items = availableMaterials.filter { mat -> pendingMaterials.none { it.id == mat.id } },
                itemTitle = { it.name },
                itemSubtitle = { it.materialUid },
                enabled = !isSaving,
                isLoading = isLoadingMaterials,
                onSelect = onAddMaterial
            )

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "MATERIALES A AGREGAR (${pendingMaterials.size})",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Bold,
                    color = spe.mutedText
                )
                if (pendingMaterials.isNotEmpty()) {
                    TextButton(onClick = onClearMaterials, enabled = !isSaving) {
                        Text("Limpiar todos", color = MaterialTheme.colorScheme.error)
                    }
                }
            }

            if (pendingMaterials.isEmpty()) {
                Surface(
                    shape = RoundedCornerShape(10.dp),
                    color = spe.card,
                    border = BorderStroke(1.dp, spe.divider),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        text = "No hay materiales pendientes de añadir. Puedes seleccionar algunos arriba o agregarlos más tarde.",
                        style = MaterialTheme.typography.labelSmall,
                        color = spe.mutedText,
                        modifier = Modifier.padding(14.dp)
                    )
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    pendingMaterials.forEach { mat ->
                        Surface(
                            shape = RoundedCornerShape(10.dp),
                            color = spe.card,
                            border = BorderStroke(1.dp, spe.divider),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        text = mat.name,
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = FontWeight.Medium,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Text(
                                        text = mat.materialUid,
                                        style = MaterialTheme.typography.labelSmall,
                                        fontFamily = FontFamily.Monospace,
                                        color = spe.mutedText
                                    )
                                }
                                IconButton(
                                    onClick = { onRemoveMaterial(mat.id) },
                                    enabled = !isSaving,
                                    modifier = Modifier.size(28.dp)
                                ) {
                                    Icon(
                                        imageVector = SpeIcons.Close,
                                        contentDescription = "Quitar de pendientes",
                                        tint = MaterialTheme.colorScheme.error,
                                        modifier = Modifier.size(16.dp)
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        Button(
            onClick = { onSubmit(bucketNumber, name) },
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
                val label = when {
                    editing != null -> "Guardar Cambios"
                    pendingMaterials.isNotEmpty() -> "Crear Cajón (con ${pendingMaterials.size} materiales)"
                    else -> "Crear Cajón"
                }
                Text(label)
            }
        }
    }
}
