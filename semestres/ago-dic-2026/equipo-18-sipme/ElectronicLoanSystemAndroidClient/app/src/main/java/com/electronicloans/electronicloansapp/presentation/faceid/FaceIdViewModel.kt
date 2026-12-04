package com.electronicloans.electronicloansapp.presentation.faceid

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.presentation.common.executeRepoCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

class CapturedFacePhoto(val bytes: ByteArray) {
    override fun equals(other: Any?): Boolean =
        this === other || (other is CapturedFacePhoto && bytes.contentEquals(other.bytes))

    override fun hashCode(): Int = bytes.contentHashCode()
}

data class FaceIdUiState(
    val isRegistered: Boolean? = null,
    val isCheckingStatus: Boolean = false,
    val isCaptureMode: Boolean = false,
    val capturedPhoto: CapturedFacePhoto? = null,
    val isUploading: Boolean = false,
    val isDeleting: Boolean = false,
    val showDeleteConfirm: Boolean = false,
    val errorMessage: String? = null,
    val successMessage: String? = null
)

class FaceIdViewModel(
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(FaceIdUiState())
    val uiState: StateFlow<FaceIdUiState> = _uiState.asStateFlow()

    fun loadStatus(forceRefresh: Boolean = false) {
        val current = _uiState.value
        if (current.isCheckingStatus) return
        if (!forceRefresh && current.isRegistered != null) return

        _uiState.update { it.copy(isCheckingStatus = true, errorMessage = null) }
        viewModelScope.launch {
            try {
                executeRepoCall(
                    authRepository = authRepository,
                    onError = { msg ->
                        _uiState.update {
                            it.copy(
                                isCaptureMode = it.isRegistered != true,
                                errorMessage = msg
                            )
                        }
                    }
                ) {
                    val registered = authRepository.getFaceIdStatus()
                    _uiState.update { state ->
                        state.copy(
                            isRegistered = registered,
                            isCaptureMode = if (state.capturedPhoto != null) true else registered != true
                        )
                    }
                }
            } finally {
                _uiState.update { it.copy(isCheckingStatus = false) }
            }
        }
    }

    fun startCapture() {
        _uiState.update {
            it.copy(
                isCaptureMode = true,
                capturedPhoto = null,
                errorMessage = null,
                successMessage = null
            )
        }
    }

    fun cancelCapture() {
        if (_uiState.value.isRegistered != true) return
        _uiState.update {
            it.copy(
                isCaptureMode = false,
                capturedPhoto = null,
                errorMessage = null
            )
        }
    }

    fun onPhotoCaptured(bytes: ByteArray) {
        _uiState.update {
            it.copy(
                isCaptureMode = true,
                capturedPhoto = CapturedFacePhoto(bytes),
                errorMessage = null,
                successMessage = null
            )
        }
    }

    fun retakePhoto() {
        _uiState.update {
            it.copy(
                isCaptureMode = true,
                capturedPhoto = null,
                errorMessage = null,
                successMessage = null
            )
        }
    }

    fun onCaptureError(message: String) {
        _uiState.update { it.copy(errorMessage = message) }
    }

    fun registerFace() {
        val current = _uiState.value
        val photo = current.capturedPhoto ?: return
        if (current.isUploading || current.isDeleting) return

        _uiState.update { it.copy(isUploading = true, errorMessage = null, successMessage = null) }
        viewModelScope.launch {
            try {
                executeRepoCall(
                    authRepository = authRepository,
                    onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
                ) {
                    authRepository.registerFaceEmbedding(photo.bytes)
                    _uiState.update {
                        it.copy(
                            isRegistered = true,
                            isCaptureMode = false,
                            capturedPhoto = null,
                            successMessage = "Rostro registrado correctamente. Ya puedes iniciar sesión con FaceID en la estación."
                        )
                    }
                }
            } finally {
                _uiState.update { it.copy(isUploading = false) }
            }
        }
    }

    fun requestDelete() {
        _uiState.update { it.copy(showDeleteConfirm = true, errorMessage = null, successMessage = null) }
    }

    fun dismissDelete() {
        _uiState.update { it.copy(showDeleteConfirm = false) }
    }

    fun confirmDelete() {
        val current = _uiState.value
        if (current.isDeleting || current.isUploading) return

        _uiState.update { it.copy(showDeleteConfirm = false, isDeleting = true, errorMessage = null, successMessage = null) }
        viewModelScope.launch {
            try {
                executeRepoCall(
                    authRepository = authRepository,
                    onError = { msg -> _uiState.update { it.copy(errorMessage = msg) } }
                ) {
                    authRepository.removeFaceEmbedding()
                    _uiState.update {
                        it.copy(
                            isRegistered = false,
                            isCaptureMode = true,
                            capturedPhoto = null,
                            successMessage = "Se eliminó el registro facial de tu cuenta."
                        )
                    }
                }
            } finally {
                _uiState.update { it.copy(isDeleting = false) }
            }
        }
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun dismissSuccess() {
        _uiState.update { it.copy(successMessage = null) }
    }
}
