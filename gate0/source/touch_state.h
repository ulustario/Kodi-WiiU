#ifndef KODI_WIIU_GATE0_TOUCH_STATE_H
#define KODI_WIIU_GATE0_TOUCH_STATE_H
#include <stdbool.h>
#include <stdint.h>

enum { DRC_WIDTH = 854, DRC_HEIGHT = 480 };
typedef enum { TOUCH_NONE, TOUCH_DOWN, TOUCH_MOVE, TOUCH_UP, TOUCH_ABORT } TouchEvent;
typedef struct { bool active; uint16_t x, y; } TouchState;

// Riceve un campione calibrato; dati assenti o non validi non generano eventi.
// Il rilascio usa l'ultima coordinata valida; mai un puntatore inventato.
static inline TouchEvent touch_step(TouchState *state, bool present, bool touched,
                                   bool valid, uint16_t x, uint16_t y)
{
    if (!present) return TOUCH_NONE;
    if (!touched) {
        if (!state->active) return TOUCH_NONE;
        state->active = false;
        return TOUCH_UP;
    }
    if (!valid || x >= DRC_WIDTH || y >= DRC_HEIGHT) return TOUCH_NONE;
    TouchEvent event = !state->active ? TOUCH_DOWN :
                       (state->x != x || state->y != y) ? TOUCH_MOVE : TOUCH_NONE;
    state->active = true;
    state->x = x;
    state->y = y;
    return event;
}

static inline TouchEvent touch_abort(TouchState *state)
{
    if (!state->active) return TOUCH_NONE;
    state->active = false;
    return TOUCH_ABORT;
}
#endif
