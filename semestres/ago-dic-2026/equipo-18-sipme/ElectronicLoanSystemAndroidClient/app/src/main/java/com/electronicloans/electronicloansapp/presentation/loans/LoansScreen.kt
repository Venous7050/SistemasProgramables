package com.electronicloans.electronicloansapp.presentation.loans

import androidx.compose.foundation.BorderStroke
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
import com.electronicloans.electronicloansapp.data.dto.LoanDto
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun LoansScreen(
    state: LoansUiState,
    isAdmin: Boolean,
    onChangeStatus: (LoanStatusTab) -> Unit,
    onRefresh: () -> Unit,
    onOpenCreate: () -> Unit,
    onDismissCreate: () -> Unit,
    onCreateLoan: (materialId: Int?, studentUserId: String?) -> Unit,
    onRequestReturn: (LoanDto) -> Unit,
    onConfirmReturn: () -> Unit,
    onDismissReturn: () -> Unit,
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

        // Cabecera superior idéntica a home-page-loans.html
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(16.dp),
            color = spe.base300,
            shadowElevation = 2.dp
        ) {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = "Gestión de Préstamos",
                            style = MaterialTheme.typography.titleLarge
                        )
                        Text(
                            text = "Control de préstamos de materiales y devoluciones",
                            style = MaterialTheme.typography.bodyMedium,
                            color = spe.mutedText
                        )
                    }
                    IconButton(onClick = onRefresh, enabled = !state.isLoading) {
                        Icon(
                            imageVector = SpeIcons.Refresh,
                            contentDescription = "Actualizar préstamos",
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }

                // Join tabs: Activos | Finalizados | Todos
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = spe.base200,
                        border = BorderStroke(1.dp, spe.divider),
                        modifier = Modifier.weight(1f)
                    ) {
                        Row(modifier = Modifier.fillMaxWidth()) {
                            LoanStatusTab.entries.forEach { tab ->
                                val selected = state.currentStatus == tab
                                Surface(
                                    onClick = { onChangeStatus(tab) },
                                    enabled = !state.isLoading,
                                    color = if (selected) MaterialTheme.colorScheme.primary else spe.base200,
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Box(
                                        modifier = Modifier.padding(vertical = 9.dp, horizontal = 4.dp),
                                        contentAlignment = Alignment.Center
                                    ) {
                                        Text(
                                            text = tab.label,
                                            style = MaterialTheme.typography.labelMedium,
                                            color = if (selected) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface
                                        )
                                    }
                                }
                            }
                        }
                    }

                    if (isAdmin) {
                        Button(
                            onClick = onOpenCreate,
                            enabled = !state.isLoading,
                            shape = RoundedCornerShape(10.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 10.dp)
                        ) {
                            Icon(SpeIcons.Plus, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(4.dp))
                            Text("Nuevo")
                        }
                    }
                }
            }
        }

        // Lista de préstamos
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(16.dp),
            color = spe.base300,
            shadowElevation = 2.dp
        ) {
            Column(modifier = Modifier.fillMaxWidth()) {
                if (state.isLoading) {
                    LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                }
                Surface(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(8.dp),
                    shape = RoundedCornerShape(12.dp),
                    color = spe.card
                ) {
                    Column(modifier = Modifier.fillMaxWidth()) {
                        if (state.items.isEmpty() && !state.isLoading) {
                            SpeEmptyState(message = "No hay préstamos para mostrar.")
                        } else {
                            state.items.forEachIndexed { index, loan ->
                                LoanItemRow(
                                    loan = loan,
                                    isAdmin = isAdmin,
                                    isBusy = state.isLoading,
                                    onReturnClick = { onRequestReturn(loan) }
                                )
                                if (index < state.items.lastIndex) {
                                    HorizontalDivider(color = spe.divider.copy(alpha = 0.5f))
                                }
                            }
                        }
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

    if (state.showCreateForm && isAdmin) {
        LoanFormSheet(
            students = state.availableStudents,
            materials = state.availableMaterials,
            isLoadingOptions = state.isLoadingFormOptions,
            isSaving = state.isSaving,
            errorMessage = state.formErrorMessage,
            onDismiss = onDismissCreate,
            onSubmit = onCreateLoan
        )
    }

    state.confirmReturnLoan?.let { loan ->
        SpeConfirmDialog(
            title = "Confirmar devolución",
            message = "¿Registrar la devolución de ${loan.material.name} (${loan.user.name} ${loan.user.lastName})?",
            confirmLabel = "Devolver",
            onConfirm = onConfirmReturn,
            onDismiss = onDismissReturn
        )
    }
}

@Composable
private fun LoanItemRow(
    loan: LoanDto,
    isAdmin: Boolean,
    isBusy: Boolean,
    onReturnClick: () -> Unit
) {
    val spe = SpeTheme.colors
    val initials = loan.material.name.trim().take(2).uppercase().ifEmpty { "MT" }
    val isReturned = loan.endDate != null

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.Top,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(42.dp)
                    .clip(RoundedCornerShape(10.dp))
                    .background(MaterialTheme.colorScheme.primary),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = initials,
                    color = MaterialTheme.colorScheme.onPrimary,
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.Bold
                )
            }

            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(3.dp)
            ) {
                Text(
                    text = "${loan.material.name} (${loan.material.materialUid})",
                    style = MaterialTheme.typography.bodyLarge,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = "Estudiante: ${loan.user.name} ${loan.user.lastName} · ${loan.user.email}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = spe.mutedText
                )
                val startText = FormValidators.formatIsoDate(loan.startDate)
                val endText = loan.endDate?.let { " | Fin: ${FormValidators.formatIsoDate(it)}" }.orEmpty()
                Text(
                    text = "Inicio: $startText$endText",
                    style = MaterialTheme.typography.labelSmall,
                    color = spe.mutedText
                )
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Surface(
                shape = RoundedCornerShape(999.dp),
                color = if (isReturned) spe.successContainer else spe.warningContainer
            ) {
                Text(
                    text = if (isReturned) "Devuelto" else "En préstamo",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.SemiBold,
                    color = if (isReturned) spe.onSuccessContainer else spe.onWarningContainer,
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                )
            }

            if (!isReturned && isAdmin) {
                OutlinedButton(
                    onClick = onReturnClick,
                    enabled = !isBusy,
                    shape = RoundedCornerShape(8.dp),
                    border = BorderStroke(1.dp, spe.onSuccessContainer),
                    colors = ButtonDefaults.outlinedButtonColors(
                        contentColor = spe.onSuccessContainer
                    ),
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)
                ) {
                    Text("Devolver", style = MaterialTheme.typography.labelMedium)
                }
            }
        }
    }
}
