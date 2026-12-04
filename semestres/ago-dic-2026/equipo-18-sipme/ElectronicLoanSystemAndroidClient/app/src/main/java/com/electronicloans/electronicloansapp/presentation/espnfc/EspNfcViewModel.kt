package com.electronicloans.electronicloansapp.presentation.espnfc

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.remote.ApiErrorParser
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.data.repository.EspCardCredentials
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class EspNfcUiState(
    val savedCard: EspCardCredentials? = null,
    val isHceEnabled: Boolean = false,
    val controlNumberInput: String = "",
    val nipInput: String = "",
    val isEditing: Boolean = false,
    val isWritingTag: Boolean = false,
    val isBusy: Boolean = false,
    val errorMessage: String? = null,
    val successMessage: String? = null
)

class EspNfcViewModel(
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(EspNfcUiState())
    val uiState: StateFlow<EspNfcUiState> = _uiState.asStateFlow()

    init {
        refreshSavedCard()
    }

    fun refreshSavedCard() {
        val saved = authRepository.getEspCard()
        val enabled = saved != null && authRepository.isHceEnabled()
        _uiState.update {
            it.copy(
                savedCard = saved,
                isHceEnabled = enabled,
                controlNumberInput = saved?.controlNumber ?: it.controlNumberInput,
                isEditing = saved == null
            )
        }
    }

    fun onControlNumberChange(value: String) {
        _uiState.update { it.copy(controlNumberInput = value, errorMessage = null, successMessage = null) }
    }

    fun onNipChange(value: String) {
        _uiState.update { it.copy(nipInput = value.uppercase(), errorMessage = null, successMessage = null) }
    }

    fun startEditing() {
        val current = _uiState.value
        _uiState.update {
            it.copy(
                isEditing = true,
                isWritingTag = false,
                controlNumberInput = current.savedCard?.controlNumber ?: current.controlNumberInput,
                nipInput = "",
                errorMessage = null,
                successMessage = null
            )
        }
    }

    fun cancelEditing() {
        if (_uiState.value.savedCard == null) return
        _uiState.update {
            it.copy(isEditing = false, nipInput = "", errorMessage = null)
        }
    }

    fun startWritingTag() {
        if (_uiState.value.savedCard == null) return
        _uiState.update {
            it.copy(isWritingTag = true, errorMessage = null, successMessage = null)
        }
    }

    fun cancelWritingTag() {
        if (!_uiState.value.isWritingTag) return
        _uiState.update { it.copy(isWritingTag = false) }
    }

    fun onTagWriteResult(result: NfcWriteResult) {
        _uiState.update {
            when (result) {
                is NfcWriteResult.Success -> it.copy(
                    isWritingTag = false,
                    errorMessage = null,
                    successMessage = result.message
                )
                is NfcWriteResult.Error -> it.copy(
                    isWritingTag = false,
                    errorMessage = result.message,
                    successMessage = null
                )
            }
        }
    }

    fun toggleHceEnabled(enabled: Boolean) {
        if (_uiState.value.savedCard == null) return
        authRepository.setHceEnabled(enabled)
        _uiState.update {
            it.copy(
                isHceEnabled = enabled,
                successMessage = if (enabled) {
                    "Tarjeta virtual activada. Ya puedes acercar tu celular al lector del ESP32."
                } else {
                    "Tarjeta virtual pausada."
                }
            )
        }
    }

    fun unlinkCard() {
        authRepository.clearEspCard()
        _uiState.update {
            EspNfcUiState(
                savedCard = null,
                isHceEnabled = false,
                isEditing = true,
                isWritingTag = false,
                successMessage = "Se desvinculó la tarjeta virtual del dispositivo."
            )
        }
    }

    fun dismissError() {
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun saveAndActivateCard() {
        val current = _uiState.value
        if (current.isBusy) return
        _uiState.update { it.copy(isBusy = true, errorMessage = null, successMessage = null) }
        viewModelScope.launch {
            try {
                val control = FormValidators.requiredText(current.controlNumberInput, "Número de control", 1, 50)
                val nip = FormValidators.requiredText(current.nipInput, "NIP", 1, 20)
                val saved = authRepository.verifyAndSaveEspCard(control, nip)
                _uiState.update {
                    it.copy(
                        savedCard = saved,
                        isHceEnabled = true,
                        nipInput = "",
                        isEditing = false,
                        successMessage = "Credenciales validadas. Acerca tu celular al ESP32 para iniciar sesión."
                    )
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Throwable) {
                _uiState.update { it.copy(errorMessage = ApiErrorParser.parse(e)) }
            } finally {
                _uiState.update { it.copy(isBusy = false) }
            }
        }
    }
}
