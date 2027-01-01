// Everything that touches the phone. In a plain browser each call quietly does what it can.
import { Capacitor } from '@capacitor/core';
import { App } from '@capacitor/app';
import { LocalNotifications } from '@capacitor/local-notifications';
import { Filesystem, Directory, Encoding } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';
import { Haptics, ImpactStyle } from '@capacitor/haptics';
import { KeepAwake } from '@capacitor-community/keep-awake';

export const native = Capacitor.isNativePlatform();
const REST_ID = 1, REMINDER_BASE = 100;
const quiet = p => Promise.resolve(p).catch(() => {});

export const tap = () => native ? quiet(Haptics.impact({ style: ImpactStyle.Light })) : undefined;
export const buzz = () => native ? quiet(Haptics.vibrate({ duration: 350 })) : navigator.vibrate?.(350);
export const awake = on => quiet(on ? KeepAwake.keepAwake() : KeepAwake.allowSleep());

let audio = null;
/** Phones only allow sound after a touch, so the one audio context is opened on the first tap. */
export function unlockAudio() {
  const C = window.AudioContext || window.webkitAudioContext;
  if (!C) return;
  audio ||= new C();
  if (audio.state === 'suspended') quiet(audio.resume());
}
export function beep(freq = 880, length = 0.45) {
  if (!audio) return;
  const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
  o.frequency.value = freq;
  g.gain.setValueAtTime(0.25, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + length);
  o.connect(g).connect(audio.destination);
  o.start(t); o.stop(t + length);
}

export async function askNotifications() {
  if (!native) return false;
  try { return (await LocalNotifications.requestPermissions()).display === 'granted'; } catch { return false; }
}
async function allowed() {
  try { return (await LocalNotifications.checkPermissions()).display === 'granted'; } catch { return false; }
}

// Android keeps the sound setting of a channel, so there is one channel for each choice
async function channels() {
  await quiet(LocalNotifications.createChannel({ id: 'rest', name: 'Dam olish taymeri', importance: 4, vibration: true }));
  await quiet(LocalNotifications.createChannel({ id: 'rest_silent', name: 'Dam olish taymeri (ovozsiz)', importance: 2 }));
  await quiet(LocalNotifications.createChannel({ id: 'reminder', name: 'Mashq eslatmasi', importance: 4, vibration: true }));
}
if (native) channels();

let restJob = Promise.resolve();
/** Used only while the app is in the background; in the foreground the app beeps itself. */
export function restNotification(at, title, sound) {
  if (!native) return;
  restJob = restJob.then(async () => {
    await quiet(LocalNotifications.cancel({ notifications: [{ id: REST_ID }] }));
    if (!at || at <= Date.now() || !(await allowed())) return;
    await quiet(LocalNotifications.schedule({ notifications: [{ id: REST_ID, channelId: sound ? 'rest' : 'rest_silent', title, body: 'Mashqqa qayting.', schedule: { at: new Date(at), allowWhileIdle: true } }] }));
  });
}

export async function setReminders({ enabled, time, days }) {
  if (!native) return;
  await quiet(LocalNotifications.cancel({ notifications: [0, 1, 2, 3, 4, 5, 6].map(d => ({ id: REMINDER_BASE + d })) }));
  if (!enabled || !days.length) return;
  const [hour, minute] = time.split(':').map(Number);
  await LocalNotifications.schedule({ notifications: days.map(d => ({ id: REMINDER_BASE + d, channelId: 'reminder', title: 'Mashq vaqti', body: 'Bugungi reja sizni kutyapti.', schedule: { on: { weekday: d + 1, hour, minute }, allowWhileIdle: true } })) });
}

export async function saveBackup(name, text) {
  if (native) {
    const { uri } = await Filesystem.writeFile({ path: name, data: text, directory: Directory.Cache, encoding: Encoding.UTF8 });
    await Share.share({ title: name, files: [uri], dialogTitle: 'Nusxani qayerga saqlaymiz?' });
    return;
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

export function onLifecycle({ back, show, hide }) {
  if (native) {
    App.addListener('backButton', () => { if (!back()) App.minimizeApp(); });
    App.addListener('appStateChange', ({ isActive }) => (isActive ? show() : hide()));
  } else {
    document.addEventListener('visibilitychange', () => (document.hidden ? hide() : show()));
  }
}
