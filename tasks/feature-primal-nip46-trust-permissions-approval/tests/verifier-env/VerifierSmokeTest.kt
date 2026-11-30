package bench.verifiersmoke

import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import dagger.hilt.android.testing.HiltAndroidRule
import dagger.hilt.android.testing.HiltAndroidTest
import dagger.hilt.android.testing.HiltTestApplication
import java.io.File
import net.primal.android.core.compose.preview.PrimalPreview
import net.primal.android.settings.connected.details.ConnectedAppDetailsContract.UiState
import net.primal.android.settings.connected.details.ConnectedAppDetailsScreen
import net.primal.android.theme.domain.PrimalTheme
import mockwebserver3.MockWebServer as MockWebServer3
import okhttp3.mockwebserver.MockWebServer
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

// Image build only: proves Hilt testing, Compose UI tests, MockWebServer and native-graphics screenshots work offline.
@HiltAndroidTest
@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], application = HiltTestApplication::class, qualifiers = "en-rUS-w411dp-h891dp-xxhdpi")
class VerifierSmokeTest {
    @get:Rule(order = 0)
    val hilt = HiltAndroidRule(this)

    @get:Rule(order = 1)
    val compose = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun drawsTheDetailsScreen() {
        MockWebServer().use { it.start() }
        MockWebServer3().use { it.start() }
        compose.setContent {
            PrimalPreview(primalTheme = PrimalTheme.Sunset) {
                ConnectedAppDetailsScreen(
                    state = UiState(loading = false, appName = "Smoke App"),
                    onClose = {},
                    eventPublisher = {},
                )
            }
        }
        compose.onNodeWithText("Smoke App").assertExists()
        compose.waitForIdle()
        val root = compose.activity.window.decorView.rootView
        val bitmap = Bitmap.createBitmap(root.width, root.height, Bitmap.Config.ARGB_8888)
        root.draw(Canvas(bitmap))
        val out = File(System.getProperty("java.io.tmpdir"), "bench-verifier-smoke.png")
        out.outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
        var colors = HashSet<Int>()
        for (x in 0 until bitmap.width step 7) for (y in 0 until bitmap.height step 7) colors.add(bitmap.getPixel(x, y))
        assertTrue("screenshot has only ${colors.size} colors", colors.size > 3)
    }
}
