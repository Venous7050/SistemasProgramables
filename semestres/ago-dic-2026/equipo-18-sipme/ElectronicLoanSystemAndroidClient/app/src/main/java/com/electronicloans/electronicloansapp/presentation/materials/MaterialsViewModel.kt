package com.electronicloans.electronicloansapp.presentation.materials

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.MaterialRequest
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.MaterialRepository
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class MaterialsUiState(
    val items: List<MaterialResponseDto> = emptyList(),
    val page: Int = 1,
    val totalPages: Int = 1,
    val totalCount: Int = 0,
    val searchQuery: String = "",
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val errorMessage: String? = null,
    val formErrorMessage: String? = null,
    val showForm: Boolean = false,
    val editingMaterial: MaterialResponseDto? = null
)

class MaterialsViewModel(
    private val materialRepository: MaterialRepository,
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(MaterialsUiState())
    val uiState: StateFlow<MaterialsUiState> = _uiState.asStateFlow()

    fun loadIfEmpty() {
        if (_uiState.value.items.isEmpty() && !_uiState.value.isLoading) {
            load(page = 1)
        }
    }

    fun onSearchQueryChange(query: String) {
        _uiState.update { it.copy(searchQuery = query) }
    }

    fun search() = load(page = 1)

    fun refresh() = load(page = _uiState.value.page)

    fun changePage(targetPage: Int) {
        val safePage = targetPage.coerceAtLeast(1)
        load(page = safePage)
    }

    fun openCreateForm() {
        _uiState.update {
            it.copy(showForm = true, editingMaterial = null, formErrorMessage = null)
        }
    }

    fun openEditForm(material: MaterialResponseDto) {
        _uiState.update {
            it.copy(showForm = true, editingMaterial = material, formErrorMessage = null)
        }
    }

    fun closeForm() {
        if (_uiState.value.isSaving) return
        _uiState.update {
            it.copy(showForm = false, editingMaterial = null, formErrorMessage = null)
        }
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun saveMaterial(name: String, materialUid: String) {
        val editing = _uiState.value.editingMaterial
        _uiState.update { it.copy(isSaving = true, formErrorMessage = null, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val validName = FormValidators.requiredText(name, "Nombre", minLength = 5, maxLength = 50)
                val validUid = FormValidators.requiredText(materialUid, "Identificador", minLength = 1)
                val request = MaterialRequest(materialUid = validUid, name = validName)
                if (editing == null) {
                    materialRepository.createMaterial(request)
                } else {
                    materialRepository.updateMaterial(editing.id, request)
                }
                _uiState.update {
                    it.copy(showForm = false, editingMaterial = null, formErrorMessage = null)
                }
                load(page = if (editing == null) 1 else _uiState.value.page)
            }
            _uiState.update { it.copy(isSaving = false) }
        }
    }

    private fun load(page: Int) {
        _uiState.update { it.copy(isLoading = true, errorMessage = null) }
        val query = _uiState.value.searchQuery.trim().ifBlank { null }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
            ) {
                val response = materialRepository.getMaterials(page = page, size = 10, name = query)
                if (response.items.isEmpty() && page > 1) {
                    val prevPage = page - 1
                    val fallback = materialRepository.getMaterials(page = prevPage, size = 10, name = query)
                    _uiState.update {
                        it.copy(
                            items = fallback.items,
                            page = fallback.currentPage,
                            totalPages = fallback.totalPages.coerceAtLeast(1),
                            totalCount = fallback.totalCount
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            items = response.items,
                            page = response.currentPage,
                            totalPages = response.totalPages.coerceAtLeast(1),
                            totalCount = response.totalCount
                        )
                    }
                }
            }
            _uiState.update { it.copy(isLoading = false) }
        }
    }
}
