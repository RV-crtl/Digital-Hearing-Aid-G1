# Quiet Riot — PCBWay H24-C portable DSP evidence
Original G1 team (Anna, Mariya, Naomi and Ryan). This archive contains a selected set of the existing R26 candidate portable C modules, original regression test and new synthetic exhaustive feature-space check. It is NOT flashable firmware. The full PCB-target QR261104.10 archive remains separate and unsynchronized. Root source on main is an earlier integration baseline. No clinical, acoustic, MCU timing or real-world classification claim.

Build from archive root:
`cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I Core/Inc Tests/test_r26_dsp.c Core/Src/g1_ambient_dsp.c Core/Src/g1_scene_ml.c Core/Src/tc_cleanup.c -lm -o r26 && ./r26`
`cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I Core/Inc Tests/test_pcbway_scene.c Core/Src/g1_scene_ml.c -o scene && ./scene`

The new check enumerates all 256^3 feature combinations against the fixed initial centroids using an independent nearest-distance calculation, checks 100,000 sequential synthetic adaptive updates and observation-counter saturation. It checks algorithmic correctness only, not accuracy or hearing benefit. Feature indices are not acoustic event labels. No user recordings are included. State size is host ABI only. Team and third-party distribution rights must be confirmed for PCBWay and its selected licence. No new licence is assigned by this archive.
