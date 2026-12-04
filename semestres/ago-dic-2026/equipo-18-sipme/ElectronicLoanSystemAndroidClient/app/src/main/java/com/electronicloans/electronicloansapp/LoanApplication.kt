package com.electronicloans.electronicloansapp

import android.app.Application
import com.electronicloans.electronicloansapp.data.repository.AppContainer

class LoanApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
