package bench.verifiersmoke

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

// Image build only (compiled, and run when an emulator is available): the instrumented-test stack works.
@RunWith(AndroidJUnit4::class)
class VerifierDeviceSmokeTest {
    @Test
    fun instrumentationReachesTheApp() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        assertEquals("net.primal.android", context.packageName)
        UiDevice.getInstance(InstrumentationRegistry.getInstrumentation()).waitForIdle()
    }
}
