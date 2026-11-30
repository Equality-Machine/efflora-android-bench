// Image warm-up only (copied in and removed again during the image build): caches the Robolectric runtime
// and the JVM UI test dependencies so the offline grader can run tests.
package bench.warmup

import android.content.Context
import android.content.Intent
import android.os.Looper
import android.view.View
import androidx.fragment.app.testing.launchFragmentInContainer
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.owncloud.android.R
import com.owncloud.android.presentation.ui.security.passcode.PassCodeActivity
import com.owncloud.android.presentation.ui.settings.fragments.SettingsSecurityFragment
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(AndroidJUnit4::class)
@Config(sdk = [31])
class WarmupTest {

    @Test
    fun passcodeScreen() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val intent = Intent(context, PassCodeActivity::class.java).setAction(PassCodeActivity.ACTION_CHECK)
        val scenario = ActivityScenario.launch<PassCodeActivity>(intent)
        shadowOf(Looper.getMainLooper()).idle()
        scenario.onActivity { it.findViewById<View>(R.id.key1).performClick() }
        scenario.close()
    }

    @Test
    fun securitySettings() {
        launchFragmentInContainer<SettingsSecurityFragment>(themeResId = R.style.Theme_ownCloud)
        shadowOf(Looper.getMainLooper()).idle()
    }
}
