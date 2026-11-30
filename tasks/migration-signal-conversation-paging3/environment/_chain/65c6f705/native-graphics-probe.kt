package org.thoughtcrime.securesms.bench.infrastructure

import android.app.Application
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import java.io.ByteArrayOutputStream
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** 只验证 SDK34 原生图形及 PNG 编码设施，不涉及题目页面或判分。 */
@RunWith(RobolectricTestRunner::class)
@Config(application = Application::class, sdk = [34])
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class NativeGraphicsProbeTest {
  @Test fun nativeCanvasCanEncodePng() {
    val bitmap = Bitmap.createBitmap(64, 32, Bitmap.Config.ARGB_8888)
    val canvas = Canvas(bitmap)
    canvas.drawColor(Color.WHITE)
    canvas.drawText("SDK34", 2f, 22f, Paint().apply { color = Color.BLACK; textSize = 14f })
    val encoded = ByteArrayOutputStream()
    assertTrue(bitmap.compress(Bitmap.CompressFormat.PNG, 100, encoded))
    assertTrue(encoded.size() > 0)
    bitmap.recycle()
  }
}
