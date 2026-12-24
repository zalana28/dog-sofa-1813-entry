# Notes

Single-image entry. Bold flat shapes, dark outlines, no text in the image so the joke reads at thumbnail size: burst cushion with stuffing erupting, fluff drifts and airborne puffs, chewed cushion chunk, tilted picture frame. The dog is the calm centre — chest out, paws together, gaze averted, fluff crown as evidence.

Technique: pure-stdlib Python rasterizer written for this entry — span-filled ellipses/rounded rects, scanline polygons, capsule strokes and elliptical arcs painted into a 2x supersampled buffer, box-downsampled to 1024x1024, hand-rolled PNG encoder. Deterministic; no external assets.
