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
        int r = engine.joinChannel(token, channel, uid, o);
        if (r != 0) err = "join " + r;
        return r;
    }

    public static void leave() {
        if (engine != null) engine.leaveChannel();
        joined = false;
        synchronized (users) { users.clear(); }
    }

    public static void mute(boolean m) {
        if (engine != null) engine.muteLocalAudioStream(m);
    }

    /** on=false: hear nobody in the room. */
    public static void speaker(boolean on) {
        if (engine != null) engine.muteAllRemoteAudioStreams(!on);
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
