package bench.warmup

import android.app.Application
import android.os.Build
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

/** Image warm-up only: fetches the Robolectric runtimes for the SDK levels the unit tests may use. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [21, 26, 33, 34, 35], application = Application::class)
class WarmupTest {
    @Test
    fun boots() {
        assertTrue(Build.VERSION.SDK_INT >= 21)
        RuntimeEnvironment.getApplication()
    }
}
