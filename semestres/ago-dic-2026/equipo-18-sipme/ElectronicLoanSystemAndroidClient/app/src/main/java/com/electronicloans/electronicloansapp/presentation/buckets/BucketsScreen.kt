package com.electronicloans.electronicloansapp.presentation.buckets

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.BucketDto
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun BucketsScreen(
    state: BucketsUiState,
    onRefresh: () -> Unit,
    onOpenCreate: () -> Unit,
    onOpenEdit: (BucketDto) -> Unit,
    onDismissForm: () -> Unit,
    onAddInitialMaterial: (MaterialResponseDto) -> Unit,
    onRemoveInitialMaterial: (Int) -> Unit,
    onClearInitialMaterials: () -> Unit,
    onSaveBucket: (bucketNumber: String, name: String) -> Unit,
    onRequestDelete: (BucketDto) -> Unit,
    onConfirmDelete: () -> Unit,
    onDismissDelete: () -> Unit,
    onOpenMaterialsManager: (BucketDto) -> Unit,
    onCloseMaterialsManager: () -> Unit,
    onAddPendingToBucket: (MaterialResponseDto) -> Unit,
    onRemovePendingFromBucket: (Int) -> Unit,
    onConfirmAddToBucket: () -> Unit,
    onToggleSelectToRemove: (Int) -> Unit,
    onRemoveSelectedFromBucket: () -> Unit,
    onRemoveSingleFromBucket: (Int) -> Unit,
    onChangeBucketMaterialsPage: (Int) -> Unit,
    onChangePage: (Int) -> Unit,
    onDismissError: () -> Unit
) {
    val spe = SpeTheme.colors

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        state.errorMessage?.let { msg ->
            SpeAlertError(message = msg, onDismiss = onDismissError)
        }

        SpeListSectionCard(
            sectionLabel = "Cajones",
            actionLabel = "Añadir",
            onActionClick = onOpenCreate,
            onRefreshClick = onRefresh,
            isLoading = state.isLoading
        ) {
            if (state.items.isEmpty() && !state.isLoading) {
                SpeEmptyState(message = "No hay cajones registrados.")
            } else {
                state.items.forEachIndexed { index, bucket ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 12.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Surface(
                            shape = RoundedCornerShape(10.dp),
                            color = spe.base100,
                            border = BorderStroke(1.dp, spe.divider),
                            modifier = Modifier.size(44.dp)
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                Text(
                                    text = "#${bucket.bucketNumber}",
                                    style = MaterialTheme.typography.titleMedium,
                                    fontFamily = FontFamily.Monospace,
                                    fontWeight = FontWeight.Bold,
                                    color = MaterialTheme.colorScheme.primary
                                )
                            }
                        }

                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = bucket.name,
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.SemiBold
                            )
                            Text(
                                text = "Cajón número ${bucket.bucketNumber}",
                                style = MaterialTheme.typography.labelSmall,
                                color = spe.mutedText
                            )
                        }

                        Row(verticalAlignment = Alignment.CenterVertically) {
                            IconButton(
                                onClick = { onOpenMaterialsManager(bucket) },
                                enabled = !state.isLoading
                            ) {
                                Icon(
                                    imageVector = SpeIcons.Materials,
                                    contentDescription = "Gestionar materiales",
                                    tint = MaterialTheme.colorScheme.primary,
                                    modifier = Modifier.size(20.dp)
                                )
                            }
                            IconButton(
                                onClick = { onOpenEdit(bucket) },
                                enabled = !state.isLoading
                            ) {
                                Icon(
                                    imageVector = SpeIcons.Pencil,
                                    contentDescription = "Editar cajón",
                                    modifier = Modifier.size(20.dp)
                                )
                            }
                            IconButton(
                                onClick = { onRequestDelete(bucket) },
                                enabled = !state.isLoading
                            ) {
                                Icon(
                                    imageVector = SpeIcons.Trash,
                                    contentDescription = "Eliminar cajón",
                                    tint = MaterialTheme.colorScheme.error,
                                    modifier = Modifier.size(20.dp)
                                )
                            }
                        }
                    }
                    if (index < state.items.lastIndex) {
                        HorizontalDivider(color = spe.divider.copy(alpha = 0.5f))
                    }
                }
            }
        }

        if (state.totalCount > 0) {
            Box(
                modifier = Modifier.fillMaxWidth(),
                contentAlignment = Alignment.Center
            ) {
                SpePaginationBar(
                    currentPage = state.page,
                    totalPages = state.totalPages,
                    isLoading = state.isLoading,
                    onPrevious = { onChangePage(state.page - 1) },
                    onNext = { onChangePage(state.page + 1) }
                )
            }
        }
    }

    if (state.showForm) {
        BucketFormSheet(
            editing = state.editingBucket,
            pendingMaterials = state.pendingInitialMaterials,
            availableMaterials = state.availableUnassignedMaterials,
            isLoadingMaterials = state.isLoadingUnassigned,
            isSaving = state.isSaving,
            errorMessage = state.formErrorMessage,
            onAddMaterial = onAddInitialMaterial,
            onRemoveMaterial = onRemoveInitialMaterial,
            onClearMaterials = onClearInitialMaterials,
            onDismiss = onDismissForm,
            onSubmit = onSaveBucket
        )
    }

    state.managingBucket?.let { bucket ->
        BucketMaterialsSheet(
            bucket = bucket,
            state = state,
            onAddPending = onAddPendingToBucket,
            onRemovePending = onRemovePendingFromBucket,
            onConfirmAdd = onConfirmAddToBucket,
            onToggleSelectRemove = onToggleSelectToRemove,
            onRemoveSelected = onRemoveSelectedFromBucket,
            onRemoveSingle = onRemoveSingleFromBucket,
            onChangePage = onChangeBucketMaterialsPage,
            onDismiss = onCloseMaterialsManager
        )
    }

    state.confirmDeleteBucket?.let { bucket ->
        SpeConfirmDialog(
            title = "Eliminar cajón",
            message = "¿Seguro que deseas eliminar el cajón ${bucket.name} (#${bucket.bucketNumber})?",
            confirmLabel = "Eliminar",
            isDestructive = true,
            onConfirm = onConfirmDelete,
            onDismiss = onDismissDelete
        )
    }
}
