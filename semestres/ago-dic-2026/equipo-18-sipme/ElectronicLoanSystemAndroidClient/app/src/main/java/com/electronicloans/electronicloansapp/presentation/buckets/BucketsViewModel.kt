package com.electronicloans.electronicloansapp.presentation.buckets

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.BucketDto
import com.electronicloans.electronicloansapp.data.dto.BucketRequest
import com.electronicloans.electronicloansapp.data.dto.MaterialResponseDto
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.BucketRepository
import com.electronicloans.electronicloansapp.data.repository.MaterialRepository
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class BucketsUiState(
    val items: List<BucketDto> = emptyList(),
    val page: Int = 1,
    val totalPages: Int = 1,
    val totalCount: Int = 0,
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val errorMessage: String? = null,
    val formErrorMessage: String? = null,
    val showForm: Boolean = false,
    val editingBucket: BucketDto? = null,
    val pendingInitialMaterials: List<MaterialResponseDto> = emptyList(),
    val availableUnassignedMaterials: List<MaterialResponseDto> = emptyList(),
    val isLoadingUnassigned: Boolean = false,
    val confirmDeleteBucket: BucketDto? = null,
    val managingBucket: BucketDto? = null,
    val bucketMaterials: List<MaterialResponseDto> = emptyList(),
    val bucketMaterialsPage: Int = 1,
    val bucketMaterialsTotalPages: Int = 1,
    val bucketMaterialsTotalCount: Int = 0,
    val isLoadingBucketMaterials: Boolean = false,
    val isUpdatingBucketMaterials: Boolean = false,
    val managerErrorMessage: String? = null,
    val pendingToAdd: List<MaterialResponseDto> = emptyList(),
    val selectedToRemoveIds: Set<Int> = emptySet()
)

