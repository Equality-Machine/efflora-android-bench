// Verifier image build only (compiled, then removed again): caches the instrumented-test dependencies. It is run on
// the emulator only when the emulator setup is checked by hand.
package bench.warmup

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class WarmupInstrumentedTest {
    @Test
    fun reachesTheDevice() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        assertTrue(instrumentation.targetContext.packageName.startsWith("com.pennywiseai.tracker"))
        UiDevice.getInstance(instrumentation).pressHome()
    }
}
