# FX evidence comparison

## performance

| Metric | OFF | ON | B − A | B vs A |
| --- | --- | --- | --- | --- |
| Original average FPS (FPS) | 59.9333 (frames.jsonl) | 58.3917 (frames.jsonl) | -1.5417 | -2.5723% |
| Actual presented FPS (FPS) | 59.1417 (frames.jsonl) | 116.75 (frames.jsonl) | 57.6083 | 97.4074% |
| Median FPS (FPS) | 60.0001 (frames.jsonl) | 120 (frames.jsonl) | 59.9999 | 99.9995% |
| Minimum FPS (FPS) | 54 (frames.jsonl) | 109 (frames.jsonl) | 55 | 101.8519% |
| Maximum FPS (FPS) | 61 (frames.jsonl) | 120 (frames.jsonl) | 59 | 96.7213% |
| 1% Low (FPS) | 28.4445 (frames.jsonl) | 57.1618 (frames.jsonl) | 28.7173 | 100.9591% |
| Mean frame time (ms) | 16.908 (frames.jsonl) | 8.5653 (frames.jsonl) | -8.3427 | -49.3416% |
| P99 frame time (ms) | 32.6222 (frames.jsonl) | 16.6667 (frames.jsonl) | -15.9555 | -48.9101% |
| Longest frame time (ms) | 44.1553 (frames.jsonl) | 33.3333 (frames.jsonl) | -10.822 | -24.509% |
| Stutters >50 ms (count) | 0 (frames.jsonl) | 0 (frames.jsonl) | 0 | N/A |
| Stutters >150 ms (count) | 0 (frames.jsonl) | 0 (frames.jsonl) | 0 | N/A |
| Stutters >50 ms per minute (count/min) | N/A | N/A | N/A | N/A |
| Stutters >150 ms per minute (count/min) | N/A | N/A | N/A | N/A |
| CPU mean (%) | 450.3783 (FGoff-resources.jsonl) | 458.1533 (FGon-resources.jsonl) | 7.775 | 1.7263% |
| GPU mean (%) | 88.3083 (FGoff-resources.jsonl) | 97.7833 (FGon-resources.jsonl) | 9.475 | 10.7295% |
| Host peak memory (GiB) | 4.3435 (FGoff-resources.jsonl) | 3.563 (FGon-resources.jsonl) | -0.7805 | -17.9685% |
| Guest peak memory (GiB) | 5.4296 (mem.txt) | 5.4341 (mem.txt) | 0.0045 | 0.0823% |
| Swap delta (GiB) | -0.0078 (FGoff-resources.jsonl) | 0 (FGon-resources.jsonl) | 0.0078 | -100% |
| Valid duration (s) | 120 (frames.jsonl) | 120 (frames.jsonl) | 0 | 0% |

## metalfx

| Metric | OFF | ON | B − A | B vs A |
| --- | --- | --- | --- | --- |
| GPU-rendered FPS (FPS) | 59.9333 (frames.jsonl) | 58.3917 (frames.jsonl) | -1.5417 | -2.5723% |
| Original presented FPS (FPS) | 59.2333 (frames.jsonl) | 58.3917 (frames.jsonl) | -0.8417 | -1.4209% |
| Generated presented FPS (FPS) | 0 (frames.jsonl) | 58.3583 (frames.jsonl) | 58.3583 | N/A |
| Deduplicated actual presented FPS (FPS) | 59.1417 (frames.jsonl) | 116.75 (frames.jsonl) | 57.6083 | 97.4074% |
| Presentation uplift (%) | N/A | 97.4074 (frames.jsonl) | N/A | N/A |
| Original FPS change (%) | N/A | -1.4209 (frames.jsonl) | N/A | N/A |
| Original presented frames (count) | 7108 (frames.jsonl) | 7007 (frames.jsonl) | -101 | -1.4209% |
| Generated presented frames (count) | 0 (frames.jsonl) | 7003 (frames.jsonl) | 7003 | N/A |
| Achieved presentation multiplier (×) | 0.9985 (frames.jsonl) | 1.9994 (frames.jsonl) | 1.001 | 100.2528% |
| Generation compute time (ms) | N/A | N/A | N/A | N/A |
| Fallbacks (count) | 0 (frames.jsonl) | 1 (frames.jsonl) | 1 | N/A |
| Additional GPU utilization (percentage points) | N/A | 9.475 (FGon/off-resources.jsonl) | N/A | N/A |
| Host memory delta (GiB) | N/A | -0.7805 (FGon/off-resources.jsonl) | N/A | N/A |
| Valid duration (s) | 120 (frames.jsonl) | 120 (frames.jsonl) | 0 | 0% |

## Compatibility

| Check | OFF | ON |
| --- | --- | --- |
| steam_launch | passed (Steam 553850 and verified cached variant) | passed (Steam 553850 and verified cached variant) |
| eac | passed (301 before game) | passed (301 before game) |
| bridge | passed (FGoff route) | passed (FGon route) |
| movement | passed (FGoff route) | passed (FGon route) |
| camera | passed (FGoff route) | passed (FGon route) |
| menus | not tested | not tested |
| scene_change | not tested | not tested |
| rendering | passed (FGoff route) | passed (FGon route) |
| audio | not tested | not tested |
| stability | passed (continuous 120 s window only) | passed (continuous 120 s window only) |
| normal_exit | passed (shared session, after OFF, menu quit, no unhandled error) | not tested (switched OFF before exit) |
| fallback | partial (OFF restored and target revoked on exit, no forced GPU fault) | partial (OFF restored and target revoked on exit, no forced GPU fault) |
