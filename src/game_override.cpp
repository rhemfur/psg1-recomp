// Settings the runtime needs for SLPM-62362.
#include "game_overrides.h"
#include "ps2_runtime.h"
#include "runtime/gs/gs_types.h"

namespace
{
    void applyPsg1(PS2Runtime &)
    {
        // The game draws 448-line art into 640x224 fields; draw every line in each frame instead.
        g_gsProgressiveFields.store(true, std::memory_order_relaxed);
    }
}

PS2_REGISTER_GAME_OVERRIDE("Phantasy Star generation:1", "SLPM_623.62", 0x100008, 0x94b5a17c, applyPsg1)
