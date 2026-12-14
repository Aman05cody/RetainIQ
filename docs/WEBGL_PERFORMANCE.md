# WebGL performance

The default fine-pointer scene uses 6,100 points at DPR up to 1.5. Compact or coarse-pointer devices use 2,600 points, capped at 1.15 DPR. Software renderers identified locally by WebGL capability information display the poster first. Activating the 3D control loads a 1,800-point scene at 0.8 DPR. Budgeting DPR matters because pixel workload scales quadratically with pixel ratio. The renderer uses one batched point cloud, a simple transparent fragment shader and a minimal set of lines and waypoints.

`HeroArt` schedules WebGL detection during idle time, checks WebGL2 support, and mounts the dynamic canvas only after intersection. R3F runs in demand mode and the visible scene schedules up to 30 invalidations per second. Scheduling stops offscreen, on a hidden page or when paused. SVG art is ready immediately and remains usable after context loss. No post-processing or textures are required. The animated point cloud conservatively bypasses culling since interpolation moves it beyond destination bounds.

An integrated GPU may perform differently from SwiftShader. Use the reproducible browser capture in [frontend performance](FRONTEND_PERFORMANCE.md) and compare the median and p95 frame intervals across the same viewport, device resolution and power profile. A browser tab with low FPS can still have a responsive static page.

Exercise. Raise DPR during a local browser test. Compare CPU and GPU timelines, then restore the cap. Large overlay meshes and excessive blending can dominate the frame even when the vertex count looks modest.
