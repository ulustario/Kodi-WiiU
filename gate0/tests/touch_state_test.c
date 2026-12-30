#include "../source/touch_state.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    TouchState s = {0};
    assert(touch_step(&s, false, false, false, 0, 0) == TOUCH_NONE);
    assert(touch_step(&s, true, true, false, 20, 20) == TOUCH_NONE);
    assert(touch_step(&s, true, true, true, DRC_WIDTH, 0) == TOUCH_NONE);
    assert(touch_step(&s, true, true, true, 0, DRC_HEIGHT) == TOUCH_NONE);
    assert(touch_step(&s, true, true, true, 0, 0) == TOUCH_DOWN);
    assert(touch_step(&s, true, true, true, 0, 0) == TOUCH_NONE);
    assert(touch_step(&s, false, false, false, 0, 0) == TOUCH_NONE && s.active);
    assert(touch_step(&s, true, true, true, DRC_WIDTH-1, DRC_HEIGHT-1) == TOUCH_MOVE);
    assert(touch_step(&s, true, true, false, 1, 1) == TOUCH_NONE && s.active);
    assert(touch_step(&s, true, false, false, 0, 0) == TOUCH_UP && !s.active);
    assert(s.x == DRC_WIDTH-1 && s.y == DRC_HEIGHT-1);
    assert(touch_step(&s, true, false, false, 0, 0) == TOUCH_NONE);
    assert(touch_step(&s, true, true, true, 427, 240) == TOUCH_DOWN);
    assert(touch_abort(&s) == TOUCH_ABORT && !s.active);
    assert(touch_abort(&s) == TOUCH_NONE);
    puts("KODI_WIIU_GATE0_TOUCH_HOST_PASS");
    return 0;
}
