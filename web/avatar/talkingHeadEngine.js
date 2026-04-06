/**
 * Senku TalkingHead Engine — Real Amplitude-Based Lip Sync
 *
 * Wrapper around met4citizen/TalkingHead for avatar lip-sync.
 *
 * ARCHITECTURE:
 *   Backend generates WAV per sentence → saved to web/audio/ →
 *   SSE sends audio_url → frontend fetches + decodes AudioBuffer →
 *   passed to TalkingHead.speakAudio() → real amplitude drives visemes.
 *
 * PUBLIC API:
 *   initTalkingHead(containerEl)         → load scene + model
 *   speakAudioBuffer(arrayBuffer, text)  → play audio WITH amplitude lip-sync
 *   speakSentence(text)                  → text-only fallback (no audio)
 *   setExpression(name)                  → change avatar mood
 *   stopSpeaking()                       → cancel current speech animation
 *   isReady()                            → check if engine is loaded
 *   getHead()                            → get raw TalkingHead instance
 */

import { TalkingHead } from './modules/talkinghead.mjs';

// ── Internal state ─────────────────────────────────────────────
let head = null;       // TalkingHead instance
let ready = false;     // true after model loads

// ── Default avatar config ──────────────────────────────────────
// Use brunette model (verified working)
const AVATAR_URL = './avatar/models/brunette.glb';
const AVATAR_FALLBACK = './avatar/models/brunette.glb';

const DEFAULT_OPTS = {
    // We do NOT use TalkingHead's built-in TTS — audio comes from backend WAV
    ttsEndpoint: '',
    ttsApikey: null,

    // Lip-sync: English rules-based (converts text → visemes)
    lipsyncModules: ['en'],

    // Camera
    cameraView: 'upper',

    // Lighting
    lightAmbientColor: 0xffffff,
    lightAmbientIntensity: 2,
    lightDirectColor: 0x8888aa,
    lightDirectIntensity: 30,

    // No camera drag / zoom (we control layout)
    cameraRotateEnable: false,
    cameraPanEnable: false,
    cameraZoomEnable: false,
};

// ════════════════════════════════════════════════════════════════
//  PUBLIC API
// ════════════════════════════════════════════════════════════════

/**
 * Initialise the TalkingHead avatar inside a container element.
 *
 * @param {HTMLElement} containerEl  A <div> that will hold the 3D scene.
 * @param {Object}      [opts={}]   Override any TalkingHead option.
 * @returns {Promise<void>}         Resolves when the model is loaded.
 */
export async function initTalkingHead(containerEl, opts = {}) {
    if (!containerEl) {
        throw new Error('[TalkingHeadEngine] containerEl is required');
    }

    // Merge user overrides
    const mergedOpts = { ...DEFAULT_OPTS, ...opts };

    // Create TalkingHead instance (sets up Three.js scene internally)
    head = new TalkingHead(containerEl, mergedOpts);

    // Determine model URL — use brunette model as default
    let avatarUrl = opts.avatarUrl || AVATAR_URL;
    let avatarBody = opts.avatarBody || 'F';  // Female brunette model

    // Check if preferred model exists by trying to load it
    // If it fails, we'll catch the error and use the fallback
    try {
        await head.showAvatar(
            {
                url: avatarUrl,
                body: avatarBody,
                avatarMood: opts.avatarMood || 'neutral',
                lipsyncLang: 'en',
            },
            (ev) => {
                if (ev.lengthComputable) {
                    const pct = Math.round((ev.loaded / ev.total) * 100);
                    console.log(`[TalkingHeadEngine] Loading avatar… ${pct}%`);
                }
            }
        );
    } catch (err) {
        console.warn(`[TalkingHeadEngine] Could not load ${avatarUrl}, trying fallback: ${AVATAR_FALLBACK}`);
        avatarUrl = AVATAR_FALLBACK;
        avatarBody = 'F';
        await head.showAvatar(
            {
                url: avatarUrl,
                body: avatarBody,
                avatarMood: opts.avatarMood || 'neutral',
                lipsyncLang: 'en',
            },
            (ev) => {
                if (ev.lengthComputable) {
                    const pct = Math.round((ev.loaded / ev.total) * 100);
                    console.log(`[TalkingHeadEngine] Loading fallback avatar… ${pct}%`);
                }
            }
        );
    }

    ready = true;
    console.log(`✅ TalkingHead avatar loaded and ready (model: ${avatarUrl}, body: ${avatarBody})`);

    // ── Debug: Log morph targets ──
    _logMorphTargets();

    // ── Debug: Verify lipsync module loaded ──
    _checkLipsyncModule();

    // Pause render when tab is hidden to save GPU
    document.addEventListener('visibilitychange', () => {
        if (!head) return;
        if (document.visibilityState === 'visible') {
            head.start();
        } else {
            head.stop();
        }
    });
}


