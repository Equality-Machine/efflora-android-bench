package bench.warmup

import android.app.Application
import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Text
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.duckduckgo.app.global.db.AppDatabase
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

// Image build only (deleted afterwards): pulls the Compose UI test libraries, the Robolectric runtime of SDK 36 and
// its native graphics into the offline caches, proves that a screen draws to real pixels (the window's root view drawn
// into a bitmap), and that the app database opens under Robolectric.
@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [36], application = Application::class, qualifiers = "en-rUS-w411dp-h891dp-xxhdpi")
class WarmupGraphicsTest {
    @get:Rule
    val compose = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun drawsToPixels() {
        compose.setContent { Column { Text("warm up") } }
        compose.onNodeWithText("warm up").assertExists()
        val root = compose.activity.window.decorView
        val bitmap = Bitmap.createBitmap(root.width, root.height, Bitmap.Config.ARGB_8888)
        root.draw(Canvas(bitmap))
        var dark = 0
        for (x in 0 until bitmap.width step 2) for (y in 0 until bitmap.height step 2) {
            if (bitmap.getPixel(x, y) and 0xFF < 128) dark++
        }
        assertTrue("nothing was drawn (${bitmap.width}x${bitmap.height})", dark > 0)
    }

    @Test
    fun opensTheAppDatabase() {
        val db = Room.inMemoryDatabaseBuilder(ApplicationProvider.getApplicationContext<Application>(), AppDatabase::class.java)
            .allowMainThreadQueries()
            .build()
        db.userAllowListDao().insert("example.com")
        assertEquals(true, db.userAllowListDao().contains("example.com"))
        db.close()
    }
}
