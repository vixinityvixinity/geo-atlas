## WebGL label tiles no longer bleed, and upload faster

Each label tile now sits in a transparent two-texel gutter and the halo shader clamps every read inside its own tile, so neighbouring text can no longer show as dashed fragments along label edges on real GPUs. Labels upload straight from the raster canvas (no ImageData copy or premultiply round trip) and the per-frame upload slice during motion is 14 ms with at least four new labels, up from 6 ms with one.
