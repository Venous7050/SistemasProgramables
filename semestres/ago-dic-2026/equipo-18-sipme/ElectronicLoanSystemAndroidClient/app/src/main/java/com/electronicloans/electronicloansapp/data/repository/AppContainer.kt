package com.electronicloans.electronicloansapp.data.repository

import android.content.Context
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import com.electronicloans.electronicloansapp.data.remote.ApiService
import com.electronicloans.electronicloansapp.data.remote.RetrofitClient
import com.electronicloans.electronicloansapp.presentation.buckets.BucketsViewModel
import com.electronicloans.electronicloansapp.presentation.dashboard.DashboardViewModel
import com.electronicloans.electronicloansapp.presentation.espnfc.EspNfcViewModel
import com.electronicloans.electronicloansapp.presentation.faceid.FaceIdViewModel
import com.electronicloans.electronicloansapp.presentation.groups.GroupsViewModel
import com.electronicloans.electronicloansapp.presentation.loans.LoansViewModel
import com.electronicloans.electronicloansapp.presentation.login.LoginViewModel
import com.electronicloans.electronicloansapp.presentation.materials.MaterialsViewModel
import com.electronicloans.electronicloansapp.presentation.students.StudentsViewModel

class AppContainer(context: Context) {

    private val sessionStore = SessionStore(context.applicationContext)

    lateinit var apiService: ApiService
        private set

    val authRepository: AuthRepository = AuthRepository(
        tokenStore = sessionStore,
        espCardStore = sessionStore,
        apiProvider = { apiService }
    )

    init {
        apiService = RetrofitClient.create(token = { authRepository.currentToken() })
    }

    val materialRepository = MaterialRepository(apiService)
    val loanRepository = LoanRepository(apiService)
    val groupRepository = GroupRepository(apiService)
    val studentRepository = StudentRepository(apiService)
    val bucketRepository = BucketRepository(apiService)

    val viewModelFactory: ViewModelProvider.Factory = object : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T = when {
            modelClass.isAssignableFrom(LoginViewModel::class.java) ->
                LoginViewModel(authRepository) as T
            modelClass.isAssignableFrom(DashboardViewModel::class.java) ->
                DashboardViewModel(authRepository) as T
            modelClass.isAssignableFrom(MaterialsViewModel::class.java) ->
                MaterialsViewModel(materialRepository, authRepository) as T
            modelClass.isAssignableFrom(LoansViewModel::class.java) ->
                LoansViewModel(loanRepository, materialRepository, studentRepository, authRepository) as T
            modelClass.isAssignableFrom(GroupsViewModel::class.java) ->
                GroupsViewModel(groupRepository, authRepository) as T
            modelClass.isAssignableFrom(StudentsViewModel::class.java) ->
                StudentsViewModel(studentRepository, groupRepository, authRepository) as T
            modelClass.isAssignableFrom(BucketsViewModel::class.java) ->
                BucketsViewModel(bucketRepository, materialRepository, authRepository) as T
            modelClass.isAssignableFrom(EspNfcViewModel::class.java) ->
                EspNfcViewModel(authRepository) as T
            modelClass.isAssignableFrom(FaceIdViewModel::class.java) ->
                FaceIdViewModel(authRepository) as T
            else -> throw IllegalArgumentException("ViewModel desconocido: ${modelClass.name}")
        }
    }
}
