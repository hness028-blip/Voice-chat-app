package org.shutup.vc;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.media.MediaPlayer;
import android.net.Uri;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.MediaController;
import android.widget.VideoView;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;

/**
 * Room music + video player.
 * Songs play through the room voice (Agora audio mixing), so people in the room hear them
 * when you are on the mic; without room voice they play on the phone only.
 * Videos play in a full-screen player with play / pause / seek.
 */
public class VcMusic {
    private static MediaPlayer local;
    private static volatile String now = "";
    private static volatile boolean paused = false;

    /** Copies a picked file (content://) into the app so it can be played; returns its path. */
    public static String copy(Context c, String uri, String name) {
        try {
            File dir = new File(c.getCacheDir(), "media");
            dir.mkdirs();
            File[] old = dir.listFiles();
            if (old != null && old.length > 6) for (File f : old) f.delete();
            File out = new File(dir, System.currentTimeMillis() + "_" + name.replaceAll("[^A-Za-z0-9._-]", "_"));
            InputStream in = c.getContentResolver().openInputStream(Uri.parse(uri));
            OutputStream o = new FileOutputStream(out);
            byte[] b = new byte[65536];
            int n;
            while ((n = in.read(b)) > 0) o.write(b, 0, n);
            in.close();
            o.close();
            return out.getAbsolutePath();
        } catch (Throwable e) {
            return "";
        }
    }

    /** Plays a song (file path or http link). Returns "room" or "phone" or an error. */
    public static String play(Context c, String src, String title) {
        stop();
        now = title == null ? "" : title;
        paused = false;
        try {
            int r = VcVoice.mix(src);
            if (r == 0) return "room";
        } catch (Throwable ignored) { }
        try {
            local = new MediaPlayer();
            local.setDataSource(c, Uri.parse(src.startsWith("/") ? "file://" + src : src));
            local.setLooping(true);
            local.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                public void onPrepared(MediaPlayer mp) { mp.start(); }
            });
            local.prepareAsync();
            return "phone";
        } catch (Throwable e) {
            now = "";
            return "error: " + e.getMessage();
        }
    }

    public static void pause(boolean p) {
        paused = p;
        try { VcVoice.mixPause(p); } catch (Throwable ignored) { }
        try {
            if (local != null) { if (p) local.pause(); else local.start(); }
        } catch (Throwable ignored) { }
    }

    public static void stop() {
        try { VcVoice.mixStop(); } catch (Throwable ignored) { }
        try { if (local != null) { local.stop(); local.release(); } } catch (Throwable ignored) { }
        local = null;
        now = "";
        paused = false;
    }

    public static String nowPlaying() { return now; }
    public static boolean isPaused() { return paused; }

    /** Full-screen video player (file path or http link). */
    public static void video(final Activity a, final String src) {
        a.runOnUiThread(new Runnable() {
            public void run() {
                try {
                    final Dialog d = new Dialog(a, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
                    FrameLayout box = new FrameLayout(a);
                    box.setBackgroundColor(Color.BLACK);
                    final VideoView v = new VideoView(a);
                    FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.CENTER);
                    box.addView(v, lp);
                    MediaController mc = new MediaController(a);
                    mc.setAnchorView(v);
                    v.setMediaController(mc);
                    v.setVideoURI(Uri.parse(src.startsWith("/") ? "file://" + src : src));
                    v.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                        public void onPrepared(MediaPlayer mp) { v.start(); }
                    });
                    d.setContentView(box);
                    if (d.getWindow() != null) d.getWindow().setBackgroundDrawable(new ColorDrawable(Color.BLACK));
                    d.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
                        public void onDismiss(android.content.DialogInterface di) { try { v.stopPlayback(); } catch (Throwable ignored) { } }
                    });
                    d.show();
                } catch (Throwable ignored) { }
            }
        });
    }
}
