# Living room, 3D model

`xona.glb` is built from a single reference photo. Sizes are estimates (6 x 6.5 m, ceiling 3.1 m).

    python3 build.py
    npx -y sculta-3d eval --strict --scene --out xona.glb room.sculta
    node preview.mjs   # preview.jpg, preview-top.jpg