/**
 * Play audio through the avatar's mouth with REAL AMPLITUDE-BASED lip sync.
 *
 * This is the PRIMARY lip-sync method. The audio travels through TalkingHead's
 * Web Audio pipeline:
 *
 *   AudioBufferSource → audioAnalyserNode → audioSpeechGainNode → destination
 *
 * The animate() loop reads audioAnalyserNode frequency data every frame to
 * modulate viseme morph targets by real volume. Meanwhile, the text is
 * converted to word→viseme timings that provide the base mouth shapes.
 *
 * @param {ArrayBuffer} arrayBuffer  Raw WAV/MP3 bytes fetched from the server.
 * @param {string}      [text='']    Sentence text for word→viseme animation.
 * @returns {Promise<void>}
 */
export async function speakAudioBuffer(arrayBuffer, text = '') {
    if (!head || !ready) {
        console.warn('[TalkingHeadEngine] Not ready — call initTalkingHead() first');
        return;
    }

    if (!arrayBuffer || arrayBuffer.byteLength === 0) {
        console.warn('[TalkingHeadEngine] Empty ArrayBuffer — nothing to play');
        return;
    }

    // Ensure AudioContext is initialized and resumed (Chrome autoplay policy)
    if (head.audioCtx && head.audioCtx.state === 'suspended') {
        try {
            await head.audioCtx.resume();
            console.log('[TalkingHeadEngine] AudioContext resumed');
        } catch (e) {
            console.warn('[TalkingHeadEngine] Could not resume AudioContext:', e);
        }
    }

    // Decode the WAV/MP3 into an AudioBuffer
    let audioBuffer;
    try {
        // Make a copy because decodeAudioData detaches the original
        const bufferCopy = arrayBuffer.slice(0);
        audioBuffer = await head.audioCtx.decodeAudioData(bufferCopy);
        console.log(
            `[TalkingHeadEngine] Decoded AudioBuffer: ` +
            `${audioBuffer.duration.toFixed(2)}s, ` +
            `${audioBuffer.sampleRate}Hz, ` +
            `${audioBuffer.numberOfChannels}ch`
        );
    } catch (err) {
        console.error('[TalkingHeadEngine] Failed to decode audio:', err);
        return;
    }

    // Build the audio object that TalkingHead.speakAudio() expects.
    // If text is provided, split into words so TalkingHead can generate
    // word→viseme timings. The amplitude from the real audio then
    // modulates those visemes in the animate() loop.
    const words = text.trim().split(/\s+/).filter(w => w.length > 0);
    const duration = audioBuffer.duration * 1000;  // ms

    const audioObj = {
        audio: audioBuffer,
    };

    // Add word timings so lipsyncWordsToVisemes can create viseme animations
    // TalkingHead expects separate arrays: words (strings), wtimes (ms), wdurations (ms)
    if (words.length > 0) {
        const msPerWord = duration / words.length;
        audioObj.words = words;
        audioObj.wtimes = words.map((_, i) => i * msPerWord);
        audioObj.wdurations = words.map(() => msPerWord);
    }

    // Call TalkingHead's speakAudio — this:
    // 1. Converts words → visemes via lipsync-en.mjs
    // 2. Adds viseme keyframes to animQueue
    // 3. Adds audioBuffer to audioPlaylist
    // 4. Calls startSpeaking → playAudio
    // 5. animate() loop reads audioAnalyserNode for amplitude
    // 6. Amplitude modulates viseme_aa/E/I/O/U intensities
    try {
        head.speakAudio(audioObj, { lipsyncLang: 'en' });
        console.log(
            `[TalkingHeadEngine] 🔊 speakAudio called: ` +
            `${words.length} words, ${(duration / 1000).toFixed(1)}s`
        );
    } catch (err) {
        console.error('[TalkingHeadEngine] speakAudio failed:', err);
    }
}


/**
 * Unlocks the Web Audio API context.
 * MUST be called directly from a user gesture (e.g. click).
 */
export async function unlockAudio() {
    if (!head || !head.audioCtx) return;

    if (head.audioCtx.state === 'suspended') {
        try {
            await head.audioCtx.resume();
            console.log('[TalkingHeadEngine] 🔓 AudioContext unlocked from user gesture');
        } catch (e) {
            console.warn('[TalkingHeadEngine] Could not resume AudioContext:', e);
        }
    }
}


