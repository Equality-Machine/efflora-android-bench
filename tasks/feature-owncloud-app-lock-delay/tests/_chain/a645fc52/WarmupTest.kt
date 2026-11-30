// Image warm-up only (copied in and removed again during the image build): caches the Robolectric runtime and the
// JVM UI test dependencies, and proves that the app starts under Robolectric, so the offline grader can run tests.
package bench.warmup

import android.content.Context
import android.content.Intent
import android.os.Looper
import androidx.fragment.app.testing.launchFragmentInContainer
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.owncloud.android.R
import com.owncloud.android.presentation.ui.security.PassCodeActivity
import com.owncloud.android.presentation.ui.settings.fragments.SettingsSecurityFragment
import com.owncloud.android.ui.activity.PatternLockActivity
import org.junit.Assert.assertNotNull
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(AndroidJUnit4::class)
@Config(sdk = [30])
class WarmupTest {

    @Test
    fun passcodeScreen() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val intent = Intent(context, PassCodeActivity::class.java).setAction(PassCodeActivity.ACTION_CHECK)
        val scenario = ActivityScenario.launch<PassCodeActivity>(intent)
        shadowOf(Looper.getMainLooper()).idle()
        scenario.close()
    }

    @Test
    fun patternScreen() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val intent = Intent(context, PatternLockActivity::class.java).setAction(PatternLockActivity.ACTION_CHECK)
        val scenario = ActivityScenario.launch<PatternLockActivity>(intent)
        shadowOf(Looper.getMainLooper()).idle()
        scenario.close()
    }

    @Test
    fun securitySettings() {
        val scenario = launchFragmentInContainer<SettingsSecurityFragment>(themeResId = R.style.Theme_ownCloud)
        shadowOf(Looper.getMainLooper()).idle()
        scenario.onFragment { assertNotNull(it.findPreference("set_pincode")) }
    }
}
