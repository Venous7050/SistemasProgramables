package com.electronicloans.electronicloansapp.presentation.login

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.remote.ApiErrorParser
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.domain.model.FormValidators
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class LoginUiState(
    val email: String = "",
    val password: String = "",
    val isBusy: Boolean = false,
    val isCheckingSession: Boolean = false,
    val hasSavedSession: Boolean = false,
    val errorMessage: String? = null
)

class LoginViewModel(
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(
        LoginUiState(
            isCheckingSession = authRepository.hasSavedSession(),
            hasSavedSession = authRepository.hasSavedSession(),
            errorMessage = authRepository.sessionExpiredMessage.value
        )
    )
    val uiState: StateFlow<LoginUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            authRepository.sessionExpiredMessage.collect { expiredMsg ->
                if (!expiredMsg.isNullOrBlank()) {
                    _uiState.update {
                        it.copy(
                            isCheckingSession = false,
                            hasSavedSession = authRepository.hasSavedSession(),
                            errorMessage = expiredMsg
                        )
                    }
                }
            }
        }
        if (authRepository.hasSavedSession()) {
            verifySavedSession()
        }
    }

    fun onEmailChange(value: String) {
        _uiState.update { it.copy(email = value, errorMessage = null) }
    }

    fun onPasswordChange(value: String) {
        _uiState.update { it.copy(password = value, errorMessage = null) }
    }

    fun dismissError() {
        authRepository.clearExpiredMessage()
        _uiState.update { it.copy(errorMessage = null) }
    }

    fun verifySavedSession() {
        if (_uiState.value.isBusy) return
        _uiState.update {
            it.copy(
                isBusy = true,
                isCheckingSession = true,
                errorMessage = null
            )
        }
        viewModelScope.launch {
            try {
                authRepository.verifySession()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Throwable) {
                if (ApiErrorParser.isUnauthorized(e)) {
                    authRepository.logout("La sesión no es válida. Inicia sesión nuevamente.")
                } else {
                    _uiState.update { it.copy(errorMessage = ApiErrorParser.parse(e)) }
                }
            } finally {
                _uiState.update {
                    it.copy(
                        isBusy = false,
                        isCheckingSession = false,
                        hasSavedSession = authRepository.hasSavedSession()
                    )
                }
            }
        }
    }

    fun login() {
        val current = _uiState.value
        if (current.isBusy) return
        _uiState.update { it.copy(isBusy = true, errorMessage = null) }
        authRepository.clearExpiredMessage()
        viewModelScope.launch {
            try {
                val validEmail = FormValidators.validEmail(current.email)
                val validPassword = FormValidators.validLoginPassword(current.password)
                authRepository.login(validEmail, validPassword)
                _uiState.update { it.copy(password = "", hasSavedSession = true) }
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
