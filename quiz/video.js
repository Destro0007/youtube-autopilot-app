// Turns a plan into an MP4 inside the browser. Nothing leaves the phone.
import { Output, Mp4OutputFormat, BufferTarget, CanvasSource, AudioBufferSource, canEncodeVideo, canEncodeAudio } from './vendor/mux.js';
import { shot, W, H } from './scene.js';
import { makeSound } from './sound.js';
const FPS = 30, VIDEO = { bitrate: 8e6 }, SOUND = { numberOfChannels: 1, sampleRate: 44100, bitrate: 160e3 };

export const canMake = async () => typeof VideoEncoder !== 'undefined' && canEncodeVideo('avc', { width: W, height: H, ...VIDEO });

export async function makeVideo(canvas, plan, onProgress) {
  const ctx = canvas.getContext('2d', { alpha: false });
  if (!await canEncodeAudio('aac', SOUND)) (await import('./vendor/aac.js')).registerAacEncoder();
  const output = new Output({ format: new Mp4OutputFormat({ fastStart: 'in-memory' }), target: new BufferTarget() });
  const video = new CanvasSource(canvas, { codec: 'avc', ...VIDEO, keyFrameInterval: 2 });
  const audio = new AudioBufferSource({ codec: 'aac', bitrate: SOUND.bitrate });
  output.addVideoTrack(video, { frameRate: FPS });
  output.addAudioTrack(audio);
  const lock = await navigator.wakeLock?.request('screen').catch(() => null); // keeps the screen on while it works
  try {
    await output.start();
    const sound = audio.add(makeSound(plan)).then(() => audio.close());
    const total = Math.round(plan.duration * FPS);
    for (let i = 0; i < total; i++) {
      shot(ctx, i / FPS);
      await video.add(i / FPS, 1 / FPS);
      if (i % 6 === 0) { onProgress(i / total); await new Promise(r => setTimeout(r)); }
    }
    video.close();
    await sound;
    await output.finalize();
    onProgress(1);
    return new Blob([output.target.buffer], { type: 'video/mp4' });
  } catch (e) {
    await output.cancel().catch(() => {});
    throw e;
  } finally { lock?.release().catch(() => {}); }
}
