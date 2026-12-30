#include <coreinit/debug.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <gx2/event.h>
#include <gx2/surface.h>
#include <proc_ui/procui.h>
#include <sndcore2/core.h>
#include <vpad/input.h>
#include <whb/gfx.h>
#include <whb/log.h>
#include <whb/log_cafe.h>
#include <whb/proc.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include "touch_state.h"

_Static_assert(sizeof(void*) == 4, "Wii U richiede ABI a 32 bit");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U richiede PowerPC big endian"
#endif

enum { MIN_FRAMES = 120, MAX_FOREGROUND_MS = 12000 };
static _Atomic uint32_t audio_frames;

static void on_audio_frame(void)
{
    // Callback senza allocazioni, I/O o lock. Misura il clock AX, non l'audio fisico.
    atomic_fetch_add_explicit(&audio_frames, 1, memory_order_relaxed);
}

static bool buffers_ready(void)
{
    const GX2ColorBuffer *tv = WHBGfxGetTVColourBuffer();
    const GX2ColorBuffer *drc = WHBGfxGetDRCColourBuffer();
    const GX2DepthBuffer *tv_depth = WHBGfxGetTVDepthBuffer();
    const GX2DepthBuffer *drc_depth = WHBGfxGetDRCDepthBuffer();
    return tv && drc && tv_depth && drc_depth &&
           tv->surface.image && drc->surface.image &&
           tv_depth->surface.image && drc_depth->surface.image &&
           tv->surface.width && tv->surface.height &&
           drc->surface.width == DRC_WIDTH && drc->surface.height == DRC_HEIGHT;
}

static void log_touch(TouchEvent event, const TouchState *t)
{
    if (event == TOUCH_DOWN)
        OSReport("KODI_WIIU_GATE0_TOUCH_DOWN x=%u y=%u\n", (unsigned)t->x, (unsigned)t->y);
    else if (event == TOUCH_UP)
        OSReport("KODI_WIIU_GATE0_TOUCH_UP x=%u y=%u\n", (unsigned)t->x, (unsigned)t->y);
    else if (event == TOUCH_ABORT)
        OSReport("KODI_WIIU_GATE0_TOUCH_ABORT\n");
}

