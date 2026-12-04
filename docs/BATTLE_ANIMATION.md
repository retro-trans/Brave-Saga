# Battle animation skip

Press **Start** during the battle entrance, attack, or counterattack. The game holds the
last picture and advances to the normal results or confirmation screen. The shortcut uses
a fresh press. The shortcut skips queued battle voices and cuts short speech already playing.

The upper-left **Press START to skip** hint appears as soon as the arena finishes its
initial fade and scroll. It uses the game's proportional font, a dark shadow, and no
background panel. The hint draws on eligible visible frames and clears at the results.

`tools/battleskip.py` installs the battle routines at `0x8000EE00`, between the shared font
code and the gameplay UI renderer. The entrance polls controller 1 before its frame wait.
An active skip bypasses tile and unit frame rendering, HUD texture uploads, and the
entrance framebuffer copies. The native entrance fade and camera steps run with their final
values. The regular battle display and HUD updates resume at the results.

The game still runs its weapon scripts, counterattacks, damage, healing, rewards, and cleanup.
The shortcut executes the native HP drain and recovery steps consecutively instead of drawing
each change. It bypasses battle voice loads and requests the game's native XA cancellation
when a battle voice is already playing. The native audio callback completes that cancellation.
GPU synchronization stays in place. The shortcut runs up to 32 battle updates per scheduled
VBlank wait without requesting a display flip.

## DuckStation timing

Armed Fighbird fired Flame Cannon at Ganymede from the same save with the emulator muted.
Times below measure from the controller input check to the start of the native results routine.

| Input | VBlanks | Seconds |
| --- | ---: | ---: |
| No skip, measured from the attack input point | 515 | 8.62 |
| v0.10.7, Start during the attack | 188 | 3.15 |
| v0.10.8, Start during the attack | 39 | 0.66 |
| v0.10.8, Start during the entrance | 109 | 1.83 |
| v0.10.8, Start during the counterattack | 9 | 0.17 |
| v0.10.8, Start during active battle speech | 35 | 0.59 |
| v0.10.14, Start after the on-screen hint | 38–39 | 0.65–0.66 |

Each replay ended with Ganymede at 79 HP and 360 EP and Armed Fighbird at 450 HP and
210 EP. The game awarded 4 EXP and ran its original cleanup after confirmation.
[Results screenshot](../work/ui/battle-skip/v0108_final_attack_240.png).

In a second replay, Ganymede started at 79 HP so the same attack defeated it. Both paths ended
with the same combatant HP, EP, and raw reward record. The results arrived in 0.50 seconds with
the shortcut, compared with 5.66 seconds from the same input point without Start.

The patch uses the game's original CD cancellation, GPU synchronization, and VBlank routines.
The hint stores its drawing code and spans at `0x8000FA40` and builds a temporary DMA
list of untextured rectangles on the stack. It waits for the GPU before releasing that list.
Timing on physical PlayStation hardware remains unverified.
