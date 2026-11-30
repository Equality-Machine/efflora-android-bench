// Verifier image build only (copied in and removed again): a Hilt test on Robolectric, so the Hilt testing runtime,
// its compiler on the test sources and the app's real object graph (Room on Robolectric) are known to work offline.
package bench.warmup

import androidx.test.ext.junit.runners.AndroidJUnit4
import com.pennywiseai.tracker.data.repository.GoalRepository
import com.pennywiseai.tracker.data.repository.TransactionRepository
import dagger.hilt.android.testing.HiltAndroidRule
import dagger.hilt.android.testing.HiltAndroidTest
import dagger.hilt.android.testing.HiltTestApplication
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import javax.inject.Inject

@HiltAndroidTest
@RunWith(AndroidJUnit4::class)
@Config(sdk = [36], application = HiltTestApplication::class)
class WarmupHiltTest {
    @get:Rule
    val hilt = HiltAndroidRule(this)

    @Inject
    lateinit var goals: GoalRepository

    @Inject
    lateinit var transactions: TransactionRepository

    @Test
    fun injectsTheAppGraph() = runTest {
        hilt.inject()
        assertEquals(0, goals.observeGoals().first().size)
        assertEquals(0, transactions.countAllTransactions())
    }
}
