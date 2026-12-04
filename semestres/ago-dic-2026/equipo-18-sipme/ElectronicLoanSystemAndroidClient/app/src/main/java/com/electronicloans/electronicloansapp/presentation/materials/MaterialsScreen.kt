package com.electronicloans.electronicloansapp.presentation.materials

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun MaterialsScreen(
    state: MaterialsUiState,
    isAdmin: Boolean,
    onSearchQueryChange: (String) -> Unit,
    onSearchSubmit: () -> Unit,
    onRefresh: () -> Unit,
    onOpenCreate: () -> Unit,
    onOpenEdit: (MaterialResponseDto) -> Unit,
    onDismissForm: () -> Unit,
    onSaveMaterial: (name: String, uid: String) -> Unit,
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
            sectionLabel = "Materiales",
            actionLabel = if (isAdmin) "Añadir" else null,
            actionEnabled = isAdmin,
            onActionClick = onOpenCreate,
            onRefreshClick = onRefresh,
            isLoading = state.isLoading,
            searchQuery = state.searchQuery,
            onSearchQueryChange = onSearchQueryChange,
            onSearchSubmit = onSearchSubmit,
            searchPlaceholder = "Buscar material por nombre..."
        ) {
            if (state.items.isEmpty() && !state.isLoading) {
                SpeEmptyState(message = "No hay materiales registrados.")
            } else {
                state.items.forEachIndexed { index, material ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Column(
                            modifier = Modifier.weight(1f),
                            verticalArrangement = Arrangement.spacedBy(3.dp)
                        ) {
                            Text(
                                text = material.name,
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.Medium
                            )
                            Text(
                                text = material.materialUid.uppercase(),
                                style = MaterialTheme.typography.labelSmall,
                                fontFamily = FontFamily.Monospace,
                                color = spe.mutedText
                            )
                        }
                        if (isAdmin) {
                            IconButton(
                                onClick = { onOpenEdit(material) },
                                enabled = !state.isLoading
                            ) {
                                Icon(
                                    imageVector = SpeIcons.Pencil,
                                    contentDescription = "Editar material",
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

    if (state.showForm && isAdmin) {
        MaterialFormSheet(
            editing = state.editingMaterial,
            isSaving = state.isSaving,
            errorMessage = state.formErrorMessage,
            onDismiss = onDismissForm,
            onSubmit = onSaveMaterial
        )
    }
}
