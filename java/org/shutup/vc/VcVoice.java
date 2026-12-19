package org.shutup.vc;

import android.content.Context;

import java.util.HashMap;
import java.util.Map;

import io.agora.rtc2.ChannelMediaOptions;
import io.agora.rtc2.Constants;
import io.agora.rtc2.IRtcEngineEventHandler;
import io.agora.rtc2.RtcEngine;
import io.agora.rtc2.RtcEngineConfig;

/**
 * Real voice for the rooms (Agora). Python calls these static methods and
 * reads the state with users() / volumes() / lastError().
 *
 * The Agora number of a person = (their app ID x 100) + seat number,
 * so everyone can see who sits on which seat without any other server.
 */
public class VcVoice {
    private static RtcEngine engine;
    private static final Map<Integer, Integer> users = new HashMap<Integer, Integer>(); // uid -> volume
    private static volatile String err = "";
    private static volatile boolean joined = false;
    private static volatile int myVol = 0;
    // keep-alive: stay on the mic for days, even with the app in the background
    private static volatile boolean muted = false;
    private static volatile String server = "", appUid = "", curChannel = "";
    private static volatile int curUid = 0;
    private static Context appCtx;

    /** Called before join: where to get new tokens, and whether my mic is muted. */
    public static void setKeep(String srv, String uid, boolean isMuted) {
        server = srv == null ? "" : srv;
        appUid = uid == null ? "" : uid;
        muted = isMuted;
    }

    private static void renew() {
        final String srv = server, ch = curChannel, au = appUid;
        final int uid = curUid;
        if (srv.length() == 0 || ch.length() == 0) return;
        new Thread(new Runnable() {
            public void run() {
                try {
                    java.net.HttpURLConnection c = (java.net.HttpURLConnection)
                            new java.net.URL(srv + "/vc/token").openConnection();
                    c.setRequestMethod("POST");
                    c.setDoOutput(true);
                    c.setConnectTimeout(15000);
                    c.setReadTimeout(15000);
                    c.setRequestProperty("Content-Type", "application/json");
                    c.setRequestProperty("User-Agent", "Mozilla/5.0 VoiceChat");
                    String body = "{\"uid\":\"" + au + "\",\"channel\":\"" + ch + "\",\"agora_uid\":" + uid + "}";
                    c.getOutputStream().write(body.getBytes("UTF-8"));
                    java.io.InputStream in = c.getInputStream();
                    java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                    byte[] b = new byte[4096];
                    int n;
                    while ((n = in.read(b)) > 0) bo.write(b, 0, n);
                    String r = bo.toString("UTF-8");
                    int i = r.indexOf("\"token\":\"");
                    if (i >= 0) {
                        int j = r.indexOf('"', i + 9);
                        String tok = r.substring(i + 9, j);
                        if (engine != null) engine.renewToken(tok);
                    }
                } catch (Exception e) {
                    err = "renew: " + e.getMessage();
                }
            }
        }).start();
    }

    private static final IRtcEngineEventHandler handler = new IRtcEngineEventHandler() {
        @Override public void onJoinChannelSuccess(String ch, int uid, int elapsed) {
            joined = true; err = "";
        }
        @Override public void onUserJoined(int uid, int elapsed) {
            synchronized (users) { users.put(uid, 0); }
        }
        @Override public void onUserOffline(int uid, int reason) {
            synchronized (users) { users.remove(uid); }
        }
        @Override public void onLeaveChannel(RtcStats stats) {
            joined = false;
            synchronized (users) { users.clear(); }
        }
        @Override public void onError(int code) { err = "error " + code; }
        @Override public void onTokenPrivilegeWillExpire(String token) { renew(); }
        @Override public void onRequestToken() { renew(); }
        @Override public void onAudioVolumeIndication(AudioVolumeInfo[] speakers, int total) {
            if (speakers == null) return;
            synchronized (users) {
                for (AudioVolumeInfo s : speakers) {
                    if (s.uid == 0) myVol = s.volume;
                    else if (users.containsKey(s.uid)) users.put(s.uid, s.volume);
                }
            }
        }
    };

