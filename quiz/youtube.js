// Google sign-in and uploads, straight from the browser to Google. There is no server, and the sign-in lasts about an hour.
import { GOOGLE_CLIENT_ID } from './config.js';
const SCOPE = 'https://www.googleapis.com/auth/youtube.upload', S = sessionStorage;
export const enabled = !!GOOGLE_CLIENT_ID;
export const signedIn = () => enabled && Number(S.tokenUntil) > Date.now() + 60e3;
export const signOut = () => {
  if (S.token) fetch('https://oauth2.googleapis.com/revoke', { method: 'POST', body: new URLSearchParams({ token: S.token }) }).catch(() => {});
  delete S.token; delete S.tokenUntil;
};

export function signIn() {
  S.state = crypto.randomUUID();
  location.href = 'https://accounts.google.com/o/oauth2/v2/auth?' + new URLSearchParams({
    client_id: GOOGLE_CLIENT_ID, redirect_uri: location.origin + location.pathname, response_type: 'token', scope: SCOPE, state: S.state, prompt: 'select_account' });
}
// Reads Google's answer after the redirect. Returns null, 'ok' or a message.
export function finishSignIn() {
  const q = new URLSearchParams(location.hash.slice(1));
  if (!q.has('state')) return null;
  history.replaceState(null, '', location.pathname);
  const expected = S.state; delete S.state;
  if (!expected || q.get('state') !== expected) return 'That sign-in could not be checked. Please try again.';
  if (!q.get('access_token')) return q.get('error') === 'access_denied' ? 'Sign-in was cancelled.' : 'Google did not finish the sign-in. Please try again.';
  if (!(q.get('scope') || '').split(' ').includes(SCOPE)) return 'To post for you, the app needs the YouTube box ticked on Google’s screen. Please sign in again and tick it.';
  S.token = q.get('access_token');
  S.tokenUntil = Date.now() + Number(q.get('expires_in') || 3600) * 1000;
  return 'ok';
}

const WORDS = {
  uploadLimitExceeded: 'YouTube says this channel has reached its upload limit for now. Try again tomorrow.',
  quotaExceeded: 'The app has used up the uploads Google allows it today. Save the video and upload it in the YouTube app, or try tomorrow.',
  rateLimitExceeded: 'The app has used up the uploads Google allows it today. Save the video and upload it in the YouTube app, or try tomorrow.',
  youtubeSignupRequired: 'This Google account has no YouTube channel yet. Create one in the YouTube app, then try again.',
};
function problem(status, text) {
  let reason = '', message = '';
  try { const e = JSON.parse(text).error; reason = e.errors?.[0]?.reason; message = e.message; } catch { /* not JSON */ }
  if (status === 401 && !WORDS[reason]) { signOut(); return new Error('Your Google sign-in has ended. Sign in again, then post.'); }
  return new Error(WORDS[reason] || `YouTube did not accept the video (${status}). ${message}`.replace(/<[^>]*>/g, ''));
}

// visibility: public, unlisted, private, or a Date to go public at. Returns YouTube's answer.
export async function upload(blob, { title, description, tags, category, kids, visibility }, onProgress) {
  const later = visibility instanceof Date;
  const clean = s => s.replace(/[<>]/g, '');
  const start = await fetch('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + S.token, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': blob.size },
    body: JSON.stringify({ snippet: { title: clean(title).slice(0, 100), description: clean(description).slice(0, 4900), tags, categoryId: category },
      status: { privacyStatus: later ? 'private' : visibility, ...(later && { publishAt: visibility.toISOString() }), selfDeclaredMadeForKids: kids } }),
  });
  if (!start.ok) throw problem(start.status, await start.text());
  return new Promise((ok, bad) => {
    const x = new XMLHttpRequest();
    x.open('PUT', start.headers.get('Location'));
    x.setRequestHeader('Content-Type', 'video/mp4');
    x.upload.onprogress = e => onProgress(e.loaded / e.total);
    x.onload = () => x.status < 300 ? ok(JSON.parse(x.responseText)) : bad(problem(x.status, x.responseText));
    x.onerror = () => bad(new Error('The connection dropped during the upload. Check YouTube Studio before you try again, so the video is not posted twice.'));
    x.send(blob);
  });
}
