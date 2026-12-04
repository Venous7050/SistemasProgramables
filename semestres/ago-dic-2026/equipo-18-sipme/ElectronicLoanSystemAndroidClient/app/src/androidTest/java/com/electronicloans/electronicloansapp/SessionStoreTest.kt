package com.electronicloans.electronicloansapp

import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.electronicloans.electronicloansapp.data.repository.SessionStore
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SessionStoreTest {
    @Test fun tokenIsEncryptedRestoredAndCleared() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val store = SessionStore(context)
        try {
            store.clear()
            assertNull(store.read())
            store.save("test-session-token")
            assertEquals("test-session-token", SessionStore(context).read())
            val stored = context.getSharedPreferences("session", 0).getString("token", null)
            assertNotNull(stored)
            assertFalse(stored!!.contains("test-session-token"))
            store.clear()
            assertNull(SessionStore(context).read())
        } finally { store.clear() }
    }
    @Test fun corruptSessionIsDiscarded() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        context.getSharedPreferences("session", 0).edit().putString("token", "corrupt").commit()
        assertNull(SessionStore(context).read())
        assertNull(context.getSharedPreferences("session", 0).getString("token", null))
    }
}
