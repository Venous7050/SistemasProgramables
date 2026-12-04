package com.electronicloans.electronicloansapp.presentation.dashboard

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.electronicloans.electronicloansapp.data.dto.AuthDto
import com.electronicloans.electronicloansapp.data.repository.AuthRepository
import com.electronicloans.electronicloansapp.domain.model.AppModule
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.domain.model.NavSection
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn

data class DashboardUiState(
    val session: AuthDto? = null,
    val sections: List<NavSection> = emptyList(),
    val isAdmin: Boolean = false
)

class DashboardViewModel(
    authRepository: AuthRepository
) : ViewModel() {

    val uiState: StateFlow<DashboardUiState> = authRepository.session
        .map { session ->
            val role = session?.role.orEmpty()
            DashboardUiState(
                session = session,
                sections = AppNavigationConfig.visibleSections(role)
                    .map { section ->
                        section.copy(items = section.items.filter { it != AppModule.HOME })
                    }
                    .filter { it.items.isNotEmpty() },
                isAdmin = role == "Admin"
            )
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = DashboardUiState()
        )
}