int main(void)
{
    bool gfx = false, ax_owned = false, ax_callback = false, ax_ok = false;
    bool input_seen = false, touch_complete = false, normal_exit = false;
    bool had_foreground = false, counters_started = false, counter_error = false;
    bool forced_failure = false;
    bool require_release = false;
    uint32_t frames = 0, touch_downs = 0, touch_ups = 0;
    uint32_t prev_swap = 0, prev_flip = 0, next_swap = 0, next_flip = 0;
    uint32_t swap_delta = 0, flip_delta = 0;
    uint32_t rate = 0, samples_per_frame = 0;
    uint32_t ax_count = 0;
    OSTime last_flip = 0, last_vsync = 0, segment_start = 0, missing_buffers_since = 0;
    uint64_t foreground_ms = 0;
    TouchState touch = {0};

    const bool cafe_log = WHBLogCafeInit();
    WHBProcInit();
    OSReport("KODI_WIIU_GATE0_ABI ppc32 big_endian\n");

    gfx = WHBGfxInit();
    if (!gfx) {
        OSReport("KODI_WIIU_GATE0_GFX_FAIL init\n");
        forced_failure = true;
        WHBProcStopRunning();
    } else {
        const bool shared_ax = AXIsInit();
        if (!shared_ax) {
            AXInitParams params = {0};
            params.renderer = AX_INIT_RENDERER_48KHZ;
            params.pipeline = AX_INIT_PIPELINE_SINGLE;
            AXInitWithParams(&params);
            ax_owned = AXIsInit();
        }
        if (AXIsInit()) {
            rate = AXGetInputSamplesPerSec();
            samples_per_frame = AXGetInputSamplesPerFrame();
            if (rate == 48000 && samples_per_frame > 0) {
                ax_callback = AXRegisterAppFrameCallback(on_audio_frame) == AX_RESULT_SUCCESS;
                ax_ok = ax_callback;
            }
        }
        OSReport("KODI_WIIU_GATE0_AX_INIT owned=%u shared=%u rate=%u samples=%u callback=%u\n",
                 (unsigned)ax_owned, (unsigned)shared_ax, (unsigned)rate,
                 (unsigned)samples_per_frame, (unsigned)ax_callback);
    }

    // WHB elabora ProcUI, compresi rilascio e riacquisto delle risorse GX2.
    // Anche un'uscita anticipata passa da WHBProcIsRunning per lo shutdown ProcUI.
    while (WHBProcIsRunning()) {
        if (!gfx) {
            WHBProcStopRunning();
            continue;
        }
        const OSTime now = OSGetTime();
        const bool foreground = ProcUIInForeground();
        const bool ready = foreground && buffers_ready();
        if (!ready) {
            if (had_foreground) {
                foreground_ms += OSTicksToMilliseconds(now - segment_start);
                log_touch(touch_abort(&touch), &touch);
                require_release = true;
                OSReport("KODI_WIIU_GATE0_FOREGROUND_LOST\n");
            }
            had_foreground = false;
            if (foreground) {
                if (!missing_buffers_since) missing_buffers_since = now;
                if (OSTicksToMilliseconds(now - missing_buffers_since) >= 3000) {
                    OSReport("KODI_WIIU_GATE0_GFX_FAIL missing foreground buffers\n");
                    forced_failure = true;
                    WHBProcStopRunning();
                }
            } else missing_buffers_since = 0;
            OSSleepTicks(OSMillisecondsToTicks(10));
            continue;
        }
        missing_buffers_since = 0;
        if (!had_foreground) {
            segment_start = now;
            had_foreground = true;
            const GX2ColorBuffer *tv = WHBGfxGetTVColourBuffer();
            const GX2ColorBuffer *drc = WHBGfxGetDRCColourBuffer();
            OSReport("KODI_WIIU_GATE0_SURFACES tv=%ux%u drc=%ux%u\n",
                     (unsigned)tv->surface.width, (unsigned)tv->surface.height,
                     (unsigned)drc->surface.width, (unsigned)drc->surface.height);
            GX2GetSwapStatus(&prev_swap, &prev_flip, &last_flip, &last_vsync);
            counters_started = true;
        }
        VPADStatus pad = {0};
        VPADReadError error = VPAD_READ_NO_SAMPLES;
        const int32_t count = VPADRead(VPAD_CHAN_0, &pad, 1, &error);
        if (count > 0 && error == VPAD_READ_SUCCESS) {
            input_seen = true;
            VPADTouchData calibrated = {0};
            const bool touched = pad.tpNormal.touched != 0;
            if (touched && pad.tpNormal.validity == VPAD_VALID) {
                VPADGetTPCalibratedPointEx(VPAD_CHAN_0, VPAD_TP_854X480,
                                           &calibrated, &pad.tpNormal);
            }
            if (!touched) require_release = false;
            if (!require_release) {
                const bool valid = pad.tpNormal.validity == VPAD_VALID &&
                                   calibrated.validity == VPAD_VALID && calibrated.touched;
                const TouchEvent event = touch_step(&touch, true, touched, valid,
                                                    calibrated.x, calibrated.y);
                log_touch(event, &touch);
                if (event == TOUCH_DOWN) ++touch_downs;
                if (event == TOUCH_UP) { ++touch_ups; touch_complete = true; }
            }
            if (pad.trigger & VPAD_BUTTON_B) {
                normal_exit = true;
                WHBProcStopRunning();
                continue;
            }
        } else if (error == VPAD_READ_INVALID_CONTROLLER || error == VPAD_READ_UNINITIALIZED) {
            log_touch(touch_abort(&touch), &touch);
            require_release = true;
        }

        // Colori originali diversi; il DRC cambia cromaticamente con coordinata
        // calibrata, nessuno shader o asset. Non è verifica pixel/scanout.
        WHBGfxBeginRender();
        WHBGfxBeginRenderTV();
        WHBGfxClearColor(0.08f, (frames % 60 < 30) ? 0.25f : 0.55f, 0.65f, 1.0f);
        WHBGfxFinishRenderTV();
        WHBGfxBeginRenderDRC();
        if (touch.active)
            WHBGfxClearColor((float)touch.x/(DRC_WIDTH-1), (float)touch.y/(DRC_HEIGHT-1), 0.2f, 1.0f);
        else
            WHBGfxClearColor(0.65f, 0.15f, (frames % 60 < 30) ? 0.25f : 0.5f, 1.0f);
        WHBGfxFinishRenderDRC();
        WHBGfxFinishRender();
        ++frames;
        GX2GetSwapStatus(&next_swap, &next_flip, &last_flip, &last_vsync);
        const uint32_t ds = next_swap - prev_swap, df = next_flip - prev_flip;
        if (ds > 16 || df > 16) counter_error = true;
        else { swap_delta += ds; flip_delta += df; }
        prev_swap = next_swap;
        prev_flip = next_flip;

        const uint64_t elapsed = foreground_ms + OSTicksToMilliseconds(OSGetTime() - segment_start);
        if (elapsed >= MAX_FOREGROUND_MS) {
            normal_exit = true;
            WHBProcStopRunning();
        }
    }

    log_touch(touch_abort(&touch), &touch);
    if (ax_callback) {
        ax_count = atomic_load_explicit(&audio_frames, memory_order_relaxed);
        if (AXDeregisterAppFrameCallback(on_audio_frame) != AX_RESULT_SUCCESS) {
            ax_ok = false;
        } else {
            // Lascia terminare l'eventuale callback già in corso e misura stabilità.
            OSSleepTicks(OSMillisecondsToTicks(20));
            const uint32_t before = atomic_load_explicit(&audio_frames, memory_order_relaxed);
            OSSleepTicks(OSMillisecondsToTicks(20));
            if (atomic_load_explicit(&audio_frames, memory_order_relaxed) != before)
                ax_ok = false;
        }
    }
    if (ax_owned) {
        AXQuit();
        if (AXIsInit()) ax_ok = false;
    }
    if (gfx) WHBGfxShutdown();

    const bool video_ok = gfx && !counter_error && frames >= MIN_FRAMES && counters_started &&
                          swap_delta >= MIN_FRAMES-1 && flip_delta >= MIN_FRAMES-2;
    const bool core_ok = !forced_failure && video_ok && ax_ok && ax_count > 0;
    OSReport("KODI_WIIU_GATE0_VIDEO frames=%u swaps=%u flips=%u submitted=%u\n",
             (unsigned)frames, (unsigned)swap_delta, (unsigned)flip_delta, (unsigned)video_ok);
    OSReport("KODI_WIIU_GATE0_TOUCH valid_read=%u down=%u up=%u %s\n",
             (unsigned)input_seen, (unsigned)touch_downs, (unsigned)touch_ups,
             touch_complete ? "OBSERVED" : "NOT_VERIFIED");
    OSReport("KODI_WIIU_GATE0_AX_CLOCK callbacks=%u cleanup_ok=%u\n",
             (unsigned)ax_count, (unsigned)ax_ok);
    OSReport("KODI_WIIU_GATE0_CLEANUP resources_released=%u normal_exit=%u\n",
             (unsigned)(ax_ok && (!ax_owned || !AXIsInit())), (unsigned)normal_exit);
    const int rc = core_ok ? 0 : (forced_failure || normal_exit) ? 1 : 2;
    OSReport("KODI_WIIU_GATE0_CORE_%s rc=%d (not physical audio/video proof)\n",
             core_ok ? "PASS" : (forced_failure || normal_exit) ? "FAIL" : "INCOMPLETE", rc);
    if (cafe_log) WHBLogCafeDeinit();
    WHBProcShutdown();
    return rc;
}
