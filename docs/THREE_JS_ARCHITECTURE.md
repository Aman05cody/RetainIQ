# Three.js and React Three Fiber

`scene.tsx` turns declarative React nodes into Three.js objects. `Canvas` owns the renderer and frame scheduling. Drei provides the perspective camera. Perspective projects a 3D point into a normalized screen space, shrinking distant points. Negative model-view z measures depth in front of the camera. Scene axes are right-handed and the camera looks into negative z by default.

The point cloud uses one `BufferGeometry` and one `ShaderMaterial`. Each 3D coordinate uses three numbers in a typed array. Tone and weight use one value per point. Built-in model-view and projection matrices transform geometry after the vertex shader interpolates between its raw and organized positions. The fragment shader derives circular alpha from `gl_PointCoord` and interpolates from violet to cyan with the supplied tone.

Geometry stores shape data. Materials define how it gets rendered. A mesh couples both and has a position and rotation. `points` and `lineSegments` are different draw primitives. The five waypoint meshes use low-poly spheres. Instanced meshes are useful when many objects share a mesh and have separate transforms. Batched points are simpler for these thousands of small marks.

`useFrame` mutates GPU uniforms and rotation refs directly. React need not reconcile a frame as UI state. The renderer disposes its declarative scene resources on unmount. The `WatchContext` effect removes the canvas event listener.

Exercise. Temporarily change the camera field of view. Predict what happens to perspective and apparent size. Confirm by comparing the center and edges of the plate.
