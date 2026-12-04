package com.electronicloans.electronicloansapp.data.repository

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

data class EspCardCredentials(
    val controlNumber: String,
    val nip: String
)

interface EspCardStore {
    fun readEspCard(): EspCardCredentials?
    fun saveEspCard(credentials: EspCardCredentials)
    fun isHceEnabled(): Boolean
    fun setHceEnabled(enabled: Boolean)
    fun clearEspCard()
}

class SessionStore(context: Context) : TokenStore, EspCardStore {
    private val prefs = context.getSharedPreferences("session", Context.MODE_PRIVATE)

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = store.getKey("loan_session", null) as? SecretKey
        if (existing != null) return existing
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").apply {
            init(
                KeyGenParameterSpec.Builder(
                    "loan_session",
                    KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
                )
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .build()
            )
        }.generateKey()
    }

    private fun encryptString(plain: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key()) }
        return Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + ":" +
            Base64.encodeToString(cipher.doFinal(plain.toByteArray(Charsets.UTF_8)), Base64.NO_WRAP)
    }

    private fun decryptString(encoded: String): String {
        val parts = encoded.split(":")
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)))
        return String(cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)), Charsets.UTF_8)
    }

    override fun read(): String? = try {
        prefs.getString("token", null)?.let { decryptString(it) }
    } catch (_: Exception) {
        clear()
        null
    }

    override fun save(token: String) {
        check(prefs.edit().putString("token", encryptString(token)).commit()) {
            "No se pudo guardar la sesión"
        }
    }

    override fun clear() {
        prefs.edit().clear().commit()
    }

    override fun readEspCard(): EspCardCredentials? = try {
        prefs.getString("esp_card", null)?.let { raw ->
            val decoded = decryptString(raw)
            val idx = decoded.indexOf('|')
            if (idx <= 0 || idx >= decoded.lastIndex) null
            else EspCardCredentials(
                controlNumber = decoded.substring(0, idx),
                nip = decoded.substring(idx + 1)
            )
        }
    } catch (_: Exception) {
        clearEspCard()
        null
    }

    override fun saveEspCard(credentials: EspCardCredentials) {
        val payload = "${credentials.controlNumber.trim()}|${credentials.nip.trim()}"
        check(prefs.edit().putString("esp_card", encryptString(payload)).commit()) {
            "No se pudo guardar la tarjeta virtual"
        }
    }

    override fun isHceEnabled(): Boolean = prefs.getBoolean("esp_hce_enabled", false)

    override fun setHceEnabled(enabled: Boolean) {
        prefs.edit().putBoolean("esp_hce_enabled", enabled).commit()
    }

    override fun clearEspCard() {
        prefs.edit().remove("esp_card").remove("esp_hce_enabled").commit()
    }
}
