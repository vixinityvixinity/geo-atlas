# Scientific references

Read from the documents themselves (fetched 2026-12-25), not from memory.

- USDA NRCS, National Engineering Handbook Part 630 Hydrology, Chapter 10, Estimation of Direct Runoff from Storm Rainfall (210-VI-NEH, July 2004). https://prod.damtoolbox.org/images/3/35/NEH10.pdf. Used: Q = (P - Ia)^2 / (P - Ia + S) for P > Ia (Eq. 10-9); Ia = 0.2S (10-10); Q = (P - 0.2S)^2/(P + 0.8S) (10-11); CN = 1000/(10 + S), S in inches (10-12). The lab uses S in mm (S = 25.4 (1000/CN - 10)).
- USDA NRCS, NEH Part 630 Chapter 16, Hydrographs (210-VI-NEH, March 2007). https://www.damtoolbox.org/images/5/5a/NEH16.pdf. Used: qp = 484 A Q / Tp, ft3/s, mi2, inches, hours (Eq. 16A-6); "L = 0.6 Tc"; the 484 factor "known to vary from about 600 in steep terrain to 100 or less in flat, swampy country"; 37.5 percent of the volume on the rising limb.
  - Converted to SI: 484 x 0.0283168 / (2.58999 x 25.4) = 0.2083, so qp (m3/s) = 0.2083 A(km2) Q(mm) / Tp(h). Equivalent to a triangle of base 2.67 Tp holding volume A Q.
  - Not confirmed from the text: Eq. 16A-7 (Tp = D/2 + L) was garbled in the extraction. The lab uses the standard form Tp = Dt/2 + L with Dt the rain time step; check it against the PDF.
- Texas DOT Hydraulic Design Manual, NRCS dimensionless unit hydrograph (Table 4-29). Cross-check only; its 645.33 x 0.75 = 484 matches.

Chosen by the lab, not sourced: area 50 km2; flow length sqrt(A x elongation); travel speed 0.35 to 0.8 m/s; CN 55 (forest) to 92 (urban) mixed by area; uniform rain. Real work takes CN from NEH Part 630 Chapter 9 and Tc from a measured flow path.
