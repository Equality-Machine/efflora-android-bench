package bench.warmup

import androidx.compose.material3.Text
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.assertNotNull
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

// Image build only (deleted afterwards): compiled once so the instrumented-test libraries (Compose UI test,
// UI Automator, androidx.test) are in the offline caches. It never runs during the build (no emulator there).
@RunWith(AndroidJUnit4::class)
class WarmupInstrumentedTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun opens() {
        assertNotNull(ApplicationProvider.getApplicationContext())
        UiDevice.getInstance(InstrumentationRegistry.getInstrumentation()).waitForIdle()
        compose.setContent { Text("warm up") }
        compose.onNodeWithText("warm up").assertExists()
    }
}
