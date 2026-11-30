// Verifier image build only (copied in and removed again): caches the Robolectric runtime (SDK 36 and 35) and
// checks native graphics by drawing a Compose screen's window to a PNG.
package bench.warmup

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import androidx.activity.ComponentActivity
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

@RunWith(AndroidJUnit4::class)
@Config(sdk = [36], application = android.app.Application::class, qualifiers = "en-rUS-w411dp-h891dp-xxhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class WarmupRobolectricTest {
    @get:Rule
    val compose = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun drawsComposeNatively() {
        compose.setContent { MaterialTheme { Surface { Text("Warm-up") } } }
        compose.onNodeWithText("Warm-up").assertIsDisplayed()
        compose.waitForIdle()
        val root = compose.activity.window.decorView.rootView
        val bitmap = Bitmap.createBitmap(root.width, root.height, Bitmap.Config.ARGB_8888)
        root.draw(Canvas(bitmap))
        val out = File("build", "warmup-compose.png")
        out.parentFile?.mkdirs()
        out.outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
        val colors = HashSet<Int>()
        for (x in 0 until bitmap.width step 4) for (y in 0 until bitmap.height step 4) colors += bitmap.getPixel(x, y)
        assertTrue("native graphics drew nothing: $colors", colors.size > 1 && colors.any { it != Color.BLACK })
    }
}

@RunWith(AndroidJUnit4::class)
@Config(sdk = [35], application = android.app.Application::class)
class WarmupRobolectricSdk35Test {
    @Test
    fun startsOnSdk35() {
        assertTrue(ApplicationProvider.getApplicationContext<android.content.Context>().packageName.isNotEmpty())
    }
}
