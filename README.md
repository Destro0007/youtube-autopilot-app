# YouTube Autopilot app

Phone app that sets up and controls your own YouTube bot. Open it at
https://destro0007.github.io/youtube-autopilot-app/

It shows one small step at a time, creates your GitHub project and installs the bot there. One phone can run several
channels, each with its own Google and GitHub account.

- `bot.json`: the bot for facts and stick-man videos. It goes into a private project.
- `animals.json`: the bot for 3D animal stories. It goes into a public project, because GitHub gives those free drawing time.
  Its tools are in `animal-bot/`, and every channel uses the newest version of them.

There are no keys here. Your GitHub key stays on your phone. Your other keys and your Google sign-in are saved as
encrypted secrets in your own GitHub project.

## Android app

Download and install steps: https://destro0007.github.io/youtube-autopilot-app/install.html

The source is in `android/`. The screens are packed into the app, so changes to them need a new APK. The bots are always fetched fresh. Google refuses sign-ins
inside an app, so that one page opens in the phone's browser and comes back.
To build it, install the Android SDK and Gradle 8.13 or newer, set `APK_KEYSTORE` and `APK_KEYSTORE_PASSWORD`, and run
`gradle assembleRelease` in `android/`, then copy the result over `youtube-autopilot.apk`. Raise `versionCode` each time and always sign with the same key, or phones refuse
the update. The key must never be added to this project.
