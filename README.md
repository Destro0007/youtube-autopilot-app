# YouTube Autopilot app

Setup and control page for the YouTube Autopilot bot. Open it at
https://destro0007.github.io/youtube-autopilot-app/

This page has no keys in it. Your GitHub token stays in your browser; your API keys and Google
login are saved as encrypted Actions secrets in your own (private) bot repo.

## Quiz Clip Maker (`quiz/`)

A free app anyone can open on a phone: https://destro0007.github.io/youtube-autopilot-app/quiz/

It makes vertical quiz videos inside the browser (food quizzes from USDA numbers, or your own questions), then saves, shares
or posts them to the person's own YouTube channel. There is no server and no AI service. It is separate from Autopilot.

To switch on the YouTube sign-in, put a Google OAuth **Web application** client ID in `quiz/config.js`. The client needs this
authorized redirect URI: `https://destro0007.github.io/youtube-autopilot-app/quiz/`. A client ID is public. Never add the client secret.

Google's limits: 100 uploads a day for the whole app, and 100 people in total until Google verifies it. Saving and sharing have no limit.

`quiz/vendor/` is [Mediabunny](https://github.com/Vanilagy/mediabunny) 1.66.8 and its AAC encoder, bundled with esbuild.
