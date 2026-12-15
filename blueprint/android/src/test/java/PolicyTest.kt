package pe.factory.mobile

import org.junit.Assert.*
import org.junit.Test

class PolicyTest {
    @Test fun rejectsUnexpectedHosts() {
        assertTrue(validServer("https://44.11.12.13"))
        listOf("http://44.11.12.13", "https://1.2.3.4/path", "https://1.2.3.999",
            "https://1.2.3.4@example.org").forEach { assertFalse(validServer(it)) }
    }

    @Test fun readOnlyUnlessOnlineAndIdle() {
        assertFalse(canEdit(false,false))
        assertFalse(canEdit(true,true))
        assertTrue(canEdit(true,false))
    }
}
