# YouTube Autopilot app

Phone app that sets up and controls your own YouTube bot. Open it at
https://destro0007.github.io/youtube-autopilot-app/

It shows one small step at a time, creates your private GitHub project and installs the bot there. You need an invite link
or the bot file from the person who told you about the app.

There are no keys here. Your GitHub key stays in your browser. Your other keys and your Google sign-in are saved as
encrypted secrets in your own private GitHub project.

## Android app

Download and install steps: https://destro0007.github.io/youtube-autopilot-app/install.html

The source is in `android/`. It opens the web app above, so changes to the web app reach everyone without a new APK.
To build it, install the Android SDK and Gradle 8.13 or newer, set `APK_KEYSTORE` and `APK_KEYSTORE_PASSWORD`, and run
`gradle assembleRelease` in `android/`, then copy the result over `youtube-autopilot.apk`. Raise `versionCode` each time and always sign with the same key, or phones refuse
the update. The key must never be added to this project.
