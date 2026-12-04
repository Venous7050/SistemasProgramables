package com.electronicloans.electronicloansapp.presentation.students

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.GroupDto
import com.electronicloans.electronicloansapp.data.dto.StudentDetails
import com.electronicloans.electronicloansapp.data.dto.StudentDto
import com.electronicloans.electronicloansapp.data.dto.StudentRequest
import com.electronicloans.electronicloansapp.data.dto.UserRequest
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.GroupRepository
import com.electronicloans.electronicloansapp.data.repository.StudentRepository
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class StudentsUiState(
    val items: List<StudentDto> = emptyList(),
    val page: Int = 1,
    val totalPages: Int = 1,
    val totalCount: Int = 0,
    val searchQuery: String = "",
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val isLoadingGroups: Boolean = false,
    val availableGroups: List<GroupDto> = emptyList(),
    val errorMessage: String? = null,
    val formErrorMessage: String? = null,
    val showForm: Boolean = false,
    val editingStudent: StudentDto? = null
)

data class StudentFormInput(
    val userName: String,
    val name: String,
    val lastName: String,
    val email: String,
    val password: String,
    val controlNumber: String,
    val semester: String,
    val groupId: Int?,
    val pin: String
)

class StudentsViewModel(
    private val studentRepository: StudentRepository,
    private val groupRepository: GroupRepository,
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(StudentsUiState())
    val uiState: StateFlow<StudentsUiState> = _uiState.asStateFlow()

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
        _uiState.update {
            it.copy(
                showForm = true,
                editingStudent = null,
                formErrorMessage = null
            )
        }
        loadGroupsIfNeeded()
    }

    fun openEditForm(student: StudentDto) {
        _uiState.update {
            it.copy(
                showForm = true,
                editingStudent = student,
                formErrorMessage = null
            )
        }
        loadGroupsIfNeeded()
    }

    fun closeForm() {
        if (_uiState.value.isSaving) return
        _uiState.update { it.copy(showForm = false, editingStudent = null, formErrorMessage = null) }
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun saveStudent(input: StudentFormInput) {
        val editing = _uiState.value.editingStudent
        _uiState.update { it.copy(isSaving = true, formErrorMessage = null, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val userName = FormValidators.requiredText(input.userName, "Nombre de usuario", 5, 50)
                val firstName = FormValidators.requiredText(input.name, "Nombre(s)", 1, 100)
                val lastName = FormValidators.requiredText(input.lastName, "Apellidos", 1, 100)
                val email = FormValidators.validEmail(input.email)
                val password = FormValidators.validStudentPassword(input.password, isEditing = editing != null)
                val controlNumber = FormValidators.requiredText(input.controlNumber, "Número de control", 6, 50)
                val semester = FormValidators.numberInRange(input.semester, "Semestre", 1, 13)
                val groupId = input.groupId ?: throw IllegalArgumentException("Debes seleccionar un grupo.")
                val pin = FormValidators.validPin(input.pin)

                val request = StudentRequest(
                    user = UserRequest(
                        userName = userName,
                        name = firstName,
                        lastName = lastName,
                        email = email,
                        password = password
                    ),
                    student = StudentDetails(
                        controlNumber = controlNumber,
                        semester = semester,
                        groupId = groupId,
                        pin = pin
                    )
                )

                if (editing == null) {
                    studentRepository.createStudent(request)
                } else {
                    studentRepository.updateStudent(editing.id, request)
                }

                _uiState.update { it.copy(showForm = false, editingStudent = null, formErrorMessage = null) }
                load(page = if (editing == null) 1 else _uiState.value.page)
            }
            _uiState.update { it.copy(isSaving = false) }
        }
    }

    private fun loadGroupsIfNeeded() {
        _uiState.update { it.copy(isLoadingGroups = true) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val groups = groupRepository.getAllGroups()
                _uiState.update { it.copy(availableGroups = groups) }
            }
            _uiState.update { it.copy(isLoadingGroups = false) }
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
                val response = studentRepository.getStudents(page = page, size = 10, name = query)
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
