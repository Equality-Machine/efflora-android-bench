// Verifier image warm-up only (copied into app/src/test during the image build and removed again): proves that
// Robolectric, the Compose UI test rule and native graphics run offline, and caches what they need.
package bench.smoke

import android.app.Application
import android.content.ComponentName
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Looper
import androidx.compose.foundation.background
import androidx.compose.foundation.text.BasicText
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.media3.session.MediaLibraryService
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.eddyizm.tempus.service.MediaService
import com.eddyizm.tempus.ui.activity.MainActivity
import java.io.File
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

private fun save(bitmap: Bitmap, name: String) {
    val dir = File(System.getProperty("bench.smokeDir") ?: "/tmp/bench-smoke").apply { mkdirs() }
    File(dir, "$name.png").outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
}

private fun distinctColors(bitmap: Bitmap): Int {
    val seen = HashSet<Int>()
    for (x in 0 until bitmap.width step 4) for (y in 0 until bitmap.height step 4) seen += bitmap.getPixel(x, y)
    return seen.size
}

@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rUS-w411dp-h891dp-xxhdpi")
class BenchComposeSmokeTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun composeDrawsNatively() {
        compose.setContent { BasicText("bench smoke", Modifier.background(Color.Yellow)) }
        compose.onNodeWithText("bench smoke").assertExists()
        val image = compose.onRoot().captureToImage().asAndroidBitmap()
        save(image, "compose")
        assertTrue("native drawing produced a blank image", distinctColors(image) > 2)
    }
}

@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rUS-w411dp-h891dp-xxhdpi")
class BenchActivitySmokeTest {
    @Test
    fun mainActivityStartsAndDraws() {
        // Media3 binds the session service; Robolectric needs to be told which binder answers.
        val app = ApplicationProvider.getApplicationContext<Application>()
        val component = ComponentName(app, MediaService::class.java)
        val service = Robolectric.buildService(MediaService::class.java).create().get()
        val binder = service.onBind(Intent(MediaLibraryService.SERVICE_INTERFACE).setComponent(component))
        shadowOf(app).setComponentNameAndServiceForBindService(component, binder)
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            shadowOf(Looper.getMainLooper()).idle()
            scenario.onActivity { activity ->
                val root = activity.window.decorView
                val bitmap = Bitmap.createBitmap(root.width.coerceAtLeast(1), root.height.coerceAtLeast(1), Bitmap.Config.ARGB_8888)
                root.draw(Canvas(bitmap))
                save(bitmap, "main_activity")
            }
        }
    }
}
