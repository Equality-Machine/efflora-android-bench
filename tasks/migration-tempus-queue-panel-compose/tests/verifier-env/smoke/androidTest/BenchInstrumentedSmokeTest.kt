// Verifier image warm-up only (copied into app/src/androidTest during the image build and removed again): caches
// the instrumented test dependencies; also run once on the emulator while drafting the image.
package bench.smoke

import androidx.compose.foundation.text.BasicText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class BenchInstrumentedSmokeTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun deviceAndComposeWork() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        assertTrue(instrumentation.targetContext.packageName.startsWith("com.eddyizm"))
        UiDevice.getInstance(instrumentation).waitForIdle()
        compose.setContent { BasicText("bench instrumented smoke") }
        compose.onNodeWithText("bench instrumented smoke").assertExists()
    }
}
