package com.electronicloans.electronicloansapp.presentation.loans

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.LoanDto
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.LoanRepository
import com.electronicloans.electronicloansapp.data.repository.MaterialRepository
import com.electronicloans.electronicloansapp.data.repository.StudentRepository
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class LoanStatusTab(val apiValue: String?, val label: String) {
    ACTIVE("active", "Activos"),
    FINISHED("finished", "Finalizados"),
    ALL(null, "Todos")
}

data class LoansUiState(
    val items: List<LoanDto> = emptyList(),
    val page: Int = 1,
    val totalPages: Int = 1,
    val totalCount: Int = 0,
    val currentStatus: LoanStatusTab = LoanStatusTab.ACTIVE,
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val errorMessage: String? = null,
    val formErrorMessage: String? = null,
    val showCreateForm: Boolean = false,
    val isLoadingFormOptions: Boolean = false,
    val availableStudents: List<StudentDto> = emptyList(),
    val availableMaterials: List<MaterialResponseDto> = emptyList(),
    val confirmReturnLoan: LoanDto? = null
)

class LoansViewModel(
    private val loanRepository: LoanRepository,
    private val materialRepository: MaterialRepository,
    private val studentRepository: StudentRepository,
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(LoansUiState())
    val uiState: StateFlow<LoansUiState> = _uiState.asStateFlow()

    fun loadIfEmpty() {
        if (_uiState.value.items.isEmpty() && !_uiState.value.isLoading) {
            load(page = 1)
        }
    }

    fun changeStatus(tab: LoanStatusTab) {
        if (_uiState.value.isLoading) return
        _uiState.update { it.copy(currentStatus = tab, errorMessage = null) }
        load(page = 1)
    }

    fun refresh() = load(page = _uiState.value.page)

    fun changePage(targetPage: Int) {
        load(page = targetPage.coerceAtLeast(1))
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun openCreateForm() {
        _uiState.update {
            it.copy(
                showCreateForm = true,
                formErrorMessage = null,
                isLoadingFormOptions = true
            )
        }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val studentsDeferred = async { studentRepository.getAllStudents() }
                val materialsDeferred = async { materialRepository.getAllMaterials() }
                _uiState.update {
                    it.copy(
                        availableStudents = studentsDeferred.await(),
                        availableMaterials = materialsDeferred.await()
                    )
                }
            }
            _uiState.update { it.copy(isLoadingFormOptions = false) }
        }
    }

    fun closeCreateForm() {
        if (_uiState.value.isSaving) return
        _uiState.update { it.copy(showCreateForm = false, formErrorMessage = null) }
    }

    fun createLoan(materialId: Int?, studentUserId: String?) {
        if (materialId == null || studentUserId.isNullOrBlank()) {
            _uiState.update { it.copy(formErrorMessage = "Debes seleccionar un estudiante y un material.") }
            return
        }
        _uiState.update { it.copy(isSaving = true, formErrorMessage = null, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                loanRepository.createLoan(materialId = materialId, userId = studentUserId)
                _uiState.update { it.copy(showCreateForm = false, formErrorMessage = null) }
                load(page = 1)
            }
            _uiState.update { it.copy(isSaving = false) }
        }
    }

    fun requestReturnConfirmation(loan: LoanDto) {
        _uiState.update { it.copy(confirmReturnLoan = loan) }
    }

    fun dismissReturnConfirmation() {
        _uiState.update { it.copy(confirmReturnLoan = null) }
    }

    fun confirmReturnLoan() {
        val loan = _uiState.value.confirmReturnLoan ?: return
        _uiState.update { it.copy(confirmReturnLoan = null, isLoading = true, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
            ) {
                loanRepository.returnLoan(loan.id)
                load(page = _uiState.value.page)
            }
            _uiState.update { it.copy(isLoading = false) }
        }
    }

    private fun load(page: Int) {
        _uiState.update { it.copy(isLoading = true, errorMessage = null) }
        val status = _uiState.value.currentStatus.apiValue
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
            ) {
                val response = loanRepository.getLoans(page = page, size = 10, status = status)
                _uiState.update {
                    it.copy(
                        items = response.items,
                        page = response.currentPage,
                        totalPages = response.totalPages.coerceAtLeast(1),
                        totalCount = response.totalCount
                    )
                }
            }
            _uiState.update { it.copy(isLoading = false) }
        }
    }
}
