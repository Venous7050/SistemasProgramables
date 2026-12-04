package com.electronicloans.electronicloansapp.presentation.espnfc

import android.nfc.cardemulation.HostApduService
import android.os.Bundle
import com.electronicloans.electronicloansapp.data.repository.SessionStore

class SpeHostApduService : HostApduService() {

    private lateinit var store: SessionStore

    override fun onCreate() {
        super.onCreate()
        store = SessionStore(applicationContext)
    }

    override fun processCommandApdu(commandApdu: ByteArray?, extras: Bundle?): ByteArray {
        val active = store.isHceEnabled() && store.read() != null
        val credentials = if (active) store.readEspCard() else null
        return EspNfcProtocol.buildCardResponse(
            commandApdu = commandApdu,
            credentials = credentials,
            isHceEnabled = active
        )
    }

    override fun onDeactivated(reason: Int) {
        // Sin estado transitorio por transacción
    }
}
