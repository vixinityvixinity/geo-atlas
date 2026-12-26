# Scientific references

Only sources whose pages were opened while building this lab are listed.

- Hanson, GENESIS - A Generalized Shoreline Change Numerical Model, Journal of Coastal Research 5(1), 1-27. https://journals.flvc.org/jcr/article/download/77829/75269/81504. Gives continuity dy/dt + (dQ/dx + q)/(D_B + D_c) = 0, Q = Q0 sin(2 alpha), the diffusion form dy/dt = eps d2y/dx2 with eps = 2 Q0/(D_B + D_c), and the groyne condition dy/dx = tan alpha at the groyne. The fetched page shows the year as 1988, while volume 5 is usually dated 1989; check before citing.
- Pelnard-Considere (1956), Essai de theorie de l'evolution des formes de rivage en plage de sable et de galets, 4th Journees de l'Hydraulique, Question III, Rapport 1, pp. 289-298. Citation as listed in Hanson's references; the paper itself was not read.
- CoastalWiki, Littoral drift and shoreline modelling. https://www.coastalwiki.org/wiki/Littoral_drift_and_shoreline_modelling. Continuity with porosity, transport proportional to sin 2 alpha_b, CERC formula. Mentions a critical deep-water angle near 42 degrees (Ashton and Murray 2006; not read).

Chosen, not from the sources: Q0 = 200 000 m3/yr, D = 10 m, 2 km coast with 10 m cells, groyne bypass rule (full pass once the updrift shoreline reaches the tip), clamp of alpha - theta at 45 degrees, straight-beach feed at the updrift boundary.

Checks: with a long groyne the model reproduces the semi-infinite diffusion solution y = tan(alpha) * 2 sqrt(eps t / pi) at the groyne within about 7% (work/sim-check.cjs); the sediment budget closes to rounding error.
