[app]
title = Voice Chat
package.name = voicechat
package.domain = org.shutup
source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf
source.exclude_dirs = bin,.github,server,__pycache__
icon.filename = %(source.dir)s/icon.png
version = 1.0
requirements = python3,kivy==2.3.0,certifi
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO
android.api = 33
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0
