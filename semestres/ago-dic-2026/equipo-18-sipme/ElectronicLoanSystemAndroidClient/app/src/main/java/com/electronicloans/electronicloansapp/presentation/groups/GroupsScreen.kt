package com.electronicloans.electronicloansapp.presentation.groups

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun GroupsScreen(
    state: GroupsUiState,
    onSearchQueryChange: (String) -> Unit,
    onSearchSubmit: () -> Unit,
    onRefresh: () -> Unit,
    onOpenCreate: () -> Unit,
    onOpenEdit: (GroupDto) -> Unit,
    onDismissForm: () -> Unit,
    onSaveGroup: (name: String, period: String, schedule: String) -> Unit,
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
            sectionLabel = "Grupos",
            actionLabel = "Añadir",
            onActionClick = onOpenCreate,
            onRefreshClick = onRefresh,
            isLoading = state.isLoading,
            searchQuery = state.searchQuery,
            onSearchQueryChange = onSearchQueryChange,
            onSearchSubmit = onSearchSubmit,
            searchPlaceholder = "Buscar grupo por nombre..."
        ) {
            if (state.items.isEmpty() && !state.isLoading) {
                SpeEmptyState(message = "No hay grupos registrados.")
            } else {
                state.items.forEachIndexed { index, group ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 12.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(42.dp)
                                .clip(RoundedCornerShape(10.dp))
                                .background(spe.base200),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = group.name.trim().firstOrNull()?.uppercase() ?: "G",
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold
                            )
                        }
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = group.name,
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.SemiBold
                            )
                            Text(
                                text = group.period.uppercase(),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = spe.mutedText
                            )
                            Text(
                                text = group.schedule,
                                style = MaterialTheme.typography.labelSmall,
                                color = spe.mutedText
                            )
                        }
                        IconButton(
                            onClick = { onOpenEdit(group) },
                            enabled = !state.isLoading
                        ) {
                            Icon(
                                imageVector = SpeIcons.Pencil,
                                contentDescription = "Editar grupo",
                                modifier = Modifier.size(20.dp)
                            )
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
        GroupFormSheet(
            editing = state.editingGroup,
            isSaving = state.isSaving,
            errorMessage = state.formErrorMessage,
            onDismiss = onDismissForm,
            onSubmit = onSaveGroup
        )
    }
}
