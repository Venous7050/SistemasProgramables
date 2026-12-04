package com.electronicloans.electronicloansapp.presentation.students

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
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun StudentsScreen(
    state: StudentsUiState,
    onSearchQueryChange: (String) -> Unit,
    onSearchSubmit: () -> Unit,
    onRefresh: () -> Unit,
    onOpenCreate: () -> Unit,
    onOpenEdit: (StudentDto) -> Unit,
    onDismissForm: () -> Unit,
    onSaveStudent: (StudentFormInput) -> Unit,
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
            sectionLabel = "Estudiantes",
            actionLabel = "Añadir",
            onActionClick = onOpenCreate,
            onRefreshClick = onRefresh,
            isLoading = state.isLoading,
            searchQuery = state.searchQuery,
            onSearchQueryChange = onSearchQueryChange,
            onSearchSubmit = onSearchSubmit,
            searchPlaceholder = "Buscar estudiante por nombre..."
        ) {
            if (state.items.isEmpty() && !state.isLoading) {
                SpeEmptyState(message = "No hay estudiantes registrados.")
            } else {
                state.items.forEachIndexed { index, student ->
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
                                text = student.user.name.trim().firstOrNull()?.uppercase() ?: "E",
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold
                            )
                        }
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = "${student.user.name} ${student.user.lastName}".trim(),
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.SemiBold
                            )
                            val groupText = student.group?.let { " · Grupo ${it.name}" }.orEmpty()
                            Text(
                                text = "NC: ${student.controlNumber} · Semestre ${student.semester}$groupText".uppercase(),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = spe.mutedText
                            )
                            Text(
                                text = student.user.email,
                                style = MaterialTheme.typography.labelSmall,
                                color = spe.mutedText
                            )
                        }
                        IconButton(
                            onClick = { onOpenEdit(student) },
                            enabled = !state.isLoading
                        ) {
                            Icon(
                                imageVector = SpeIcons.Pencil,
                                contentDescription = "Editar estudiante",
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
        StudentFormSheet(
            editing = state.editingStudent,
            groups = state.availableGroups,
            isLoadingGroups = state.isLoadingGroups,
            isSaving = state.isSaving,
            errorMessage = state.formErrorMessage,
            onDismiss = onDismissForm,
            onSubmit = onSaveStudent
        )
    }
}
