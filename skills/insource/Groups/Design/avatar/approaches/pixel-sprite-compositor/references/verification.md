# Verification Rules — pixel-sprite-compositor

1. **Schema & Token Lint:** Every layer is exact `16x16`, owned by its slot, and uses only declared tokens.
2. **Envelope Isolation:** Swapping any single slot changes pixels strictly inside its `[x0, y0, x1, y1]` box.
3. **4-Connected Silhouette:** Without the backdrop, all foreground pixels form exactly 1 connected piece.
4. **Sharpness / Palette Purity:** Every upscaled PNG pixel belongs strictly to the active palette RGBA set.
