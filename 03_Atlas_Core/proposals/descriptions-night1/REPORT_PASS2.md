# Concept descriptions, second pass

Proposals only. Core is unchanged. Source-fit and Thai checks are Claude model checks, not independent review.

- Source-fit on pass-1 drafts: 404 checked, 364 fit, 40 mismatch (rejected), 0 without a verdict
- New sources searched for 175 concepts (135 previously skipped, 40 mismatched); a source was found for 120
- New descriptions that passed: 65 for skipped concepts, 19 redrafts of mismatches
- Usable descriptions now: 448 of 571 concepts
- Thai wording flagged for review: 217 (see THAI_REVIEW.md)
- API cost: $0.588 of $2.00 cap (claude-haiku-5-5 $0.265, claude-sonnet-5-5 $0.323)
- Errors: 0; GPU max before a local call: 75 C

## Mismatches found

- G000009 Aeolian erosion: Source covers all aeolian processes (erosion, transport, deposition), not erosion specifically
- G000039 Population: Draft defines population as a headcount; the concept is the discipline of distribution and demographic change.
- G000052 Climate change: Sources and draft center on global warming; concept is broader long-term climate pattern change including natural paleoclimate shifts.
- G000068 Space: Sources describe physical/mathematical space, not geography's spatial arrangement and relationships among phenomena
- G000343 Sustainable forest management: Source covers general forest management, not sustainability; draft omits sustainable-management principles and calls it simply forest management.
- G000345 Physical property of minerals: Sources cover generic physical properties, not mineral properties like hardness, luster, cleavage.
- G000353 Proto-earth: Sources cover whole Earth history; draft presents early-Earth stage details not specific to proto-Earth.
- G000363 Commercial agriculture: Source is intensive farming; commercial agriculture is defined by market sale, not intensity or machinery.
- G000367 Active remote sensing: Sources cover remote sensing generally, not the active type; no mention of emitted signals or active sensors.
- G000391 Aerial photo mosaic: Sources describe decorative art mosaic, not aerial photograph mosaic in remote sensing
- G000392 Radiation: Sources focus on physics and ionizing radiation; the atlas sense is thermal radiation in physical geography, contrasted with conduction and convection.
- G000439 Append: Source covers generic string concatenation, not GIS append of spatial datasets/features contrasted with merge.
- G000447 Pattern (interpretation element): Source is generic pattern (math/nature); concept is image interpretation element for remote sensing.
- G000449 Size (interpretation element): Source is generic size/magnitude; concept is image interpretation element in remote sensing, not covered.
- G000458 Vector data: Sources describe general vector graphics, not GIS vector data model (points, lines, polygons with attributes)
- G000460 Constructive wave: Sources describe swash generally, not constructive waves that build beaches and contrast with destructive waves.
- G000465 Sand beach: Sources describe beaches generally (sand, gravel, shingle); the concept is specifically sand beach, contrasted with shingle beach.
- G000475 Polygon feature: Sources define area as a geometric measure, not the GIS polygon vector feature type.
- G000476 Pothole: English source is road pothole; draft mixes it with the geomorphic pothole.
- G000477 Point feature: Source is only a textbook figure example, not a definition of a point feature in GIS.
- G000478 Line feature: Source describes Thai length unit 'sen' (40 m), not GIS line feature geometry.
- G000494 Resource management: Source covers organizational/project resource management, not geography's natural resource management in integrated geography.
- G000523 Spatial dispersion: Source is physics wavevector dependence of materials; concept is geographic dispersion of phenomena, contrasted with areal extent.
- G000528 Mirror stereoscope: Source covers stereoscopes generally; lacks mirror-type specifics (angled mirrors, used with aerial photos).
- G000535 Digital number: Draft treats digital number as grayscale color scale, not pixel brightness value recorded by sensors.
- G000555 Lithospheric plate: Sources describe plate tectonics theory; draft defines lithosphere, not the plate itself
- G000597 Coal rank: Source is coal analysis methods; coal rank is maturation grade from peat to anthracite.
- G000605 Wave: Draft mixes general physics wave with a coastal longshore-current claim; the concept is ocean waves in geomorphology.
- G000609 Precession: Sources cover general physics precession; atlas concept is Earth's axial precession affecting solar radiation.
- G000612 Dissolved oxygen: Source covers oxygen saturation (relative percent, includes blood oximetry), not dissolved oxygen concentration itself.
- G000631 Quantitative data: Source covers quantitative research strategy, not quantitative data as a type of data/measurement level.
- G000634 Hazardous waste treatment: Source defines hazardous waste itself, not its treatment methods (technique).
- G000636 Open dump: Source covers illegal dumping (fly-tipping), not open dump as a waste-disposal method contrasting with sanitary landfill.
- G000674 Soil degradation: Source describes pedolysis, a narrow vegetation-replacement sense; misses erosion, nutrient loss, and salinization
- G000704 Spatial data: Sources describe geographic data generally; draft muddles spatial vs geographic data and omits vector/raster spatial data meaning.
- G000736 Raster data: Sources cover raster graphics/bitmap images generally, not GIS raster data (gridded geographic data).
- G000740 Tropical depression: Sources cover tropical cyclones in general; tropical depression is just one weak category, not defined.
- G000748 Carbonation: Source gives general chemistry; geomorphology sense is carbonic acid dissolving limestone, leading to sinkholes.
- G000791 Upslope fog: Sources describe fog generally; nothing on upslope formation by adiabatic cooling over rising terrain.
- G000802 Immigrant: Sources define immigration (the process), not immigrant (the person); draft describes the movement and its effects.
