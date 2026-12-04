package com.electronicloans.electronicloansapp.presentation.groups

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.data.dto.GroupRequest
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.GroupRepository
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class GroupsUiState(
    val items: List<GroupDto> = emptyList(),
    val page: Int = 1,
    val totalPages: Int = 1,
    val totalCount: Int = 0,
    val searchQuery: String = "",
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val errorMessage: String? = null,
    val formErrorMessage: String? = null,
    val showForm: Boolean = false,
    val editingGroup: GroupDto? = null
)

class GroupsViewModel(
    private val groupRepository: GroupRepository,
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(GroupsUiState())
    val uiState: StateFlow<GroupsUiState> = _uiState.asStateFlow()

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
        load(page = targetPage.coerceAtLeast(1))
    }

    fun openCreateForm() {
        _uiState.update { it.copy(showForm = true, editingGroup = null, formErrorMessage = null) }
    }

    fun openEditForm(group: GroupDto) {
        _uiState.update { it.copy(showForm = true, editingGroup = group, formErrorMessage = null) }
    }

    fun closeForm() {
        if (_uiState.value.isSaving) return
        _uiState.update { it.copy(showForm = false, editingGroup = null, formErrorMessage = null) }
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun saveGroup(name: String, period: String, schedule: String) {
        val editing = _uiState.value.editingGroup
        _uiState.update { it.copy(isSaving = true, formErrorMessage = null, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val request = GroupRequest(
                    name = FormValidators.requiredText(name, "Nombre", 1, 50),
                    period = FormValidators.requiredText(period, "Periodo", 1, 50),
                    schedule = FormValidators.requiredText(schedule, "Horario", 1, 50)
                )
                if (editing == null) {
                    groupRepository.createGroup(request)
                } else {
                    groupRepository.updateGroup(editing.id, request)
                }
                _uiState.update { it.copy(showForm = false, editingGroup = null, formErrorMessage = null) }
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
                val response = groupRepository.getGroups(page = page, size = 10, name = query)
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
