package bench.warmup;

import android.content.Context;
import androidx.test.core.app.ApplicationProvider;
import de.danoeh.antennapod.core.feed.Chapter;
import de.danoeh.antennapod.core.feed.Feed;
import de.danoeh.antennapod.core.feed.FeedItem;
import de.danoeh.antennapod.core.feed.SimpleChapter;
import de.danoeh.antennapod.core.preferences.UserPreferences;
import de.danoeh.antennapod.core.storage.DBReader;
import de.danoeh.antennapod.core.storage.PodDBAdapter;
import de.danoeh.antennapod.core.syndication.handler.FeedHandler;
import de.danoeh.antennapod.core.syndication.handler.FeedHandlerResult;
import java.io.File;
import java.io.FileWriter;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import org.junit.After;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 28)
public class WarmupCoreTest {
    @After
    public void tearDown() { PodDBAdapter.tearDownTests(); }

    @Test
    public void dbRoundTrip() {
        Context ctx = ApplicationProvider.getApplicationContext();
        UserPreferences.init(ctx);
        PodDBAdapter.init(ctx);
        PodDBAdapter.deleteDatabase();
        Feed feed = new Feed("http://example.com/feed", null, "Feed");
        feed.setItems(new ArrayList<>());
        FeedItem item = new FeedItem(0, "E1", "e1", "http://example.com/e1", new Date(), FeedItem.UNPLAYED, feed);
        List<Chapter> chapters = new ArrayList<>();
        chapters.add(new SimpleChapter(0, "Intro", item, "http://example.com/l1"));
        chapters.add(new SimpleChapter(300000, "Mid", item, null));
        item.setChapters(chapters);
        feed.getItems().add(item);
        PodDBAdapter adapter = PodDBAdapter.getInstance();
        adapter.open();
        adapter.setCompleteFeed(feed);
        adapter.close();
        FeedItem loaded = DBReader.getFeedItem(item.getId());
        assertNotNull(loaded);
        assertEquals(2, loaded.getChapters().size());
        System.out.println("WARMUP db ok " + loaded.getChapters().get(0).getLink());
    }

    @Test
    public void dbSecondTest() {
        Context ctx = ApplicationProvider.getApplicationContext();
        PodDBAdapter.init(ctx);
        PodDBAdapter.deleteDatabase();
        assertEquals(0, DBReader.getFeedList().size());
    }

    @Test
    public void parsePodlove() throws Exception {
        File f = File.createTempFile("feed", ".xml");
        try (FileWriter w = new FileWriter(f)) {
            w.write("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<rss version=\"2.0\" xmlns:psc=\"http://podlove.org/simple-chapters\"><channel><title>T</title>"
                + "<item><title>E1</title><guid>g1</guid><enclosure url=\"http://example.com/a.mp3\" length=\"1\" type=\"audio/mpeg\"/>"
                + "<psc:chapters version=\"1.2\"><psc:chapter start=\"00:00:00\" title=\"Intro\" href=\"http://t/l1\" image=\"http://t/img1.png\"/>"
                + "<psc:chapter start=\"00:05:00\" title=\"Mid\"/></psc:chapters></item></channel></rss>");
        }
        Feed feed = new Feed("http://example.com/feed", null);
        feed.setFile_url(f.getAbsolutePath());
        FeedHandlerResult r = new FeedHandler().parseFeed(feed);
        assertEquals(2, r.feed.getItems().get(0).getChapters().size());
        System.out.println("WARMUP parse ok");
    }
}
