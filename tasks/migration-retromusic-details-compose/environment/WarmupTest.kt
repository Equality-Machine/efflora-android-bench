// Image warm-up only (copied in and removed again during the image build): caches the Robolectric
// runtimes and the JVM UI test dependencies so the offline grader can run tests.
package bench.warmup

import android.Manifest
import android.view.ViewGroup
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import code.name.monkey.retromusic.activities.MainActivity
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class WarmupTest {
    @get:Rule
    val compose = createEmptyComposeRule()

    private fun open(): MainActivity {
        shadowOf(ApplicationProvider.getApplicationContext<android.app.Application>()).grantPermissions(
            Manifest.permission.READ_MEDIA_AUDIO,
            Manifest.permission.POST_NOTIFICATIONS,
            Manifest.permission.READ_EXTERNAL_STORAGE,
        )
        return Robolectric.buildActivity(MainActivity::class.java).setup().get()
    }

    @Test
    @Config(sdk = [35])
    fun composeInsideMainActivitySdk35() {
        val activity = open()
        activity.addContentView(
            ComposeView(activity).apply { setContent { MaterialTheme { Text("warmup") } } },
            ViewGroup.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT),
        )
        compose.onNodeWithText("warmup").assertExists()
    }

    @Test
    @Config(sdk = [36])
    fun mainActivitySdk36() {
        open()
    }
}
