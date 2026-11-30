package bench.warmup;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.os.Looper;
import android.view.View;
import android.widget.ImageView;
import android.widget.ListView;
import androidx.fragment.app.FragmentActivity;
import androidx.test.core.app.ApplicationProvider;
import de.danoeh.antennapod.R;
import de.danoeh.antennapod.adapter.ChaptersListAdapter;
import de.danoeh.antennapod.core.feed.Chapter;
import de.danoeh.antennapod.core.feed.Feed;
import de.danoeh.antennapod.core.feed.FeedItem;
import de.danoeh.antennapod.core.feed.FeedMedia;
import de.danoeh.antennapod.core.feed.SimpleChapter;
import de.danoeh.antennapod.core.preferences.PlaybackPreferences;
import de.danoeh.antennapod.core.service.playback.PlayerStatus;
import de.danoeh.antennapod.core.storage.PodDBAdapter;
import de.danoeh.antennapod.fragment.CoverFragment;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Date;
import java.util.List;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okio.Buffer;
import org.junit.After;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.Shadows;
import org.robolectric.android.controller.ActivityController;
import org.robolectric.annotation.Config;
import org.robolectric.shadows.ShadowLooper;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 28)
public class WarmupAppTest {
    @After
    public void tearDown() { PodDBAdapter.tearDownTests(); }

    // 2x3 PNG
    static final String PNG = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAADCAIAAAA2iEnWAAAAEklEQVR4nGP4z8DAwMDAwMDAAAYcAf+1TEnRAAAAAElFTkSuQmCC";

    @Test
    public void appStartsAndAdapterRenders() {
        Context ctx = ApplicationProvider.getApplicationContext();
        System.out.println("WARMUP app class " + ctx.getClass().getName());
        FeedItem item = new FeedItem(0, "E1", "e1", "http://example.com/e1", new Date(), FeedItem.UNPLAYED, null);
        FeedMedia media = new FeedMedia(item, "http://example.com/a.mp3", 1, "audio/mpeg");
        media.setDuration(600000);
        item.setMedia(media);
        List<Chapter> chapters = new ArrayList<>();
        for (int i = 0; i < 12; i++) {
            chapters.add(new SimpleChapter(i * 10000, "C" + i, item, null));
        }
        item.setChapters(chapters);
        ActivityController<FragmentActivity> c = Robolectric.buildActivity(FragmentActivity.class);
        c.get().setTheme(R.style.Theme_AntennaPod_Light);
        c.setup();
        ChaptersListAdapter adapter = new ChaptersListAdapter(c.get(), 0, pos -> System.out.println("WARMUP click " + pos));
        adapter.setMedia(media);
        ListView lv = new ListView(c.get());
        lv.setAdapter(adapter);
        c.get().setContentView(lv);
        ShadowLooper.idleMainLooper();
        View row = adapter.getView(3, null, lv);
        row.findViewById(R.id.secondaryActionButton).performClick();
        assertEquals(12, adapter.getCount());
        System.out.println("WARMUP listview children " + lv.getChildCount());
    }
}
