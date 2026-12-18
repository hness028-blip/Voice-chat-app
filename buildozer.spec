[app]
title = VIBE WORLD
package.name = voicechat
package.domain = org.shutup
source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf,zip
source.exclude_dirs = bin,.github,server,__pycache__,shared,svga,tests,shots,tools
icon.filename = %(source.dir)s/icon.png
version = 1.0
requirements = python3,kivy==2.3.0,certifi,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,BLUETOOTH,BLUETOOTH_CONNECT,FOREGROUND_SERVICE,FOREGROUND_SERVICE_MICROPHONE,WAKE_LOCK,POST_NOTIFICATIONS
android.api = 33
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = v2024.01.21
android.add_src = java
android.add_resources = vc_manifest.xml:../../debug/AndroidManifest.xml
android.gradle_dependencies = io.agora.rtc:voice-sdk:4.3.2
android.enable_androidx = True

[buildozer]
log_level = 2
warn_on_root = 0