/**
 * Text-only fallback lip-sync (when no audio_url is available).
 *
 * Uses TalkingHead's speakText() to animate mouth from text alone.
 * No audio is played — this is purely visual.
 *
 * @param {string} text  The sentence to lip-sync.
 */
export function speakSentence(text) {
    if (!head || !ready) {
        console.warn('[TalkingHeadEngine] Not ready — call initTalkingHead() first');
        return;
    }

    if (!text || !text.trim()) return;

    const cleanText = text.trim();
    console.log(`[TalkingHeadEngine] speakSentence (text-only fallback): "${cleanText.substring(0, 60)}…"`);

    try {
        // speakText uses lipsync rules to generate visemes with estimated timing
        head.speakText(cleanText, { lipsyncLang: 'en' });
    } catch (err) {
        console.error('[TalkingHeadEngine] speakText failed:', err);
    }
}


/**
 * Set the avatar's facial expression / mood.
 *
 * @param {string} name  Expression name (e.g. 'happy', 'sad', 'neutral')
 */
export function setExpression(name) {
    if (!head || !ready) return;
    try {
        head.setMood(name);
    } catch (err) {
        console.warn('[TalkingHeadEngine] setExpression failed:', err);
    }
}


/**
 * Stop any in-progress speech animation and reset the mouth.
 */
export function stopSpeaking() {
    if (!head || !ready) return;
    try {
        head.stopSpeaking();
        console.log('[TalkingHeadEngine] Stopped speaking');
    } catch (err) {
        console.warn('[TalkingHeadEngine] stopSpeaking failed:', err);
    }
}


/**
 * Check if the engine is loaded and ready.
 * @returns {boolean}
 */
export function isReady() {
    return ready && head !== null;
}


/**
 * Get the raw TalkingHead instance for advanced usage.
 * @returns {TalkingHead|null}
 */
export function getHead() {
    return head;
}


// ════════════════════════════════════════════════════════════════
//  INTERNAL DIAGNOSTICS
// ════════════════════════════════════════════════════════════════

/**
 * Log the avatar's morph targets, highlighting viseme-related ones.
 */
function _logMorphTargets() {
    if (!head) return;

    const mt = head.mtAvatar;
    if (!mt || typeof mt !== 'object') {
        console.warn('[TalkingHeadEngine] ⚠️ No morph target dictionary found on avatar');
        return;
    }

    const allTargets = Object.keys(mt);
    const visemeTargets = allTargets.filter(k => k.startsWith('viseme_'));

    console.groupCollapsed(`[TalkingHeadEngine] 🔍 Morph Target Diagnostics (${allTargets.length} total)`);
    console.log('All morph targets:', allTargets);

    if (visemeTargets.length > 0) {
        console.log(`✅ Viseme targets (${visemeTargets.length}):`, visemeTargets.join(', '));
    } else {
        console.error('❌ Model has NO viseme morph targets — lip sync will not work!');
        console.error('   Required targets: viseme_aa, viseme_E, viseme_I, viseme_O, viseme_U, etc.');
    }

    // Check audio graph
    if (head.audioCtx) {
        console.log(`✅ AudioContext: state=${head.audioCtx.state}, sampleRate=${head.audioCtx.sampleRate}`);
    } else {
        console.error('❌ No AudioContext — audio playback will fail');
    }

    if (head.audioAnalyzerNode) {
        console.log(`✅ AnalyserNode: fftSize=${head.audioAnalyzerNode.fftSize}`);
    } else {
        console.warn('⚠️ No AnalyserNode — amplitude-based lip sync will be flat');
    }

    console.groupEnd();
}


/**
 * Verify that the English lipsync rules module is loaded.
 */
function _checkLipsyncModule() {
    if (!head) return;

    // Test lipsync by converting a simple word
    try {
        if (typeof head.lipsyncWordsToVisemes === 'function') {
            const test = head.lipsyncWordsToVisemes('hello', 'en');
            if (test && test.visemes && test.visemes.length > 0) {
                console.log(
                    `✅ English lipsync module loaded — ` +
                    `test word "hello" → ${test.visemes.length} visemes:`,
                    test.visemes.map(v => v.viseme).join(', ')
                );
            } else {
                console.warn('⚠️ Lipsync module loaded but returned no visemes for "hello"');
            }
        } else {
            console.warn('⚠️ lipsyncWordsToVisemes not available on TalkingHead instance');
        }
    } catch (err) {
        console.warn('⚠️ Could not test lipsync module:', err);
    }
}
