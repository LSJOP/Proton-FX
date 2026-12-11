# FXFG technology selection

1. Prefer public Apple SDK APIs, reference implementations and GPTK skills when they meet the requirement.
2. Reuse licensed source with demonstrated in-game results where the relevant limits are understood.
3. Implement only the missing bridge or capability. Pin source, preserve notices, and document why preceding choices do not fit.

Keep scene-input MetalFX, image-pair estimation, and direct Metal warp experiments distinct.
The explicitly authorized, default-off image experiment may use constant depth and approximate camera parameters, labeled as image approximations.
Never mark approximations as engine inputs or enable them in the game path by implication.
Preserve stock presentation on missing or late evidence. Do not use screen capture,
independent windows, or modify game/EAC. Build/test the affected component through existing CI.
Report source review, compilation, GPU execution and real-game validation separately.
The FXFG integrator owns PresentThread, the live WMTR scheduler, the original
CAMetalLayer, and Mac DEV acceptance. Do not duplicate those paths here.
