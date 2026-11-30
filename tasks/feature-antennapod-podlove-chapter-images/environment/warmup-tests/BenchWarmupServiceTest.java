package de.danoeh.antennapod.core.service.playback;

import android.app.Application;
import android.content.ComponentName;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.widget.ImageView;
import androidx.fragment.app.FragmentActivity;
import androidx.test.core.app.ApplicationProvider;
import de.danoeh.antennapod.R;
import de.danoeh.antennapod.core.event.PlaybackPositionEvent;
import de.danoeh.antennapod.core.feed.Feed;
import de.danoeh.antennapod.core.feed.FeedItem;
import de.danoeh.antennapod.core.feed.FeedMedia;
import de.danoeh.antennapod.core.storage.PodDBAdapter;
import de.danoeh.antennapod.core.util.playback.Playable;
import de.danoeh.antennapod.fragment.CoverFragment;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Date;
import okhttp3.mockwebserver.Dispatcher;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import okio.Buffer;
import org.greenrobot.eventbus.EventBus;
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

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 28)
public class BenchWarmupServiceTest {
    static final String PNG23 = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAADCAIAAAA2iEnWAAAAEElEQVR4nGP4z8AARAwoFABE0AX7pM/egAAAAABJRU5ErkJggg==";
    static final String PNG45 = "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAFCAIAAADtz9qMAAAAD0lEQVR4nGNg+M+AQGRwAIfVE+1mW2kmAAAAAElFTkSuQmCC";

    public static class FakeService extends PlaybackService {
        volatile Playable playable;
        volatile int position;
        @Override public PlaybackServiceMediaPlayer.PSMPInfo getPSMPInfo() {
            return new PlaybackServiceMediaPlayer.PSMPInfo(PlayerStatus.PAUSED, PlayerStatus.PAUSED, playable);
        }
        @Override public int getCurrentPosition() { return position; }
        @Override public int getDuration() { return playable.getDuration(); }
        @Override public PlayerStatus getStatus() { return PlayerStatus.PAUSED; }
        @Override public Playable getPlayable() { return playable; }
    }

    @After
    public void tearDown() {
        PlaybackService.isRunning = false;
        PodDBAdapter.tearDownTests();
    }

    static FeedMedia media(Feed feed, String title, String image) {
        FeedItem item = new FeedItem(0, title, title, "http://example.com/" + title, new Date(), FeedItem.UNPLAYED, feed);
        FeedMedia m = new FeedMedia(item, "http://example.com/" + title + ".mp3", 1, "audio/mpeg");
        m.setDuration(600000);
        item.setMedia(m);
        item.setImageUrl(image);
        feed.getItems().add(item);
        return m;
    }

    static String waitImage(ActivityController<FragmentActivity> c, String expect) throws Exception {
        String last = null;
        long end = System.currentTimeMillis() + 10000;
        while (System.currentTimeMillis() < end) {
            ShadowLooper.runUiThreadTasksIncludingDelayedTasks();
            ImageView img = c.get().findViewById(R.id.imgvCover);
            Drawable d = img.getDrawable();
            if (d instanceof BitmapDrawable) {
                Bitmap b = ((BitmapDrawable) d).getBitmap();
                last = (b.getWidth() * 10 / b.getHeight() == 6) ? "2x3" : (b.getWidth() * 10 / b.getHeight() == 7 ? "4x5" : b.getWidth() + "x" + b.getHeight());
                if (last.equals(expect)) return last;
            } else {
                last = String.valueOf(d);
            }
            Thread.sleep(30);
        }
        return last;
    }

    @Test
    public void coverFollowsBoundService() throws Exception {
        Application app = ApplicationProvider.getApplicationContext();
        MockWebServer server = new MockWebServer();
        server.setDispatcher(new Dispatcher() {
            @Override public MockResponse dispatch(RecordedRequest r) {
                String b64 = r.getPath().contains("e2") ? PNG45 : PNG23;
                return new MockResponse().setBody(new Buffer().write(Base64.getDecoder().decode(b64)));
            }
        });
        server.start();
        PodDBAdapter.init(app);
        PodDBAdapter.deleteDatabase();
        Feed feed = new Feed("http://example.com/feed", null, "Feed");
        feed.setItems(new ArrayList<>());
        FeedMedia m1 = media(feed, "e1", server.url("/e1.png").toString());
        FeedMedia m2 = media(feed, "e2", server.url("/e2.png").toString());
        PodDBAdapter a = PodDBAdapter.getInstance();
        a.open();
        a.setCompleteFeed(feed);
        a.close();

        FakeService fake = new FakeService();
        fake.playable = m1;
        de.danoeh.antennapod.core.preferences.PlaybackPreferences.writeMediaPlaying(m1, PlayerStatus.PAUSED, false);
        PlaybackService.isRunning = true;
        Shadows.shadowOf(app).setComponentNameAndServiceForBindService(
                new ComponentName(app, PlaybackService.class), fake.new LocalBinder());

        ActivityController<FragmentActivity> c = Robolectric.buildActivity(FragmentActivity.class);
        c.get().setTheme(R.style.Theme_AntennaPod_Light);
        c.setup();
        c.get().getSupportFragmentManager().beginTransaction().add(android.R.id.content, new CoverFragment()).commitNow();
        String s1 = waitImage(c, "2x3");
        System.out.println("WARMUP first " + s1 + " requests " + server.getRequestCount());
        fake.playable = m2;
        de.danoeh.antennapod.core.preferences.PlaybackPreferences.writeMediaPlaying(m2, PlayerStatus.PAUSED, false);
        app.sendBroadcast(new Intent(PlaybackService.ACTION_PLAYER_NOTIFICATION)
                .putExtra(PlaybackService.EXTRA_NOTIFICATION_TYPE, PlaybackService.NOTIFICATION_TYPE_RELOAD)
                .putExtra(PlaybackService.EXTRA_NOTIFICATION_CODE, 0));
        String s2 = waitImage(c, "4x5");
        System.out.println("WARMUP after reload " + s2 + " requests " + server.getRequestCount());
        EventBus.getDefault().post(new PlaybackPositionEvent(5000, 600000));
        ShadowLooper.idleMainLooper();
        c.recreate();
        String s3 = waitImage(c, "4x5");
        System.out.println("WARMUP after recreate " + s3);
        server.shutdown();
        assertEquals("2x3", s1);
        assertEquals("4x5", s2);
        assertEquals("4x5", s3);
    }
}