class BucketsViewModel(
    private val bucketRepository: BucketRepository,
    private val materialRepository: MaterialRepository,
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(BucketsUiState())
    val uiState: StateFlow<BucketsUiState> = _uiState.asStateFlow()

    fun loadIfEmpty() {
        if (_uiState.value.items.isEmpty() && !_uiState.value.isLoading) {
            loadBuckets(page = 1)
        }
    }

    fun refresh() = loadBuckets(page = _uiState.value.page)

    fun changePage(targetPage: Int) {
        loadBuckets(page = targetPage.coerceAtLeast(1))
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun openCreateForm() {
        _uiState.update {
            it.copy(
                showForm = true,
                editingBucket = null,
                pendingInitialMaterials = emptyList(),
                formErrorMessage = null
            )
        }
        loadUnassignedMaterials()
    }

    fun openEditForm(bucket: BucketDto) {
        _uiState.update {
            it.copy(
                showForm = true,
                editingBucket = bucket,
                pendingInitialMaterials = emptyList(),
                formErrorMessage = null
            )
        }
    }

    fun closeForm() {
        if (_uiState.value.isSaving) return
        _uiState.update {
            it.copy(
                showForm = false,
                editingBucket = null,
                pendingInitialMaterials = emptyList(),
                formErrorMessage = null
            )
        }
    }

    fun addInitialMaterial(material: MaterialResponseDto) {
        _uiState.update { state ->
            if (state.pendingInitialMaterials.any { it.id == material.id }) state
            else state.copy(pendingInitialMaterials = state.pendingInitialMaterials + material)
        }
    }

    fun removeInitialMaterial(materialId: Int) {
        _uiState.update { state ->
            state.copy(pendingInitialMaterials = state.pendingInitialMaterials.filterNot { it.id == materialId })
        }
    }

    fun clearInitialMaterials() {
        _uiState.update { it.copy(pendingInitialMaterials = emptyList()) }
    }

    fun saveBucket(bucketNumberRaw: String, name: String) {
        val editing = _uiState.value.editingBucket
        val initialIds = _uiState.value.pendingInitialMaterials.map { it.id }
        _uiState.update { it.copy(isSaving = true, formErrorMessage = null, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(formErrorMessage = msg) } }
            ) {
                val number = FormValidators.numberInRange(bucketNumberRaw, "Número de cajón", min = 1)
                val validName = FormValidators.requiredText(name, "Nombre del cajón", 1, 50)
                val request = BucketRequest(
                    bucketNumber = number,
                    name = validName,
                    materialIds = if (editing == null) initialIds else emptyList()
                )
                if (editing == null) {
                    bucketRepository.createBucket(request)
                } else {
                    bucketRepository.updateBucket(editing.id, request)
                }
                _uiState.update {
                    it.copy(
                        showForm = false,
                        editingBucket = null,
                        pendingInitialMaterials = emptyList(),
                        formErrorMessage = null
                    )
                }
                loadBuckets(page = if (editing == null) 1 else _uiState.value.page)
            }
            _uiState.update { it.copy(isSaving = false) }
        }
    }

    fun requestDelete(bucket: BucketDto) {
        _uiState.update { it.copy(confirmDeleteBucket = bucket) }
    }

    fun dismissDelete() {
        _uiState.update { it.copy(confirmDeleteBucket = null) }
    }

    fun confirmDelete() {
        val bucket = _uiState.value.confirmDeleteBucket ?: return
        _uiState.update { it.copy(confirmDeleteBucket = null, isLoading = true, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
            ) {
                bucketRepository.deleteBucket(bucket.id)
                loadBuckets(page = _uiState.value.page)
            }
            _uiState.update { it.copy(isLoading = false) }
        }
    }

    // Gestor de materiales del cajón
    fun openMaterialsManager(bucket: BucketDto) {
        _uiState.update {
            it.copy(
                managingBucket = bucket,
                bucketMaterials = emptyList(),
                bucketMaterialsPage = 1,
                bucketMaterialsTotalPages = 1,
                bucketMaterialsTotalCount = 0,
                pendingToAdd = emptyList(),
                selectedToRemoveIds = emptySet(),
                managerErrorMessage = null
            )
        }
        loadBucketMaterials(bucketId = bucket.id, page = 1)
        loadUnassignedMaterials()
    }

    fun closeMaterialsManager() {
        if (_uiState.value.isUpdatingBucketMaterials) return
        _uiState.update {
            it.copy(
                managingBucket = null,
                pendingToAdd = emptyList(),
                selectedToRemoveIds = emptySet(),
                managerErrorMessage = null
            )
        }
    }

    fun changeBucketMaterialsPage(page: Int) {
        val bucket = _uiState.value.managingBucket ?: return
        loadBucketMaterials(bucketId = bucket.id, page = page.coerceAtLeast(1))
    }

    fun addPendingMaterialToBucket(material: MaterialResponseDto) {
        _uiState.update { state ->
            if (state.pendingToAdd.any { it.id == material.id }) state
            else state.copy(pendingToAdd = state.pendingToAdd + material)
        }
    }

    fun removePendingMaterialFromBucket(materialId: Int) {
        _uiState.update { state ->
            state.copy(pendingToAdd = state.pendingToAdd.filterNot { it.id == materialId })
        }
    }

    fun toggleSelectToRemove(materialId: Int) {
        _uiState.update { state ->
            val updated = if (materialId in state.selectedToRemoveIds) {
                state.selectedToRemoveIds - materialId
            } else {
                state.selectedToRemoveIds + materialId
            }
            state.copy(selectedToRemoveIds = updated)
        }
    }

    fun confirmAddMaterialsToBucket() {
        val bucket = _uiState.value.managingBucket ?: return
        val ids = _uiState.value.pendingToAdd.map { it.id }
        if (ids.isEmpty()) return

        _uiState.update { it.copy(isUpdatingBucketMaterials = true, managerErrorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(managerErrorMessage = msg) } }
            ) {
                bucketRepository.addMaterials(bucket.id, ids)
                _uiState.update { it.copy(pendingToAdd = emptyList()) }
                loadBucketMaterials(bucket.id, _uiState.value.bucketMaterialsPage)
                loadUnassignedMaterials()
            }
            _uiState.update { it.copy(isUpdatingBucketMaterials = false) }
        }
    }

    fun removeSelectedMaterialsFromBucket() {
        val ids = _uiState.value.selectedToRemoveIds.toList()
        if (ids.isEmpty()) return
        removeMaterialsFromBucket(ids)
    }

    fun removeSingleMaterialFromBucket(materialId: Int) {
        removeMaterialsFromBucket(listOf(materialId))
    }

    private fun removeMaterialsFromBucket(ids: List<Int>) {
        val bucket = _uiState.value.managingBucket ?: return
        _uiState.update { it.copy(isUpdatingBucketMaterials = true, managerErrorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(managerErrorMessage = msg) } }
            ) {
                bucketRepository.removeMaterials(bucket.id, ids)
                _uiState.update { it.copy(selectedToRemoveIds = it.selectedToRemoveIds - ids.toSet()) }
                loadBucketMaterials(bucket.id, _uiState.value.bucketMaterialsPage)
                loadUnassignedMaterials()
            }
            _uiState.update { it.copy(isUpdatingBucketMaterials = false) }
        }
    }

    private fun loadUnassignedMaterials() {
        _uiState.update { it.copy(isLoadingUnassigned = true) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg ->
                    _uiState.update {
                        it.copy(formErrorMessage = msg, managerErrorMessage = msg)
                    }
                }
            ) {
                val materials = materialRepository.getAllMaterials(withoutBucket = true)
                _uiState.update { it.copy(availableUnassignedMaterials = materials) }
            }
            _uiState.update { it.copy(isLoadingUnassigned = false) }
        }
    }

    private fun loadBucketMaterials(bucketId: Int, page: Int) {
        _uiState.update { it.copy(isLoadingBucketMaterials = true, managerErrorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(managerErrorMessage = msg) } }
            ) {
                val response = bucketRepository.getBucketMaterials(bucketId = bucketId, page = page, size = 10)
                if (response.items.isEmpty() && page > 1) {
                    val prev = bucketRepository.getBucketMaterials(bucketId = bucketId, page = page - 1, size = 10)
                    _uiState.update {
                        it.copy(
                            bucketMaterials = prev.items,
                            bucketMaterialsPage = prev.currentPage,
                            bucketMaterialsTotalPages = prev.totalPages.coerceAtLeast(1),
                            bucketMaterialsTotalCount = prev.totalCount
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            bucketMaterials = response.items,
                            bucketMaterialsPage = response.currentPage,
                            bucketMaterialsTotalPages = response.totalPages.coerceAtLeast(1),
                            bucketMaterialsTotalCount = response.totalCount
                        )
                    }
                }
            }
            _uiState.update { it.copy(isLoadingBucketMaterials = false) }
        }
    }

    private fun loadBuckets(page: Int) {
        _uiState.update { it.copy(isLoading = true, errorMessage = null) }
        viewModelScope.launch {
            executeRepoCall(
                authRepository = authRepository,
                onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
            ) {
                val response = bucketRepository.getBuckets(page = page, size = 10)
                if (response.items.isEmpty() && page > 1) {
                    val prev = bucketRepository.getBuckets(page = page - 1, size = 10)
                    _uiState.update {
                        it.copy(
                            items = prev.items,
                            page = prev.currentPage,
                            totalPages = prev.totalPages.coerceAtLeast(1),
                            totalCount = prev.totalCount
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
