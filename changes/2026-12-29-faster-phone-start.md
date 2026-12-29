## Faster first map on phones

- A phone release with WebGL now draws its first map from the launch part of the geometry and parses Core two frames later, or at the first tap, scroll or key. Links to a concept (`#id`), `?data=` and desktop load as before.
- Repeated colour mixes are blended once.
- On the 10,000-concept 4x-phone proxy in a cloud container the median first map went from 856 to 698 ms before the colour-mix change (15 interleaved runs each), which took about 20 ms more.