    public static boolean init(Context ctx, String appId) {
        if (engine != null) return true;
        try {
            RtcEngineConfig c = new RtcEngineConfig();
            c.mContext = ctx.getApplicationContext();
            appCtx = ctx.getApplicationContext();
            c.mAppId = appId;
            c.mEventHandler = handler;
            engine = RtcEngine.create(c);
            engine.setChannelProfile(Constants.CHANNEL_PROFILE_LIVE_BROADCASTING);
            engine.setAudioProfile(Constants.AUDIO_PROFILE_MUSIC_STANDARD,
                    Constants.AUDIO_SCENARIO_CHATROOM);
            engine.enableAudio();
            engine.enableAudioVolumeIndication(400, 3, false);
            engine.setDefaultAudioRoutetoSpeakerphone(true);
            return true;
        } catch (Exception e) {
            err = "init: " + e.getMessage();
            return false;
        }
    }

    /** onMic = true: speak (seat), false: only listen. */
    public static int join(String token, String channel, int uid, boolean onMic) {
        if (engine == null) return -1;
        ChannelMediaOptions o = new ChannelMediaOptions();
        o.clientRoleType = onMic ? Constants.CLIENT_ROLE_BROADCASTER : Constants.CLIENT_ROLE_AUDIENCE;
        o.channelProfile = Constants.CHANNEL_PROFILE_LIVE_BROADCASTING;
        o.autoSubscribeAudio = true;
        o.publishMicrophoneTrack = onMic;
        synchronized (users) { users.clear(); }
        curChannel = channel;
        curUid = uid;
        // only people on a seat open the phone's mic; listeners never hold it
        engine.enableLocalAudio(onMic);
        int r = engine.joinChannel(token, channel, uid, o);
        if (r == -17) {               // still inside an old channel: leave cleanly and try once more
            engine.leaveChannel();
            try { Thread.sleep(900); } catch (InterruptedException ignored) {}
            r = engine.joinChannel(token, channel, uid, o);
        }
        if (r != 0) err = "join " + r;
        // a muted mic stays muted after changing seat
        engine.muteLocalAudioStream(muted);
        if (appCtx != null) {
            if (onMic) VcKeep.start(appCtx); else VcKeep.stop(appCtx);
        }
        return r;
    }

    public static void leave() {
        if (engine != null) {
            engine.leaveChannel();
            engine.enableLocalAudio(false);   // give the mic back to the phone (other apps can use it)
        }
        curChannel = "";
        if (appCtx != null) VcKeep.stop(appCtx);
        joined = false;
        synchronized (users) { users.clear(); }
    }

    public static void mute(boolean m) {
        muted = m;
        if (engine != null) engine.muteLocalAudioStream(m);
    }

    /** on=false: hear nobody in the room. */
    public static void speaker(boolean on) {
        if (engine != null) engine.muteAllRemoteAudioStreams(!on);
    }

    /** Room music: mixes a song into my mic stream (people in the room hear it). 0 = ok. */
    public static int mix(String src) {
        if (engine == null || !joined) return -1;
        return engine.startAudioMixing(src, false, -1);
    }

    public static void mixPause(boolean p) {
        if (engine == null) return;
        if (p) engine.pauseAudioMixing(); else engine.resumeAudioMixing();
    }

    public static void mixStop() {
        if (engine != null) engine.stopAudioMixing();
    }

    public static boolean isJoined() { return joined; }
    public static String lastError() { return err; }
    public static int myVolume() { return myVol; }

    /** "uid:volume,uid:volume" of everyone who is speaking in the room. */
    public static String users() {
        StringBuilder sb = new StringBuilder();
        synchronized (users) {
            for (Map.Entry<Integer, Integer> e : users.entrySet()) {
                if (sb.length() > 0) sb.append(',');
                sb.append(e.getKey() & 0xffffffffL).append(':').append(e.getValue());
            }
        }
        return sb.toString();
    }
}
