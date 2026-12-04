package com.electronicloans.electronicloansapp.presentation.buckets

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.BucketDto
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun BucketMaterialsSheet(
    bucket: BucketDto,
    state: BucketsUiState,
    onAddPending: (MaterialResponseDto) -> Unit,
    onRemovePending: (Int) -> Unit,
    onConfirmAdd: () -> Unit,
    onToggleSelectRemove: (Int) -> Unit,
    onRemoveSelected: () -> Unit,
    onRemoveSingle: (Int) -> Unit,
    onChangePage: (Int) -> Unit,
    onDismiss: () -> Unit
) {
    val spe = SpeTheme.colors

    SpeFormSheet(
        title = "#${bucket.bucketNumber} · ${bucket.name}",
        subtitle = "Administra los materiales asignados a este cajón.",
        onDismiss = onDismiss
    ) {
        state.managerErrorMessage?.let { SpeAlertError(message = it) }

        // Sección: Agregar Materiales
        Surface(
            shape = RoundedCornerShape(12.dp),
            color = spe.card,
            border = BorderStroke(1.dp, spe.divider),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "AGREGAR MATERIALES",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Bold,
                    color = spe.mutedText
                )

                SpeSearchSelectField(
                    label = "Buscar material disponible",
                    selectedText = null,
                    placeholder = "Seleccionar material sin cajón...",
                    items = state.availableUnassignedMaterials.filter { mat ->
                        state.pendingToAdd.none { it.id == mat.id }
                    },
                    itemTitle = { it.name },
                    itemSubtitle = { it.materialUid },
                    enabled = !state.isUpdatingBucketMaterials,
                    isLoading = state.isLoadingUnassigned,
                    onSelect = onAddPending
                )

                if (state.pendingToAdd.isNotEmpty()) {
                    Text(
                        text = "Por agregar (${state.pendingToAdd.size}):",
                        style = MaterialTheme.typography.labelSmall,
                        color = spe.mutedText
                    )
                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        state.pendingToAdd.forEach { item ->
                            Surface(
                                shape = RoundedCornerShape(8.dp),
                                color = spe.base100,
                                border = BorderStroke(1.dp, spe.divider),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Text(
                                        text = "${item.name} (${item.materialUid})",
                                        style = MaterialTheme.typography.bodyMedium,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f)
                                    )
                                    IconButton(
                                        onClick = { onRemovePending(item.id) },
                                        enabled = !state.isUpdatingBucketMaterials,
                                        modifier = Modifier.size(26.dp)
                                    ) {
                                        Icon(
                                            imageVector = SpeIcons.Close,
                                            contentDescription = "Quitar",
                                            tint = MaterialTheme.colorScheme.error,
                                            modifier = Modifier.size(14.dp)
                                        )
                                    }
                                }
                            }
                        }
                    }

                    Button(
                        onClick = onConfirmAdd,
                        enabled = !state.isUpdatingBucketMaterials,
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(SpeIcons.Plus, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("Confirmar y agregar (${state.pendingToAdd.size})")
                    }
                }
            }
        }

        // Sección: Materiales en el cajón
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = "MATERIALES EN EL CAJÓN (${state.bucketMaterialsTotalCount})",
                style = MaterialTheme.typography.labelSmall,
                fontWeight = FontWeight.Bold,
                color = spe.mutedText
            )
            if (state.selectedToRemoveIds.isNotEmpty()) {
                Button(
                    onClick = onRemoveSelected,
                    enabled = !state.isUpdatingBucketMaterials,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.error,
                        contentColor = MaterialTheme.colorScheme.onError
                    ),
                    contentPadding = PaddingValues(horizontal = 10.dp, vertical = 6.dp),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Icon(SpeIcons.Trash, contentDescription = null, modifier = Modifier.size(14.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("Quitar (${state.selectedToRemoveIds.size})", style = MaterialTheme.typography.labelSmall)
                }
            }
        }

        Surface(
            shape = RoundedCornerShape(12.dp),
            color = spe.card,
            border = BorderStroke(1.dp, spe.divider),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(modifier = Modifier.fillMaxWidth()) {
                if (state.isLoadingBucketMaterials || state.isUpdatingBucketMaterials) {
                    LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                }

                if (state.bucketMaterials.isEmpty() && !state.isLoadingBucketMaterials) {
                    SpeEmptyState(message = "Este cajón no tiene materiales asignados actualmente.")
                } else {
                    state.bucketMaterials.forEachIndexed { index, item ->
                        val checked = item.id in state.selectedToRemoveIds
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable(enabled = !state.isUpdatingBucketMaterials) {
                                    onToggleSelectRemove(item.id)
                                }
                                .padding(horizontal = 10.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Checkbox(
                                checked = checked,
                                onCheckedChange = { onToggleSelectRemove(item.id) },
                                enabled = !state.isUpdatingBucketMaterials
                            )
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = item.name,
                                    style = MaterialTheme.typography.bodyMedium,
                                    fontWeight = FontWeight.Medium,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    text = item.materialUid,
                                    style = MaterialTheme.typography.labelSmall,
                                    fontFamily = FontFamily.Monospace,
                                    color = spe.mutedText
                                )
                            }
                            IconButton(
                                onClick = { onRemoveSingle(item.id) },
                                enabled = !state.isUpdatingBucketMaterials
                            ) {
                                Icon(
                                    imageVector = SpeIcons.Trash,
                                    contentDescription = "Desvincular del cajón",
                                    tint = MaterialTheme.colorScheme.error,
                                    modifier = Modifier.size(18.dp)
                                )
                            }
                        }
                        if (index < state.bucketMaterials.lastIndex) {
                            HorizontalDivider(color = spe.divider.copy(alpha = 0.5f))
                        }
                    }
                }
            }
        }

        if (state.bucketMaterialsTotalCount > 0) {
            Box(
                modifier = Modifier.fillMaxWidth(),
                contentAlignment = Alignment.Center
            ) {
                SpePaginationBar(
                    currentPage = state.bucketMaterialsPage,
                    totalPages = state.bucketMaterialsTotalPages,
                    isLoading = state.isLoadingBucketMaterials || state.isUpdatingBucketMaterials,
                    onPrevious = { onChangePage(state.bucketMaterialsPage - 1) },
                    onNext = { onChangePage(state.bucketMaterialsPage + 1) }
                )
            }
        }
    }
}
