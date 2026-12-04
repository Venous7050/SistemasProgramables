package com.electronicloans.electronicloansapp.ui

import com.electronicloans.electronicloansapp.data.remote.ApiErrorParser
import com.electronicloans.electronicloansapp.domain.model.AppModule
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.domain.model.FormValidators

typealias Module = AppModule

fun allowedModules(role: String): List<AppModule> =
    AppNavigationConfig.allowedModules(role)

fun required(v: Map<String, String>, key: String, min: Int = 1, max: Int = Int.MAX_VALUE): String =
    FormValidators.requiredText(v[key], key, min, max)

fun number(v: Map<String, String>, key: String, min: Int = 1, max: Int = Int.MAX_VALUE): Int =
    FormValidators.numberInRange(v[key], key, min, max)

fun errorText(e: Exception): String =
    ApiErrorParser.parse(e)
