# Fill ingestion preview

Offline projection with editorial recommendations. No IDs reserved or allocated.

Run `python -B -X utf8 08_Tools/extraction/fill_preview.py` from the repository root. On PR 82, append `--full PATH` pointing to the completed `03_Atlas_Core/proposals/full-concepts-01` directory from PR 83 to include it. If present in the checkout, all seven batches are included automatically. Redirect stdout to save this report. Requires Python and Node.js.

## Scope

- 3376 proposals from gapfill-01, core-concepts-01, batch-01, batch-02, batch-03, batch-04, batch-05, batch-06, batch-07.
- 104 proposed matches reviewed. 15 merge (2 into Core and 13 into other candidates), 80 keep separate, 9 need review.
- 3352 new concepts after excluding unresolved proposals.
- Core would grow from 571 to 3923 concepts.
- 11992 of 12020 source claims pass (6184 Wikipedia-only, 187 on existing concepts). Projected claim count 12673.
- 2316 of 2349 proposed directed links survive endpoint, evidence and duplicate checks. Strength remains unassessed.
- 54 parents exceed ten direct children. No automatic splits.
- Regions layout-check.cjs overall PASS. Projection with 3974 nodes including 51 headings has mean linked distance at 0.80 divided by that at 0.35 of 0.72355360 (limit 0.80). No unrelated staged layer.
- Additional growth checks (nodes / ratio, limit 0.80) — 3974 / 0.72956753, 3974 / 0.72956753, 5000 / 0.76991229, 10000 / 0.77299132, 15000 / 0.77295025, 20000 / 0.77890504.

The source gate requires a matching HTTP(S) URL, nonblank quote and successful producer check. The fills document a verbatim script check. Only excerpts are bundled, so this run relies on that check and cannot reconfirm the original passages. Wikipedia revisions qualify on their own. Upstream rejections stay excluded. No scientific verdicts or corrected knowledge are inferred.

## Identity audit

Normalized English and Thai labels, aliases, legacy IDs and Wikipedia titles identify possible matches. Decisions compare the scope of the labels and claims. Only merge rows redirect evidence. Keep separate restores the original proposal. Needs review holds that proposal, its claims and dependent links while retaining the proposed target. Counts refer to claim records, including overlapping statements. See [review inputs](fill-review.tsv).

| Proposal | Label | Proposed target | Target label | Matched keys | Decision | Reason |
|---|---|---|---|---|---|---|
| TGN-f63e0e30e8 | River erosion and deposition | G000035 | Erosion | erosion | keep separate | River incision and deposition form a fluvial topic. Erosion alone omits deposition and includes other agents. |
| TGN-b17591697b | Undernourishment | G000495 | Malnutrition | malnutrition | keep separate | The proposal concerns insufficient nourishment. Malnutrition also covers other nutritional imbalances. |
| TGN-d5a6726d8c | Agricultural systems | G000045 | Agricultural geography | agriculture | keep separate | Farming systems are arrangements of production studied by agricultural geography. The article title Agriculture does not identify the discipline. |
| TGN-911fbb6533 | Beach | G000465 | Sand beach | หาดทราย | keep separate | The shared Thai term suggests sand, but Beach does not specify sediment type. Sand beach is narrower. |
| TGN-da3713c1cc | cultural geography and regional identities | G000040 | Cultural geography | cultural geography | merge | The claims cover the discipline, its origins and cultural landscapes. Core already includes identity in its scope. |
| TGN-7c5a732c29 | economic geography and globalization | G000041 | Economic geography | economic geography | merge | The candidate defines economic geography and discusses trade as an application. Core covers the spatial organization of economic activity. |
| TGN-f2efe842c3 | tourism and tourism management | G000046 | Tourism geography | tourism | needs review | The evidence covers travel and demand shocks. Decide whether the combined heading should cover management or the geography of tourism. |
| TGN-6607b5d097 | Chemical weathering | G000592 | Weathering | weathering | keep separate | Reaction with water and gases is one mechanism of weathering. |
| TGN-3bc3182b16 | Barrier reef | TGN-912b56f8f4 | Coral reef | coral reef | keep separate | The candidate explicitly lists barrier reefs as one of four reef forms. |
| TGN-afb3f2e702 | Pluvial flood | G000505 | Flood | flood | keep separate | Rainfall flooding excludes other flood origins such as river overflow. |
| TGN-13ca455f4b | Urban land use | TGN-aa201c78fe | Land use | land use | keep separate | Built-up urban uses are a specific setting within all land use. |
| TGN-03c0217ade | Water stress | TGN-a19feedf2e | Water scarcity | water scarcity | keep separate | The stress claims describe symptoms and indices of scarcity. The scarcity record covers supply and demand. |
| TGN-5bca6756fa | Biological weathering | G000592 | Weathering | weathering | keep separate | Organism-mediated weathering is one process within the broader weathering class. |
| TGN-a5f807a645 | Isohyet | G000489 | Contour line | contour line | keep separate | An isohyet fixes rainfall for a period. Contours can represent many other variables. |
| TGN-7ee7559812 | Mechanical weathering | G000592 | Weathering | weathering | keep separate | Physical breakdown is one weathering mechanism alongside chemical reactions. |
| TGN-f42e06c597 | Neap tide | TGN-48591bc083 | Tide | tide | keep separate | Neap tide denotes the reduced-range phase of the tidal cycle. |
| TGN-a7750ed355 | Spring tide | TGN-48591bc083 | Tide | tide | keep separate | Spring tide denotes the increased-range phase around new and full moons. |
| TGN-ed6d1e6fda | Water insecurity | TGN-33e2b8b4d8 | Water security | water security | keep separate | Insecurity describes deprivation and risks. Its inverse is the desired security condition. |
| TGN-9274746c0e | Demographic transition | TGN-a2715a1643 | Demographic transition model | demographic transition | keep separate | The historical demographic shift and the model explaining its stages serve different purposes even where claims overlap. |
| TGN-4c3621649a | Malthusianism | TGN-8c78761b55 | Malthusian theory of population | malthusianism | merge | Both records describe the population and subsistence theory of Malthus and its constraints on living standards. |
| TGN-de5f831f01 | Lapse rate | TGN-2494a2c4d0 | Environmental lapse rate | lapse rate | keep separate | The general rate applies to atmospheric variables. The environmental rate is the actual temperature profile at a place and time. |
| TGN-135568fe89 | Climograph | TGN-4b97af62b0 | Climatograph | climograph | merge | Both define the same graphical climate summary using the term climograph. |
| TGN-485786017d | Climate | G000028 | Climatology | climate | keep separate | Long-term weather patterns are the subject studied by climatology. The legacy key climate names the discipline. |
| TGN-28e4244141 | Sustainable development | TGN-bc78bdfb0f | environmental geography and sustainable development | sustainable development | needs review | Both sets of claims define sustainable development, but the target also names environmental geography. Resolve the scope of that syllabus heading first. |
| TGN-8d1cd3f01b | Agriculture | G000045 | Agricultural geography | agriculture | keep separate | Cultivation is an activity. Agricultural geography studies its spatial distribution. |
| TGN-2ef7adb24b | Mass wasting | TGN-c8a997a48d | Mass movement | mass wasting | merge | Both cover gravity-driven downslope movement of material. Submarine slides in the target are examples of that movement. |
| TGN-ba8b96b506 | Salinity | TGN-0f52afc077 | Ocean salinity | salinity | keep separate | Salinity also applies to lakes in the proposal. Ocean salinity restricts the water body. |
| TGN-1db19285e4 | Culture | G000040 | Cultural geography | culture | keep separate | Culture is the subject of cultural geography. A short legacy key cannot equate it with the field. |
| TGN-9e1f6748d3 | Shanty town | TGN-ed76c2b5fc | Slum | ชุมชนแออัด | keep separate | Improvised construction characterizes the shanty town record. Slum describes wider settlement conditions. |
| TGN-3abeb21971 | Relative location | TGN-d219c68101 | Location | location | keep separate | Relative location describes relationships to other places. Location also admits absolute coordinates. |
| TGN-76022a00a1 | Ocean | G000031 | Oceanography | ocean | keep separate | Oceans are water bodies. Oceanography is the discipline that studies them. |
| TGN-33a692cbf0 | Cliffed coast | TGN-9579973461 | Sea cliff | cliffed coast | keep separate | A cliffed coast is a stretch of shoreline characterized by cliffs. A sea cliff is an individual feature, despite shared retreat claims. |
| TGN-116e5576aa | Time–space compression | TGN-bdb788fb97 | Time-space compression | time space compression | merge | The dash is typographic. Both describe the same compression of perceived space and time. |
| TGN-54c3b9cbf1 | Transport network analysis | TGN-b478d7aea7 | Transport network | transport network analysis | keep separate | Route analysis is a method applied to a network of nodes and edges. The network is the object analyzed. |
| TGN-6f72ddbaf5 | Downhill creep | TGN-344d36ff93 | Soil creep | downhill creep | merge | Both definitions explicitly cover the slow downslope progression of rock and soil on gentle slopes. |
| TGN-2ce4fb016b | Landform | TGN-93b5843a51 | landforms, landscapes and land use | landform | needs review | The target claims exemplify landforms but its heading also names landscapes and land use. Check whether it is a syllabus container. |
| TGN-3d875cfed0 | Soil salinity | TGN-63beac70db | Soil salinization | soil salinity | keep separate | Soil salinity measures salt content. Salinization is the process increasing it. |
| TGN-58c23f670b | Sea | G000064 | Southeast Asia | sea | keep separate | SEA abbreviates Southeast Asia here. The candidate describes a partially enclosed water body. |
| TGN-b0a2a96847 | Climate model | TGN-47f7e1d182 | Climate model projection | climate model | keep separate | The model generates projections. A projection is an output under assumptions. |
| TGN-8170f09e8a | Periglaciation | TGN-06ad801b66 | Periglacial environment | periglaciation | keep separate | Freeze-thaw processes shape the periglacial environment. The process and its setting need separate entries. |
| TGN-69ebcd89b9 | Aerosol | TGN-5cb33577da | Volcanic aerosol | aerosol | keep separate | Volcanic aerosols are a source-specific subset of suspended particles. |
| TGN-7c6d970149 | Integrated catchment management | TGN-6976df7b96 | Catchment management | integrated catchment management, การจัดการลุ่มน้ํา | merge | The target explicitly defines integrated management and discusses integration across scales and disciplines throughout. |
| TGN-fb187254c1 | Watershed management | TGN-6976df7b96 | Catchment management | integrated catchment management, การจัดการลุ่มน้ํา | needs review | Watershed and catchment overlap, but the target emphasizes integrated planning while the proposal covers general runoff practices. Confirm intended scope. |
| TGN-dbe33f48bd | Rainfed agriculture | TGN-c57ecd7587 | Dryland farming | เกษตรน้ําฝน | keep separate | Reliance on rainfall is broader than dry-season cultivation using residual moisture. |
| TGN-5f131688e5 | Free-trade zone | TGN-312fa122e0 | Free trade area | เขตการค้าเสรี | keep separate | A special economic zone occupies a designated site. The trade area concerns agreements among economies. |
| TGN-80b1651475 | Food loss and waste | TGN-502f7fee1e | Food waste | food loss and waste | needs review | The target uses waste broadly for losses along the chain. Decide whether to distinguish production losses from downstream waste before combining. |
| TGN-b11232b2e0 | Human population projections | TGN-1f92cff43b | Population projection | การคาดประมาณประชากร | merge | Both estimate future human population sizes for specified dates using demographic data. |
| TGN-91a6e1d474 | Cultural services | TGN-ffd10af16a | Ecosystem services | ecosystem service | keep separate | Cultural benefits are one class of ecosystem services. |
| TGN-468705d656 | Inbound tourism | G000046 | Tourism geography | tourism | keep separate | Inbound visitor flows are a tourism measure within the discipline. |
| TGN-921809aa07 | Linear dune | G000015 | Dune | dune | keep separate | A linear dune is one named morphological type of dune. |
| TGN-6f416bed03 | Old-age dependency ratio | TGN-302d09da33 | Dependency ratio | dependency ratio | keep separate | Only the older dependent population enters this numerator. The general ratio can include children. |
| TGN-f4225d78d0 | Outbound tourism | G000046 | Tourism geography | tourism | keep separate | Outbound travel describes departures from an origin. Tourism geography includes many other flows. |
| TGN-1480947a5b | Polar cell | TGN-95f7cb1c09 | Global atmospheric circulation | atmospheric circulation | keep separate | The polar cell is one high-latitude component of global circulation. |
| TGN-a3fc766912 | Regulating services | TGN-ffd10af16a | Ecosystem services | ecosystem service | keep separate | Regulating services are one explicitly enumerated service category. |
| TGN-25a12b6d9d | Salinization | TGN-63beac70db | Soil salinization | soil salinity | merge | The unqualified proposal explicitly defines an increase in soil salt content and covers the same drought and irrigation processes. |
| TGN-40b2fb5324 | Supporting services | TGN-ffd10af16a | Ecosystem services | ecosystem service | keep separate | Supporting services are one ecosystem service category. |
| TGN-6bb5bf2094 | Youth dependency ratio | TGN-302d09da33 | Dependency ratio | dependency ratio | keep separate | This numerator counts young dependents only. The general ratio also covers older dependents. |
| TGN-146b6bc1b6 | Fracking | TGN-5db7d98820 | Hydraulic fracturing | fracking | merge | Both terms refer to the same pressure-driven well stimulation technique. |
| TGN-f85cae2975 | Marine coastal ecosystem | TGN-717a2be479 | Coastal ecosystems | marine coastal ecosystem | needs review | Both describe marine examples, but the target also describes coastal ecosystems generally. Check whether its scope includes nonmarine habitats. |
| TGN-5071b0f563 | Sedimentary budget | TGN-5e501ddfe7 | Sediment budget | sedimentary budget | merge | Both define the coastal accounting of sediment inputs and outputs using sources and sinks. |
| TGN-634dbd253b | Water extraction | TGN-a7a6cbbb5d | Water withdrawal | water extraction | merge | Both describe removal of water from a source and trace the same groundwater pressure and saltwater effects. |
| TGN-2be9e4f5b2 | Urban microclimate | TGN-26ae17ee06 | Microclimate | microclimate, ภูมิอากาศจุลภาค | keep separate | Urban conditions restrict this microclimate topic to built environments. |
| TGN-0b2272cc2c | Rangeland | TGN-1cdda02736 | Pasture | ทุ่งหญ้าเลี้ยงสัตว์ | keep separate | Rangelands encompass extensive grazing landscapes. The pasture record explicitly distinguishes a narrower land class. |
| TGN-b1dd5ab01c | Greywater | TGN-beff86dacd | Effluent | น้ําทิ้ง | keep separate | Greywater is a household wastewater stream. Effluent also covers industrial discharges. |
| TGN-ca6d0e3aaa | Stage (hydrology) | TGN-2acd312aaa | Water level | ระดับน้ํา | merge | The target explicitly gives stage and gauge height as names for water level relative to a datum. |
| TGN-e41813b99e | Torrid zone | TGN-5e8c5dbcb3 | Tropics | เขตร้อน | keep separate | The proposal concerns a historical climatic classification and its assumptions. The target describes the physical tropics and their changing extent. |
| TGN-66a67957ed | International waters | TGN-0893e49e03 | Transboundary water resources | international waters | needs review | The proposal uses international waters informally for shared systems. Confirm the intended usage before equating it with cross-border resources. |
| TGN-3498f714af | Resource rent | TGN-6c7fbf4c81 | Natural resource rent | resource rent | merge | Both use the same natural dividend framework of differential, regulatory and locational rents. |
| TGN-241fd2dfc3 | Apophyte | TGN-72ba59d473 | Anthropophyte | synanthrope | keep separate | The proposal specifies native origin and the target specifies introduced origin. Both share a broader synanthrope article. |
| TGN-3dee40e6b4 | Base saturation | TGN-7be72b14ad | Cation-exchange capacity | cation exchange capacity | keep separate | Base saturation is the percentage of exchange capacity occupied by bases. Capacity is the denominator. |
| TGN-6a517a8549 | Biomass gasification | TGN-558e4e74de | Gasification | gasification | keep separate | Biomass specifies a feedstock. The target also includes coal gasification. |
| TGN-2e88da774f | Biotic pump | TGN-d48682f1b4 | Biological pump | ปั๊มชีวภาพ | keep separate | The biotic pump proposal concerns atmospheric winds. The biological pump record describes carbon transport into the ocean. |
| TGN-17f5c097a4 | Box canyon | TGN-c83039d1ac | Canyon | canyon | keep separate | A box canyon is a specific canyon form with a restricted end. |
| TGN-3a9e394304 | Class A pan | TGN-23a93d91f2 | Pan evaporation | pan evaporation | keep separate | Class A identifies a standardized instrument design. Pan evaporation is the measurement taken with it. |
| TGN-6f669c81f1 | Complex crater | TGN-c2b3b0d73a | Central peak | complex crater | keep separate | A central peak is a feature of some complex craters. Other complex craters have rings instead. |
| TGN-5802735642 | Endangered language | TGN-a59a3daf30 | Language endangerment | endangered language | needs review | The records repeat the same risk definition but distinguish an at-risk language from the endangerment process. Decide whether to model both. |
| TGN-960ae1cf8e | Environmental monitoring | TGN-2404453e8e | Environmental audit | การตรวจสอบสิ่งแวดล้อม | keep separate | Monitoring collects observations over time. Auditing evaluates performance against criteria. |
| TGN-85e6693cd3 | Evaporation pan | TGN-23a93d91f2 | Pan evaporation | pan evaporation | keep separate | The evaporation pan is the instrument used to measure the evaporation quantity. |
| TGN-69ccf86134 | Flexible specialization | TGN-c2c5bcec4b | Post-Fordism | post fordism | keep separate | Flexible specialization is a production strategy. Post-Fordism also describes changes in labor and markets. |
| TGN-804f6f8c72 | Frozen fog | G000386 | Fog | fog | needs review | The label says frozen fog but the evidence describes freezing of supercooled droplets on contact. Resolve terminology before placing this under Fog. |
| TGN-b5163b0620 | Furrow irrigation | TGN-8c1fd97a29 | Surface irrigation | surface irrigation | keep separate | Furrows are one method of distributing surface irrigation water. |
| TGN-73dfd5cb31 | Getis-Ord General G | TGN-c2236969cd | Hot spot analysis | getis ord statistics | keep separate | General G measures overall spatial association. Hot spot analysis also addresses local clusters. |
| TGN-347ca596e0 | Hotine oblique Mercator projection | TGN-51b9508f03 | Oblique Mercator projection | oblique mercator projection | keep separate | Hotine specifies a particular formulation of the broader oblique projection. |
| TGN-a2d8503310 | Ideoscape | TGN-fdafab13d6 | Global cultural flows | global cultural flows | keep separate | Ideoscape is explicitly one of five cultural flows. |
| TGN-5e9824ef89 | Isodrosotherm | G000489 | Contour line | contour line | keep separate | This contour holds dew point constant. The target permits other variables. |
| TGN-e44b6c1eb0 | Isogon (meteorology) | G000489 | Contour line | contour line | keep separate | The meteorological isogon joins equal directions. Contour line is generic. |
| TGN-fd84e114bf | Isohume | G000489 | Contour line | contour line | keep separate | An isohume joins equal relative humidity values, one contour variable. |
| TGN-e585682d2c | Lower plane bed | TGN-d2cdddb8f2 | Bedform | bedform | keep separate | A lower plane bed is a particular flat river bed configuration. |
| TGN-f20f5a26ad | Macroburst | TGN-7a0b86e5e6 | Downburst | downburst | keep separate | The record distinguishes large macrobursts from microbursts within downbursts. |
| TGN-c8e4999418 | Mini-supercell | TGN-bce17fd807 | Supercell | supercell | keep separate | The miniature storm is a size-specific supercell subtype. |
| TGN-0fdeef900d | Nacreous cloud | TGN-c336f911e0 | Polar stratospheric cloud | polar stratospheric cloud | keep separate | The candidate explicitly limits nacreous clouds to Type II of the broader stratospheric class. |
| TGN-59aea645fe | Nilas | TGN-79ffdc139b | Sea ice | sea ice | keep separate | Nilas is a thin crust with a thickness criterion. Sea ice includes thicker forms. |
| TGN-60dad4389c | Prograde metamorphism | TGN-5a5638eeac | Metamorphism | metamorphism | keep separate | Prograde specifies a direction of changing metamorphic conditions. |
| TGN-83f81bc155 | Reflective surfaces (climate engineering) | TGN-b14fa3e1e2 | Cool roof | reflective surfaces climate engineering | keep separate | Reflective surfaces cover a wider intervention class. Roofs are one application. |
| TGN-a1c56eb412 | Semivariogram | TGN-322e113acc | Variogram | variogram | keep separate | The candidate explicitly states that the variogram is twice the semivariogram. |
| TGN-9e82748a8b | Separatism | TGN-943df06a52 | Partition (politics) | การแบ่งแยกดินแดน | keep separate | Separatism is a political aim or movement. Partition describes territorial division. |
| TGN-5910e91d39 | Stage–discharge relation | TGN-ea460005b3 | Stream gauge | stream gauge | keep separate | A rating relation converts measured stage into discharge. The gauge is the observation site. |
| TGN-d99fa74d0a | Statistical hydrology | G000030 | Hydrology | hydrology | keep separate | Statistical methods applied to water data form one approach within hydrology. |
| TGN-8137a13083 | Thaw lake | TGN-3c9ae33b1e | Thermokarst | thermokarst | keep separate | A thaw lake is a water body resulting from ground thaw. Thermokarst describes the process or terrain. |
| TGN-5564406980 | Transmissivity | TGN-8452e60e0f | Hydraulic conductivity | hydraulic conductivity | keep separate | Transmissivity incorporates saturated thickness. Hydraulic conductivity characterizes the material. |
| TGN-00f14f814a | Tropospheric delay | TGN-7e0e657d29 | Ionospheric delay | error analysis for the global positioning system | keep separate | The propagation delays arise in different atmospheric layers and require distinct corrections. |
| TGN-3aec3c1221 | Untied aid | TGN-65f8be615c | Tied aid | tied aid | keep separate | Untied and tied aid impose opposite procurement conditions. |
| TGN-975bf8d8d2 | Wind ripple | TGN-8d651f8567 | Wind abrasion | aeolian processes | keep separate | A wind ripple is a bedform. Abrasion describes wear by transported material. |
| TGN-6e0e499d59 | Zonal flow | TGN-2f618c84b9 | Zonal and meridional flow | zonal and meridional flow | keep separate | Zonal flow is one directional component. The target explicitly includes the meridional counterpart. |

## Fallback placement audit

| Proposal | Original parent | Projected parent | Decision | Reason |
|---|---|---|---|---|
| Electric vehicle (TGN-0a2e23a305) | Economic geography | Transport (TGN-c10d76c9a4) | move | Electric propulsion defines a mode of transport. Use Economic geography when Transport is absent. |
| Malaria (TGN-bd120a908e) | Population | Health geography (TGN-627be60c9b) | move | The claims concern the distribution of a mosquito-borne disease. Health geography covers disease patterns. Population is the broader alternative. |
| Non-communicable disease (TGN-710922800c) | Population | Health geography (TGN-627be60c9b) | move | The record describes disease determinants and burden. Use Health geography when present, otherwise Population. |
| Paralympic Games (TGN-04911d126b) | Cultural geography | Cultural geography (G000040) | retain | Retain Cultural geography for an organized sporting event. The classification claim gives no evidence of visitor flows. |
| Reforestation (TGN-e8beaa91ec) | Biogeography | Sustainable forest management (G000343) | move | Restoring damaged forests is a management practice. Sustainable forest management is more specific than Biogeography. |

## Parents above ten

Counts use taxonomy.py primary parents after the overlay. Unrelated pending ancestors are skipped. Keep existing headings whole where their named subject groups peer topics. Broad category anchors need editorial placement review before ingestion.

| Parent | Name | Before | Added | After | Recommendation and reason |
|---|---|---:|---:|---:|---|
| G000001 | Geomorphology | 9 | 267 | 276 | Review. Broad category anchor used as a fallback. |
| G000032 | Biogeography | 6 | 223 | 229 | Review. Broad category anchor used as a fallback. |
| G000029 | Meteorology | 10 | 202 | 212 | Review. Broad category anchor used as a fallback. |
| G000034 | Geology | 7 | 194 | 201 | Review. Broad category anchor used as a fallback. |
| G000030 | Hydrology | 5 | 195 | 200 | Review. Broad category anchor used as a fallback. |
| G000031 | Oceanography | 1 | 161 | 162 | Review. Broad category anchor used as a fallback. |
| G000042 | Urban geography | 8 | 135 | 143 | Review. Broad category anchor used as a fallback. |
| G000033 | Soil geography | 4 | 138 | 142 | Review. Broad category anchor used as a fallback. |
| G000028 | Climatology | 7 | 109 | 116 | Review. Broad category anchor used as a fallback. |
| G000055 | Cartography | 10 | 99 | 109 | Review. Broad category anchor used as a fallback. |
| G000041 | Economic geography | 5 | 98 | 103 | Review. Broad category anchor used as a fallback. |
| G000043 | Political geography | 0 | 101 | 101 | Review. Broad category anchor used as a fallback. |
| G000045 | Agricultural geography | 4 | 87 | 91 | Review. Broad category anchor used as a fallback. |
| G000039 | Population | 5 | 77 | 82 | Review. Broad category anchor used as a fallback. |
| G000057 | Remote sensing | 6 | 71 | 77 | Review. Broad category anchor used as a fallback. |
| NAV-3069c38c69 | Coastal processes and landforms | 7 | 60 | 67 | Keep whole. The same subject covers Coastal defence, Bayhead, Coastal flooding. A numerical split would separate related topics. |
| NAV-N-6fb41e0ac2 | Energy and heat | 5 | 60 | 65 | Keep whole. The same subject covers Geothermal activity, Geothermal energy, Offshore wind power. A numerical split would separate related topics. |
| NAV-core-pollution | Pollution and environmental degradation | 7 | 56 | 63 | Keep whole. The same subject covers Polluter pays principle, Point source pollution, Waste-to-energy. A numerical split would separate related topics. |
| G000040 | Cultural geography | 6 | 54 | 60 | Review. Broad category anchor used as a fallback. |
| NAV-N-91eb85885a | Volcanism and volcanic products | 7 | 52 | 59 | Keep whole. The same subject covers Volcanic cone, Large igneous province, Pit crater. A numerical split would separate related topics. |
| G000056 | GIS | 5 | 44 | 49 | Review. Broad category anchor used as a fallback. |
| G000059 | Spatial statistics | 1 | 48 | 49 | Review. Broad category anchor used as a fallback. |
| NAV-N-3a35828875 | Water quality and pollution | 4 | 45 | 49 | Keep whole. The same subject covers Oil spill, Nonpoint source pollution, Coliform bacteria. A numerical split would separate related topics. |
| NAV-N-411432ab38 | Environmental management instruments | 9 | 34 | 43 | Keep whole. The same subject covers Pigouvian tax, DPSIR, Emissions trading. A numerical split would separate related topics. |
| NAV-tou-types | Types of tourism | 1 | 42 | 43 | Keep whole. The same subject covers Religious tourism, Yoga tourism, Astrotourism. A numerical split would separate related topics. |
| NAV-agr-systems | Agricultural systems | 4 | 37 | 41 | Keep whole. The same subject covers Industrial agriculture, Intercropping, Convertible husbandry. A numerical split would separate related topics. |
| NAV-N-8edd1c2484 | Plate tectonics and plate boundaries | 4 | 35 | 39 | Keep whole. The same subject covers Andesite line, Passive margin, Pull-apart basin. A numerical split would separate related topics. |
| G000044 | Development | 4 | 34 | 38 | Review. Broad category anchor used as a fallback. |
| G000027 | Physical geography | 9 | 26 | 35 | Review. Broad category anchor used as a fallback. |
| NAV-clim-circulation | Atmospheric circulation | 6 | 28 | 34 | Keep whole. The same subject covers Antarctic oscillation, Polar cell, Brewer–Dobson circulation. A numerical split would separate related topics. |
| G000060 | Fieldwork | 0 | 33 | 33 | Review. Broad category anchor used as a fallback. |
| G000048 | Integrated geography | 9 | 23 | 32 | Review. Broad category anchor used as a fallback. |
| NAV-0b7c962554 | Mineral properties and deposits | 3 | 29 | 32 | Keep whole. The same subject covers Tailings, Seafloor massive sulfide deposits, Feldspar. A numerical split would separate related topics. |
| NAV-geo-sediment | Sediments and their properties | 6 | 26 | 32 | Keep whole. The same subject covers Sapropel, Colluvium, Turbidite. A numerical split would separate related topics. |
| NAV-e6b5856f92 | Storms and cyclones | 5 | 26 | 31 | Keep whole. The same subject covers Explosive cyclogenesis, Funnel cloud, Tornadogenesis. A numerical split would separate related topics. |
| G000038 | Human geography | 9 | 16 | 25 | Review. Broad category anchor used as a fallback. |
| NAV-dev-theories | Development theories and models | 0 | 25 | 25 | Keep whole. The same subject covers Capability approach, Periphery countries, Harris–Todaro model. A numerical split would separate related topics. |
| NAV-geo-landforms | Landforms and landscapes | 5 | 20 | 25 | Keep whole. The same subject covers Alluvial fan, Peninsula, Kame delta. A numerical split would separate related topics. |
| G000002 | Aeolian geomorphology | 8 | 15 | 23 | Review. Broad category anchor used as a fallback. |
| G000067 | Core concepts | 4 | 19 | 23 | Review. Broad category anchor used as a fallback. |
| NAV-5d7b4465e4 | Radiation and the atmosphere | 5 | 18 | 23 | Keep whole. The same subject covers Crepuscular rays, Irradiance, Radiative transfer. A numerical split would separate related topics. |
| NAV-64d6053a0e | Clouds and precipitation | 9 | 14 | 23 | Keep whole. The same subject covers Lenticular cloud, Ice pellets, Rain. A numerical split would separate related topics. |
| NAV-772bf8bad8 | Rocks and the rock cycle | 7 | 16 | 23 | Keep whole. The same subject covers Igneous differentiation, Breccia, Metamorphism. A numerical split would separate related topics. |
| NAV-dev-indicators | Development indicators and country groups | 3 | 20 | 23 | Keep whole. The same subject covers Gross enrolment ratio, Maternal mortality ratio, Improved water source. A numerical split would separate related topics. |
| G000058 | GNSS | 0 | 22 | 22 | Review. Broad category anchor used as a fallback. |
| G000046 | Tourism geography | 9 | 12 | 21 | Review. Broad category anchor used as a fallback. |
| NAV-N-6287b86599 | Earthquakes and their measurement | 6 | 14 | 20 | Keep whole. The same subject covers Intermediate-depth earthquake, Megathrust earthquake, Megatsunami. A numerical split would separate related topics. |
| NAV-agr-crops | Crops and agricultural biotechnology | 3 | 17 | 20 | Keep whole. The same subject covers Plant breeding, Vegetable oil, Perennial grain. A numerical split would separate related topics. |
| G000054 | Geographical techniques | 7 | 11 | 18 | Review. Broad category anchor used as a fallback. |
| NAV-agr-land-use | Agricultural land use and location | 1 | 17 | 18 | Keep whole. The same subject covers Land grabbing, Sharecropping, Non-timber forest product. A numerical split would separate related topics. |
| NAV-N-6c08c54cad | Geological resources | 4 | 11 | 15 | Keep whole. The same subject covers Peak coal, Lignite, Natural gas. A numerical split would separate related topics. |
| G000062 | Regional geography | 4 | 7 | 11 | Review. Broad category anchor used as a fallback. |
| NAV-0e9971f861 | Satellites and orbits | 2 | 9 | 11 | Keep whole. The same subject covers Walker constellation, Ephemeris, Geosynchronous orbit. A numerical split would separate related topics. |
| NAV-urb-structure | Urban land use and internal structure | 1 | 10 | 11 | Keep whole. The same subject covers Multiple nuclei model, City centre, Inner city. A numerical split would separate related topics. |

## Held items

Paths use the batch folder and zero-based array index for upstream holds. TGC identifies a claim and TGR a relationship.

### duplicate_link (8)

- gapfill-01/TGR-76f4147822
- gapfill-01/TGR-3125e932ae
- gapfill-01/TGR-98a72e965e
- gapfill-01/TGR-cb9f1bb466
- gapfill-01/TGR-77ae0bf8c9
- gapfill-01/TGR-b25659d2c8
- gapfill-01/TGR-545f1a0d8d
- core-concepts-01/TGR-ce4dfa311c

### endpoint_needs_review (10)

- core-concepts-01/TGR-3060a62dd1
- batch-01/TGR-ebdacae5b0
- batch-01/TGR-1a7dd10716
- batch-01/TGR-b9158016f9
- batch-02/TGR-678d9274bd
- batch-05/TGR-0b051733a9
- batch-05/TGR-cefda870fa
- batch-06/TGR-d59fc593fb
- batch-06/TGR-990f67a6fc
- batch-06/TGR-9058d0ec52

### identity_needs_review (9)

- TGN-66a67957ed
- TGN-28e4244141
- TGN-2ce4fb016b
- TGN-f2efe842c3
- TGN-f85cae2975
- TGN-fb187254c1
- TGN-80b1651475
- TGN-5802735642
- TGN-804f6f8c72

### missing_or_invalid_url (2)

- batch-03/TGC-18a2f52011
- batch-03/TGR-851cbe5e3a

### needs_scan_check (1)

- gapfill-01/textbook_claims/0 Atmospheric pressure

### subject_needs_review (27)

- gapfill-01/TGC-ba2f2858cd
- gapfill-01/TGC-bddae5aa87
- core-concepts-01/TGC-26a51a657c
- core-concepts-01/TGC-9f04f4e0c4
- core-concepts-01/TGC-e4c9c5fd6d
- batch-01/TGC-c49b042ed3
- batch-01/TGC-c2c299cc6a
- batch-01/TGC-666086f7e1
- batch-01/TGC-4414b88136
- batch-02/TGC-fa9aeb6743
- batch-02/TGC-388e623ea7
- batch-02/TGC-eab384169a
- batch-02/TGC-f68dacc265
- batch-02/TGC-545de31abb
- batch-02/TGC-8940b7a008
- batch-02/TGC-d1d6c0cb6d
- batch-03/TGC-bf5ab8c18c
- batch-03/TGC-9fc378ee2a
- batch-03/TGC-f7477e339a
- batch-03/TGC-8b4b434f72
- batch-05/TGC-2dbca82019
- batch-05/TGC-f12bf0c01d
- batch-06/TGC-b067032993
- batch-06/TGC-82678c52f0
- batch-06/TGC-087eda50d7
- batch-06/TGC-294e7621d2
- batch-06/TGC-827945b734

### unresolved_endpoint (14)

- batch-01/TGR-db7b432082
- batch-01/TGR-ad04e8be99
- batch-01/TGR-2825a74503
- batch-03/TGR-9980b58b5b
- batch-03/TGR-c21ef217ef
- batch-05/TGR-047e4175c3
- batch-05/TGR-fd315fd468
- batch-05/TGR-4871d856a3
- batch-06/TGR-ac08b1cba9
- batch-06/TGR-28afff76ff
- batch-06/TGR-422d338348
- batch-06/TGR-de3d0c681a
- batch-06/TGR-d7f3a1ada9
- batch-07/TGR-e076509849

### weak_source (1222)

- gapfill-01/held/0 Tourist carrying capacity
- gapfill-01/held/1 Tourist carrying capacity
- gapfill-01/held/2 Urban planning
- gapfill-01/held/3 Urban planning
- gapfill-01/held/4 Urban planning
- gapfill-01/held/5 Fossil fuel
- gapfill-01/held/6 Fossil fuel
- gapfill-01/held/7 Fossil fuel
- gapfill-01/held/8 Climate classification
- gapfill-01/held/9 Climate classification
- gapfill-01/held/10 Climate classification
- gapfill-01/held/11 Ecotourism
- gapfill-01/held/12 Ecotourism
- gapfill-01/held/13 International trade
- gapfill-01/held/14 International trade
- gapfill-01/held/15 International trade
- gapfill-01/held/16 Polar climate
- gapfill-01/held/17 Polar climate
- gapfill-01/held/18 Prevailing winds
- gapfill-01/held/19 Energy security
- gapfill-01/held/20 Least developed countries
- gapfill-01/held/21 Least developed countries
- gapfill-01/held/22 Overgrazing
- gapfill-01/held/23 Positive feedback
- gapfill-01/held/24 Positive feedback
- gapfill-01/held/25 Positive feedback
- gapfill-01/held/26 Precision agriculture
- gapfill-01/held/27 Transport network
- gapfill-01/held/28 Transport network
- gapfill-01/held/29 Transport network
- gapfill-01/held/30 Transport network
- gapfill-01/held/31 Urbanisation
- gapfill-01/held/32 Urbanisation
- gapfill-01/held/33 Wave-cut platform
- gapfill-01/held/34 Wave-cut platform
- gapfill-01/held/35 Wave-cut platform
- gapfill-01/held/36 Wave-cut platform
- gapfill-01/held/37 Wave-cut platform
- gapfill-01/held/38 Atoll
- gapfill-01/held/39 Containerisation
- gapfill-01/held/40 Hjulström curve
- gapfill-01/held/41 Hjulström curve
- gapfill-01/held/42 Hjulström curve
- gapfill-01/held/43 Environmental migration
- gapfill-01/held/44 Environmental migration
- gapfill-01/held/45 Environmental migration
- gapfill-01/held/46 Environmental migration
- gapfill-01/held/47 Environmental migration
- gapfill-01/held/48 Modal split
- gapfill-01/held/49 Monsoon
- gapfill-01/held/50 Monsoon
- gapfill-01/held/51 Weather front
- gapfill-01/held/52 Avalanche
- gapfill-01/held/53 Convectional precipitation
- gapfill-01/held/54 Convectional precipitation
- gapfill-01/held/55 Convectional precipitation
- gapfill-01/held/56 Dependency ratio
- gapfill-01/held/57 Digital economy
- gapfill-01/held/58 Digital economy
- gapfill-01/held/59 Digital economy
- gapfill-01/held/60 Digital economy
- gapfill-01/held/61 Floodplain
- gapfill-01/held/62 Fringing reef
- gapfill-01/held/63 Fringing reef
- gapfill-01/held/64 Fringing reef
- gapfill-01/held/65 Infectious disease
- gapfill-01/held/66 Laterite
- gapfill-01/held/67 Malthusian theory of population
- gapfill-01/held/68 Malthusian theory of population
- gapfill-01/held/69 McKelvey diagram
- gapfill-01/held/70 Mining
- gapfill-01/held/71 Natural resource rent
- gapfill-01/held/72 Natural resource rent
- gapfill-01/held/73 Periglacial environment
- gapfill-01/held/74 Periglacial environment
- gapfill-01/held/75 Periglacial environment
- gapfill-01/held/76 Sustainable drainage system
- gapfill-01/held/77 Sustainable drainage system
- gapfill-01/held/78 Sustainable drainage system
- gapfill-01/held/79 Tropical rainforest
- gapfill-01/held/80 Tropical rainforest
- gapfill-01/held/81 Economic recession
- gapfill-01/held/82 Environmental impact assessment
- gapfill-01/held/83 Environmental impact assessment
- gapfill-01/held/84 Epidemic
- gapfill-01/held/85 Katabatic wind
- gapfill-01/held/86 Katabatic wind
- gapfill-01/held/87 Land reclamation
- gapfill-01/held/88 Ocean salinity
- gapfill-01/held/89 Paralympic Games
- gapfill-01/held/90 Paralympic Games
- gapfill-01/held/91 Paralympic Games
- gapfill-01/held/92 Paralympic Games
- gapfill-01/held/93 Population pyramid
- gapfill-01/held/94 Population pyramid
- gapfill-01/held/95 Sand dune
- gapfill-01/held/96 Sand dune
- gapfill-01/held/97 Tidal barrage
- gapfill-01/held/98 Tidal power
- gapfill-01/held/99 Tidal power
- gapfill-01/held/100 Vernacular architecture
- gapfill-01/held/101 Vernacular architecture
- gapfill-01/held/102 Vernacular architecture
- core-concepts-01/held/0 Demographic transition
- core-concepts-01/held/1 Malthusianism
- core-concepts-01/held/2 Slum
- core-concepts-01/held/3 Continental shelf
- core-concepts-01/held/4 Continental shelf
- core-concepts-01/held/5 Continental shelf
- core-concepts-01/held/6 Environmental determinism
- core-concepts-01/held/7 Environmental determinism
- core-concepts-01/held/8 Environmental determinism
- core-concepts-01/held/9 Environmental determinism
- core-concepts-01/held/10 Environmental determinism
- core-concepts-01/held/11 Population density
- core-concepts-01/held/12 Population density
- core-concepts-01/held/13 Population density
- core-concepts-01/held/14 Population density
- core-concepts-01/held/15 Population density
- core-concepts-01/held/16 Graben
- core-concepts-01/held/17 Graben
- core-concepts-01/held/18 Graben
- core-concepts-01/held/19 Graben
- core-concepts-01/held/20 Horst
- core-concepts-01/held/21 Horst
- core-concepts-01/held/22 Horst
- core-concepts-01/held/23 Salinity
- core-concepts-01/held/24 Salinity
- core-concepts-01/held/25 Salinity
- core-concepts-01/held/26 Nation
- core-concepts-01/held/27 Epicenter
- core-concepts-01/held/28 Epicenter
- core-concepts-01/held/29 Earth's rotation
- core-concepts-01/held/30 Ecological succession
- core-concepts-01/held/31 Ecological succession
- core-concepts-01/held/32 Ecological succession
- core-concepts-01/held/33 Shanty town
- core-concepts-01/held/34 Shanty town
- core-concepts-01/held/35 Multinational corporation
- core-concepts-01/held/36 Multinational corporation
- core-concepts-01/held/37 Multinational corporation
- core-concepts-01/held/38 Nomadic pastoralism
- core-concepts-01/held/39 Nomadic pastoralism
- core-concepts-01/held/40 Nomadic pastoralism
- core-concepts-01/held/41 Nomadic pastoralism
- core-concepts-01/held/42 Nomadic pastoralism
- core-concepts-01/held/43 Stratus cloud
- core-concepts-01/held/44 Magnetic declination
- core-concepts-01/held/45 Topographic profile
- core-concepts-01/held/46 Ribbon lake
- core-concepts-01/held/47 Ribbon lake
- core-concepts-01/held/48 Ribbon lake
- core-concepts-01/held/49 Ribbon lake
- core-concepts-01/held/50 Ribbon lake
- core-concepts-01/held/51 High-yielding variety
- core-concepts-01/held/52 High-yielding variety
- core-concepts-01/held/53 High-yielding variety
- batch-01/held/0 Wave-cut platform
- batch-01/held/1 Wave-cut platform
- batch-01/held/2 Wave-cut platform
- batch-01/held/3 Wave-cut platform
- batch-01/held/4 Wave-cut platform
- batch-01/held/5 Environmental migrant
- batch-01/held/6 Environmental migrant
- batch-01/held/7 Environmental migrant
- batch-01/held/8 Environmental migrant
- batch-01/held/9 Environmental migrant
- batch-01/held/10 Transport network analysis
- batch-01/held/11 Transport network analysis
- batch-01/held/12 Coastal defence
- batch-01/held/13 Coastal defence
- batch-01/held/14 Coastal defence
- batch-01/held/15 Topography
- batch-01/held/16 Polder
- batch-01/held/17 Polder
- batch-01/held/18 Polder
- batch-01/held/19 Polder
- batch-01/held/20 Agroforestry
- batch-01/held/21 Agroforestry
- batch-01/held/22 Water conservation
- batch-01/held/23 Habitat
- batch-01/held/24 Habitat
- batch-01/held/25 Nadir
- batch-01/held/26 Bay
- batch-01/held/27 Bay
- batch-01/held/28 Frost
- batch-01/held/29 Frost
- batch-01/held/30 Canyon
- batch-01/held/31 Canyon
- batch-01/held/32 Canyon
- batch-01/held/33 Canyon
- batch-01/held/34 Paddy field
- batch-01/held/35 Paddy field
- batch-01/held/36 Sustainable energy
- batch-01/held/37 Earth's orbit
- batch-01/held/38 Earth's orbit
- batch-01/held/39 Guyot
- batch-01/held/40 Guyot
- batch-01/held/41 Echo sounding
- batch-01/held/42 Echo sounding
- batch-01/held/43 Echo sounding
- batch-01/held/44 Rainwater harvesting
- batch-01/held/45 Rainwater harvesting
- batch-01/held/46 Permeability
- batch-01/held/47 Permeability
- batch-01/held/48 Permeability
- batch-01/held/49 Ekman transport
- batch-01/held/50 Ekman transport
- batch-01/held/51 Ekman transport
- batch-01/held/52 Map algebra
- batch-01/held/53 Map algebra
- batch-01/held/54 Map algebra
- batch-01/held/55 Peninsula
- batch-01/held/56 Biogas
- batch-01/held/57 Biogas
- batch-01/held/58 Rapids
- batch-01/held/59 Rapids
- batch-01/held/60 Rapids
- batch-01/held/61 Megalopolis
- batch-01/held/62 Megalopolis
- batch-01/held/63 Photogrammetry
- batch-01/held/64 Photogrammetry
- batch-01/held/65 Wave power
- batch-01/held/66 Drip irrigation
- batch-01/held/67 Fallow
- batch-01/held/68 Fallow
- batch-01/held/69 Butte
- batch-01/held/70 Butte
- batch-01/held/71 Butte
- batch-01/held/72 Contour plowing
- batch-01/held/73 Contour plowing
- batch-01/held/74 Contour plowing
- batch-01/held/75 Contour plowing
- batch-01/held/76 Stratigraphy
- batch-01/held/77 Stratigraphy
- batch-01/held/78 Blizzard
- batch-01/held/79 Blizzard
- batch-01/held/80 Blizzard
- batch-01/held/81 Blizzard
- batch-01/held/82 Blizzard
- batch-01/held/83 Anemometer
- batch-01/held/84 Anemometer
- batch-01/held/85 Anemometer
- batch-01/held/86 Anemometer
- batch-01/held/87 Anemometer
- batch-01/held/88 Oceanic climate
- batch-01/held/89 Rain gauge
- batch-01/held/90 Rain gauge
- batch-01/held/91 Tourist attraction
- batch-01/held/92 Tourist attraction
- batch-01/held/93 Tourist attraction
- batch-01/held/94 Natural capital
- batch-01/held/95 Natural capital
- batch-01/held/96 Natural capital
- batch-01/held/97 Natural capital
- batch-01/held/98 Natural capital
- batch-01/held/99 Cash crop
- batch-01/held/100 Carbon offsets and credits
- batch-01/held/101 Carbon offsets and credits
- batch-01/held/102 Carbon offsets and credits
- batch-01/held/103 Crop yield
- batch-01/held/104 Transit-oriented development
- batch-01/held/105 Wind fetch
- batch-01/held/106 Wind fetch
- batch-01/held/107 Radar
- batch-01/held/108 Tropics
- batch-01/held/109 Tropics
- batch-01/held/110 Globe
- batch-01/held/111 Alluvium
- batch-01/held/112 Alluvium
- batch-01/held/113 Alluvium
- batch-01/held/114 Alluvium
- batch-01/held/115 Alluvium
- batch-01/held/116 Wadi
- batch-01/held/117 Wadi
- batch-01/held/118 Chernozem
- batch-01/held/119 Earth observation satellite
- batch-01/held/120 Earth observation satellite
- batch-01/held/121 Afforestation
- batch-01/held/122 Afforestation
- batch-01/held/123 Afforestation
- batch-01/held/124 Wind shear
- batch-01/held/125 Wind shear
- batch-01/held/126 Turbidity
- batch-01/held/127 Turbidity
- batch-01/held/128 Free trade area
- batch-01/held/129 Free trade area
- batch-01/held/130 Polar front
- batch-01/held/131 Polar front
- batch-01/held/132 Polar front
- batch-01/held/133 Polar front
- batch-01/held/134 Irradiance
- batch-01/held/135 Irradiance
- batch-01/held/136 Irradiance
- batch-01/held/137 Religious tourism
- batch-01/held/138 Urban runoff
- batch-01/held/139 Feedlot
- batch-01/held/140 Feedlot
- batch-01/held/141 Acid mine drainage
- batch-01/held/142 Acid mine drainage
- batch-01/held/143 Land tenure
- batch-01/held/144 Land tenure
- batch-01/held/145 Land tenure
- batch-01/held/146 Land tenure
- batch-01/held/147 Smart growth
- batch-01/held/148 Smart growth
- batch-01/held/149 Smart growth
- batch-01/held/150 Graticule
- batch-01/held/151 Graticule
- batch-01/held/152 Spatial join
- batch-01/held/153 Rainforest
- batch-01/held/154 Quartz
- batch-01/held/155 Quartz
- batch-01/held/156 Quartz
- batch-01/held/157 Pleistocene
- batch-01/held/158 Pleistocene
- batch-01/held/159 Diaspora
- batch-01/held/160 Pilgrimage
- batch-01/held/161 Ionosphere
- batch-01/held/162 Ionosphere
- batch-01/held/163 Beaufort scale
- batch-01/held/164 Beaufort scale
- batch-01/held/165 Tariff
- batch-01/held/166 Tariff
- batch-01/held/167 Tariff
- batch-01/held/168 Brackish water
- batch-01/held/169 Breccia
- batch-01/held/170 Abyssal zone
- batch-01/held/171 Abyssal zone
- batch-01/held/172 Abyssal zone
- batch-01/held/173 Abyssal zone
- batch-01/held/174 Abyssal zone
- batch-01/held/175 Supply chain
- batch-01/held/176 Supply chain
- batch-01/held/177 Overfishing
- batch-01/held/178 Overfishing
- batch-01/held/179 Overfishing
- batch-01/held/180 Diagenesis
- batch-02/held/0 Ecumene
- batch-02/held/1 Ecumene
- batch-02/held/2 Clay mineral
- batch-02/held/3 Microfinance
- batch-02/held/4 Microfinance
- batch-02/held/5 Microfinance
- batch-02/held/6 Offshoring
- batch-02/held/7 Offshoring
- batch-02/held/8 Primary production
- batch-02/held/9 Primary production
- batch-02/held/10 Azores High
- batch-02/held/11 Overtourism
- batch-02/held/12 Overtourism
- batch-02/held/13 Great-circle distance
- batch-02/held/14 Great-circle distance
- batch-02/held/15 Vein
- batch-02/held/16 Vein
- batch-02/held/17 Vein
- batch-02/held/18 Seaside resort
- batch-02/held/19 Structural adjustment
- batch-02/held/20 Structural adjustment
- batch-02/held/21 Structural adjustment
- batch-02/held/22 Buys Ballot's law
- batch-02/held/23 Buys Ballot's law
- batch-02/held/24 Georeferencing
- batch-02/held/25 Passive margin
- batch-02/held/26 Multiple cropping
- batch-02/held/27 Multiple cropping
- batch-02/held/28 Multiple cropping
- batch-02/held/29 Aspect
- batch-02/held/30 Environmental standard
- batch-02/held/31 Environmental standard
- batch-02/held/32 Permanent crop
- batch-02/held/33 Permanent crop
- batch-02/held/34 Effluent
- batch-02/held/35 Effluent
- batch-02/held/36 Effluent
- batch-02/held/37 Periphery countries
- batch-02/held/38 Periphery countries
- batch-02/held/39 Inverse distance weighting
- batch-02/held/40 Rank–size distribution
- batch-02/held/41 Rank–size distribution
- batch-02/held/42 Wave height
- batch-02/held/43 Wind generated current
- batch-02/held/44 Wind generated current
- batch-02/held/45 Wind generated current
- batch-02/held/46 Wind generated current
- batch-02/held/47 Wind generated current
- batch-02/held/48 Wind generated current
- batch-02/held/49 Rice
- batch-02/held/50 Imperialism
- batch-02/held/51 Imperialism
- batch-02/held/52 Federation
- batch-02/held/53 Unemployment
- batch-02/held/54 Unemployment
- batch-02/held/55 Gravel
- batch-02/held/56 Gravel
- batch-02/held/57 Sulfur dioxide
- batch-02/held/58 Protectionism
- batch-02/held/59 Multiculturalism
- batch-02/held/60 Syncretism
- batch-02/held/61 Syncretism
- batch-02/held/62 Fish farming
- batch-02/held/63 Fish farming
- batch-02/held/64 Stalagmite
- batch-02/held/65 Metadata
- batch-02/held/66 Metadata
- batch-02/held/67 Amphibole
- batch-02/held/68 Stefan–Boltzmann law
- batch-02/held/69 Stefan–Boltzmann law
- batch-02/held/70 Photovoltaics
- batch-02/held/71 Photovoltaics
- batch-02/held/72 Acculturation
- batch-02/held/73 Acculturation
- batch-02/held/74 Acculturation
- batch-02/held/75 Gerrymandering
- batch-02/held/76 Gerrymandering
- batch-02/held/77 Spheroid
- batch-02/held/78 Precious metal
- batch-02/held/79 Satellite imagery
- batch-02/held/80 Market town
- batch-02/held/81 Temperate rainforest
- batch-02/held/82 Temperate rainforest
- batch-02/held/83 Temperate rainforest
- batch-02/held/84 Temperate rainforest
- batch-02/held/85 Financial centre
- batch-02/held/86 Financial centre
- batch-02/held/87 Centroid
- batch-02/held/88 Centroid
- batch-02/held/89 Emissivity
- batch-02/held/90 Emissivity
- batch-02/held/91 Emissivity
- batch-02/held/92 Grid plan
- batch-02/held/93 Grid plan
- batch-02/held/94 Material culture
- batch-02/held/95 Material culture
- batch-02/held/96 Megadiverse countries
- batch-02/held/97 Megadiverse countries
- batch-02/held/98 Megadiverse countries
- batch-02/held/99 Cultural area
- batch-02/held/100 Cultural area
- batch-02/held/101 Gall–Peters projection
- batch-02/held/102 Gall–Peters projection
- batch-02/held/103 Gall–Peters projection
- batch-02/held/104 Mechanised agriculture
- batch-02/held/105 Mechanised agriculture
- batch-02/held/106 Limiting factor
- batch-02/held/107 Limiting factor
- batch-02/held/108 Placer deposit
- batch-02/held/109 Placer deposit
- batch-02/held/110 Package tour
- batch-02/held/111 Package tour
- batch-02/held/112 Primate city
- batch-02/held/113 Primate city
- batch-02/held/114 Primate city
- batch-02/held/115 Solutional cave
- batch-02/held/116 Solutional cave
- batch-02/held/117 Solutional cave
- batch-02/held/118 Solutional cave
- batch-02/held/119 Cross-bedding
- batch-02/held/120 Cross-bedding
- batch-02/held/121 Cross-bedding
- batch-02/held/122 Cross-bedding
- batch-02/held/123 Sinusoidal projection
- batch-02/held/124 Sinusoidal projection
- batch-02/held/125 Sinusoidal projection
- batch-02/held/126 Multidimensional Poverty Index
- batch-02/held/127 Multidimensional Poverty Index
- batch-02/held/128 Quadrat
- batch-02/held/129 Quadrat
- batch-02/held/130 Quadrat
- batch-02/held/131 Quadrat
- batch-02/held/132 Nature tourism
- batch-02/held/133 Alpine transhumance
- batch-02/held/134 Alpine transhumance
- batch-02/held/135 Fluvioglacial landform
- batch-02/held/136 Fluvioglacial landform
- batch-02/held/137 Fluvioglacial landform
- batch-02/held/138 Fluvioglacial landform
- batch-02/held/139 Fluvioglacial landform
- batch-02/held/140 Collaborative mapping
- batch-02/held/141 Collaborative mapping
- batch-02/held/142 Collaborative mapping
- batch-02/held/143 Energy consumption
- batch-02/held/144 Core city
- batch-02/held/145 Soil salinity control
- batch-02/held/146 Soil salinity control
- batch-02/held/147 Soil salinity control
- batch-02/held/148 New towns movement
- batch-02/held/149 Tornado intensity
- batch-02/held/150 Hot spot analysis
- batch-02/held/151 Hot spot analysis
- batch-03/held/0 Least-cost theory
- batch-03/held/1 Least-cost theory
- batch-03/held/2 Recycling
- batch-03/held/3 Reclaimed water
- batch-03/held/4 Permaculture
- batch-03/held/5 Permaculture
- batch-03/held/6 No-till farming
- batch-03/held/7 Hypoxia
- batch-03/held/8 Hypoxia
- batch-03/held/9 Hypoxia
- batch-03/held/10 Hypoxia
- batch-03/held/11 Hypoxia
- batch-03/held/12 Geofence
- batch-03/held/13 Geofence
- batch-03/held/14 Geofence
- batch-03/held/15 Linear park
- batch-03/held/16 Linear park
- batch-03/held/17 Linear park
- batch-03/held/18 Participatory GIS
- batch-03/held/19 Participatory GIS
- batch-03/held/20 Participatory GIS
- batch-03/held/21 Pasture
- batch-03/held/22 Pasture
- batch-03/held/23 Consumerism
- batch-03/held/24 Zero waste
- batch-03/held/25 Zero waste
- batch-03/held/26 Zero waste
- batch-03/held/27 Inclinometer
- batch-03/held/28 Inclinometer
- batch-03/held/29 Rogue wave
- batch-03/held/30 Rogue wave
- batch-03/held/31 Muskeg
- batch-03/held/32 Muskeg
- batch-03/held/33 Buffer strip
- batch-03/held/34 Blue roof
- batch-03/held/35 Blue roof
- batch-03/held/36 Blue roof
- batch-03/held/37 Neighborhood effect averaging problem
- batch-03/held/38 Town
- batch-03/held/39 Theodolite
- batch-03/held/40 Theodolite
- batch-03/held/41 Theodolite
- batch-03/held/42 Islet
- batch-03/held/43 Islet
- batch-03/held/44 Islet
- batch-03/held/45 Islet
- batch-03/held/46 Islet
- batch-03/held/47 Graupel
- batch-03/held/48 Cove
- batch-03/held/49 Cove
- batch-03/held/50 Cove
- batch-03/held/51 Cove
- batch-03/held/52 Cove
- batch-03/held/53 Cove
- batch-03/held/54 Nautical chart
- batch-03/held/55 Nautical chart
- batch-03/held/56 Benthic zone
- batch-03/held/57 Benthic zone
- batch-03/held/58 Benthic zone
- batch-03/held/59 Benthic zone
- batch-03/held/60 Thalweg
- batch-03/held/61 Thalweg
- batch-03/held/62 Urban design
- batch-03/held/63 Urban design
- batch-03/held/64 Urban design
- batch-03/held/65 Geotagging
- batch-03/held/66 Slum tourism
- batch-03/held/67 Slum tourism
- batch-03/held/68 Slum tourism
- batch-03/held/69 Hydraulic conductivity
- batch-03/held/70 Hydraulic conductivity
- batch-03/held/71 Moulin
- batch-03/held/72 Moulin
- batch-03/held/73 Moulin
- batch-03/held/74 Sponge city
- batch-03/held/75 Detention basin
- batch-03/held/76 Detention basin
- batch-03/held/77 Detention basin
- batch-03/held/78 Detention basin
- batch-03/held/79 Plat
- batch-03/held/80 Plat
- batch-03/held/81 Plat
- batch-03/held/82 Zero population growth
- batch-03/held/83 Barachois
- batch-03/held/84 Barachois
- batch-03/held/85 Barachois
- batch-03/held/86 Ecodistrict
- batch-03/held/87 Ecodistrict
- batch-03/held/88 Ecodistrict
- batch-03/held/89 Terracette
- batch-03/held/90 Terracette
- batch-03/held/91 Terracette
- batch-03/held/92 Fortress conservation
- batch-03/held/93 Human impact on river systems
- batch-03/held/94 Human impact on river systems
- batch-03/held/95 Baseline
- batch-03/held/96 Baseline
- batch-03/held/97 Hill
- batch-03/held/98 Indomalayan realm
- batch-03/held/99 Indomalayan realm
- batch-03/held/100 Indomalayan realm
- batch-03/held/101 Indomalayan realm
- batch-03/held/102 Quicksand
- batch-03/held/103 Quicksand
- batch-03/held/104 Engineering geology
- batch-03/held/105 Engineering geology
- batch-03/held/106 Engineering geology
- batch-03/held/107 Engineering geology
- batch-03/held/108 Engineering geology
- batch-03/held/109 Hamada
- batch-03/held/110 Hamada
- batch-03/held/111 Hamada
- batch-03/held/112 Hamada
- batch-03/held/113 Hamada
- batch-03/held/114 Hamada
- batch-03/held/115 Hamada
- batch-03/held/116 Hamada
- batch-03/held/117 Aphotic zone
- batch-03/held/118 Aphotic zone
- batch-03/held/119 Intensive animal farming
- batch-03/held/120 Intensive animal farming
- batch-03/held/121 Dolomite
- batch-03/held/122 Dolomite
- batch-03/held/123 Dolomite
- batch-03/held/124 Dolomite
- batch-03/held/125 Squall
- batch-03/held/126 Squall
- batch-03/held/127 Squall
- batch-03/held/128 Squall
- batch-03/held/129 Squall
- batch-03/held/130 Coppicing
- batch-03/held/131 Coppicing
- batch-03/held/132 Coppicing
- batch-03/held/133 Regenerative agriculture
- batch-03/held/134 Benchmark
- batch-03/held/135 Endonym and exonym
- batch-03/held/136 Spur
- batch-03/held/137 Spur
- batch-03/held/138 Spur
- batch-03/held/139 Polar desert
- batch-03/held/140 Polar desert
- batch-03/held/141 Polar desert
- batch-03/held/142 Ice storm
- batch-03/held/143 Ice storm
- batch-03/held/144 Aerial survey
- batch-03/held/145 Ecosystem engineer
- batch-03/held/146 Ecosystem engineer
- batch-03/held/147 Heat index
- batch-03/held/148 Heat index
- batch-03/held/149 Heat index
- batch-03/held/150 Heat index
- batch-03/held/151 Heat index
- batch-03/held/152 Non-timber forest product
- batch-03/held/153 Calanque
- batch-03/held/154 Calanque
- batch-03/held/155 Calanque
- batch-03/held/156 Calanque
- batch-03/held/157 Center-pivot irrigation
- batch-03/held/158 Center-pivot irrigation
- batch-03/held/159 Significant wave height
- batch-03/held/160 Gustnado
- batch-03/held/161 Landspout
- batch-03/held/162 Acid sulfate soil
- batch-03/held/163 Acid sulfate soil
- batch-04/held/0 Energy quality
- batch-04/held/1 Expansive clay
- batch-04/held/2 Expansive clay
- batch-04/held/3 Expansive clay
- batch-04/held/4 Expansive clay
- batch-04/held/5 Micro-irrigation
- batch-04/held/6 Web GIS
- batch-04/held/7 Critical cartography
- batch-04/held/8 Critical cartography
- batch-04/held/9 Critical cartography
- batch-04/held/10 Critical cartography
- batch-04/held/11 Flood bypass
- batch-04/held/12 Flood bypass
- batch-04/held/13 Flood bypass
- batch-04/held/14 Kame delta
- batch-04/held/15 Kame delta
- batch-04/held/16 Groundwater contamination by pharmaceuticals
- batch-04/held/17 Natural resource valuation
- batch-04/held/18 Pfafstetter Coding System
- batch-04/held/19 Pfafstetter Coding System
- batch-04/held/20 Yazoo stream
- batch-04/held/21 Etchplain
- batch-04/held/22 Etchplain
- batch-04/held/23 Normalized difference red edge index
- batch-04/held/24 Normalized difference red edge index
- batch-04/held/25 Normalized difference red edge index
- batch-04/held/26 Normalized difference red edge index
- batch-04/held/27 Cardinal direction
- batch-04/held/28 Cardinal direction
- batch-04/held/29 Cardinal direction
- batch-04/held/30 Cardinal direction
- batch-04/held/31 Street
- batch-04/held/32 Zenith
- batch-04/held/33 Zenith
- batch-04/held/34 Adsorption
- batch-04/held/35 Adsorption
- batch-04/held/36 Adsorption
- batch-04/held/37 Gravitational field
- batch-04/held/38 Gravitational field
- batch-04/held/39 Sirocco
- batch-04/held/40 Sirocco
- batch-04/held/41 Biodiesel
- batch-04/held/42 Biodiesel
- batch-04/held/43 Biodiesel
- batch-04/held/44 Biodiesel
- batch-04/held/45 Cadastre
- batch-04/held/46 Cadastre
- batch-04/held/47 Cadastre
- batch-04/held/48 Qanat
- batch-04/held/49 Gaia hypothesis
- batch-04/held/50 Biodegradation
- batch-04/held/51 Average
- batch-04/held/52 Energy storage
- batch-04/held/53 Salt flat
- batch-04/held/54 Salt flat
- batch-04/held/55 Salt flat
- batch-04/held/56 Salt flat
- batch-04/held/57 Salt flat
- batch-04/held/58 Salt flat
- batch-04/held/59 Terra nullius
- batch-04/held/60 Inertial navigation system
- batch-04/held/61 Inertial navigation system
- batch-04/held/62 Inertial navigation system
- batch-04/held/63 Orography
- batch-04/held/64 Orography
- batch-04/held/65 Visibility
- batch-04/held/66 Light pillar
- batch-04/held/67 Light pillar
- batch-04/held/68 Light pillar
- batch-04/held/69 Limestone pavement
- batch-04/held/70 Limestone pavement
- batch-04/held/71 Limestone pavement
- batch-04/held/72 Limestone pavement
- batch-04/held/73 Limestone pavement
- batch-04/held/74 Limestone pavement
- batch-04/held/75 Limestone pavement
- batch-04/held/76 Pyranometer
- batch-04/held/77 Pyranometer
- batch-04/held/78 Pyranometer
- batch-04/held/79 Limnic eruption
- batch-04/held/80 Allen's rule
- batch-04/held/81 Wadati–Benioff zone
- batch-04/held/82 Gasification
- batch-04/held/83 Gasification
- batch-04/held/84 Gasification
- batch-04/held/85 Historic preservation
- batch-04/held/86 Offshore financial centre
- batch-04/held/87 Equirectangular projection
- batch-04/held/88 Equirectangular projection
- batch-04/held/89 Political ecology
- batch-04/held/90 Food sovereignty
- batch-04/held/91 Jacob's staff
- batch-04/held/92 Agglomerate
- batch-04/held/93 Agglomerate
- batch-04/held/94 Secchi disk
- batch-04/held/95 Secchi disk
- batch-04/held/96 Terrane
- batch-04/held/97 Terrane
- batch-04/held/98 Zud
- batch-04/held/99 Life table
- batch-04/held/100 Life table
- batch-04/held/101 Life table
- batch-04/held/102 Life table
- batch-04/held/103 Life table
- batch-04/held/104 Life table
- batch-04/held/105 Accretionary wedge
- batch-04/held/106 Accretionary wedge
- batch-04/held/107 Accretionary wedge
- batch-04/held/108 Accretionary wedge
- batch-04/held/109 Offshore wind power
- batch-04/held/110 Blueschist
- batch-04/held/111 Blueschist
- batch-04/held/112 Blueschist
- batch-04/held/113 Sunshine duration
- batch-04/held/114 Waypoint
- batch-04/held/115 Waypoint
- batch-04/held/116 Debt-trap diplomacy
- batch-04/held/117 Debt-trap diplomacy
- batch-04/held/118 Debt-trap diplomacy
- batch-04/held/119 Floor area ratio
- batch-04/held/120 Pileus
- batch-04/held/121 Pileus
- batch-04/held/122 Biofouling
- batch-04/held/123 Winkel tripel projection
- batch-04/held/124 Winkel tripel projection
- batch-04/held/125 Winkel tripel projection
- batch-04/held/126 Cloud physics
- batch-04/held/127 Spatial data infrastructure
- batch-04/held/128 Spatial data infrastructure
- batch-04/held/129 Embodied energy
- batch-04/held/130 Embodied energy
- batch-04/held/131 International Terrestrial Reference System and Frame
- batch-04/held/132 International Terrestrial Reference System and Frame
- batch-04/held/133 International Terrestrial Reference System and Frame
- batch-04/held/134 International Terrestrial Reference System and Frame
- batch-04/held/135 Seasonal thermal energy storage
- batch-04/held/136 Alder carr
- batch-04/held/137 Alder carr
- batch-04/held/138 Carr
- batch-04/held/139 Carr
- batch-04/held/140 Arc measurement
- batch-04/held/141 Geological hazard
- batch-04/held/142 Wall cloud
- batch-04/held/143 Wall cloud
- batch-04/held/144 Adventive plant
- batch-04/held/145 Adventive plant
- batch-04/held/146 Adventive plant
- batch-04/held/147 Ait
- batch-04/held/148 Ait
- batch-04/held/149 Ait
- batch-04/held/150 Ait
- batch-04/held/151 Ait
- batch-04/held/152 Frontier market
- batch-04/held/153 Garden tourism
- batch-04/held/154 Garden tourism
- batch-04/held/155 Placemaking
- batch-04/held/156 Placemaking
- batch-04/held/157 Placemaking
- batch-04/held/158 Interbasin transfer
- batch-04/held/159 Interbasin transfer
- batch-04/held/160 Nautical tourism
- batch-04/held/161 Nautical tourism
- batch-04/held/162 Radio spectrum pollution
- batch-04/held/163 Strike and dip
- batch-04/held/164 Strike and dip
- batch-04/held/165 Strike and dip
- batch-04/held/166 Megadrought
- batch-04/held/167 Megadrought
- batch-04/held/168 Megadrought
- batch-04/held/169 Megadrought
- batch-04/held/170 Nutation
- batch-04/held/171 Nutation
- batch-04/held/172 Gunter's chain
- batch-04/held/173 Gunter's chain
- batch-04/held/174 Gunter's chain
- batch-04/held/175 Hydrosere
- batch-04/held/176 I = PAT
- batch-04/held/177 I = PAT
- batch-04/held/178 I = PAT
- batch-04/held/179 Boomtown
- batch-04/held/180 Boomtown
- batch-04/held/181 Boomtown
- batch-04/held/182 Boomtown
- batch-04/held/183 Crisis mapping
- batch-04/held/184 Crisis mapping
- batch-04/held/185 Crisis mapping
- batch-04/held/186 Geodimeter
- batch-04/held/187 Geodimeter
- batch-04/held/188 Lixisol
- batch-04/held/189 Lixisol
- batch-04/held/190 Lixisol
- batch-04/held/191 Agrarian system
- batch-04/held/192 Agrarian system
- batch-04/held/193 Agrarian system
- batch-04/held/194 Agrarian system
- batch-04/held/195 Bottom water
- batch-04/held/196 Bottom water
- batch-05/held/0 Fajã
- batch-05/held/1 Fajã
- batch-05/held/2 Fajã
- batch-05/held/3 Hobby farm
- batch-05/held/4 Hobby farm
- batch-05/held/5 Nurse crop
- batch-05/held/6 Nurse crop
- batch-05/held/7 Nurse crop
- batch-05/held/8 Nurse crop
- batch-05/held/9 Nurse crop
- batch-05/held/10 Resource productivity
- batch-05/held/11 Resource productivity
- batch-05/held/12 Resource productivity
- batch-05/held/13 Charter city
- batch-05/held/14 Charter city
- batch-05/held/15 Charter city
- batch-05/held/16 Charter city
- batch-05/held/17 Dematerialization
- batch-05/held/18 Halal tourism
- batch-05/held/19 Halal tourism
- batch-05/held/20 Kosher tourism
- batch-05/held/21 Kosher tourism
- batch-05/held/22 Daily urban system
- batch-05/held/23 Initial point
- batch-05/held/24 Initial point
- batch-05/held/25 Initial point
- batch-05/held/26 Visual hierarchy
- batch-05/held/27 Warm core ring
- batch-05/held/28 Warm core ring
- batch-05/held/29 Warm core ring
- batch-05/held/30 Crest
- batch-05/held/31 Crest
- batch-05/held/32 Crest
- batch-05/held/33 Crest
- batch-05/held/34 Inclusionary zoning
- batch-05/held/35 Map communication model
- batch-05/held/36 Private city
- batch-05/held/37 Private city
- batch-05/held/38 Propagating rift
- batch-05/held/39 Propagating rift
- batch-05/held/40 Volcano tourism
- batch-05/held/41 Volcano tourism
- batch-05/held/42 Referendum
- batch-05/held/43 Apsis
- batch-05/held/44 Apsis
- batch-05/held/45 Cuisine
- batch-05/held/46 Deciduous
- batch-05/held/47 Deciduous
- batch-05/held/48 Deciduous
- batch-05/held/49 Deciduous
- batch-05/held/50 Cloud seeding
- batch-05/held/51 Cloud seeding
- batch-05/held/52 Cloud seeding
- batch-05/held/53 Cloud seeding
- batch-05/held/54 Cloud seeding
- batch-05/held/55 Pillow lava
- batch-05/held/56 Planned community
- batch-05/held/57 NIMBY
- batch-05/held/58 Scoria
- batch-05/held/59 Scoria
- batch-05/held/60 Scoria
- batch-05/held/61 Scoria
- batch-05/held/62 Scoria
- batch-05/held/63 Scoria
- batch-05/held/64 Scoria
- batch-05/held/65 Adventure travel
- batch-05/held/66 Delaunay triangulation
- batch-05/held/67 Pyrheliometer
- batch-05/held/68 Pyrheliometer
- batch-05/held/69 Pyrheliometer
- batch-05/held/70 Hard power
- batch-05/held/71 Hard power
- batch-05/held/72 Hard power
- batch-05/held/73 Lee waves
- batch-05/held/74 Alkalinity
- batch-05/held/75 Alkalinity
- batch-05/held/76 Obduction
- batch-05/held/77 Obduction
- batch-05/held/78 Runaway greenhouse effect
- batch-05/held/79 Runaway greenhouse effect
- batch-05/held/80 Microfiltration
- batch-05/held/81 Microfiltration
- batch-05/held/82 Microfiltration
- batch-05/held/83 Total dissolved solids
- batch-05/held/84 Total dissolved solids
- batch-05/held/85 Total dissolved solids
- batch-05/held/86 Aphanite
- batch-05/held/87 Aphanite
- batch-05/held/88 Aphanite
- batch-05/held/89 Spatial database
- batch-05/held/90 Spatial database
- batch-05/held/91 Sports tourism
- batch-05/held/92 Sports tourism
- batch-05/held/93 Azimuthal equidistant projection
- batch-05/held/94 Azimuthal equidistant projection
- batch-05/held/95 Albers projection
- batch-05/held/96 Albers projection
- batch-05/held/97 Hachure map
- batch-05/held/98 Hachure map
- batch-05/held/99 Hachure map
- batch-05/held/100 Hachure map
- batch-05/held/101 Interplate earthquake
- batch-05/held/102 Interplate earthquake
- batch-05/held/103 Interplate earthquake
- batch-05/held/104 Hyetograph
- batch-05/held/105 Hyetograph
- batch-05/held/106 Flyway
- batch-05/held/107 Flyway
- batch-05/held/108 Resource rent
- batch-05/held/109 Resource rent
- batch-05/held/110 Resource rent
- batch-05/held/111 Tropical Warm Pool
- batch-05/held/112 Oblique Mercator projection
- batch-05/held/113 Oblique Mercator projection
- batch-05/held/114 Reverse osmosis plant
- batch-05/held/115 Reverse osmosis plant
- batch-05/held/116 Reverse osmosis plant
- batch-05/held/117 Backdoor cold front
- batch-05/held/118 Backdoor cold front
- batch-05/held/119 Backdoor cold front
- batch-05/held/120 Backdoor cold front
- batch-05/held/121 Backdoor cold front
- batch-05/held/122 Backdoor cold front
- batch-05/held/123 Block and ash flow
- batch-05/held/124 Block and ash flow
- batch-05/held/125 Block and ash flow
- batch-05/held/126 Block and ash flow
- batch-05/held/127 Lake-effect rain
- batch-05/held/128 Lake-effect rain
- batch-05/held/129 Lake-effect rain
- batch-05/held/130 Lake-effect rain
- batch-05/held/131 Lake-effect rain
- batch-05/held/132 Sag pond
- batch-05/held/133 Sag pond
- batch-05/held/134 Sag pond
- batch-05/held/135 Sag pond
- batch-05/held/136 Scroll plain
- batch-05/held/137 Aerial roof markings
- batch-05/held/138 Aerial roof markings
- batch-05/held/139 Airborne wind energy
- batch-05/held/140 Airborne wind energy
- batch-05/held/141 Albite
- batch-05/held/142 Albite
- batch-05/held/143 Albite
- batch-05/held/144 Albite
- batch-05/held/145 Aleurite
- batch-05/held/146 Aleurite
- batch-05/held/147 Aleurite
- batch-05/held/148 Aleurite
- batch-05/held/149 Aleurite
- batch-05/held/150 All-inclusive resort
- batch-05/held/151 All-inclusive resort
- batch-05/held/152 All-inclusive resort
- batch-05/held/153 Allodial title
- batch-05/held/154 Allodial title
- batch-05/held/155 Alpenglow
- batch-05/held/156 Alpenglow
- batch-05/held/157 Alpenglow
- batch-05/held/158 Alpenglow
- batch-05/held/159 Alpenglow
- batch-05/held/160 Alpenglow
- batch-05/held/161 Ammonia pollution
- batch-05/held/162 Assisted GPS
- batch-05/held/163 Associated petroleum gas
- batch-05/held/164 Astrotourism
- batch-06/held/0 Back-to-back house
- batch-06/held/1 Beer–Lambert law
- batch-06/held/2 Bioconcentration
- batch-06/held/3 Biomass gasification
- batch-06/held/4 Biomass gasification
- batch-06/held/5 Biomass gasification
- batch-06/held/6 Biosand filter
- batch-06/held/7 Biosand filter
- batch-06/held/8 Biosand filter
- batch-06/held/9 Boutique hotel
- batch-06/held/10 Boutique hotel
- batch-06/held/11 Boutique hotel
- batch-06/held/12 Boutique hotel
- batch-06/held/13 Buffalo wallow
- batch-06/held/14 Burgage
- batch-06/held/15 CTD
- batch-06/held/16 CTD
- batch-06/held/17 CTD
- batch-06/held/18 CTD
- batch-06/held/19 Calima
- batch-06/held/20 Calima
- batch-06/held/21 Calorific value
- batch-06/held/22 Calorific value
- batch-06/held/23 Calorific value
- batch-06/held/24 Cellulosic ethanol
- batch-06/held/25 Cellulosic ethanol
- batch-06/held/26 Charrette
- batch-06/held/27 Charrette
- batch-06/held/28 Charrette
- batch-06/held/29 Charrette
- batch-06/held/30 Clarifier
- batch-06/held/31 Clarifier
- batch-06/held/32 Clarifier
- batch-06/held/33 Columnar jointing
- batch-06/held/34 Community separator
- batch-06/held/35 Community separator
- batch-06/held/36 Community separator
- batch-06/held/37 Crocodile cracking
- batch-06/held/38 Crosswind
- batch-06/held/39 Crosswind
- batch-06/held/40 Demolition by neglect
- batch-06/held/41 Distribution center
- batch-06/held/42 Distribution center
- batch-06/held/43 Distribution center
- batch-06/held/44 Distribution center
- batch-06/held/45 District heating
- batch-06/held/46 Diverse economies
- batch-06/held/47 Diverse economies
- batch-06/held/48 Droplet
- batch-06/held/49 Dune migration
- batch-06/held/50 Dune migration
- batch-06/held/51 Dynamic agroforestry
- batch-06/held/52 Dynamic agroforestry
- batch-06/held/53 Dynamic agroforestry
- batch-06/held/54 Dynamic agroforestry
- batch-06/held/55 E-commerce
- batch-06/held/56 Emissions intensity
- batch-06/held/57 Enotourism
- batch-06/held/58 Experiential travel
- batch-06/held/59 Extraterritoriality
- batch-06/held/60 Extraterritoriality
- batch-06/held/61 Extraterritoriality
- batch-06/held/62 Farmer-managed natural regeneration
- batch-06/held/63 Feeder bluff
- batch-06/held/64 Feeder bluff
- batch-06/held/65 Felsite
- batch-06/held/66 Fiber crop
- batch-06/held/67 Food tourism
- batch-06/held/68 Food tourism
- batch-06/held/69 Food tourism
- batch-06/held/70 Food tourism
- batch-06/held/71 Free-market environmentalism
- batch-06/held/72 Free-market environmentalism
- batch-06/held/73 Free-market environmentalism
- batch-06/held/74 Froude number
- batch-06/held/75 Froude number
- batch-06/held/76 GNSS jamming
- batch-06/held/77 GNSS jamming
- batch-06/held/78 Game drive
- batch-06/held/79 Game drive
- batch-06/held/80 Game drive
- batch-06/held/81 Game drive
- batch-06/held/82 Game drive
- batch-06/held/83 Germplasm
- batch-06/held/84 Germplasm
- batch-06/held/85 Germplasm
- batch-06/held/86 Global atmospheric electrical circuit
- batch-06/held/87 Global atmospheric electrical circuit
- batch-06/held/88 Heat map
- batch-06/held/89 Heat map
- batch-06/held/90 Heating degree day
- batch-06/held/91 Heating degree day
- batch-06/held/92 Heating degree day
- batch-06/held/93 Heating degree day
- batch-06/held/94 Heating degree day
- batch-06/held/95 Heirloom plant
- batch-06/held/96 Herfindahl–Hirschman index
- batch-06/held/97 Heterotopia
- batch-06/held/98 Heterotopia
- batch-06/held/99 Hiking
- batch-06/held/100 Holiday home
- batch-06/held/101 Holiday home
- batch-06/held/102 Homeland
- batch-06/held/103 Homeland
- batch-06/held/104 Homeland
- batch-06/held/105 Homestay
- batch-06/held/106 Homestay
- batch-06/held/107 Hotine oblique Mercator projection
- batch-06/held/108 Hotine oblique Mercator projection
- batch-06/held/109 Hotine oblique Mercator projection
- batch-06/held/110 Hydraulic mining
- batch-06/held/111 Indigenous planning
- batch-06/held/112 Industrial tourism
- batch-06/held/113 Industrial tourism
- batch-06/held/114 Industrial tourism
- batch-06/held/115 Infill development
- batch-06/held/116 Intermodal freight transport
- batch-06/held/117 Join count statistic
- batch-06/held/118 Just-in-time manufacturing
- batch-06/held/119 Just-in-time manufacturing
- batch-06/held/120 Karst window
- batch-06/held/121 Labor-intensive
- batch-06/held/122 Labor-intensive
- batch-06/held/123 Labor-intensive
- batch-06/held/124 Labor-intensive
- batch-06/held/125 Land grant
- batch-06/held/126 Leisure
- batch-06/held/127 Lift irrigation
- batch-06/held/128 Low-tide elevation
- batch-06/held/129 MICE tourism
- batch-06/held/130 MICE tourism
- batch-06/held/131 MICE tourism
- batch-06/held/132 MICE tourism
- batch-06/held/133 MIRAB
- batch-06/held/134 Matrix
- batch-06/held/135 Metropolitan agriculture
- batch-06/held/136 Metropolitan agriculture
- batch-06/held/137 Min–max normalization
- batch-06/held/138 Min–max normalization
- batch-06/held/139 Nansen bottle
- batch-06/held/140 Nansen bottle
- batch-06/held/141 Nansen bottle
- batch-06/held/142 Nansen bottle
- batch-06/held/143 Navigation Technology Satellite
- batch-06/held/144 Navigation Technology Satellite
- batch-06/held/145 Noise
- batch-06/held/146 Noise
- batch-06/held/147 Non-ferrous metals
- batch-06/held/148 Non-ferrous metals
- batch-06/held/149 Non-ferrous metals
- batch-06/held/150 Non-ferrous metals
- batch-06/held/151 Octant projection
- batch-06/held/152 Octant projection
- batch-06/held/153 Octant projection
- batch-06/held/154 Octant projection
- batch-06/held/155 Oil palm
- batch-06/held/156 Oil palm
- batch-06/held/157 Ombrotrophic
- batch-06/held/158 Ombrotrophic
- batch-06/held/159 Ombrotrophic
- batch-06/held/160 Ontology
- batch-06/held/161 Ontology
- batch-07/held/0 Parhelia
- batch-07/held/1 Patina
- batch-07/held/2 Patina
- batch-07/held/3 Patina
- batch-07/held/4 Patina
- batch-07/held/5 Personal rapid transit
- batch-07/held/6 Piazza
- batch-07/held/7 Pictorial maps
- batch-07/held/8 Pictorial maps
- batch-07/held/9 Population cycle
- batch-07/held/10 Population cycle
- batch-07/held/11 Population cycle
- batch-07/held/12 Radioactive waste
- batch-07/held/13 Schmidt hammer
- batch-07/held/14 Sea loch
- batch-07/held/15 Shapefile
- batch-07/held/16 Shapefile
- batch-07/held/17 Shapefile
- batch-07/held/18 Shapefile
- batch-07/held/19 Shapefile
- batch-07/held/20 Size–frequency distribution
- batch-07/held/21 Size–frequency distribution
- batch-07/held/22 Solar Radiation Management
- batch-07/held/23 State-building
- batch-07/held/24 Surface energy
- batch-07/held/25 Surface energy
- batch-07/held/26 Surface energy
- batch-07/held/27 Thaw lake
- batch-07/held/28 Theme park
- batch-07/held/29 Timeshare
- batch-07/held/30 Timeshare
- batch-07/held/31 Transmissivity
- batch-07/held/32 Transmissivity
- batch-07/held/33 Two-line element set
- batch-07/held/34 Unitary urbanism
- batch-07/held/35 Unitary urbanism
- batch-07/held/36 Vog
- batch-07/held/37 Western disturbance
- batch-07/held/38 Western disturbance
- batch-07/held/39 Wet-bulb globe temperature
- batch-07/held/40 Wet-bulb globe temperature
- batch-07/held/41 Wide-area motion imagery
- batch-07/held/42 Woonerf
- batch-07/held/43 Zircon

## Concept placements

Targets retain their existing parent. Claim counts are totals on the target, repeated for duplicates. Fallback marks missing membership. A heading with the same name remains separate.

| Batch | Proposal | Label | Target | Parent | Claims | Review |
|---|---|---|---|---|---:|---|
| gapfill-01 | TGN-3424dc8de5 | Deforestation | TGN-3424dc8de5 | G000048 Integrated geography | 4 |  |
| gapfill-01 | TGN-b948777ea6 | Land degradation | TGN-b948777ea6 | G000048 Integrated geography | 5 |  |
| gapfill-01 | TGN-929889d4c7 | Tourist carrying capacity | TGN-929889d4c7 | G000046 Tourism geography | 1 |  |
| gapfill-01 | TGN-f28543989c | Greenhouse effect | TGN-f28543989c | G000028 Climatology | 3 |  |
| gapfill-01 | TGN-4a7c76e2ea | Albedo | TGN-4a7c76e2ea | G000028 Climatology | 5 |  |
| gapfill-01 | TGN-6444ec9b5f | Drainage basin | TGN-6444ec9b5f | G000030 Hydrology | 5 |  |
| gapfill-01 | TGN-ffd10af16a | Ecosystem services | TGN-ffd10af16a | G000032 Biogeography | 4 |  |
| gapfill-01 | TGN-fb279a2c4b | Ice-albedo feedback | TGN-fb279a2c4b | G000028 Climatology | 5 |  |
| gapfill-01 | TGN-a593c85724 | Urban sustainability | TGN-a593c85724 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-ff0996c8ff | Globalisation | TGN-ff0996c8ff | G000038 Human geography | 4 |  |
| gapfill-01 | TGN-fca6fcda8e | Irrigation | TGN-fca6fcda8e | G000045 Agricultural geography | 4 |  |
| gapfill-01 | TGN-faed7dda72 | Sustainable transport | TGN-faed7dda72 | G000044 Development | 3 |  |
| gapfill-01 | TGN-0893e49e03 | Transboundary water resources | TGN-0893e49e03 | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-82004a7c4e | Aridity index | TGN-82004a7c4e | G000028 Climatology | 4 |  |
| gapfill-01 | TGN-4295bdeb08 | Climate-smart agriculture | TGN-4295bdeb08 | G000045 Agricultural geography | 4 |  |
| gapfill-01 | TGN-7489c908f4 | Environmental impact of transport | TGN-7489c908f4 | G000048 Integrated geography | 5 |  |
| gapfill-01 | TGN-ae6d1bf617 | Fossil fuel | TGN-ae6d1bf617 | G000034 Geology | 1 |  |
| gapfill-01 | TGN-45e7d66d98 | Hydroelectric power | TGN-45e7d66d98 | G000041 Economic geography | 3 |  |
| gapfill-01 | TGN-f63e0e30e8 | River erosion and deposition | TGN-f63e0e30e8 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-63beac70db | Soil salinization | TGN-63beac70db | G000033 Soil geography | 7 |  |
| gapfill-01 | TGN-b17591697b | Undernourishment | TGN-b17591697b | G000044 Development | 5 |  |
| gapfill-01 | TGN-a4986fae8b | Climate change adaptation | TGN-a4986fae8b | G000028 Climatology | 5 |  |
| gapfill-01 | TGN-4b97af62b0 | Climatograph | TGN-4b97af62b0 | G000028 Climatology | 8 |  |
| gapfill-01 | TGN-9172c43320 | Disaster risk reduction | TGN-9172c43320 | G000048 Integrated geography | 3 |  |
| gapfill-01 | TGN-22de62569b | Ecotourism | TGN-22de62569b | G000046 Tourism geography | 1 |  |
| gapfill-01 | TGN-95f7cb1c09 | Global atmospheric circulation | TGN-95f7cb1c09 | G000028 Climatology | 3 |  |
| gapfill-01 | TGN-143b8e7a99 | Green infrastructure | TGN-143b8e7a99 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-d44e109a78 | Greenhouse gas | TGN-d44e109a78 | G000028 Climatology | 5 |  |
| gapfill-01 | TGN-dfd4b7e55d | Impervious surface | TGN-dfd4b7e55d | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-c5567f8b0b | International trade | TGN-c5567f8b0b | G000041 Economic geography | 2 |  |
| gapfill-01 | TGN-7cb985b03d | Longshore drift | TGN-7cb985b03d | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-4ab65d6a20 | Prevailing winds | TGN-4ab65d6a20 | G000029 Meteorology | 4 |  |
| gapfill-01 | TGN-33e2b8b4d8 | Water security | TGN-33e2b8b4d8 | G000030 Hydrology | 4 |  |
| gapfill-01 | TGN-609b3ce066 | Water-sensitive urban design | TGN-609b3ce066 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-fc24ae3b89 | Wildfire | TGN-fc24ae3b89 | G000027 Physical geography | 4 |  |
| gapfill-01 | TGN-912b56f8f4 | Coral reef | TGN-912b56f8f4 | G000032 Biogeography | 3 |  |
| gapfill-01 | TGN-4654e4e019 | Energy conservation | TGN-4654e4e019 | G000044 Development | 4 |  |
| gapfill-01 | TGN-0d7086fb6a | Freight transport | TGN-0d7086fb6a | G000041 Economic geography | 4 |  |
| gapfill-01 | TGN-e75d7c1e19 | Intensive and extensive farming | TGN-e75d7c1e19 | G000045 Agricultural geography | 4 |  |
| gapfill-01 | TGN-dbba758b4e | Least developed countries | TGN-dbba758b4e | G000044 Development | 3 |  |
| gapfill-01 | TGN-c0d20c99d4 | Overgrazing | TGN-c0d20c99d4 | G000045 Agricultural geography | 4 |  |
| gapfill-01 | TGN-d78e27f00f | Population growth | TGN-d78e27f00f | G000039 Population | 4 |  |
| gapfill-01 | TGN-52a45908a0 | Positive feedback | TGN-52a45908a0 | G000067 Core concepts | 1 |  |
| gapfill-01 | TGN-4830d784cb | Precision agriculture | TGN-4830d784cb | G000045 Agricultural geography | 3 |  |
| gapfill-01 | TGN-98ea33d3c7 | Sea level rise | TGN-98ea33d3c7 | G000031 Oceanography | 4 |  |
| gapfill-01 | TGN-1aaf31ac54 | Smart city | TGN-1aaf31ac54 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-8fe1dabe75 | Soil erosion | TGN-8fe1dabe75 | G000033 Soil geography | 5 |  |
| gapfill-01 | TGN-2ffb1796af | Spatial inequality | TGN-2ffb1796af | G000041 Economic geography | 4 |  |
| gapfill-01 | TGN-b478d7aea7 | Transport network | TGN-b478d7aea7 | G000067 Core concepts | 3 |  |
| gapfill-01 | TGN-d3204ac089 | Urbanisation | TGN-d3204ac089 | G000042 Urban geography | 3 |  |
| gapfill-01 | TGN-a7a6cbbb5d | Water withdrawal | TGN-a7a6cbbb5d | G000030 Hydrology | 7 |  |
| gapfill-01 | TGN-780b9afe3a | Wind power | TGN-780b9afe3a | G000027 Physical geography | 2 |  |
| gapfill-01 | TGN-d5a6726d8c | Agricultural systems | TGN-d5a6726d8c | G000045 Agricultural geography | 5 |  heading NAV-agr-systems |
| gapfill-01 | TGN-d775a3b0ed | Atoll | TGN-d775a3b0ed | G000001 Geomorphology | 3 |  |
| gapfill-01 | TGN-911fbb6533 | Beach | TGN-911fbb6533 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-9a7a48b82d | Climate change mitigation | TGN-9a7a48b82d | G000028 Climatology | 3 |  |
| gapfill-01 | TGN-47f7e1d182 | Climate model projection | TGN-47f7e1d182 | G000028 Climatology | 4 |  |
| gapfill-01 | TGN-cfc3115db7 | Earth flow | TGN-cfc3115db7 | G000001 Geomorphology | 5 |  |
| gapfill-01 | TGN-87daf102c6 | Hjulström curve | TGN-87daf102c6 | G000001 Geomorphology | 1 |  |
| gapfill-01 | TGN-0e137e53d9 | Marine pollution | TGN-0e137e53d9 | G000031 Oceanography | 3 |  |
| gapfill-01 | TGN-c8a997a48d | Mass movement | TGN-c8a997a48d | G000001 Geomorphology | 8 |  |
| gapfill-01 | TGN-51db24c633 | Plate tectonics | TGN-51db24c633 | G000034 Geology | 5 |  |
| gapfill-01 | TGN-3ae5b29fdc | Protected area | TGN-3ae5b29fdc | G000032 Biogeography | 4 |  |
| gapfill-01 | TGN-5e501ddfe7 | Sediment budget | TGN-5e501ddfe7 | G000001 Geomorphology | 7 |  |
| gapfill-01 | TGN-d069089418 | Transnational corporation | TGN-d069089418 | G000041 Economic geography | 4 |  |
| gapfill-01 | TGN-a19feedf2e | Water scarcity | TGN-a19feedf2e | G000030 Hydrology | 4 |  |
| gapfill-01 | TGN-da3713c1cc | cultural geography and regional identities | G000040 | G000038 Human geography | 3 |  |
| gapfill-01 | TGN-0dea2a68c5 | development geography and spatial inequality | TGN-0dea2a68c5 | G000044 Development | 5 |  |
| gapfill-01 | TGN-7c5a732c29 | economic geography and globalization | G000041 | G000038 Human geography | 3 |  |
| gapfill-01 | TGN-bc78bdfb0f | environmental geography and sustainable development | TGN-bc78bdfb0f | G000044 Development | 3 |  |
| gapfill-01 | TGN-93b5843a51 | landforms, landscapes and land use | TGN-93b5843a51 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-f2efe842c3 | tourism and tourism management | - | held | 0 |  |
| gapfill-01 | TGN-67f4985450 | urban geography, urban renewal and urban planning | TGN-67f4985450 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-5510f69056 | Central business district | TGN-5510f69056 | G000042 Urban geography | 5 |  |
| gapfill-01 | TGN-6607b5d097 | Chemical weathering | TGN-6607b5d097 | G000001 Geomorphology | 5 |  |
| gapfill-01 | TGN-45e2936fd0 | Coral bleaching | TGN-45e2936fd0 | G000031 Oceanography | 4 |  |
| gapfill-01 | TGN-3a0172e1cb | Desalination | TGN-3a0172e1cb | G000030 Hydrology | 5 |  |
| gapfill-01 | TGN-225c88a863 | Drought | TGN-225c88a863 | G000028 Climatology | 4 |  |
| gapfill-01 | TGN-3c7e11497e | Economic growth | TGN-3c7e11497e | G000041 Economic geography | 3 |  |
| gapfill-01 | TGN-bc5ed567b3 | Glacier mass balance | TGN-bc5ed567b3 | G000027 Physical geography | 3 |  |
| gapfill-01 | TGN-0395bab3a5 | Ice sheet | TGN-0395bab3a5 | G000027 Physical geography | 4 |  |
| gapfill-01 | TGN-7afcdb1349 | Jet stream | TGN-7afcdb1349 | G000029 Meteorology | 3 |  |
| gapfill-01 | TGN-aa201c78fe | Land use | TGN-aa201c78fe | G000038 Human geography | 3 |  |
| gapfill-01 | TGN-f97663a836 | Modal split | TGN-f97663a836 | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-20539421d9 | Ocean current | TGN-20539421d9 | G000031 Oceanography | 4 |  |
| gapfill-01 | TGN-3337bb2ff5 | Ocean gyre | TGN-3337bb2ff5 | G000031 Oceanography | 4 |  |
| gapfill-01 | TGN-bb42657c89 | Permafrost | TGN-bb42657c89 | G000033 Soil geography | 4 |  |
| gapfill-01 | TGN-1ee1755d73 | Push and pull factors in migration | TGN-1ee1755d73 | G000039 Population | 3 |  |
| gapfill-01 | TGN-9579973461 | Sea cliff | TGN-9579973461 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-67bbd0f760 | Settling velocity | TGN-67bbd0f760 | G000027 Physical geography | 4 |  |
| gapfill-01 | TGN-142624f639 | Soil compaction | TGN-142624f639 | G000033 Soil geography | 5 |  |
| gapfill-01 | TGN-3f65faddc3 | Solifluction | TGN-3f65faddc3 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-5934a1adc6 | Tidal range | TGN-5934a1adc6 | G000031 Oceanography | 3 |  |
| gapfill-01 | TGN-48591bc083 | Tide | TGN-48591bc083 | G000031 Oceanography | 3 |  |
| gapfill-01 | TGN-bdb788fb97 | Time-space compression | TGN-bdb788fb97 | G000038 Human geography | 10 |  |
| gapfill-01 | TGN-a827a130cb | Urban tourism | TGN-a827a130cb | G000046 Tourism geography | 4 |  |
| gapfill-01 | TGN-0ac367a894 | Agglomeration economies | TGN-0ac367a894 | G000041 Economic geography | 4 |  |
| gapfill-01 | TGN-1efd3e2801 | Aquaculture | TGN-1efd3e2801 | G000045 Agricultural geography | 5 |  |
| gapfill-01 | TGN-b7b33d823b | Avalanche | TGN-b7b33d823b | G000027 Physical geography | 2 |  |
| gapfill-01 | TGN-3bc3182b16 | Barrier reef | TGN-3bc3182b16 | G000001 Geomorphology | 3 |  |
| gapfill-01 | TGN-d5c92d8c97 | Bioplastic | TGN-d5c92d8c97 | G000048 Integrated geography | 4 |  |
| gapfill-01 | TGN-8cc347d09b | Boserup theory | TGN-8cc347d09b | G000045 Agricultural geography | 4 |  |
| gapfill-01 | TGN-2989d736a8 | Braided river | TGN-2989d736a8 | G000001 Geomorphology | 1 |  |
| gapfill-01 | TGN-3687b216f2 | Carbon footprint | TGN-3687b216f2 | G000028 Climatology | 3 |  |
| gapfill-01 | TGN-717a2be479 | Coastal ecosystems | TGN-717a2be479 | G000032 Biogeography | 5 |  |
| gapfill-01 | TGN-41cebf2fba | Condensation trail | TGN-41cebf2fba | G000029 Meteorology | 1 |  |
| gapfill-01 | TGN-1e34286fcc | Cruise tourism | TGN-1e34286fcc | G000046 Tourism geography | 4 |  |
| gapfill-01 | TGN-a2715a1643 | Demographic transition model | TGN-a2715a1643 | G000039 Population | 4 |  |
| gapfill-01 | TGN-302d09da33 | Dependency ratio | TGN-302d09da33 | G000039 Population | 1 |  |
| gapfill-01 | TGN-24d01ec79b | Digital divide | TGN-24d01ec79b | G000038 Human geography | 5 |  |
| gapfill-01 | TGN-0a2e23a305 | Electric vehicle | TGN-0a2e23a305 | TGN-c10d76c9a4 Transport | 3 | fallback reviewed |
| gapfill-01 | TGN-b537460cea | Endorheic basin | TGN-b537460cea | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-3c247ff07c | Eutrophication | TGN-3c247ff07c | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-35c801dc77 | Fringing reef | TGN-35c801dc77 | G000031 Oceanography | 2 |  |
| gapfill-01 | TGN-c1cc9c1715 | Global warming potential | TGN-c1cc9c1715 | G000028 Climatology | 4 |  |
| gapfill-01 | TGN-c42a2fdd1a | Green Revolution | TGN-c42a2fdd1a | G000045 Agricultural geography | 3 |  |
| gapfill-01 | TGN-653e1269f3 | Hydrograph | TGN-653e1269f3 | G000030 Hydrology | 4 |  |
| gapfill-01 | TGN-56e6c8b8b0 | Ice cap | TGN-56e6c8b8b0 | G000027 Physical geography | 4 |  |
| gapfill-01 | TGN-f7f9bad7ba | Infectious disease | TGN-f7f9bad7ba | G000039 Population | 3 |  |
| gapfill-01 | TGN-b80ba2b934 | Irregular migration | TGN-b80ba2b934 | G000038 Human geography | 3 |  |
| gapfill-01 | TGN-24ebe978ab | Lagoon | TGN-24ebe978ab | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-b6d9c3032d | Land subsidence | TGN-b6d9c3032d | G000001 Geomorphology | 5 |  |
| gapfill-01 | TGN-3c71f3bd05 | Laterite | TGN-3c71f3bd05 | G000033 Soil geography | 3 |  |
| gapfill-01 | TGN-8c78761b55 | Malthusian theory of population | TGN-8c78761b55 | G000039 Population | 3 |  |
| gapfill-01 | TGN-8628b4fee9 | McKelvey diagram | TGN-8628b4fee9 | G000034 Geology | 4 |  |
| gapfill-01 | TGN-d2152e2656 | Megacity | TGN-d2152e2656 | G000042 Urban geography | 3 |  |
| gapfill-01 | TGN-faabcf8b4b | Mining | TGN-faabcf8b4b | G000034 Geology | 3 |  |
| gapfill-01 | TGN-6c7fbf4c81 | Natural resource rent | TGN-6c7fbf4c81 | G000041 Economic geography | 3 |  |
| gapfill-01 | TGN-06ad801b66 | Periglacial environment | TGN-06ad801b66 | G000001 Geomorphology | 2 |  |
| gapfill-01 | TGN-afb3f2e702 | Pluvial flood | TGN-afb3f2e702 | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-dc0c9996a4 | Resource curse | TGN-dc0c9996a4 | G000044 Development | 4 |  |
| gapfill-01 | TGN-79ffdc139b | Sea ice | TGN-79ffdc139b | G000031 Oceanography | 4 |  |
| gapfill-01 | TGN-6dbe81a5a3 | Ski resort | TGN-6dbe81a5a3 | G000046 Tourism geography | 4 |  |
| gapfill-01 | TGN-5759230f89 | Sustainable drainage system | TGN-5759230f89 | G000042 Urban geography | 3 |  |
| gapfill-01 | TGN-dab388f9fe | Tropical rainforest | TGN-dab388f9fe | G000032 Biogeography | 2 |  |
| gapfill-01 | TGN-13ca455f4b | Urban land use | TGN-13ca455f4b | G000042 Urban geography | 4 |  |
| gapfill-01 | TGN-03c0217ade | Water stress | TGN-03c0217ade | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-ce5fc437b6 | Biocapacity | TGN-ce5fc437b6 | G000067 Core concepts | 4 |  |
| gapfill-01 | TGN-5bca6756fa | Biological weathering | TGN-5bca6756fa | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-6976df7b96 | Catchment management | TGN-6976df7b96 | G000048 Integrated geography | 8 |  |
| gapfill-01 | TGN-e92ea4449b | Colonialism | TGN-e92ea4449b | G000043 Political geography | 4 |  |
| gapfill-01 | TGN-2932e852b6 | Cultural heritage | TGN-2932e852b6 | G000040 Cultural geography | 3 |  |
| gapfill-01 | TGN-2c333ee207 | Deindustrialisation | TGN-2c333ee207 | G000041 Economic geography | 3 |  |
| gapfill-01 | TGN-af1f4e4712 | Dependency theory | TGN-af1f4e4712 | G000044 Development | 6 |  |
| gapfill-01 | TGN-deb5c9d46c | Ecological footprint | TGN-deb5c9d46c | G000048 Integrated geography | 3 |  |
| gapfill-01 | TGN-bd2f6b2e23 | Ecological overshoot | TGN-bd2f6b2e23 | G000067 Core concepts | 2 |  |
| gapfill-01 | TGN-2a9a931b48 | Economic recession | TGN-2a9a931b48 | G000041 Economic geography | 4 |  |
| gapfill-01 | TGN-2494a2c4d0 | Environmental lapse rate | TGN-2494a2c4d0 | G000029 Meteorology | 4 |  |
| gapfill-01 | TGN-88b2cbe456 | Epidemic | TGN-88b2cbe456 | G000039 Population | 2 |  |
| gapfill-01 | TGN-e20a7e91af | Epidemiological transition | TGN-e20a7e91af | G000039 Population | 4 |  |
| gapfill-01 | TGN-ccaf0032df | Family planning | TGN-ccaf0032df | G000039 Population | 3 |  |
| gapfill-01 | TGN-502f7fee1e | Food waste | TGN-502f7fee1e | G000038 Human geography | 4 |  |
| gapfill-01 | TGN-661039f112 | Frost shattering | TGN-661039f112 | G000001 Geomorphology | 3 |  |
| gapfill-01 | TGN-40aaf71ed0 | Glocalisation | TGN-40aaf71ed0 | G000038 Human geography | 5 |  |
| gapfill-01 | TGN-79cfb2c15e | Hotspot (geology) | TGN-79cfb2c15e | G000034 Geology | 5 |  |
| gapfill-01 | TGN-5db7d98820 | Hydraulic fracturing | TGN-5db7d98820 | G000034 Geology | 8 |  |
| gapfill-01 | TGN-3f54e823b1 | Indigenous peoples | TGN-3f54e823b1 | G000040 Cultural geography | 2 |  |
| gapfill-01 | TGN-a5f807a645 | Isohyet | TGN-a5f807a645 | G000028 Climatology | 2 |  |
| gapfill-01 | TGN-eafcc8ba53 | Katabatic wind | TGN-eafcc8ba53 | G000029 Meteorology | 2 |  |
| gapfill-01 | TGN-7c5c592ba1 | Lake | TGN-7c5c592ba1 | G000030 Hydrology | 3 |  |
| gapfill-01 | TGN-23c3930715 | Land reclamation | TGN-23c3930715 | G000001 Geomorphology | 3 |  |
| gapfill-01 | TGN-a59a3daf30 | Language endangerment | TGN-a59a3daf30 | G000040 Cultural geography | 5 |  |
| gapfill-01 | TGN-bd120a908e | Malaria | TGN-bd120a908e | TGN-627be60c9b Health geography | 5 | fallback reviewed |
| gapfill-01 | TGN-00b3d2ceb6 | Mangrove forest | TGN-00b3d2ceb6 | G000032 Biogeography | 5 |  |
| gapfill-01 | TGN-7ee7559812 | Mechanical weathering | TGN-7ee7559812 | G000001 Geomorphology | 4 |  |
| gapfill-01 | TGN-57d10b9a10 | Millennium Development Goals | TGN-57d10b9a10 | G000044 Development | 4 |  |
| gapfill-01 | TGN-6b70408abe | Nature conservation | TGN-6b70408abe | G000067 Core concepts | 5 |  |
| gapfill-01 | TGN-f42e06c597 | Neap tide | TGN-f42e06c597 | G000031 Oceanography | 1 |  |
| gapfill-01 | TGN-710922800c | Non-communicable disease | TGN-710922800c | TGN-627be60c9b Health geography | 4 | fallback reviewed |
| gapfill-01 | TGN-46f98b531f | Ocean acidification | TGN-46f98b531f | G000031 Oceanography | 3 |  |
| gapfill-01 | TGN-0f52afc077 | Ocean salinity | TGN-0f52afc077 | G000031 Oceanography | 2 |  |
| gapfill-01 | TGN-04911d126b | Paralympic Games | TGN-04911d126b | G000040 Cultural geography | 1 | fallback reviewed |
| gapfill-01 | TGN-1c979c408a | Population pyramid | TGN-1c979c408a | G000039 Population | 3 |  |
| gapfill-01 | TGN-c3d9fd0e30 | Poverty cycle | TGN-c3d9fd0e30 | G000044 Development | 4 |  |
| gapfill-01 | TGN-e8beaa91ec | Reforestation | TGN-e8beaa91ec | G000343 Sustainable forest management | 3 | fallback reviewed |
| gapfill-01 | TGN-65b1690631 | Rural-urban migration | TGN-65b1690631 | G000038 Human geography | 2 |  |
| gapfill-01 | TGN-a569280b3b | Seismic wave | TGN-a569280b3b | G000034 Geology | 3 |  |
| gapfill-01 | TGN-c80a23b24b | Seismometer | TGN-c80a23b24b | G000054 Geographical techniques | 3 |  |
| gapfill-01 | TGN-420a99b600 | Shale gas | TGN-420a99b600 | G000034 Geology | 3 |  |
| gapfill-01 | TGN-bc74a3c800 | Sharing economy | TGN-bc74a3c800 | G000041 Economic geography | 2 |  |
| gapfill-01 | TGN-9d66d77d2d | Shield volcano | TGN-9d66d77d2d | G000034 Geology | 4 |  |
| gapfill-01 | TGN-8a669487be | Snow line | TGN-8a669487be | G000028 Climatology | 5 |  |
| gapfill-01 | TGN-344d36ff93 | Soil creep | TGN-344d36ff93 | G000001 Geomorphology | 9 |  |
| gapfill-01 | TGN-dd4f356c22 | Soil functions | TGN-dd4f356c22 | G000033 Soil geography | 3 |  |
| gapfill-01 | TGN-0175dad0e3 | Soil liquefaction | TGN-0175dad0e3 | G000033 Soil geography | 4 |  |
| gapfill-01 | TGN-a7750ed355 | Spring tide | TGN-a7750ed355 | G000031 Oceanography | 3 |  |
| gapfill-01 | TGN-3398606f4d | Stratovolcano | TGN-3398606f4d | G000034 Geology | 6 |  |
| gapfill-01 | TGN-dc74574e57 | Tidal barrage | TGN-dc74574e57 | G000030 Hydrology | 4 |  |
| gapfill-01 | TGN-78ea70509c | Tidal force | TGN-78ea70509c | G000027 Physical geography | 5 |  |
| gapfill-01 | TGN-53540c24d7 | Tidal power | TGN-53540c24d7 | G000027 Physical geography | 1 |  |
| gapfill-01 | TGN-5616ca21d4 | Urban morphology | TGN-5616ca21d4 | G000042 Urban geography | 3 |  |
| gapfill-01 | TGN-e73c432ffe | Valley glacier | TGN-e73c432ffe | G000027 Physical geography | 4 |  |
| gapfill-01 | TGN-9b6bbcf3a4 | Vernacular architecture | TGN-9b6bbcf3a4 | G000040 Cultural geography | 2 |  |
| gapfill-01 | TGN-5cb33577da | Volcanic aerosol | TGN-5cb33577da | G000028 Climatology | 3 |  |
| gapfill-01 | TGN-191fd88d8f | Volcanic eruption forecasting | TGN-191fd88d8f | G000034 Geology | 3 |  |
| gapfill-01 | TGN-ed6d1e6fda | Water insecurity | TGN-ed6d1e6fda | G000030 Hydrology | 4 |  |
| gapfill-01 | TGN-6aab79f596 | Weather forecasting | TGN-6aab79f596 | G000029 Meteorology | 3 |  |
| gapfill-01 | TGN-81fc571e13 | Zoonotic disease | TGN-81fc571e13 | G000038 Human geography | 5 |  |
| core-concepts-01 | TGN-9274746c0e | Demographic transition | TGN-9274746c0e | G000039 Population | 3 |  |
| core-concepts-01 | TGN-2d60549043 | Meander | TGN-2d60549043 | G000001 Geomorphology | 3 |  |
| core-concepts-01 | TGN-4c3621649a | Malthusianism | TGN-8c78761b55 | G000039 Population | 3 |  |
| core-concepts-01 | TGN-855b89766b | Deposition (geology) | TGN-855b89766b | G000001 Geomorphology | 3 |  |
| core-concepts-01 | TGN-ed76c2b5fc | Slum | TGN-ed76c2b5fc | NAV-urb-issues Urban functions and problems | 3 |  |
| core-concepts-01 | TGN-de5f831f01 | Lapse rate | TGN-de5f831f01 | G000029 Meteorology | 3 |  |
| core-concepts-01 | TGN-135568fe89 | Climograph | TGN-4b97af62b0 | G000028 Climatology | 8 |  |
| core-concepts-01 | TGN-9f12cdfc54 | Ecosystem | TGN-9f12cdfc54 | G000032 Biogeography | 5 |  |
| core-concepts-01 | TGN-e7e950e5d3 | Estuary | TGN-e7e950e5d3 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| core-concepts-01 | TGN-8ea2c5b5f2 | Volcano | TGN-8ea2c5b5f2 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| core-concepts-01 | TGN-485786017d | Climate | TGN-485786017d | G000028 Climatology | 3 |  |
| core-concepts-01 | TGN-ab478f3efc | Map | TGN-ab478f3efc | G000055 Cartography | 3 |  |
| core-concepts-01 | TGN-ee8943744c | Continental shelf | TGN-ee8943744c | G000031 Oceanography | 1 |  |
| core-concepts-01 | TGN-28e4244141 | Sustainable development | - | held | 0 |  |
| core-concepts-01 | TGN-77d0a4b78e | Meridian (geography) | TGN-77d0a4b78e | G000055 Cartography | 4 |  |
| core-concepts-01 | TGN-5c43282756 | Wetland | TGN-5c43282756 | G000030 Hydrology | 3 |  |
| core-concepts-01 | TGN-d219c68101 | Location | TGN-d219c68101 | G000067 Core concepts | 4 |  |
| core-concepts-01 | TGN-fb54995d6e | Environmental determinism | TGN-fb54995d6e | NAV-int-thought History of geographic thought | 1 |  |
| core-concepts-01 | TGN-a0c8e71d6b | Digital elevation model | TGN-a0c8e71d6b | G000056 GIS | 4 |  |
| core-concepts-01 | TGN-6f9f011c5d | Longitude | TGN-6f9f011c5d | G000055 Cartography | 1 |  |
| core-concepts-01 | TGN-60d5e73a36 | Precipitation | TGN-60d5e73a36 | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| core-concepts-01 | TGN-5f3a833d60 | Ozone depletion | TGN-5f3a833d60 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| core-concepts-01 | TGN-6282076ab8 | Map projection | TGN-6282076ab8 | G000055 Cartography | 4 |  |
| core-concepts-01 | TGN-44da9dfb99 | Prime meridian | TGN-44da9dfb99 | G000067 Core concepts | 2 |  |
| core-concepts-01 | TGN-bf09bab59c | Horst (geology) | TGN-bf09bab59c | G000001 Geomorphology | 3 |  |
| core-concepts-01 | TGN-a514da1094 | Elevation | TGN-a514da1094 | G000001 Geomorphology | 2 |  |
| core-concepts-01 | TGN-28511eb60e | Central place theory | TGN-28511eb60e | NAV-urb-systems Urban hierarchy and systems | 3 |  |
| core-concepts-01 | TGN-de019a901d | River | TGN-de019a901d | G000030 Hydrology | 1 |  |
| core-concepts-01 | TGN-8d1cd3f01b | Agriculture | TGN-8d1cd3f01b | G000045 Agricultural geography | 3 |  |
| core-concepts-01 | TGN-ced3905ec8 | Latitude | TGN-ced3905ec8 | G000067 Core concepts | 5 |  |
| core-concepts-01 | TGN-34118050b2 | Plain | TGN-34118050b2 | G000001 Geomorphology | 4 |  |
| core-concepts-01 | TGN-686569edfe | Ice age | TGN-686569edfe | G000028 Climatology | 3 |  |
| core-concepts-01 | TGN-b9a3fb9ac6 | Lava | TGN-b9a3fb9ac6 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| core-concepts-01 | TGN-3548c92508 | Magma | TGN-3548c92508 | G000034 Geology | 4 |  |
| core-concepts-01 | TGN-7cb20ee153 | Coast | TGN-7cb20ee153 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| core-concepts-01 | TGN-b954c39290 | Developing country | TGN-b954c39290 | NAV-dev-indicators Development indicators and country groups | 5 |  |
| core-concepts-01 | TGN-45c3617858 | Geopolitics | TGN-45c3617858 | G000043 Political geography | 3 |  |
| core-concepts-01 | TGN-c0fc920e7d | Caldera | TGN-c0fc920e7d | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| core-concepts-01 | TGN-7dc4bea618 | Landscape | TGN-7dc4bea618 | G000048 Integrated geography | 4 |  |
| core-concepts-01 | TGN-db2e4b7a8b | Karst | TGN-db2e4b7a8b | NAV-geo-landforms Landforms and landscapes | 3 |  |
| core-concepts-01 | TGN-9d5daffa07 | Fault (geology) | TGN-9d5daffa07 | G000034 Geology | 3 |  |
| core-concepts-01 | TGN-30619ac54c | Subduction | TGN-30619ac54c | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| core-concepts-01 | TGN-82d6b190e8 | Orogeny | TGN-82d6b190e8 | G000034 Geology | 4 |  |
| core-concepts-01 | TGN-7656d1a17f | Island arc | TGN-7656d1a17f | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| core-concepts-01 | TGN-1d9fa56700 | Carrying capacity | TGN-1d9fa56700 | G000039 Population | 1 |  |
| core-concepts-01 | TGN-2ef7adb24b | Mass wasting | TGN-c8a997a48d | G000001 Geomorphology | 8 |  |
| core-concepts-01 | TGN-4271627f4f | City | TGN-4271627f4f | NAV-urb-systems Urban hierarchy and systems | 4 |  |
| core-concepts-01 | TGN-c61755a1ee | Mountain | TGN-c61755a1ee | G000001 Geomorphology | 2 |  |
| core-concepts-01 | TGN-95fba34442 | Valley | TGN-95fba34442 | G000001 Geomorphology | 4 |  |
| core-concepts-01 | TGN-0f21717994 | Region | TGN-0f21717994 | G000062 Regional geography | 4 |  |
| core-concepts-01 | TGN-880b19561b | Ozone layer | TGN-880b19561b | G000029 Meteorology | 4 |  |
| core-concepts-01 | TGN-c7fe07d048 | Limestone | TGN-c7fe07d048 | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| core-concepts-01 | TGN-36b875edce | Famine | TGN-36b875edce | NAV-agr-food-security Food security | 4 |  |
| core-concepts-01 | TGN-ffa0293b1f | Taiga | TGN-ffa0293b1f | G000032 Biogeography | 4 |  |
| core-concepts-01 | TGN-3ff13bd14d | Asthenosphere | TGN-3ff13bd14d | G000034 Geology | 5 |  |
| core-concepts-01 | TGN-ba8b96b506 | Salinity | TGN-ba8b96b506 | NAV-N-3a35828875 Water quality and pollution | 2 |  |
| core-concepts-01 | TGN-994c50e089 | Hadley cell | TGN-994c50e089 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| core-concepts-01 | TGN-ec5aa63868 | Possibilism (geography) | TGN-ec5aa63868 | NAV-int-thought History of geographic thought | 3 |  |
| core-concepts-01 | TGN-0320902c1d | Distance decay | TGN-0320902c1d | G000067 Core concepts | 4 |  |
| core-concepts-01 | TGN-1db19285e4 | Culture | TGN-1db19285e4 | G000040 Cultural geography | 4 |  |
| core-concepts-01 | TGN-135c7e55f4 | Nation | TGN-135c7e55f4 | G000043 Political geography | 4 |  |
| core-concepts-01 | TGN-3595b3150e | Geologic time scale | TGN-3595b3150e | G000034 Geology | 3 |  |
| core-concepts-01 | TGN-f8474b4981 | Sovereign state | TGN-f8474b4981 | G000043 Political geography | 3 |  |
| core-concepts-01 | TGN-fc3ea7b050 | Dew point | TGN-fc3ea7b050 | G000029 Meteorology | 3 |  |
| core-concepts-01 | TGN-9abb3c19f3 | Mortality rate | TGN-9abb3c19f3 | G000039 Population | 4 |  |
| core-concepts-01 | TGN-9cd2bd97c2 | Inversion (meteorology) | TGN-9cd2bd97c2 | G000029 Meteorology | 5 |  |
| core-concepts-01 | TGN-67f7b0091b | Topographic map | TGN-67f7b0091b | G000055 Cartography | 5 |  |
| core-concepts-01 | TGN-895056db30 | Erg (landform) | TGN-895056db30 | G000002 Aeolian geomorphology | 5 |  |
| core-concepts-01 | TGN-8d5619926b | Global North and Global South | TGN-8d5619926b | NAV-dev-indicators Development indicators and country groups | 5 |  |
| core-concepts-01 | TGN-fe2415aa01 | Soil horizon | TGN-fe2415aa01 | G000033 Soil geography | 4 |  |
| core-concepts-01 | TGN-fb4d763009 | Greenhouse gas emissions | TGN-fb4d763009 | G000028 Climatology | 4 |  |
| core-concepts-01 | TGN-b94947dc19 | Gross domestic product | TGN-b94947dc19 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| core-concepts-01 | TGN-65adb9c296 | Humidity | TGN-65adb9c296 | G000029 Meteorology | 5 |  |
| core-concepts-01 | TGN-5d6635825f | Gini coefficient | TGN-5d6635825f | NAV-dev-indicators Development indicators and country groups | 1 |  |
| core-concepts-01 | TGN-119e21313c | Tributary | TGN-119e21313c | G000030 Hydrology | 4 |  |
| core-concepts-01 | TGN-c9b2ffacc7 | Epicenter | TGN-c9b2ffacc7 | NAV-N-6287b86599 Earthquakes and their measurement | 2 |  |
| core-concepts-01 | TGN-efdd4609c0 | Earth's rotation | TGN-efdd4609c0 | G000027 Physical geography | 3 |  |
| core-concepts-01 | TGN-5d3a7cf109 | Birth rate | TGN-5d3a7cf109 | G000039 Population | 4 |  |
| core-concepts-01 | TGN-a4a80c6f2b | Mercator projection | TGN-a4a80c6f2b | G000055 Cartography | 4 |  |
| core-concepts-01 | TGN-6816fe2985 | Pyroclastic flow | TGN-6816fe2985 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| core-concepts-01 | TGN-e4e6fad677 | Ecological succession | TGN-e4e6fad677 | G000032 Biogeography | 2 |  |
| core-concepts-01 | TGN-93d2ff53aa | Latent heat | TGN-93d2ff53aa | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| core-concepts-01 | TGN-044fa2402b | Biogeochemical cycle | TGN-044fa2402b | NAV-core-spheres Earth spheres | 4 |  |
| core-concepts-01 | TGN-0ccd8d7325 | Total fertility rate | TGN-0ccd8d7325 | G000039 Population | 3 |  |
| core-concepts-01 | TGN-194b957085 | Intertropical Convergence Zone | TGN-194b957085 | NAV-clim-circulation Atmospheric circulation | 3 |  |
| core-concepts-01 | TGN-088566363a | Upwelling | TGN-088566363a | G000031 Oceanography | 3 |  |
| core-concepts-01 | TGN-0519b1994d | Cold front | TGN-0519b1994d | G000029 Meteorology | 5 |  |
| core-concepts-01 | TGN-4bfff83884 | Pollutant | TGN-4bfff83884 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| core-concepts-01 | TGN-388adf6c6e | Warm front | TGN-388adf6c6e | G000029 Meteorology | 5 |  |
| core-concepts-01 | TGN-e06e2c3354 | Soil texture | TGN-e06e2c3354 | G000033 Soil geography | 4 |  |
| core-concepts-01 | TGN-9e1f6748d3 | Shanty town | TGN-9e1f6748d3 | NAV-urb-issues Urban functions and problems | 3 |  |
| core-concepts-01 | TGN-b784d86ce3 | Mountain breeze and valley breeze | TGN-b784d86ce3 | G000029 Meteorology | 4 |  |
| core-concepts-01 | TGN-2c5d1407c4 | Stationary front | TGN-2c5d1407c4 | G000029 Meteorology | 3 |  |
| core-concepts-01 | TGN-e5b11e4b67 | Domestic tourism | TGN-e5b11e4b67 | NAV-tou-visitors Visitor and travel classifications | 3 |  |
| core-concepts-01 | TGN-20e9b0358c | International tourism | TGN-20e9b0358c | NAV-tou-visitors Visitor and travel classifications | 4 |  |
| core-concepts-01 | TGN-1d39d29de0 | Pangaea | TGN-1d39d29de0 | G000034 Geology | 4 |  |
| core-concepts-01 | TGN-4e79d26787 | Refugee | TGN-4e79d26787 | G000039 Population | 5 |  |
| core-concepts-01 | TGN-5f35d1ac24 | Earth's mantle | TGN-5f35d1ac24 | G000034 Geology | 4 |  |
| core-concepts-01 | TGN-faa44b7eef | Multinational corporation | TGN-faa44b7eef | G000041 Economic geography | 1 |  |
| core-concepts-01 | TGN-f87f180496 | Fertility | TGN-f87f180496 | G000039 Population | 4 |  |
| core-concepts-01 | TGN-b85bcb910f | Hypocenter | TGN-b85bcb910f | NAV-N-6287b86599 Earthquakes and their measurement | 5 |  |
| core-concepts-01 | TGN-db524321fc | Oceanic trench | TGN-db524321fc | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| core-concepts-01 | TGN-1db1efcc85 | Nimbostratus cloud | TGN-1db1efcc85 | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| core-concepts-01 | TGN-5a5638eeac | Metamorphism | TGN-5a5638eeac | NAV-772bf8bad8 Rocks and the rock cycle | 5 |  |
| core-concepts-01 | TGN-8cc9123b95 | Cultural diffusion | TGN-8cc9123b95 | NAV-cul-change Cultural diffusion and change | 4 |  |
| core-concepts-01 | TGN-51b2db620a | Earth's energy budget | TGN-51b2db620a | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| core-concepts-01 | TGN-4be564884d | Cultural landscape | TGN-4be564884d | G000040 Cultural geography | 3 |  |
| core-concepts-01 | TGN-4c77e6374d | Modernization theory | TGN-4c77e6374d | NAV-dev-theories Development theories and models | 3 |  |
| core-concepts-01 | TGN-2d01a7e5a3 | Suburbanization | TGN-2d01a7e5a3 | NAV-urb-change Urbanization and urban change | 5 |  |
| core-concepts-01 | TGN-b5f0e78f76 | Water balance | TGN-b5f0e78f76 | G000030 Hydrology | 4 |  |
| core-concepts-01 | TGN-cae0933b13 | Nomadic pastoralism | TGN-cae0933b13 | NAV-agr-systems Agricultural systems | 2 |  |
| core-concepts-01 | TGN-7aa6186fdd | Location theory | TGN-7aa6186fdd | G000041 Economic geography | 3 |  |
| core-concepts-01 | TGN-2620f5029b | Multiple nuclei model | TGN-2620f5029b | NAV-urb-structure Urban land use and internal structure | 3 |  |
| core-concepts-01 | TGN-6346c8af0e | Internal migration | TGN-6346c8af0e | G000039 Population | 4 |  |
| core-concepts-01 | TGN-f46373fbd9 | Bid rent theory | TGN-f46373fbd9 | NAV-urb-structure Urban land use and internal structure | 3 |  |
| core-concepts-01 | TGN-e1e1ddcb10 | Net migration rate | TGN-e1e1ddcb10 | G000039 Population | 4 |  |
| core-concepts-01 | TGN-18217e4cc2 | Secondary succession | TGN-18217e4cc2 | G000032 Biogeography | 4 |  |
| core-concepts-01 | TGN-741a081887 | Gravity model | TGN-741a081887 | G000041 Economic geography | 5 |  |
| core-concepts-01 | TGN-b20458edb4 | Nation state | TGN-b20458edb4 | G000043 Political geography | 5 |  |
| core-concepts-01 | TGN-4ed74db6d8 | Stratus cloud | TGN-4ed74db6d8 | NAV-64d6053a0e Clouds and precipitation | 3 |  |
| core-concepts-01 | TGN-edad0f548b | Magnetic declination | TGN-edad0f548b | G000055 Cartography | 3 |  |
| core-concepts-01 | TGN-741d6c4833 | Sampling (statistics) | TGN-741d6c4833 | G000060 Fieldwork | 5 |  |
| core-concepts-01 | TGN-1b0aacdb47 | Informal economy | TGN-1b0aacdb47 | G000041 Economic geography | 4 |  |
| core-concepts-01 | TGN-060bf9e46e | Sustainable tourism | TGN-060bf9e46e | NAV-tou-sustainability Tourism sustainability and impacts | 3 |  |
| core-concepts-01 | TGN-04d34802e6 | Residential area | TGN-04d34802e6 | NAV-core-urb-structure Urban land-use zones | 4 |  |
| core-concepts-01 | TGN-af0bce079f | Topographic profile | TGN-af0bce079f | G000055 Cartography | 4 |  |
| core-concepts-01 | TGN-310e1640a2 | International migration | TGN-310e1640a2 | G000039 Population | 5 |  |
| core-concepts-01 | TGN-f24d769da9 | High-yielding variety | TGN-f24d769da9 | NAV-agr-crops Crops and agricultural biotechnology | 2 |  |
| core-concepts-01 | TGN-caad30c432 | Spatial resolution | TGN-caad30c432 | G000057 Remote sensing | 1 |  |
| core-concepts-01 | TGN-27a56d945a | Human–environment interaction | TGN-27a56d945a | G000067 Core concepts | 4 |  |
| core-concepts-01 | TGN-3abeb21971 | Relative location | TGN-3abeb21971 | G000067 Core concepts | 3 |  |
| batch-01 | TGN-76022a00a1 | Ocean | TGN-76022a00a1 | G000031 Oceanography | 2 |  |
| batch-01 | TGN-33a692cbf0 | Cliffed coast | TGN-33a692cbf0 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-116e5576aa | Time–space compression | TGN-bdb788fb97 | G000038 Human geography | 10 |  |
| batch-01 | TGN-ad5e166fac | Environmental migrant | TGN-ad5e166fac | G000039 Population | 1 |  |
| batch-01 | TGN-54c3b9cbf1 | Transport network analysis | TGN-54c3b9cbf1 | G000056 GIS | 2 |  |
| batch-01 | TGN-6f72ddbaf5 | Downhill creep | TGN-344d36ff93 | G000001 Geomorphology | 9 |  |
| batch-01 | TGN-01c186bc1d | Coastal defence | TGN-01c186bc1d | NAV-3069c38c69 Coastal processes and landforms | 1 |  |
| batch-01 | TGN-405d48acf5 | Geodesy | TGN-405d48acf5 | G000054 Geographical techniques | 3 |  |
| batch-01 | TGN-2bc98382a7 | Ecology | TGN-2bc98382a7 | G000032 Biogeography | 2 |  |
| batch-01 | TGN-8d2ebcace7 | Sea level | TGN-8d2ebcace7 | G000031 Oceanography | 4 |  |
| batch-01 | TGN-716bba7da1 | Levee | TGN-716bba7da1 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-8d964d1e26 | Topography | TGN-8d964d1e26 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-ec990a0aab | Surveying | TGN-ec990a0aab | G000054 Geographical techniques | 3 |  |
| batch-01 | TGN-e19e0d173f | Soil conservation | TGN-e19e0d173f | G000033 Soil geography | 5 |  |
| batch-01 | TGN-89677615c2 | Spring (hydrology) | TGN-89677615c2 | G000030 Hydrology | 5 |  |
| batch-01 | TGN-43e5053600 | Polder | TGN-43e5053600 | G000030 Hydrology | 1 |  |
| batch-01 | TGN-6a3e96f02b | Crop rotation | TGN-6a3e96f02b | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-81417213aa | Abyssal plain | TGN-81417213aa | G000031 Oceanography | 4 |  |
| batch-01 | TGN-f5515d09b1 | Sustainable agriculture | TGN-f5515d09b1 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-01 | TGN-0686767fa8 | Emissions trading | TGN-0686767fa8 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-01 | TGN-daf288704d | Terrace (earthworks) | TGN-daf288704d | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-01 | TGN-724e7d55ec | Agroforestry | TGN-724e7d55ec | NAV-agr-systems Agricultural systems | 2 |  |
| batch-01 | TGN-526de69001 | Intertidal zone | TGN-526de69001 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-dcf4075287 | New Urbanism | TGN-dcf4075287 | G000042 Urban geography | 3 |  |
| batch-01 | TGN-463ef59261 | Sea surface temperature | TGN-463ef59261 | G000031 Oceanography | 4 |  |
| batch-01 | TGN-bf8541bd57 | Water conservation | TGN-bf8541bd57 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-0974deaad3 | Headland | TGN-0974deaad3 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-9c8238f655 | Snow | TGN-9c8238f655 | NAV-64d6053a0e Clouds and precipitation | 5 |  |
| batch-01 | TGN-eebe662bd8 | Habitat | TGN-eebe662bd8 | G000032 Biogeography | 2 |  |
| batch-01 | TGN-168454e25b | Nadir | TGN-168454e25b | G000057 Remote sensing | 2 |  |
| batch-01 | TGN-d748e5c2cb | Invasive species | TGN-d748e5c2cb | G000032 Biogeography | 5 |  |
| batch-01 | TGN-914447220e | Fair trade | TGN-914447220e | G000041 Economic geography | 4 |  |
| batch-01 | TGN-8f01a3a649 | Ecoregion | TGN-8f01a3a649 | G000032 Biogeography | 4 |  |
| batch-01 | TGN-2ef38eacde | Landscape ecology | TGN-2ef38eacde | G000032 Biogeography | 4 |  |
| batch-01 | TGN-09edd26c48 | Bathymetry | TGN-09edd26c48 | G000031 Oceanography | 4 |  |
| batch-01 | TGN-aca92e72e6 | Thermocline | TGN-aca92e72e6 | G000031 Oceanography | 3 |  |
| batch-01 | TGN-6440fe789b | Radiative forcing | TGN-6440fe789b | G000028 Climatology | 4 |  |
| batch-01 | TGN-2cb7c2c68a | Kettle (landform) | TGN-2cb7c2c68a | NAV-geo-landforms Landforms and landscapes | 4 |  |
| batch-01 | TGN-31b648e1f5 | Water footprint | TGN-31b648e1f5 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-07a15dcdb6 | Intercropping | TGN-07a15dcdb6 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-01 | TGN-30c42a03e2 | Kriging | TGN-30c42a03e2 | G000059 Spatial statistics | 4 |  |
| batch-01 | TGN-2c2b14c8ac | World Geodetic System | TGN-2c2b14c8ac | G000058 GNSS | 4 |  |
| batch-01 | TGN-40f45d0998 | Groundwater recharge | TGN-40f45d0998 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-5776df5a19 | Pacific decadal oscillation | TGN-5776df5a19 | G000028 Climatology | 4 |  |
| batch-01 | TGN-c695277e36 | Triangulation (surveying) | TGN-c695277e36 | G000055 Cartography | 4 |  |
| batch-01 | TGN-da957185d5 | Bay | TGN-da957185d5 | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-01 | TGN-113ce078b8 | Fertilizer | TGN-113ce078b8 | G000045 Agricultural geography | 3 |  |
| batch-01 | TGN-6032a672e3 | Frost | TGN-6032a672e3 | G000029 Meteorology | 2 |  |
| batch-01 | TGN-c83039d1ac | Canyon | TGN-c83039d1ac | NAV-geo-landforms Landforms and landscapes | 1 |  |
| batch-01 | TGN-074697ac05 | Water vapor | TGN-074697ac05 | G000029 Meteorology | 2 |  |
| batch-01 | TGN-de9225f68e | Cliff | TGN-de9225f68e | NAV-geo-landforms Landforms and landscapes | 5 |  |
| batch-01 | TGN-e236666c31 | Hydropower | TGN-e236666c31 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-5178df6a82 | Organic farming | TGN-5178df6a82 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-01 | TGN-222ef3633b | Marsh | TGN-222ef3633b | G000030 Hydrology | 3 |  |
| batch-01 | TGN-c11c487f7b | Drainage divide | TGN-c11c487f7b | G000030 Hydrology | 5 |  |
| batch-01 | TGN-e83b3a8527 | Humus | TGN-e83b3a8527 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-2ce4fb016b | Landform | - | held | 0 |  |
| batch-01 | TGN-fb858d496a | Swamp | TGN-fb858d496a | G000030 Hydrology | 4 |  |
| batch-01 | TGN-e394fd1655 | Earth's magnetic field | TGN-e394fd1655 | G000034 Geology | 5 |  |
| batch-01 | TGN-9de4e0248d | Grassland | TGN-9de4e0248d | G000032 Biogeography | 3 |  |
| batch-01 | TGN-e1b9ca0002 | Seawater | TGN-e1b9ca0002 | G000031 Oceanography | 3 |  |
| batch-01 | TGN-88a732088d | Paddy field | TGN-88a732088d | G000045 Agricultural geography | 2 |  |
| batch-01 | TGN-c6e799c671 | Hydrogeology | TGN-c6e799c671 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-56cdf89af0 | Anthropocene | TGN-56cdf89af0 | G000034 Geology | 4 |  |
| batch-01 | TGN-f363deda73 | Palaeogeography | TGN-f363deda73 | G000034 Geology | 4 |  |
| batch-01 | TGN-5c544b73d5 | Oxbow lake | TGN-5c544b73d5 | NAV-geo-landforms Landforms and landscapes | 4 |  |
| batch-01 | TGN-2e2c4b4d64 | Shoal | TGN-2e2c4b4d64 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-099cb674fb | Geochronology | TGN-099cb674fb | G000034 Geology | 3 |  |
| batch-01 | TGN-ffda25f82e | Sustainable energy | TGN-ffda25f82e | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-0241a15e2c | Alluvial fan | TGN-0241a15e2c | NAV-geo-landforms Landforms and landscapes | 5 |  |
| batch-01 | TGN-1728ae6006 | Isostasy | TGN-1728ae6006 | G000034 Geology | 4 |  |
| batch-01 | TGN-ffefa634b8 | Earth's orbit | TGN-ffefa634b8 | G000028 Climatology | 3 |  |
| batch-01 | TGN-f52216bb0b | Denudation | TGN-f52216bb0b | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-7e4f498b4e | Global dimming | TGN-7e4f498b4e | G000028 Climatology | 5 |  |
| batch-01 | TGN-62a6fab0bf | Guyot | TGN-62a6fab0bf | G000031 Oceanography | 3 |  |
| batch-01 | TGN-c8aa0d5e26 | Holocene extinction | TGN-c8aa0d5e26 | G000032 Biogeography | 4 |  |
| batch-01 | TGN-3d875cfed0 | Soil salinity | TGN-3d875cfed0 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-7deb65f8e9 | Urban agriculture | TGN-7deb65f8e9 | G000042 Urban geography | 4 |  |
| batch-01 | TGN-6f15735b0d | Echo sounding | TGN-6f15735b0d | G000031 Oceanography | 1 |  |
| batch-01 | TGN-6f2ec4ab90 | Planetary boundaries | TGN-6f2ec4ab90 | G000048 Integrated geography | 4 |  |
| batch-01 | TGN-6b00a63347 | North Atlantic oscillation | TGN-6b00a63347 | G000028 Climatology | 3 |  |
| batch-01 | TGN-7f99ef2c80 | Post-glacial rebound | TGN-7f99ef2c80 | G000034 Geology | 4 |  |
| batch-01 | TGN-467339e04d | Earth ellipsoid | TGN-467339e04d | G000055 Cartography | 3 |  |
| batch-01 | TGN-acb3fdb8d1 | Inlet | TGN-acb3fdb8d1 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-01 | TGN-4ea10f6b5c | Rainwater harvesting | TGN-4ea10f6b5c | G000030 Hydrology | 2 |  |
| batch-01 | TGN-ab3ec9ddc3 | Built environment | TGN-ab3ec9ddc3 | G000042 Urban geography | 4 |  |
| batch-01 | TGN-06c94e5eb2 | Large igneous province | TGN-06c94e5eb2 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-01 | TGN-10490abe3d | Escarpment | TGN-10490abe3d | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-83017e0a30 | Flood management | TGN-83017e0a30 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-29e7381f62 | High-pressure area | TGN-29e7381f62 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-01 | TGN-661bbe4932 | Permeability (porous media) | TGN-661bbe4932 | G000030 Hydrology | 1 |  |
| batch-01 | TGN-0860828c34 | Spatial analysis | TGN-0860828c34 | G000059 Spatial statistics | 4 |  |
| batch-01 | TGN-6890d94c7f | Constructed wetland | TGN-6890d94c7f | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-01 | TGN-d133a478ca | Dead zone (ecology) | TGN-d133a478ca | G000031 Oceanography | 4 |  |
| batch-01 | TGN-9cf29204c2 | Topsoil | TGN-9cf29204c2 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-76dafc5ade | Ekman transport | TGN-76dafc5ade | G000031 Oceanography | 2 |  |
| batch-01 | TGN-7ff2be75ec | Harmful algal bloom | TGN-7ff2be75ec | G000031 Oceanography | 5 |  |
| batch-01 | TGN-073394448f | Coastal flooding | TGN-073394448f | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-81dcffdd3b | Map algebra | TGN-81dcffdd3b | NAV-N-ca95820043 Overlay operations | 3 |  |
| batch-01 | TGN-58c23f670b | Sea | TGN-58c23f670b | G000031 Oceanography | 4 |  |
| batch-01 | TGN-132a732d69 | Island | TGN-132a732d69 | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-260855af6e | Peninsula | TGN-260855af6e | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-01 | TGN-455252104d | Archipelago | TGN-455252104d | G000001 Geomorphology | 2 |  |
| batch-01 | TGN-8eeb80e2d7 | Cave | TGN-8eeb80e2d7 | NAV-geo-landforms Landforms and landscapes | 5 |  |
| batch-01 | TGN-cc332a402e | Strait | TGN-cc332a402e | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-fd3cbc4346 | Ozone | TGN-fd3cbc4346 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-1106de11db | Geothermal energy | TGN-1106de11db | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-4cabc0f07e | Metropolitan area | TGN-4cabc0f07e | G000042 Urban geography | 1 |  |
| batch-01 | TGN-6e383b2332 | Nature reserve | TGN-6e383b2332 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-01 | TGN-43d0e46a3b | Biogas | TGN-43d0e46a3b | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-01 | TGN-de50eb36d1 | Biomass | TGN-de50eb36d1 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-6ff3c822a8 | Bog | TGN-6ff3c822a8 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-7b64af419c | Geoid | TGN-7b64af419c | G000054 Geographical techniques | 4 |  |
| batch-01 | TGN-b442be037c | Noise pollution | TGN-b442be037c | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-01 | TGN-3b9bdf03ea | Little Ice Age | TGN-3b9bdf03ea | G000028 Climatology | 4 |  |
| batch-01 | TGN-137920040c | Phytoplankton | TGN-137920040c | G000031 Oceanography | 3 |  |
| batch-01 | TGN-62ee80d235 | Rapids | TGN-62ee80d235 | G000030 Hydrology | 1 |  |
| batch-01 | TGN-24cbc1d1b9 | Volcanic ash | TGN-24cbc1d1b9 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-01 | TGN-49d6bec1fe | Megalopolis | TGN-49d6bec1fe | G000042 Urban geography | 1 |  |
| batch-01 | TGN-68602f2a99 | Mesa | TGN-68602f2a99 | NAV-geo-landforms Landforms and landscapes | 4 |  |
| batch-01 | TGN-80dc33a64e | Monoculture | TGN-80dc33a64e | NAV-agr-systems Agricultural systems | 5 |  |
| batch-01 | TGN-df063869e1 | Stream | TGN-df063869e1 | G000030 Hydrology | 5 |  |
| batch-01 | TGN-0fe8df1421 | Freezing rain | TGN-0fe8df1421 | NAV-64d6053a0e Clouds and precipitation | 3 |  |
| batch-01 | TGN-9f064f88b3 | Stratum | TGN-9f064f88b3 | G000034 Geology | 4 |  |
| batch-01 | TGN-ba1df0cb82 | Biogeographic realm | TGN-ba1df0cb82 | G000032 Biogeography | 4 |  |
| batch-01 | TGN-c0c445de8a | Photogrammetry | TGN-c0c445de8a | G000057 Remote sensing | 2 |  |
| batch-01 | TGN-5513e38b0a | Wave power | TGN-5513e38b0a | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-3e47bce03c | Dike (geology) | TGN-3e47bce03c | G000034 Geology | 4 |  |
| batch-01 | TGN-353d3e4eee | Transhumance | TGN-353d3e4eee | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-e744578a01 | Loam | TGN-e744578a01 | G000033 Soil geography | 5 |  |
| batch-01 | TGN-47b595bd33 | Dust devil | TGN-47b595bd33 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-a6b970eba5 | Bioenergy | TGN-a6b970eba5 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-cff970dc9c | Drip irrigation | TGN-cff970dc9c | G000045 Agricultural geography | 3 |  |
| batch-01 | TGN-25e9b2c8c5 | Fallow | TGN-25e9b2c8c5 | G000045 Agricultural geography | 2 |  |
| batch-01 | TGN-bc23a44fdc | Soil fertility | TGN-bc23a44fdc | G000033 Soil geography | 4 |  |
| batch-01 | TGN-b785bf694f | Scree | TGN-b785bf694f | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-01 | TGN-32ae4259f7 | Commuting | TGN-32ae4259f7 | G000042 Urban geography | 4 |  |
| batch-01 | TGN-56966dd3e2 | Pingo | TGN-56966dd3e2 | NAV-geo-landforms Landforms and landscapes | 4 |  |
| batch-01 | TGN-d5cc328356 | Butte | TGN-d5cc328356 | NAV-geo-landforms Landforms and landscapes | 1 |  |
| batch-01 | TGN-ad529ab581 | Seiche | TGN-ad529ab581 | G000031 Oceanography | 3 |  |
| batch-01 | TGN-d687596397 | Geodetic datum | TGN-d687596397 | G000055 Cartography | 5 |  |
| batch-01 | TGN-9aee846613 | Chinook wind | TGN-9aee846613 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-6e1fbb3f85 | Transport geography | TGN-6e1fbb3f85 | G000041 Economic geography | 4 |  |
| batch-01 | TGN-b0a2a96847 | Climate model | TGN-b0a2a96847 | G000028 Climatology | 4 |  |
| batch-01 | TGN-11069839ae | Carbon sink | TGN-11069839ae | G000028 Climatology | 2 |  |
| batch-01 | TGN-eb0ebb5b1e | Orthophoto | TGN-eb0ebb5b1e | G000057 Remote sensing | 5 |  |
| batch-01 | TGN-faa5486a17 | Rift valley | TGN-faa5486a17 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-01 | TGN-a6ec85a78e | Address geocoding | TGN-a6ec85a78e | G000056 GIS | 3 |  |
| batch-01 | TGN-100740aa2d | Critical geography | TGN-100740aa2d | NAV-int-thought History of geographic thought | 5 |  |
| batch-01 | TGN-249f3061b9 | Behavioral geography | TGN-249f3061b9 | NAV-int-thought History of geographic thought | 4 |  |
| batch-01 | TGN-3e44ce8c4c | Col | TGN-3e44ce8c4c | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-93d0de6225 | Downwelling | TGN-93d0de6225 | G000031 Oceanography | 3 |  |
| batch-01 | TGN-8170f09e8a | Periglaciation | TGN-8170f09e8a | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-49f34f89c9 | Soil acidification | TGN-49f34f89c9 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-1064ca4e14 | Strategic environmental assessment | TGN-1064ca4e14 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-01 | TGN-a59491fd6f | Integrated coastal zone management | TGN-a59491fd6f | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-01 | TGN-59bb82f787 | Point bar | TGN-59bb82f787 | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-8ad0bbaefa | Contour plowing | TGN-8ad0bbaefa | NAV-agr-land-use Agricultural land use and location | 1 |  |
| batch-01 | TGN-6b6f1e31c8 | Groundwater depletion | TGN-6b6f1e31c8 | G000030 Hydrology | 5 |  |
| batch-01 | TGN-bf49738582 | Spot height | TGN-bf49738582 | G000055 Cartography | 4 |  |
| batch-01 | TGN-2513cf08a1 | Continent | TGN-2513cf08a1 | G000001 Geomorphology | 2 |  |
| batch-01 | TGN-0a858c95bc | Rain | TGN-0a858c95bc | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| batch-01 | TGN-f41c4e4dab | Forest | TGN-f41c4e4dab | G000032 Biogeography | 5 |  |
| batch-01 | TGN-f265571363 | Waterfall | TGN-f265571363 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-cbe0e6d939 | Mountain range | TGN-cbe0e6d939 | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-e00d5664a7 | Clay | TGN-e00d5664a7 | NAV-geo-sediment Sediments and their properties | 5 |  |
| batch-01 | TGN-73a624ff73 | Solar energy | TGN-73a624ff73 | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-01 | TGN-38d843327e | Natural gas | TGN-38d843327e | NAV-N-6c08c54cad Geological resources | 1 |  |
| batch-01 | TGN-56c8079e05 | Extinction | TGN-56c8079e05 | G000032 Biogeography | 6 |  |
| batch-01 | TGN-2de5a8fbba | Iceberg | TGN-2de5a8fbba | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-f2ed90b6b2 | Savanna | TGN-f2ed90b6b2 | G000032 Biogeography | 5 |  |
| batch-01 | TGN-d178584835 | Livestock | TGN-d178584835 | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-0bafc1bbb3 | Plankton | TGN-0bafc1bbb3 | G000031 Oceanography | 5 |  |
| batch-01 | TGN-d3e7fa9aca | Geyser | TGN-d3e7fa9aca | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-567f61ece7 | Barometer | TGN-567f61ece7 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-20d8e90df4 | Pesticide | TGN-20d8e90df4 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-01 | TGN-af9606a955 | Fresh water | TGN-af9606a955 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-5309b51fb3 | Human settlement | TGN-5309b51fb3 | G000038 Human geography | 4 |  |
| batch-01 | TGN-f19a9f3c64 | Reservoir | TGN-f19a9f3c64 | G000030 Hydrology | 5 |  |
| batch-01 | TGN-08ee748635 | Stratigraphy | TGN-08ee748635 | G000034 Geology | 2 |  |
| batch-01 | TGN-69ebcd89b9 | Aerosol | TGN-69ebcd89b9 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-d5c86ecad5 | Endemism | TGN-d5c86ecad5 | G000032 Biogeography | 4 |  |
| batch-01 | TGN-95b5c5a4f3 | Dust storm | TGN-95b5c5a4f3 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-b992485cb1 | Ecological niche | TGN-b992485cb1 | G000032 Biogeography | 3 |  |
| batch-01 | TGN-c08317aa3d | Anemometer | TGN-c08317aa3d | G000029 Meteorology | 1 |  |
| batch-01 | TGN-23bb25ce48 | Oceanic climate | TGN-23bb25ce48 | G000028 Climatology | 2 |  |
| batch-01 | TGN-efe1cc15da | Territorial waters | TGN-efe1cc15da | G000043 Political geography | 4 |  |
| batch-01 | TGN-64cb24464f | Arable land | TGN-64cb24464f | G000045 Agricultural geography | 3 |  |
| batch-01 | TGN-d105f6620d | Chlorofluorocarbon | TGN-d105f6620d | G000028 Climatology | 4 |  |
| batch-01 | TGN-c899f282da | Rain gauge | TGN-c899f282da | G000029 Meteorology | 2 |  |
| batch-01 | TGN-d9cbee47ed | Circular economy | TGN-d9cbee47ed | G000041 Economic geography | 4 |  |
| batch-01 | TGN-74c4a315c9 | Abrasion (geology) | TGN-74c4a315c9 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-e011743171 | Lahar | TGN-e011743171 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-278991367a | Conurbation | TGN-278991367a | G000042 Urban geography | 4 |  |
| batch-01 | TGN-74a64b1943 | Drainage | TGN-74a64b1943 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-4c024af769 | Tourist attraction | TGN-4c024af769 | NAV-tou-system Tourism system and supply | 1 |  |
| batch-01 | TGN-baf5fd2cf3 | Confluence | TGN-baf5fd2cf3 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-fad8690391 | Batholith | TGN-fad8690391 | NAV-772bf8bad8 Rocks and the rock cycle | 3 |  |
| batch-01 | TGN-1574e2ac28 | Oceanic crust | TGN-1574e2ac28 | G000034 Geology | 4 |  |
| batch-01 | TGN-e038ed23b8 | Historical geography | TGN-e038ed23b8 | G000048 Integrated geography | 4 |  |
| batch-01 | TGN-876cb643f0 | Badlands | TGN-876cb643f0 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-dbd2fb3b37 | Pedosphere | TGN-dbd2fb3b37 | NAV-core-spheres Earth spheres | 4 |  |
| batch-01 | TGN-8c4305c0b0 | Porosity | TGN-8c4305c0b0 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-dd5723d284 | Continental crust | TGN-dd5723d284 | G000034 Geology | 3 |  |
| batch-01 | TGN-5ed673bb69 | Advection | TGN-5ed673bb69 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-8519f9c693 | Alpide belt | TGN-8519f9c693 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-01 | TGN-c88c3e61d2 | Polar vortex | TGN-c88c3e61d2 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-961a699931 | Bioaccumulation | TGN-961a699931 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-01 | TGN-b35351b840 | Cuesta | TGN-b35351b840 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-0a258366fd | Evaporite | TGN-0a258366fd | G000034 Geology | 4 |  |
| batch-01 | TGN-b7bd3a041a | Extensive farming | TGN-b7bd3a041a | NAV-agr-systems Agricultural systems | 5 |  |
| batch-01 | TGN-0827141931 | Shield (geology) | TGN-0827141931 | G000034 Geology | 2 |  |
| batch-01 | TGN-c33bbfb51d | Biodiversity hotspot | TGN-c33bbfb51d | G000032 Biogeography | 4 |  |
| batch-01 | TGN-3a2364e40d | Rip current | TGN-3a2364e40d | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-46bd1777ab | Ecotone | TGN-46bd1777ab | G000032 Biogeography | 4 |  |
| batch-01 | TGN-aba4f482f3 | Inselberg | TGN-aba4f482f3 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-caa36a55b7 | Carbon tax | TGN-caa36a55b7 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-01 | TGN-bcb7e12e5c | Garden city movement | TGN-bcb7e12e5c | G000042 Urban geography | 4 |  |
| batch-01 | TGN-e442a861c5 | Soil pH | TGN-e442a861c5 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-e2ea965c26 | Habitat fragmentation | TGN-e2ea965c26 | G000032 Biogeography | 3 |  |
| batch-01 | TGN-5dbba099ba | Habitat destruction | TGN-5dbba099ba | G000032 Biogeography | 3 |  |
| batch-01 | TGN-3d92779fa3 | Trough (meteorology) | TGN-3d92779fa3 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-3ee669ff98 | Volcanic arc | TGN-3ee669ff98 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-01 | TGN-45e68e546a | Geostrophic balance | TGN-45e68e546a | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-01 | TGN-fb1ad5c43e | Natural capital | TGN-fb1ad5c43e | NAV-N-411432ab38 Environmental management instruments | 2 |  |
| batch-01 | TGN-7a0b86e5e6 | Downburst | TGN-7a0b86e5e6 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-01 | TGN-d94a9a2d6d | Fluvial terrace | TGN-d94a9a2d6d | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-501eb1debf | World-systems theory | TGN-501eb1debf | NAV-dev-theories Development theories and models | 5 |  |
| batch-01 | TGN-a93fd87506 | Cash crop | TGN-a93fd87506 | NAV-agr-crops Crops and agricultural biotechnology | 2 |  |
| batch-01 | TGN-cd2b833b28 | Synoptic scale meteorology | TGN-cd2b833b28 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-3c9ae33b1e | Thermokarst | TGN-3c9ae33b1e | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-51b82a7618 | Growing season | TGN-51b82a7618 | G000028 Climatology | 3 |  |
| batch-01 | TGN-d525e9cb1d | Marine regression | TGN-d525e9cb1d | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-0934430a0b | Carbon offsets and credits | TGN-0934430a0b | NAV-N-411432ab38 Environmental management instruments | 1 |  |
| batch-01 | TGN-c57ecd7587 | Dryland farming | TGN-c57ecd7587 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-01 | TGN-f5bcea171f | Haboob | TGN-f5bcea171f | G000029 Meteorology | 3 |  |
| batch-01 | TGN-9ad0959af5 | Wind direction | TGN-9ad0959af5 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-73d864b831 | Crop yield | TGN-73d864b831 | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-fdd8299dec | General circulation model | TGN-fdd8299dec | G000028 Climatology | 4 |  |
| batch-01 | TGN-cd05de287c | Halocline | TGN-cd05de287c | G000031 Oceanography | 3 |  |
| batch-01 | TGN-6c837fd1ab | Rossby wave | TGN-6c837fd1ab | NAV-clim-circulation Atmospheric circulation | 5 |  |
| batch-01 | TGN-57b37e0cb8 | Flood basalt | TGN-57b37e0cb8 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-01 | TGN-a6f1d7244e | Arctic oscillation | TGN-a6f1d7244e | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-01 | TGN-01b502e205 | Polluter pays principle | TGN-01b502e205 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-01 | TGN-121eb7e42e | Counterurbanization | TGN-121eb7e42e | NAV-urb-change Urbanization and urban change | 4 |  |
| batch-01 | TGN-27df9865dc | Brownfield land | TGN-27df9865dc | NAV-core-urb-issues Urban environmental effects | 3 |  |
| batch-01 | TGN-b9371b8b1f | Time geography | TGN-b9371b8b1f | NAV-int-thought History of geographic thought | 4 |  |
| batch-01 | TGN-2a6439acc4 | Carbon budget | TGN-2a6439acc4 | G000028 Climatology | 5 |  |
| batch-01 | TGN-7be72b14ad | Cation-exchange capacity | TGN-7be72b14ad | G000033 Soil geography | 3 |  |
| batch-01 | TGN-e140460ced | Productivity (ecology) | TGN-e140460ced | G000032 Biogeography | 4 |  |
| batch-01 | TGN-7640b16699 | Carbon sequestration | TGN-7640b16699 | G000028 Climatology | 4 |  |
| batch-01 | TGN-defcaacc49 | Transit-oriented development | TGN-defcaacc49 | G000042 Urban geography | 1 |  |
| batch-01 | TGN-084e4abc10 | Real-time kinematic positioning | TGN-084e4abc10 | G000058 GNSS | 5 |  |
| batch-01 | TGN-06e60da82a | Virtual water | TGN-06e60da82a | G000030 Hydrology | 5 |  |
| batch-01 | TGN-b49c022419 | Climate resilience | TGN-b49c022419 | G000028 Climatology | 4 |  |
| batch-01 | TGN-28df97b46f | Frost heaving | TGN-28df97b46f | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-b512cdc1d3 | Mixed-use development | TGN-b512cdc1d3 | G000042 Urban geography | 4 |  |
| batch-01 | TGN-f0f89f24bf | Planetary boundary layer | TGN-f0f89f24bf | G000029 Meteorology | 3 |  |
| batch-01 | TGN-ed70888f36 | Tor (rock formation) | TGN-ed70888f36 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-70f29a2416 | Web mapping | TGN-70f29a2416 | G000055 Cartography | 3 |  |
| batch-01 | TGN-c817c2ed9a | Cartographic generalization | TGN-c817c2ed9a | G000055 Cartography | 5 |  |
| batch-01 | TGN-89e5e053fa | Soil organic matter | TGN-89e5e053fa | G000033 Soil geography | 5 |  |
| batch-01 | TGN-3fe030dfda | Wind fetch | TGN-3fe030dfda | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-01 | TGN-d94f87fe17 | Edge city | TGN-d94f87fe17 | G000042 Urban geography | 4 |  |
| batch-01 | TGN-469fc2c770 | Plunge pool | TGN-469fc2c770 | NAV-geo-landforms Landforms and landscapes | 5 |  |
| batch-01 | TGN-2498089b1b | Mixed farming | TGN-2498089b1b | NAV-agr-systems Agricultural systems | 4 |  |
| batch-01 | TGN-08b9560a79 | Wave shoaling | TGN-08b9560a79 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-01 | TGN-3082ec215a | Land cover | TGN-3082ec215a | G000057 Remote sensing | 4 |  |
| batch-01 | TGN-30bf39a210 | Soil moisture | TGN-30bf39a210 | G000033 Soil geography | 5 |  |
| batch-01 | TGN-4b976d0f64 | Active layer | TGN-4b976d0f64 | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-7155bcda70 | Cut bank | TGN-7155bcda70 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-7be4b33cad | Orogenic belt | TGN-7be4b33cad | G000034 Geology | 3 |  |
| batch-01 | TGN-e9451442d3 | Desakota | TGN-e9451442d3 | NAV-urb-structure Urban land use and internal structure | 4 |  |
| batch-01 | TGN-803e0d02e3 | Multispectral imaging | TGN-803e0d02e3 | G000057 Remote sensing | 3 |  |
| batch-01 | TGN-546091ec90 | Vegetation index | TGN-546091ec90 | G000057 Remote sensing | 3 |  |
| batch-01 | TGN-ecf8a3fb58 | Physiological density | TGN-ecf8a3fb58 | G000039 Population | 4 |  |
| batch-01 | TGN-582d8eb850 | Soil sealing | TGN-582d8eb850 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-304dd9fd7c | Viewshed | TGN-304dd9fd7c | G000056 GIS | 3 |  |
| batch-01 | TGN-7c6d970149 | Integrated catchment management | TGN-6976df7b96 | G000048 Integrated geography | 8 |  |
| batch-01 | TGN-eea79afd83 | Time zone | TGN-eea79afd83 | G000067 Core concepts | 4 |  |
| batch-01 | TGN-c69bd72e18 | Carbon dioxide | TGN-c69bd72e18 | G000028 Climatology | 4 |  |
| batch-01 | TGN-22b83715c5 | Nuclear power | TGN-22b83715c5 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-01 | TGN-6e7824c2dd | Methane | TGN-6e7824c2dd | G000028 Climatology | 3 |  |
| batch-01 | TGN-8609b800d9 | Dew | TGN-8609b800d9 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-d338d3edac | Census | TGN-d338d3edac | G000039 Population | 3 |  |
| batch-01 | TGN-aad82db2cb | Radar | TGN-aad82db2cb | G000057 Remote sensing | 3 |  |
| batch-01 | TGN-5e8c5dbcb3 | Tropics | TGN-5e8c5dbcb3 | G000028 Climatology | 3 |  |
| batch-01 | TGN-42316a12b6 | Waste | TGN-42316a12b6 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-01 | TGN-643e3fb2e7 | Holocene | TGN-643e3fb2e7 | G000034 Geology | 1 |  |
| batch-01 | TGN-9033464465 | Arctic Circle | TGN-9033464465 | G000067 Core concepts | 4 |  |
| batch-01 | TGN-03e00429ae | Globe | TGN-03e00429ae | G000055 Cartography | 4 |  |
| batch-01 | TGN-e389825fbc | Antarctic Circle | TGN-e389825fbc | G000067 Core concepts | 5 |  |
| batch-01 | TGN-01f6af28b9 | Rural area | TGN-01f6af28b9 | G000038 Human geography | 3 |  |
| batch-01 | TGN-69f535a9c9 | Sublimation | TGN-69f535a9c9 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-857733ec1d | Wind wave | TGN-857733ec1d | G000031 Oceanography | 4 |  |
| batch-01 | TGN-0963bd656d | Geographical pole | TGN-0963bd656d | G000067 Core concepts | 5 |  |
| batch-01 | TGN-2c039d0da5 | Hot spring | TGN-2c039d0da5 | NAV-N-a00a7b001d Endogenic hazards and processes | 5 |  |
| batch-01 | TGN-86d9451b29 | Impact crater | TGN-86d9451b29 | G000034 Geology | 4 |  |
| batch-01 | TGN-e629ccac12 | Polar circle | TGN-e629ccac12 | G000027 Physical geography | 5 |  |
| batch-01 | TGN-816857b712 | Volcanic crater | TGN-816857b712 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-a51def86e1 | Sea breeze | TGN-a51def86e1 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-d38d57cc1d | Andesite | TGN-d38d57cc1d | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-01 | TGN-3dc434d025 | Light pollution | TGN-3dc434d025 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-01 | TGN-59ff3b42cd | Reef | TGN-59ff3b42cd | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-9a78fda654 | Alluvium | TGN-9a78fda654 | NAV-geo-sediment Sediments and their properties | 2 |  |
| batch-01 | TGN-bd84bf00ab | Extinction event | TGN-bd84bf00ab | G000032 Biogeography | 3 |  |
| batch-01 | TGN-9be7ad4d67 | Free trade | TGN-9be7ad4d67 | G000041 Economic geography | 3 |  |
| batch-01 | TGN-a446c13f26 | Wadi | TGN-a446c13f26 | G000001 Geomorphology | 1 |  |
| batch-01 | TGN-b3ec4c3e3c | Wastewater | TGN-b3ec4c3e3c | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-01 | TGN-c7b44eb52b | Racial segregation | TGN-c7b44eb52b | G000042 Urban geography | 5 |  |
| batch-01 | TGN-1567d755b1 | Chernozem | TGN-1567d755b1 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-7fdbcae7a0 | Electronic waste | TGN-7fdbcae7a0 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-01 | TGN-16bdd61c2b | Foreign direct investment | TGN-16bdd61c2b | G000041 Economic geography | 3 |  |
| batch-01 | TGN-f828ce9ead | Geological map | TGN-f828ce9ead | G000055 Cartography | 3 |  |
| batch-01 | TGN-6c874710e0 | Tropopause | TGN-6c874710e0 | G000029 Meteorology | 3 |  |
| batch-01 | TGN-92c9221aa7 | Regolith | TGN-92c9221aa7 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-db21244fae | Anticline | TGN-db21244fae | G000034 Geology | 3 |  |
| batch-01 | TGN-cbc9cfee37 | Land reform | TGN-cbc9cfee37 | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-c307765169 | Lidar | TGN-c307765169 | G000057 Remote sensing | 4 |  |
| batch-01 | TGN-d76d50ef25 | Hydrothermal vent | TGN-d76d50ef25 | G000031 Oceanography | 4 |  |
| batch-01 | TGN-2d7b99213e | Species distribution | TGN-2d7b99213e | G000032 Biogeography | 3 |  |
| batch-01 | TGN-e1f78c85c8 | Uniformitarianism | TGN-e1f78c85c8 | G000034 Geology | 3 |  |
| batch-01 | TGN-741384099d | Special economic zone | TGN-741384099d | G000041 Economic geography | 3 |  |
| batch-01 | TGN-26ae17ee06 | Microclimate | TGN-26ae17ee06 | G000028 Climatology | 4 |  |
| batch-01 | TGN-c47cadef07 | Water supply | TGN-c47cadef07 | G000030 Hydrology | 5 |  |
| batch-01 | TGN-cb783d4a30 | Gross national income | TGN-cb783d4a30 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-01 | TGN-dc0effd20f | Syncline | TGN-dc0effd20f | G000034 Geology | 3 |  |
| batch-01 | TGN-1f1ac38930 | Compass rose | TGN-1f1ac38930 | G000055 Cartography | 3 |  |
| batch-01 | TGN-9bc41f9102 | Fujita scale | TGN-9bc41f9102 | NAV-e6b5856f92 Storms and cyclones | 5 |  |
| batch-01 | TGN-91377d1aba | Carbon capture and storage | TGN-91377d1aba | G000028 Climatology | 4 |  |
| batch-01 | TGN-fb3c611e55 | Earth observation satellite | TGN-fb3c611e55 | NAV-0e9971f861 Satellites and orbits | 2 |  |
| batch-01 | TGN-5606f55a17 | Flash flood | TGN-5606f55a17 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-2ec9205900 | Mudflat | TGN-2ec9205900 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-f8df4e3c1f | Solar constant | TGN-f8df4e3c1f | NAV-5d7b4465e4 Radiation and the atmosphere | 1 |  |
| batch-01 | TGN-37e34b992f | Biodiversity loss | TGN-37e34b992f | G000032 Biogeography | 3 |  |
| batch-01 | TGN-8434c8e4bd | Enclave and exclave | TGN-8434c8e4bd | G000043 Political geography | 3 |  |
| batch-01 | TGN-a88bd29009 | Magma chamber | TGN-a88bd29009 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-5c6fb2ab18 | Afforestation | TGN-5c6fb2ab18 | NAV-agr-land-use Agricultural land use and location | 3 |  |
| batch-01 | TGN-5cf6787739 | Cultural tourism | TGN-5cf6787739 | NAV-tou-types Types of tourism | 4 |  |
| batch-01 | TGN-76fe0105c7 | Persistent organic pollutant | TGN-76fe0105c7 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-01 | TGN-2e26d50222 | Wind shear | TGN-2e26d50222 | G000029 Meteorology | 2 |  |
| batch-01 | TGN-e027672216 | Economic globalization | TGN-e027672216 | G000041 Economic geography | 4 |  |
| batch-01 | TGN-6f48be09c6 | Mantle plume | TGN-6f48be09c6 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-0bdcd7eabf | Occluded front | TGN-0bdcd7eabf | G000029 Meteorology | 4 |  |
| batch-01 | TGN-6a9b80ab0c | Turbidity | TGN-6a9b80ab0c | NAV-N-3a35828875 Water quality and pollution | 2 |  |
| batch-01 | TGN-41d70f61b4 | Peneplain | TGN-41d70f61b4 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-f306ed3a42 | Voronoi diagram | TGN-f306ed3a42 | G000059 Spatial statistics | 5 |  |
| batch-01 | TGN-95736473c3 | Hinterland | TGN-95736473c3 | G000041 Economic geography | 4 |  |
| batch-01 | TGN-2d8e7cad0f | Thermal pollution | TGN-2d8e7cad0f | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-01 | TGN-0a83b98601 | Agribusiness | TGN-0a83b98601 | G000045 Agricultural geography | 2 |  |
| batch-01 | TGN-7202f659d9 | Energy transition | TGN-7202f659d9 | G000041 Economic geography | 5 |  |
| batch-01 | TGN-312fa122e0 | Free trade area | TGN-312fa122e0 | G000041 Economic geography | 3 |  |
| batch-01 | TGN-0ac28032b0 | Last Glacial Maximum | TGN-0ac28032b0 | G000028 Climatology | 3 |  |
| batch-01 | TGN-53ac9c10dd | Aquatic ecosystem | TGN-53ac9c10dd | G000032 Biogeography | 5 |  |
| batch-01 | TGN-906f065275 | Business cluster | TGN-906f065275 | G000041 Economic geography | 2 |  |
| batch-01 | TGN-93d50397e2 | Continental margin | TGN-93d50397e2 | G000031 Oceanography | 5 |  |
| batch-01 | TGN-8eacb3036d | Land consolidation | TGN-8eacb3036d | NAV-agr-land-use Agricultural land use and location | 3 |  |
| batch-01 | TGN-8a03b92a9f | Anabatic wind | TGN-8a03b92a9f | G000029 Meteorology | 4 |  |
| batch-01 | TGN-896c96426d | Agricultural pollution | TGN-896c96426d | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-01 | TGN-bfd58ee3a2 | Community (ecology) | TGN-bfd58ee3a2 | G000032 Biogeography | 5 |  |
| batch-01 | TGN-25423eeb9e | Irradiance | TGN-25423eeb9e | NAV-5d7b4465e4 Radiation and the atmosphere | 1 |  |
| batch-01 | TGN-21927e6b90 | Sharecropping | TGN-21927e6b90 | NAV-agr-land-use Agricultural land use and location | 3 |  |
| batch-01 | TGN-b046b46121 | Coastal plain | TGN-b046b46121 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-a3086ba790 | Energy poverty | TGN-a3086ba790 | G000044 Development | 4 |  |
| batch-01 | TGN-9846c445a7 | Import substitution industrialization | TGN-9846c445a7 | NAV-dev-theories Development theories and models | 5 |  |
| batch-01 | TGN-8e18240747 | Smallholding | TGN-8e18240747 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-01 | TGN-7307dc4327 | Agroecosystem | TGN-7307dc4327 | G000045 Agricultural geography | 5 |  |
| batch-01 | TGN-4db070cab6 | Cartogram | TGN-4db070cab6 | G000055 Cartography | 2 |  |
| batch-01 | TGN-01e98b8e57 | Religious tourism | TGN-01e98b8e57 | NAV-tou-types Types of tourism | 4 |  |
| batch-01 | TGN-7ad30d91d0 | Sea cave | TGN-7ad30d91d0 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-01 | TGN-b48bbc5f57 | Urban decay | TGN-b48bbc5f57 | NAV-urb-issues Urban functions and problems | 5 |  |
| batch-01 | TGN-5297ae908d | Igneous intrusion | TGN-5297ae908d | G000034 Geology | 4 |  |
| batch-01 | TGN-d25f312545 | Geothermal power | TGN-d25f312545 | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-01 | TGN-35bf199b37 | Business tourism | TGN-35bf199b37 | NAV-tou-types Types of tourism | 5 |  |
| batch-01 | TGN-1c1b4e2952 | Indian Ocean Dipole | TGN-1c1b4e2952 | NAV-clim-circulation Atmospheric circulation | 5 |  |
| batch-01 | TGN-8c9f476d2b | Mantle convection | TGN-8c9f476d2b | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-01 | TGN-080bf1452b | Colluvium | TGN-080bf1452b | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-01 | TGN-ca2d644c49 | Environmental remediation | TGN-ca2d644c49 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-01 | TGN-20a6814bc5 | Geotourism | TGN-20a6814bc5 | NAV-tou-types Types of tourism | 4 |  |
| batch-01 | TGN-a0335327ee | Mesopelagic zone | TGN-a0335327ee | G000031 Oceanography | 4 |  |
| batch-01 | TGN-42cf2cdfbf | Pediment (geology) | TGN-42cf2cdfbf | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-ccd9a8d9e3 | Tectonic uplift | TGN-ccd9a8d9e3 | G000034 Geology | 4 |  |
| batch-01 | TGN-a31bc939a8 | Turbidity current | TGN-a31bc939a8 | G000031 Oceanography | 3 |  |
| batch-01 | TGN-75a279e567 | World Reference Base for Soil Resources | TGN-75a279e567 | G000033 Soil geography | 4 |  |
| batch-01 | TGN-ef87bda34a | Atlantic multidecadal oscillation | TGN-ef87bda34a | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-01 | TGN-3cd2ecec46 | Feminist geography | TGN-3cd2ecec46 | NAV-int-thought History of geographic thought | 5 |  |
| batch-01 | TGN-38476770ce | Field capacity | TGN-38476770ce | G000033 Soil geography | 3 |  |
| batch-01 | TGN-d037ce5178 | Cyclogenesis | TGN-d037ce5178 | NAV-e6b5856f92 Storms and cyclones | 5 |  |
| batch-01 | TGN-d0246d5cee | Hubbert peak theory | TGN-d0246d5cee | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-01 | TGN-36228e5d76 | Hyperspectral imaging | TGN-36228e5d76 | G000057 Remote sensing | 4 |  |
| batch-01 | TGN-03904a02cb | Saltwater intrusion | TGN-03904a02cb | G000030 Hydrology | 4 |  |
| batch-01 | TGN-25f1beb819 | Car dependency | TGN-25f1beb819 | NAV-urb-issues Urban functions and problems | 4 |  |
| batch-01 | TGN-5eed76fddb | Cryoturbation | TGN-5eed76fddb | G000033 Soil geography | 2 |  |
| batch-01 | TGN-bf75e4f32c | Heritage tourism | TGN-bf75e4f32c | NAV-tou-types Types of tourism | 4 |  |
| batch-01 | TGN-0b630eb156 | Urban runoff | TGN-0b630eb156 | G000030 Hydrology | 3 |  |
| batch-01 | TGN-0fb4236c88 | Fault scarp | TGN-0fb4236c88 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-fad395413a | Feedlot | TGN-fad395413a | NAV-agr-systems Agricultural systems | 1 |  |
| batch-01 | TGN-b700ef8ab3 | Food system | TGN-b700ef8ab3 | G000045 Agricultural geography | 3 |  |
| batch-01 | TGN-a9371db6d5 | Map symbol | TGN-a9371db6d5 | G000055 Cartography | 4 |  |
| batch-01 | TGN-e5eb4cb517 | Meltwater | TGN-e5eb4cb517 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-986b91e54b | Pediplain | TGN-986b91e54b | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-428fb0ef65 | Acid mine drainage | TGN-428fb0ef65 | NAV-N-3a35828875 Water quality and pollution | 2 |  |
| batch-01 | TGN-0bc41c1153 | Equal-area projection | TGN-0bc41c1153 | G000055 Cartography | 3 |  |
| batch-01 | TGN-812c5ea987 | Climate change scenario | TGN-812c5ea987 | G000028 Climatology | 4 |  |
| batch-01 | TGN-d22318dfd2 | Climate risk | TGN-d22318dfd2 | G000028 Climatology | 4 |  |
| batch-01 | TGN-9d0211cce4 | Drylands | TGN-9d0211cce4 | G000028 Climatology | 4 |  |
| batch-01 | TGN-7aeb4462d7 | Smart growth | TGN-7aeb4462d7 | G000042 Urban geography | 2 |  |
| batch-01 | TGN-1dda952e11 | Urban density | TGN-1dda952e11 | G000042 Urban geography | 3 |  |
| batch-01 | TGN-75725173e3 | Cleaner production | TGN-75725173e3 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-01 | TGN-b69bbf4958 | Mental mapping | TGN-b69bbf4958 | G000040 Cultural geography | 3 |  |
| batch-01 | TGN-dfe642b162 | Middle latitudes | TGN-dfe642b162 | G000028 Climatology | 4 |  |
| batch-01 | TGN-7922249fdf | Mineralization (geology) | TGN-7922249fdf | NAV-0b7c962554 Mineral properties and deposits | 2 |  |
| batch-01 | TGN-f3553267f5 | Avulsion (river) | TGN-f3553267f5 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-ebd4035547 | Cross-cutting relationships | TGN-ebd4035547 | G000034 Geology | 3 |  |
| batch-01 | TGN-aea29bcb97 | Slump (geology) | TGN-aea29bcb97 | G000001 Geomorphology | 5 |  |
| batch-01 | TGN-8c694bf3cf | Ground truth | TGN-8c694bf3cf | G000057 Remote sensing | 4 |  |
| batch-01 | TGN-d216c6ac5d | Pseudorange | TGN-d216c6ac5d | G000058 GNSS | 4 |  |
| batch-01 | TGN-45d1adc13b | Anthropogenic biome | TGN-45d1adc13b | G000032 Biogeography | 3 |  |
| batch-01 | TGN-7ed76cd1d8 | Cloud albedo | TGN-7ed76cd1d8 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-3acec8d15d | Graticule | TGN-3acec8d15d | G000055 Cartography | 2 |  |
| batch-01 | TGN-1b50bcdc71 | Hypsometric tints | TGN-1b50bcdc71 | G000055 Cartography | 4 |  |
| batch-01 | TGN-0a880ea4cd | Soil quality | TGN-0a880ea4cd | G000033 Soil geography | 4 |  |
| batch-01 | TGN-a18aea7fcd | Crag and tail | TGN-a18aea7fcd | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-13abfc968f | Cultural homogenization | TGN-13abfc968f | NAV-cul-change Cultural diffusion and change | 4 |  |
| batch-01 | TGN-4dda4230b0 | Knickpoint | TGN-4dda4230b0 | G000001 Geomorphology | 3 |  |
| batch-01 | TGN-23951abaea | Meander cutoff | TGN-23951abaea | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-af5fd6628e | Vital statistics (government records) | TGN-af5fd6628e | G000039 Population | 4 |  |
| batch-01 | TGN-9c14dadff3 | Geographical segregation | TGN-9c14dadff3 | G000042 Urban geography | 3 |  |
| batch-01 | TGN-a05fd24651 | Groundwater-related subsidence | TGN-a05fd24651 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-cb0debb89c | Stream order | TGN-cb0debb89c | G000030 Hydrology | 5 |  |
| batch-01 | TGN-0545f19b73 | Horton overland flow | TGN-0545f19b73 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-eedd2e5681 | Jenks natural breaks optimization | TGN-eedd2e5681 | G000059 Spatial statistics | 4 |  |
| batch-01 | TGN-b76ee350ce | Slip-off slope | TGN-b76ee350ce | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-06d5a7e078 | Sustainable livelihood | TGN-06d5a7e078 | NAV-dev-sustainability Sustainable development policy and goals | 4 |  |
| batch-01 | TGN-8a8972761d | Intraplate volcanism | TGN-8a8972761d | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-3c5a4908d2 | Slab pull | TGN-3c5a4908d2 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-01 | TGN-547501c4a4 | Change detection (GIS) | TGN-547501c4a4 | NAV-25d995b18b Imagery interpretation and processing | 3 |  |
| batch-01 | TGN-fe757d0016 | Throughflow | TGN-fe757d0016 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-0ea0329aa1 | Spatial join | TGN-0ea0329aa1 | NAV-N-ca95820043 Overlay operations | 3 |  |
| batch-01 | TGN-86f6c9e8e0 | Visual variable | TGN-86f6c9e8e0 | G000055 Cartography | 4 |  |
| batch-01 | TGN-d1ffec930b | Satellite | TGN-d1ffec930b | NAV-0e9971f861 Satellites and orbits | 4 |  |
| batch-01 | TGN-bb5b2f22d0 | Ultraviolet | TGN-bb5b2f22d0 | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-01 | TGN-8b70545f9e | Fossil | TGN-8b70545f9e | G000034 Geology | 4 |  |
| batch-01 | TGN-d78ae2a90f | Rainforest | TGN-d78ae2a90f | G000032 Biogeography | 4 |  |
| batch-01 | TGN-028b1cb123 | Domestication | TGN-028b1cb123 | G000045 Agricultural geography | 4 |  |
| batch-01 | TGN-262c6a11ba | National park | TGN-262c6a11ba | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-01 | TGN-00b859fddb | Gondwana | TGN-00b859fddb | G000034 Geology | 3 |  |
| batch-01 | TGN-6f163f8797 | Pleistocene | TGN-6f163f8797 | G000034 Geology | 2 |  |
| batch-01 | TGN-dc171ec1b8 | Purchasing power parity | TGN-dc171ec1b8 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-01 | TGN-d214e17ecc | Unitary state | TGN-d214e17ecc | G000043 Political geography | 3 |  |
| batch-01 | TGN-5d10d3f421 | Border | TGN-5d10d3f421 | G000043 Political geography | 4 |  |
| batch-01 | TGN-079aa8f794 | Diaspora | TGN-079aa8f794 | G000039 Population | 3 |  |
| batch-01 | TGN-2fec71cd0e | Isthmus | TGN-2fec71cd0e | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-01 | TGN-bfb68bd908 | Wet season | TGN-bfb68bd908 | G000028 Climatology | 3 |  |
| batch-01 | TGN-6f6ae63db7 | Precambrian | TGN-6f6ae63db7 | G000034 Geology | 5 |  |
| batch-01 | TGN-ac8145f797 | Pilgrimage | TGN-ac8145f797 | NAV-cul-religion Geography of religion | 2 |  |
| batch-01 | TGN-8404d0895d | Self-determination | TGN-8404d0895d | G000043 Political geography | 3 |  |
| batch-01 | TGN-1569571266 | River mouth | TGN-1569571266 | G000030 Hydrology | 4 |  |
| batch-01 | TGN-1618ec019d | Feldspar | TGN-1618ec019d | NAV-0b7c962554 Mineral properties and deposits | 2 |  |
| batch-01 | TGN-f16b2c7e1a | Ionosphere | TGN-f16b2c7e1a | G000029 Meteorology | 3 |  |
| batch-01 | TGN-3bf5c611b2 | Beaufort scale | TGN-3bf5c611b2 | G000029 Meteorology | 2 |  |
| batch-01 | TGN-c7283553e7 | Tariff | TGN-c7283553e7 | G000041 Economic geography | 1 |  |
| batch-01 | TGN-53208c41ee | Artesian well | TGN-53208c41ee | G000030 Hydrology | 2 |  |
| batch-01 | TGN-76bab6b5d4 | Great circle | TGN-76bab6b5d4 | G000055 Cartography | 2 |  |
| batch-01 | TGN-2c7bd96a9d | Supercontinent | TGN-2c7bd96a9d | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-01 | TGN-69aab4ac1d | Exclusive economic zone | TGN-69aab4ac1d | G000043 Political geography | 4 |  |
| batch-01 | TGN-80c57dfb03 | Foehn wind | TGN-80c57dfb03 | G000029 Meteorology | 5 |  |
| batch-01 | TGN-c1c97b82cc | Brackish water | TGN-c1c97b82cc | G000030 Hydrology | 2 |  |
| batch-01 | TGN-41fd32e7f5 | Tuff | TGN-41fd32e7f5 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-01 | TGN-343d5af623 | Breccia | TGN-343d5af623 | NAV-772bf8bad8 Rocks and the rock cycle | 3 |  |
| batch-01 | TGN-b6ba0db1f8 | Fold (geology) | TGN-b6ba0db1f8 | G000034 Geology | 4 |  |
| batch-01 | TGN-61e8c5191e | Abiotic component | TGN-61e8c5191e | G000032 Biogeography | 3 |  |
| batch-01 | TGN-9a83071bb2 | Rayleigh scattering | TGN-9a83071bb2 | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-01 | TGN-6a9858c9bf | Interpolation | TGN-6a9858c9bf | G000059 Spatial statistics | 3 |  |
| batch-01 | TGN-9e87030a01 | Breakwater (structure) | TGN-9e87030a01 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-01 | TGN-2fda6a71e4 | Ice shelf | TGN-2fda6a71e4 | G000001 Geomorphology | 4 |  |
| batch-01 | TGN-497685dbbb | Nitrogen fixation | TGN-497685dbbb | G000033 Soil geography | 4 |  |
| batch-01 | TGN-aec6e0cf65 | Aerial photography | TGN-aec6e0cf65 | G000057 Remote sensing | 3 |  |
| batch-01 | TGN-a7c89900f4 | Human capital | TGN-a7c89900f4 | G000044 Development | 5 |  |
| batch-01 | TGN-513fe46e30 | Newly industrialized country | TGN-513fe46e30 | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-01 | TGN-1d9456f685 | Comparative advantage | TGN-1d9456f685 | G000041 Economic geography | 5 |  |
| batch-01 | TGN-fb85566784 | Supply chain | TGN-fb85566784 | G000041 Economic geography | 2 |  |
| batch-01 | TGN-d519b666b8 | Geosphere | TGN-d519b666b8 | NAV-core-spheres Earth spheres | 3 |  |
| batch-01 | TGN-4c82b86555 | Cloud cover | TGN-4c82b86555 | G000029 Meteorology | 4 |  |
| batch-01 | TGN-a3d34b1827 | Overfishing | TGN-a3d34b1827 | G000031 Oceanography | 1 |  |
| batch-01 | TGN-29da993938 | Cluster analysis | TGN-29da993938 | G000059 Spatial statistics | 4 |  |
| batch-01 | TGN-65fb794f10 | Diagenesis | TGN-65fb794f10 | G000034 Geology | 2 |  |
| batch-02 | TGN-b0cc0bebf9 | Surface water | TGN-b0cc0bebf9 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-79db3589c3 | Euclidean distance | TGN-79db3589c3 | G000056 GIS | 4 |  |
| batch-02 | TGN-62cb4b81da | Satellite city | TGN-62cb4b81da | G000042 Urban geography | 3 |  |
| batch-02 | TGN-42d2c2bca9 | Questionnaire | TGN-42d2c2bca9 | G000060 Fieldwork | 5 |  |
| batch-02 | TGN-41ce3c5cd3 | Ecumene | TGN-41ce3c5cd3 | G000039 Population | 2 |  |
| batch-02 | TGN-825d2d1847 | Municipal solid waste | TGN-825d2d1847 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-2b505fdfcb | Volatile organic compound | TGN-2b505fdfcb | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-057c0f3797 | Allopatric speciation | TGN-057c0f3797 | G000032 Biogeography | 4 |  |
| batch-02 | TGN-69ec995345 | Precautionary principle | TGN-69ec995345 | NAV-N-411432ab38 Environmental management instruments | 5 |  |
| batch-02 | TGN-927a2b939a | Laccolith | TGN-927a2b939a | NAV-geo-landforms Landforms and landscapes | 4 |  |
| batch-02 | TGN-85dbe99395 | Bedrock | TGN-85dbe99395 | G000034 Geology | 4 |  |
| batch-02 | TGN-e66e9b17ee | Clay mineral | TGN-e66e9b17ee | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-02 | TGN-ba4b843b41 | Geothermal gradient | TGN-ba4b843b41 | G000034 Geology | 3 |  |
| batch-02 | TGN-e912c53190 | Microfinance | TGN-e912c53190 | NAV-dev-poverty Poverty and inequality | 2 |  |
| batch-02 | TGN-a711ba2951 | Cultural diversity | TGN-a711ba2951 | G000040 Cultural geography | 3 |  |
| batch-02 | TGN-f99641aa63 | Development aid | TGN-f99641aa63 | G000044 Development | 4 |  |
| batch-02 | TGN-5bc6f16946 | Synthetic-aperture radar | TGN-5bc6f16946 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-df21d49eb5 | Aridity | TGN-df21d49eb5 | G000028 Climatology | 4 |  |
| batch-02 | TGN-8d0a3a5450 | Humid continental climate | TGN-8d0a3a5450 | G000028 Climatology | 3 |  |
| batch-02 | TGN-77a5d119ce | Lorenz curve | TGN-77a5d119ce | NAV-dev-poverty Poverty and inequality | 4 |  |
| batch-02 | TGN-e2c5658fa1 | Remittance | TGN-e2c5658fa1 | G000039 Population | 3 |  |
| batch-02 | TGN-bb828bcdb9 | Climax community | TGN-bb828bcdb9 | G000032 Biogeography | 4 |  |
| batch-02 | TGN-84cd88c4e5 | Offshoring | TGN-84cd88c4e5 | NAV-eco-industry Industry and industrial location | 2 |  |
| batch-02 | TGN-46af14e919 | Primary production | TGN-46af14e919 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-9fd67dc2db | Azores High | TGN-9fd67dc2db | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-02 | TGN-2807ef71c5 | Supranational union | TGN-2807ef71c5 | G000043 Political geography | 4 |  |
| batch-02 | TGN-cabd35f03c | Good governance | TGN-cabd35f03c | G000044 Development | 5 |  |
| batch-02 | TGN-4109d81a12 | Trade bloc | TGN-4109d81a12 | G000041 Economic geography | 5 |  |
| batch-02 | TGN-85bb96c381 | Mafic | TGN-85bb96c381 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-02 | TGN-022551ea52 | Overtourism | TGN-022551ea52 | NAV-tou-sustainability Tourism sustainability and impacts | 3 |  |
| batch-02 | TGN-1ac93fd385 | Great-circle distance | TGN-1ac93fd385 | G000055 Cartography | 1 |  |
| batch-02 | TGN-e47b821db9 | Lithification | TGN-e47b821db9 | G000034 Geology | 3 |  |
| batch-02 | TGN-0de52fa97a | Tailings | TGN-0de52fa97a | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-02 | TGN-3e97613ad8 | City centre | TGN-3e97613ad8 | NAV-urb-structure Urban land use and internal structure | 4 |  |
| batch-02 | TGN-ddbdb8d56e | Pioneer species | TGN-ddbdb8d56e | G000032 Biogeography | 4 |  |
| batch-02 | TGN-c1df674776 | Vein (geology) | TGN-c1df674776 | NAV-0b7c962554 Mineral properties and deposits | 1 |  |
| batch-02 | TGN-acab3c6e38 | Felsic | TGN-acab3c6e38 | G000034 Geology | 4 |  |
| batch-02 | TGN-b3e77db238 | Sex ratio | TGN-b3e77db238 | G000039 Population | 3 |  |
| batch-02 | TGN-67ccc9aceb | Climate system | TGN-67ccc9aceb | G000028 Climatology | 4 |  |
| batch-02 | TGN-3932a82179 | Radiance | TGN-3932a82179 | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-02 | TGN-11334c8277 | Robinson projection | TGN-11334c8277 | G000055 Cartography | 4 |  |
| batch-02 | TGN-8b11fc5ff6 | Icelandic Low | TGN-8b11fc5ff6 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-02 | TGN-cf83e6d049 | Regional planning | TGN-cf83e6d049 | G000062 Regional geography | 4 |  |
| batch-02 | TGN-4b3d10cfba | Continental rise | TGN-4b3d10cfba | G000031 Oceanography | 3 |  |
| batch-02 | TGN-f59b6e19df | Stratified sampling | TGN-f59b6e19df | G000059 Spatial statistics | 3 |  |
| batch-02 | TGN-110916d44c | Insular biogeography | TGN-110916d44c | G000032 Biogeography | 4 |  |
| batch-02 | TGN-35e3151a5c | Proglacial lake | TGN-35e3151a5c | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-b04e5328b7 | Seaside resort | TGN-b04e5328b7 | NAV-tou-setting Tourism by setting | 3 |  |
| batch-02 | TGN-dd623d80c3 | Waste hierarchy | TGN-dd623d80c3 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-02 | TGN-c3abca8923 | Baseflow | TGN-c3abca8923 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-668eb14abe | Economic union | TGN-668eb14abe | G000041 Economic geography | 4 |  |
| batch-02 | TGN-dac4598f3e | Marine sediment | TGN-dac4598f3e | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-02 | TGN-77d5232c98 | Redlining | TGN-77d5232c98 | G000042 Urban geography | 5 |  |
| batch-02 | TGN-35e19316b8 | Trilateration | TGN-35e19316b8 | G000058 GNSS | 4 |  |
| batch-02 | TGN-d78bf59c94 | Volcanic plateau | TGN-d78bf59c94 | NAV-N-91eb85885a Volcanism and volcanic products | 2 |  |
| batch-02 | TGN-b452060b1a | Back-arc basin | TGN-b452060b1a | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-02 | TGN-49bfdd3880 | Base level | TGN-49bfdd3880 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-e6bc08e510 | Freshwater ecosystem | TGN-e6bc08e510 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-71e20beaa6 | Lake stratification | TGN-71e20beaa6 | G000030 Hydrology | 2 |  |
| batch-02 | TGN-df25228f49 | Patterned ground | TGN-df25228f49 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-0a145674de | Stream gradient | TGN-0a145674de | G000030 Hydrology | 4 |  |
| batch-02 | TGN-b96f04367b | Structural adjustment | TGN-b96f04367b | NAV-dev-theories Development theories and models | 1 |  |
| batch-02 | TGN-20a97586a5 | Thermal wind | TGN-20a97586a5 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-02 | TGN-5e7320eb49 | Water conflict | TGN-5e7320eb49 | G000043 Political geography | 5 |  |
| batch-02 | TGN-20facb1494 | Buys Ballot's law | TGN-20facb1494 | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-02 | TGN-5f1bc7132c | Climate change feedbacks | TGN-5f1bc7132c | G000028 Climatology | 4 |  |
| batch-02 | TGN-cde9b33f29 | Glacial landform | TGN-cde9b33f29 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-7d648f6451 | Ice stream | TGN-7d648f6451 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-6d0ed61ada | Sub-replacement fertility | TGN-6d0ed61ada | G000039 Population | 4 |  |
| batch-02 | TGN-78efa41e64 | Urban climate | TGN-78efa41e64 | NAV-core-urb-issues Urban environmental effects | 2 |  |
| batch-02 | TGN-cde19108f2 | Bathymetric chart | TGN-cde19108f2 | G000055 Cartography | 4 |  |
| batch-02 | TGN-aa1abe95ca | Bulk density | TGN-aa1abe95ca | G000033 Soil geography | 4 |  |
| batch-02 | TGN-a92e76573a | Illuvium | TGN-a92e76573a | G000033 Soil geography | 4 |  |
| batch-02 | TGN-69774bb153 | Parent material | TGN-69774bb153 | G000033 Soil geography | 4 |  |
| batch-02 | TGN-b933cb85d1 | Quantitative revolution | TGN-b933cb85d1 | NAV-int-thought History of geographic thought | 3 |  |
| batch-02 | TGN-1da8b7c6e9 | Transverse Mercator projection | TGN-1da8b7c6e9 | G000055 Cartography | 5 |  |
| batch-02 | TGN-c028a2a427 | Bed load | TGN-c028a2a427 | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-29744f01a7 | Cultural globalization | TGN-29744f01a7 | G000040 Cultural geography | 4 |  |
| batch-02 | TGN-4912c31661 | Demographic dividend | TGN-4912c31661 | G000039 Population | 4 |  |
| batch-02 | TGN-2404453e8e | Environmental audit | TGN-2404453e8e | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-cdba84f338 | Kernel density estimation | TGN-cdba84f338 | G000059 Spatial statistics | 4 |  |
| batch-02 | TGN-4ffd8d68d7 | Nationally determined contribution | TGN-4ffd8d68d7 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-acf810a519 | Representative Concentration Pathway | TGN-acf810a519 | G000028 Climatology | 3 |  |
| batch-02 | TGN-042da76562 | Triple bottom line | TGN-042da76562 | NAV-dev-sustainability Sustainable development policy and goals | 4 |  |
| batch-02 | TGN-90702e2f11 | Earth's internal heat budget | TGN-90702e2f11 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-02 | TGN-cd3801440c | Extended producer responsibility | TGN-cd3801440c | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-02 | TGN-5fe4640277 | Georeferencing | TGN-5fe4640277 | G000056 GIS | 2 |  |
| batch-02 | TGN-8de567c875 | Glacial lake outburst flood | TGN-8de567c875 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-030cd56179 | Global change | TGN-030cd56179 | G000048 Integrated geography | 4 |  |
| batch-02 | TGN-5adb86c9dc | Mountain formation | TGN-5adb86c9dc | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-02 | TGN-0e218fa3dc | Passive margin | TGN-0e218fa3dc | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-02 | TGN-f8a02627cb | Pelagic sediment | TGN-f8a02627cb | NAV-geo-sediment Sediments and their properties | 2 |  |
| batch-02 | TGN-20ffced555 | Polar amplification | TGN-20ffced555 | G000028 Climatology | 3 |  |
| batch-02 | TGN-99ebddadec | Regional integration | TGN-99ebddadec | G000043 Political geography | 5 |  |
| batch-02 | TGN-e511c58e7c | Multiple cropping | TGN-e511c58e7c | NAV-agr-systems Agricultural systems | 1 |  |
| batch-02 | TGN-bc41f16b5a | Primary succession | TGN-bc41f16b5a | G000032 Biogeography | 4 |  |
| batch-02 | TGN-b6b4724dc8 | Radiative cooling | TGN-b6b4724dc8 | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-02 | TGN-d1fe32b2b8 | River morphology | TGN-d1fe32b2b8 | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-fe9ff7afe0 | Triangulated irregular network | TGN-fe9ff7afe0 | G000056 GIS | 4 |  |
| batch-02 | TGN-78731c98aa | Net reproduction rate | TGN-78731c98aa | G000039 Population | 4 |  |
| batch-02 | TGN-04868b0281 | Nonpoint source pollution | TGN-04868b0281 | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-02 | TGN-1f92cff43b | Population projection | TGN-1f92cff43b | G000039 Population | 10 |  |
| batch-02 | TGN-9a155864e8 | Pressure system | TGN-9a155864e8 | G000029 Meteorology | 4 |  |
| batch-02 | TGN-9eaffe0dad | Shared Socioeconomic Pathways | TGN-9eaffe0dad | G000028 Climatology | 5 |  |
| batch-02 | TGN-02b9d1319a | Species–area relationship | TGN-02b9d1319a | G000032 Biogeography | 4 |  |
| batch-02 | TGN-ba573964a6 | Aspect (geography) | TGN-ba573964a6 | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-9c01533da6 | Boundary current | TGN-9c01533da6 | G000031 Oceanography | 4 |  |
| batch-02 | TGN-83207ea824 | Climate migration | TGN-83207ea824 | G000039 Population | 4 |  |
| batch-02 | TGN-f20114e219 | Environmental standard | TGN-f20114e219 | NAV-N-411432ab38 Environmental management instruments | 1 |  |
| batch-02 | TGN-65e5386bd3 | International environmental agreement | TGN-65e5386bd3 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-a279b4073f | Oceanic zone | TGN-a279b4073f | G000031 Oceanography | 3 |  |
| batch-02 | TGN-0c3e56789a | Water mass | TGN-0c3e56789a | G000031 Oceanography | 5 |  |
| batch-02 | TGN-b305bd57ab | Geocode | TGN-b305bd57ab | G000056 GIS | 5 |  |
| batch-02 | TGN-9c902ed7fd | Greenhouse and icehouse Earth | TGN-9c902ed7fd | G000028 Climatology | 3 |  |
| batch-02 | TGN-716a1431a3 | Ice wedge | TGN-716a1431a3 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-492d4c1b21 | Inner city | TGN-492d4c1b21 | NAV-urb-structure Urban land use and internal structure | 3 |  |
| batch-02 | TGN-c1d14261e6 | Permanent crop | TGN-c1d14261e6 | NAV-agr-crops Crops and agricultural biotechnology | 2 |  |
| batch-02 | TGN-b55bd15396 | Systematic sampling | TGN-b55bd15396 | G000060 Fieldwork | 4 |  |
| batch-02 | TGN-0d6192e251 | Vertical datum | TGN-0d6192e251 | G000055 Cartography | 4 |  |
| batch-02 | TGN-043cf261f6 | Agricultural productivity | TGN-043cf261f6 | G000045 Agricultural geography | 4 |  |
| batch-02 | TGN-beba2d5217 | Antecedent drainage stream | TGN-beba2d5217 | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-4d8202c50a | Doubling time | TGN-4d8202c50a | G000039 Population | 4 |  |
| batch-02 | TGN-beff86dacd | Effluent | TGN-beff86dacd | NAV-N-3a35828875 Water quality and pollution | 2 |  |
| batch-02 | TGN-23ec85b568 | Environmental governance | TGN-23ec85b568 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-feeb3412ed | Marxist geography | TGN-feeb3412ed | NAV-int-thought History of geographic thought | 3 |  |
| batch-02 | TGN-d7e81ef30e | Moran's I | TGN-d7e81ef30e | G000059 Spatial statistics | 5 |  |
| batch-02 | TGN-6c77df08fd | Peri-urbanisation | TGN-6c77df08fd | NAV-urb-change Urbanization and urban change | 3 |  |
| batch-02 | TGN-03a0b0fdd6 | Periphery countries | TGN-03a0b0fdd6 | NAV-dev-theories Development theories and models | 1 |  |
| batch-02 | TGN-b5325b64a5 | Rocky shore | TGN-b5325b64a5 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-02 | TGN-fb187254c1 | Watershed management | - | held | 0 |  |
| batch-02 | TGN-42b8c0f5d0 | Catena (soil) | TGN-42b8c0f5d0 | G000033 Soil geography | 2 |  |
| batch-02 | TGN-6b1db31c9b | Habitat conservation | TGN-6b1db31c9b | G000032 Biogeography | 5 |  |
| batch-02 | TGN-39ec9e5477 | Inverse distance weighting | TGN-39ec9e5477 | G000059 Spatial statistics | 2 |  |
| batch-02 | TGN-173d34d7e0 | Pull-apart basin | TGN-173d34d7e0 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-02 | TGN-dbe33f48bd | Rainfed agriculture | TGN-dbe33f48bd | NAV-agr-systems Agricultural systems | 2 |  |
| batch-02 | TGN-d07efc740e | Semi-periphery countries | TGN-d07efc740e | NAV-dev-theories Development theories and models | 3 |  |
| batch-02 | TGN-60c09bae12 | Shrinking city | TGN-60c09bae12 | NAV-urb-change Urbanization and urban change | 4 |  |
| batch-02 | TGN-b5d515219e | Adaptive capacity | TGN-b5d515219e | G000044 Development | 4 |  |
| batch-02 | TGN-d93448cbfd | Key Biodiversity Area | TGN-d93448cbfd | G000032 Biogeography | 2 |  |
| batch-02 | TGN-0d7cdb66ad | Potential evapotranspiration | TGN-0d7cdb66ad | G000030 Hydrology | 3 |  |
| batch-02 | TGN-9d5e6cb5c5 | Bank erosion | TGN-9d5e6cb5c5 | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-71e5741537 | Coagulation (water treatment) | TGN-71e5741537 | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-02 | TGN-4bca978b91 | Geospatial topology | TGN-4bca978b91 | G000056 GIS | 2 |  |
| batch-02 | TGN-07061acf4c | Global commons | TGN-07061acf4c | G000043 Political geography | 4 |  |
| batch-02 | TGN-1152adf815 | Lithosphere–asthenosphere boundary | TGN-1152adf815 | G000034 Geology | 4 |  |
| batch-02 | TGN-45a9020e48 | Marine spatial planning | TGN-45a9020e48 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-02 | TGN-1508f37f78 | Maternal mortality ratio | TGN-1508f37f78 | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-02 | TGN-a201a3975d | Monocropping | TGN-a201a3975d | NAV-agr-systems Agricultural systems | 4 |  |
| batch-02 | TGN-404bb94589 | Rank–size distribution | TGN-404bb94589 | NAV-urb-systems Urban hierarchy and systems | 2 |  |
| batch-02 | TGN-cd3230fb4e | Return migration | TGN-cd3230fb4e | G000039 Population | 3 |  |
| batch-02 | TGN-4bf90d343b | Snowpack | TGN-4bf90d343b | G000030 Hydrology | 5 |  |
| batch-02 | TGN-c145de62ec | Storm cell | TGN-c145de62ec | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-02 | TGN-8f735402b3 | Wave height | TGN-8f735402b3 | G000031 Oceanography | 2 |  |
| batch-02 | TGN-d723aad687 | Circular migration | TGN-d723aad687 | G000039 Population | 4 |  |
| batch-02 | TGN-8ddffe39d5 | Environmental gradient | TGN-8ddffe39d5 | G000032 Biogeography | 5 |  |
| batch-02 | TGN-306439c000 | Global value chain | TGN-306439c000 | G000041 Economic geography | 4 |  |
| batch-02 | TGN-8f53c3d14f | Image rectification | TGN-8f53c3d14f | G000057 Remote sensing | 3 |  |
| batch-02 | TGN-52186e57a7 | Service economy | TGN-52186e57a7 | G000041 Economic geography | 4 |  |
| batch-02 | TGN-27b90405a3 | Solubility pump | TGN-27b90405a3 | G000031 Oceanography | 3 |  |
| batch-02 | TGN-378e9e163b | Sorting (sediment) | TGN-378e9e163b | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-02 | TGN-1c4134827d | Volcanic hazard | TGN-1c4134827d | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-02 | TGN-d0daac6b87 | Complete spatial randomness | TGN-d0daac6b87 | G000059 Spatial statistics | 3 |  |
| batch-02 | TGN-5ef1da2e1e | Elevational diversity gradient | TGN-5ef1da2e1e | G000032 Biogeography | 3 |  |
| batch-02 | TGN-30fa9a10a5 | Eustatic sea level | TGN-30fa9a10a5 | G000031 Oceanography | 3 |  |
| batch-02 | TGN-89f0d79c4a | Map layout | TGN-89f0d79c4a | G000055 Cartography | 4 |  |
| batch-02 | TGN-a125b0d86d | Population momentum | TGN-a125b0d86d | G000039 Population | 2 |  |
| batch-02 | TGN-95e19919ba | Cartographic design | TGN-95e19919ba | G000055 Cartography | 4 |  |
| batch-02 | TGN-1b01a52ca9 | Geoconservation | TGN-1b01a52ca9 | G000034 Geology | 4 |  |
| batch-02 | TGN-10b2db585b | Intensive crop farming | TGN-10b2db585b | NAV-agr-systems Agricultural systems | 4 |  |
| batch-02 | TGN-f533982334 | Land-use conflict | TGN-f533982334 | G000042 Urban geography | 3 |  |
| batch-02 | TGN-7e415ac22f | Tower karst | TGN-7e415ac22f | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-5fc195910e | Urban growth boundary | TGN-5fc195910e | G000042 Urban geography | 3 |  |
| batch-02 | TGN-9a42f3a2ba | Atmospheric correction | TGN-9a42f3a2ba | G000057 Remote sensing | 3 |  |
| batch-02 | TGN-c8adf3a3d0 | Chain migration | TGN-c8adf3a3d0 | G000039 Population | 3 |  |
| batch-02 | TGN-7c825ea984 | Data model (GIS) | TGN-7c825ea984 | G000056 GIS | 4 |  |
| batch-02 | TGN-02e7d1654c | Drainage density | TGN-02e7d1654c | G000030 Hydrology | 5 |  |
| batch-02 | TGN-a973e8561e | Enhanced vegetation index | TGN-a973e8561e | G000057 Remote sensing | 5 |  |
| batch-02 | TGN-e216e2230f | Hydraulic action | TGN-e216e2230f | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-b67f222563 | Radar remote sensing | TGN-b67f222563 | G000057 Remote sensing | 3 |  |
| batch-02 | TGN-edef4c202f | Ribbon development | TGN-edef4c202f | NAV-urb-structure Urban land use and internal structure | 4 |  |
| batch-02 | TGN-7c839fd1a2 | Water demand management | TGN-7c839fd1a2 | G000030 Hydrology | 3 |  |
| batch-02 | TGN-b5a9c1538f | Watershed delineation | TGN-b5a9c1538f | G000056 GIS | 4 |  |
| batch-02 | TGN-7c477f8251 | Airshed | TGN-7c477f8251 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-7d1fb0265c | Point pattern analysis | TGN-7d1fb0265c | G000059 Spatial statistics | 3 |  |
| batch-02 | TGN-64c6c8067a | Suitability analysis | TGN-64c6c8067a | G000056 GIS | 4 |  |
| batch-02 | TGN-a7f137aab4 | Thermal remote sensing | TGN-a7f137aab4 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-077005f0fa | Truncated spur | TGN-077005f0fa | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-068818a3b5 | Viewshed analysis | TGN-068818a3b5 | G000056 GIS | 3 |  |
| batch-02 | TGN-89b86ab0e6 | Language | TGN-89b86ab0e6 | G000040 Cultural geography | 3 |  |
| batch-02 | TGN-b04d58c69d | Religion | TGN-b04d58c69d | NAV-cul-religion Geography of religion | 4 |  |
| batch-02 | TGN-e3f3a94c4c | Rice | TGN-e3f3a94c4c | NAV-agr-crops Crops and agricultural biotechnology | 3 |  |
| batch-02 | TGN-f93a9137ae | Nationalism | TGN-f93a9137ae | G000043 Political geography | 4 |  |
| batch-02 | TGN-83a7238826 | Species | TGN-83a7238826 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-b0811e470d | Trade | TGN-b0811e470d | G000041 Economic geography | 5 |  |
| batch-02 | TGN-2afe7b8b3a | Cereal | TGN-2afe7b8b3a | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-02 | TGN-91a07d7911 | Imperialism | TGN-91a07d7911 | G000043 Political geography | 1 |  |
| batch-02 | TGN-61639145e0 | Language family | TGN-61639145e0 | G000040 Cultural geography | 4 |  |
| batch-02 | TGN-ec37c87c97 | Federation | TGN-ec37c87c97 | G000043 Political geography | 1 |  |
| batch-02 | TGN-de781637a9 | Unmanned aerial vehicle | TGN-de781637a9 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-e03947cc0c | Sovereignty | TGN-e03947cc0c | G000043 Political geography | 4 |  |
| batch-02 | TGN-0ae981803c | Unemployment | TGN-0ae981803c | G000041 Economic geography | 3 |  |
| batch-02 | TGN-797b5e2f80 | Solstice | TGN-797b5e2f80 | G000067 Core concepts | 5 |  |
| batch-02 | TGN-c00af4c064 | Ecliptic | TGN-c00af4c064 | G000027 Physical geography | 4 |  |
| batch-02 | TGN-20524fc4a8 | Popular culture | TGN-20524fc4a8 | G000040 Cultural geography | 4 |  |
| batch-02 | TGN-958dd493ea | Microwave | TGN-958dd493ea | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-df2bfa225e | Gravel | TGN-df2bfa225e | NAV-geo-sediment Sediments and their properties | 2 |  |
| batch-02 | TGN-2fb22c15fb | Neolithic Revolution | TGN-2fb22c15fb | G000045 Agricultural geography | 4 |  |
| batch-02 | TGN-cf20210e69 | Electromagnetic spectrum | TGN-cf20210e69 | G000057 Remote sensing | 1 |  |
| batch-02 | TGN-e85dc94f4d | Sulfur dioxide | TGN-e85dc94f4d | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-02 | TGN-5f257454e8 | Market economy | TGN-5f257454e8 | G000041 Economic geography | 4 |  |
| batch-02 | TGN-7c3c26361b | Protectionism | TGN-7c3c26361b | G000041 Economic geography | 4 |  |
| batch-02 | TGN-e38f4ebec9 | Decolonization | TGN-e38f4ebec9 | G000043 Political geography | 4 |  |
| batch-02 | TGN-1b6b5b3180 | Lignite | TGN-1b6b5b3180 | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-02 | TGN-de9a493d38 | Black body | TGN-de9a493d38 | NAV-5d7b4465e4 Radiation and the atmosphere | 3 |  |
| batch-02 | TGN-79260dcca2 | Prairie | TGN-79260dcca2 | G000032 Biogeography | 4 |  |
| batch-02 | TGN-678acf7d6a | Multiculturalism | TGN-678acf7d6a | G000040 Cultural geography | 3 |  |
| batch-02 | TGN-64c4a84d4a | Syncretism | TGN-64c4a84d4a | NAV-cul-religion Geography of religion | 1 |  |
| batch-02 | TGN-461ddeee20 | Cultural assimilation | TGN-461ddeee20 | NAV-cul-change Cultural diffusion and change | 3 |  |
| batch-02 | TGN-bd3fd7d7a9 | Intangible cultural heritage | TGN-bd3fd7d7a9 | G000040 Cultural geography | 4 |  |
| batch-02 | TGN-bb243d9907 | Stalactite | TGN-bb243d9907 | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-1ad11e7512 | Silicate mineral | TGN-1ad11e7512 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-02 | TGN-762547c0e4 | Fish farming | TGN-762547c0e4 | G000045 Agricultural geography | 2 |  |
| batch-02 | TGN-5130ce9dcb | Olivine | TGN-5130ce9dcb | NAV-0b7c962554 Mineral properties and deposits | 2 |  |
| batch-02 | TGN-abdc47930f | Stalagmite | TGN-abdc47930f | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-8a43eb8a27 | Irredentism | TGN-8a43eb8a27 | G000043 Political geography | 3 |  |
| batch-02 | TGN-251edc0eb5 | Metadata | TGN-251edc0eb5 | G000056 GIS | 3 |  |
| batch-02 | TGN-3273cfdcc4 | Neocolonialism | TGN-3273cfdcc4 | G000044 Development | 3 |  |
| batch-02 | TGN-9e73c0cb62 | Amphibole | TGN-9e73c0cb62 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-02 | TGN-2fa08fc088 | Animal migration | TGN-2fa08fc088 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-c480d0fef5 | Heavy metals | TGN-c480d0fef5 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-02 | TGN-93a674176c | Stefan–Boltzmann law | TGN-93a674176c | NAV-5d7b4465e4 Radiation and the atmosphere | 3 |  |
| batch-02 | TGN-a0f38a3f22 | Hygrometer | TGN-a0f38a3f22 | G000029 Meteorology | 2 |  |
| batch-02 | TGN-39d2e1f642 | Failed state | TGN-39d2e1f642 | G000043 Political geography | 3 |  |
| batch-02 | TGN-b11ab94fef | Human capital flight | TGN-b11ab94fef | G000039 Population | 4 |  |
| batch-02 | TGN-b1e86e47f5 | Photovoltaics | TGN-b1e86e47f5 | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-02 | TGN-9968b0070b | Acculturation | TGN-9968b0070b | NAV-cul-change Cultural diffusion and change | 1 |  |
| batch-02 | TGN-47c374017a | Demilitarized zone | TGN-47c374017a | G000043 Political geography | 5 |  |
| batch-02 | TGN-a504239394 | Gerrymandering | TGN-a504239394 | G000043 Political geography | 2 |  |
| batch-02 | TGN-0241a6aec8 | Saffir–Simpson scale | TGN-0241a6aec8 | G000029 Meteorology | 4 |  |
| batch-02 | TGN-1482e3a57c | Secularization | TGN-1482e3a57c | NAV-cul-religion Geography of religion | 5 |  |
| batch-02 | TGN-7587f8766f | Bituminous coal | TGN-7587f8766f | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-02 | TGN-5f131688e5 | Free-trade zone | TGN-5f131688e5 | G000041 Economic geography | 3 |  |
| batch-02 | TGN-02e9491241 | Oil spill | TGN-02e9491241 | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-02 | TGN-e2fb981ba9 | Spheroid | TGN-e2fb981ba9 | G000055 Cartography | 4 |  |
| batch-02 | TGN-ca59f9f287 | Staple food | TGN-ca59f9f287 | G000045 Agricultural geography | 3 |  |
| batch-02 | TGN-bc170b8024 | Stereoscopy | TGN-bc170b8024 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-dcc2f4716c | Wien's displacement law | TGN-dcc2f4716c | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-02 | TGN-a18a7cc7c9 | Ethnicity | TGN-a18a7cc7c9 | G000040 Cultural geography | 3 |  |
| batch-02 | TGN-67edbd7535 | Tree line | TGN-67edbd7535 | G000032 Biogeography | 4 |  |
| batch-02 | TGN-e641f29f9c | Water resources | TGN-e641f29f9c | G000030 Hydrology | 4 |  |
| batch-02 | TGN-7a18357a35 | Organic matter | TGN-7a18357a35 | G000033 Soil geography | 4 |  |
| batch-02 | TGN-6ce4a6d44c | Low-pressure area | TGN-6ce4a6d44c | G000029 Meteorology | 4 |  |
| batch-02 | TGN-044562ecb2 | Time series | TGN-044562ecb2 | G000059 Spatial statistics | 5 |  |
| batch-02 | TGN-57189dc60a | Economic integration | TGN-57189dc60a | G000041 Economic geography | 4 |  |
| batch-02 | TGN-b501f60256 | Linear regression | TGN-b501f60256 | G000059 Spatial statistics | 4 |  |
| batch-02 | TGN-80b1651475 | Food loss and waste | - | held | 0 |  |
| batch-02 | TGN-f0f11c543d | Precious metal | TGN-f0f11c543d | NAV-0b7c962554 Mineral properties and deposits | 2 |  |
| batch-02 | TGN-39e935c2d6 | Satellite imagery | TGN-39e935c2d6 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-8ed096c888 | Aftershock | TGN-8ed096c888 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-02 | TGN-be6b9cac20 | Fordism | TGN-be6b9cac20 | NAV-eco-industry Industry and industrial location | 3 |  |
| batch-02 | TGN-fdf2632a8b | Knowledge economy | TGN-fdf2632a8b | G000041 Economic geography | 4 |  |
| batch-02 | TGN-0adf2731f7 | Marine transgression | TGN-0adf2731f7 | G000034 Geology | 4 |  |
| batch-02 | TGN-0b766e900c | Radiometric dating | TGN-0b766e900c | G000034 Geology | 4 |  |
| batch-02 | TGN-254dfdc89d | Volcanic explosivity index | TGN-254dfdc89d | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-02 | TGN-4e75e6399e | Devolution | TGN-4e75e6399e | G000043 Political geography | 4 |  |
| batch-02 | TGN-cc993ba560 | Internally displaced person | TGN-cc993ba560 | G000039 Population | 5 |  |
| batch-02 | TGN-adec82e3f1 | Market town | TGN-adec82e3f1 | G000042 Urban geography | 1 |  |
| batch-02 | TGN-dbc8d927df | Trophic level | TGN-dbc8d927df | G000032 Biogeography | 3 |  |
| batch-02 | TGN-f6a60f9193 | Denitrification | TGN-f6a60f9193 | G000033 Soil geography | 3 |  |
| batch-02 | TGN-bba4bb9939 | Ecological pyramid | TGN-bba4bb9939 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-f41e9bd6ed | Nitrification | TGN-f41e9bd6ed | G000033 Soil geography | 4 |  |
| batch-02 | TGN-b7ab4a8bb0 | Polar orbit | TGN-b7ab4a8bb0 | NAV-0e9971f861 Satellites and orbits | 4 |  |
| batch-02 | TGN-f9ba9ec167 | Temperate rainforest | TGN-f9ba9ec167 | G000032 Biogeography | 1 |  |
| batch-02 | TGN-dc3cb45a2c | Territorial dispute | TGN-dc3cb45a2c | G000043 Political geography | 2 |  |
| batch-02 | TGN-008717a042 | Forced displacement | TGN-008717a042 | G000039 Population | 4 |  |
| batch-02 | TGN-167e06333a | Chaparral | TGN-167e06333a | G000032 Biogeography | 3 |  |
| batch-02 | TGN-d8e30c336d | Financial centre | TGN-d8e30c336d | G000041 Economic geography | 2 |  |
| batch-02 | TGN-6945ac4717 | Hard water | TGN-6945ac4717 | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-02 | TGN-5fd3361ff1 | Lustre (mineralogy) | TGN-5fd3361ff1 | NAV-0b7c962554 Mineral properties and deposits | 5 |  |
| batch-02 | TGN-59c493e201 | Siberian high | TGN-59c493e201 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-02 | TGN-525597bd4a | Autocorrelation | TGN-525597bd4a | G000059 Spatial statistics | 3 |  |
| batch-02 | TGN-2e37e42e32 | Biomagnification | TGN-2e37e42e32 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-02 | TGN-c52a89ef9d | Centroid | TGN-c52a89ef9d | G000059 Spatial statistics | 3 |  |
| batch-02 | TGN-00f1c49b37 | Emissivity | TGN-00f1c49b37 | G000057 Remote sensing | 1 |  |
| batch-02 | TGN-dd17a6fae9 | Eye (cyclone) | TGN-dd17a6fae9 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-02 | TGN-6359232bb0 | Grid plan | TGN-6359232bb0 | NAV-urb-structure Urban land use and internal structure | 3 |  |
| batch-02 | TGN-03857ec4a1 | Conformal map | TGN-03857ec4a1 | G000055 Cartography | 4 |  |
| batch-02 | TGN-7fbc1ac6ae | Environmental policy | TGN-7fbc1ac6ae | NAV-N-411432ab38 Environmental management instruments | 5 |  |
| batch-02 | TGN-024497f26f | Volcanic cone | TGN-024497f26f | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-02 | TGN-8b21388784 | Gated community | TGN-8b21388784 | NAV-urb-structure Urban land use and internal structure | 4 |  |
| batch-02 | TGN-5abc2f2541 | Linear settlement | TGN-5abc2f2541 | G000042 Urban geography | 4 |  |
| batch-02 | TGN-fc47ae07cf | Material culture | TGN-fc47ae07cf | G000040 Cultural geography | 2 |  |
| batch-02 | TGN-fe483fd387 | Percolation | TGN-fe483fd387 | G000030 Hydrology | 3 |  |
| batch-02 | TGN-15329ac5e3 | Crater | TGN-15329ac5e3 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-02 | TGN-8b15e03dc2 | Population dynamics | TGN-8b15e03dc2 | G000039 Population | 6 |  |
| batch-02 | TGN-00603e4947 | Pigouvian tax | TGN-00603e4947 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-620d8c8189 | Wind rose | TGN-620d8c8189 | G000029 Meteorology | 4 |  |
| batch-02 | TGN-1fa317ac0b | Diffuse reflection | TGN-1fa317ac0b | G000057 Remote sensing | 5 |  |
| batch-02 | TGN-f6eb7895fd | Specular reflection | TGN-f6eb7895fd | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-968546583a | Gangue | TGN-968546583a | NAV-0b7c962554 Mineral properties and deposits | 5 |  |
| batch-02 | TGN-bf5271c090 | Maritime boundary | TGN-bf5271c090 | G000043 Political geography | 4 |  |
| batch-02 | TGN-4dc9f3869e | Biological dispersal | TGN-4dc9f3869e | G000032 Biogeography | 4 |  |
| batch-02 | TGN-146c7dd97d | Cultural area | TGN-146c7dd97d | G000040 Cultural geography | 1 |  |
| batch-02 | TGN-800e4d642c | Eruption column | TGN-800e4d642c | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-02 | TGN-ec7ac8c9a8 | Lambert conformal conic projection | TGN-ec7ac8c9a8 | G000055 Cartography | 4 |  |
| batch-02 | TGN-e3f6facbb4 | Mechanised agriculture | TGN-e3f6facbb4 | G000045 Agricultural geography | 3 |  |
| batch-02 | TGN-a80aaca4fb | Middle income trap | TGN-a80aaca4fb | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-02 | TGN-e4843b5b36 | Gender Inequality Index | TGN-e4843b5b36 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-02 | TGN-9f0245344b | Human sex ratio | TGN-9f0245344b | G000039 Population | 4 |  |
| batch-02 | TGN-8745d5819b | Rural development | TGN-8745d5819b | G000044 Development | 4 |  |
| batch-02 | TGN-d92b02dc3a | Sacred space | TGN-d92b02dc3a | NAV-cul-religion Geography of religion | 4 |  |
| batch-02 | TGN-c921dc8344 | Surface mining | TGN-c921dc8344 | G000041 Economic geography | 5 |  |
| batch-02 | TGN-9aa929d7e3 | Limiting factor | TGN-9aa929d7e3 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-8c1ebb30f9 | Malthusian growth model | TGN-8c1ebb30f9 | G000039 Population | 4 |  |
| batch-02 | TGN-2ab34b6c91 | Mountain chain | TGN-2ab34b6c91 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-8ea618fe42 | Placer deposit | TGN-8ea618fe42 | NAV-0b7c962554 Mineral properties and deposits | 1 |  |
| batch-02 | TGN-176b942052 | Pyramidal peak | TGN-176b942052 | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-b5baa4a70e | Confusion matrix | TGN-b5baa4a70e | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-cbd8857255 | Discharge regime | TGN-cbd8857255 | G000030 Hydrology | 5 |  |
| batch-02 | TGN-93880b9c9c | Landfall | TGN-93880b9c9c | NAV-e6b5856f92 Storms and cyclones | 3 |  |
| batch-02 | TGN-f15a89ec63 | Maquiladora | TGN-f15a89ec63 | NAV-eco-industry Industry and industrial location | 3 |  |
| batch-02 | TGN-202dfce743 | Package tour | TGN-202dfce743 | NAV-tou-types Types of tourism | 2 |  |
| batch-02 | TGN-9380c93dfb | Primate city | TGN-9380c93dfb | NAV-urb-systems Urban hierarchy and systems | 1 |  |
| batch-02 | TGN-977889545b | Black carbon | TGN-977889545b | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-02 | TGN-b46347bea6 | Disturbance (ecology) | TGN-b46347bea6 | G000032 Biogeography | 3 |  |
| batch-02 | TGN-d4c400c709 | Local extinction | TGN-d4c400c709 | G000032 Biogeography | 4 |  |
| batch-02 | TGN-774f40267f | Partial melting | TGN-774f40267f | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-02 | TGN-c2c5bcec4b | Post-Fordism | TGN-c2c5bcec4b | NAV-eco-industry Industry and industrial location | 1 |  |
| batch-02 | TGN-5052e7b968 | Prospecting | TGN-5052e7b968 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-02 | TGN-48f8712942 | Supercontinent cycle | TGN-48f8712942 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-02 | TGN-a5f16f88d7 | Wilson Cycle | TGN-a5f16f88d7 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-02 | TGN-4fc0e2bc80 | Current (hydrology) | TGN-4fc0e2bc80 | G000031 Oceanography | 2 |  |
| batch-02 | TGN-37f494b20b | Disjunct distribution | TGN-37f494b20b | G000032 Biogeography | 3 |  |
| batch-02 | TGN-e246146541 | Orthographic map projection | TGN-e246146541 | G000055 Cartography | 3 |  |
| batch-02 | TGN-9f8ca5e2b8 | Cartagena Protocol on Biosafety | TGN-9f8ca5e2b8 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-02 | TGN-57dfcb2cea | Cementation (geology) | TGN-57dfcb2cea | G000034 Geology | 4 |  |
| batch-02 | TGN-4156f71ca0 | Compact city | TGN-4156f71ca0 | G000042 Urban geography | 4 |  |
| batch-02 | TGN-eb2c392625 | Convergence zone | TGN-eb2c392625 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-02 | TGN-44929c6c0b | GNSS augmentation | TGN-44929c6c0b | G000058 GNSS | 3 |  |
| batch-02 | TGN-0e1fabeb42 | Land grabbing | TGN-0e1fabeb42 | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-02 | TGN-30e894232c | Leachate | TGN-30e894232c | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-02 | TGN-116e71f4c6 | Solutional cave | TGN-116e71f4c6 | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-a809d04b93 | Cross-bedding | TGN-a809d04b93 | NAV-geo-sediment Sediments and their properties | 2 |  |
| batch-02 | TGN-5a897ff5e7 | Sinusoidal projection | TGN-5a897ff5e7 | G000055 Cartography | 2 |  |
| batch-02 | TGN-a74b73ba23 | Stratigraphic column | TGN-a74b73ba23 | G000034 Geology | 4 |  |
| batch-02 | TGN-3cfe232898 | Thermal low | TGN-3cfe232898 | G000029 Meteorology | 4 |  |
| batch-02 | TGN-dd3440dd09 | Backscatter | TGN-dd3440dd09 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-be94ac830e | Continental divide | TGN-be94ac830e | G000030 Hydrology | 4 |  |
| batch-02 | TGN-bc6e0afd2a | Ethnic enclave | TGN-bc6e0afd2a | G000042 Urban geography | 4 |  |
| batch-02 | TGN-9fd5dfe305 | Flying geese paradigm | TGN-9fd5dfe305 | NAV-dev-theories Development theories and models | 4 |  |
| batch-02 | TGN-3aff300c61 | Ground-level ozone | TGN-3aff300c61 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-e4a1c2d8dd | Multipath propagation | TGN-e4a1c2d8dd | G000058 GNSS | 4 |  |
| batch-02 | TGN-981bd7bec1 | Spectral resolution | TGN-981bd7bec1 | G000057 Remote sensing | 3 |  |
| batch-02 | TGN-7a78f4b01b | Atmospheric instability | TGN-7a78f4b01b | G000029 Meteorology | 4 |  |
| batch-02 | TGN-bf2815984e | Early warning system | TGN-bf2815984e | G000048 Integrated geography | 5 |  |
| batch-02 | TGN-df2842946c | Emission standard | TGN-df2842946c | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-71cb307eb4 | Energy intensity | TGN-71cb307eb4 | G000041 Economic geography | 4 |  |
| batch-02 | TGN-f9ed77f71b | Trophic cascade | TGN-f9ed77f71b | G000032 Biogeography | 4 |  |
| batch-02 | TGN-d5c2468208 | Underdevelopment | TGN-d5c2468208 | NAV-dev-theories Development theories and models | 4 |  |
| batch-02 | TGN-357f4eb0f9 | Deglaciation | TGN-357f4eb0f9 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-65d3f1c7d3 | Diurnal temperature variation | TGN-65d3f1c7d3 | G000028 Climatology | 4 |  |
| batch-02 | TGN-b48291d54b | Goode homolosine projection | TGN-b48291d54b | G000055 Cartography | 4 |  |
| batch-02 | TGN-24a3075b2d | Hawaii hotspot | TGN-24a3075b2d | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-02 | TGN-c0def1c39c | Teleconnection | TGN-c0def1c39c | G000028 Climatology | 3 |  |
| batch-02 | TGN-b6e1edf01c | Beach nourishment | TGN-b6e1edf01c | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-02 | TGN-9980336e64 | Extensional tectonics | TGN-9980336e64 | G000034 Geology | 4 |  |
| batch-02 | TGN-95375b48fe | Functional urban area | TGN-95375b48fe | NAV-urb-systems Urban hierarchy and systems | 4 |  |
| batch-02 | TGN-52778e2435 | Multidimensional Poverty Index | TGN-52778e2435 | NAV-dev-indicators Development indicators and country groups | 2 |  |
| batch-02 | TGN-92a0712ccc | Quadrat | TGN-92a0712ccc | G000060 Fieldwork | 1 |  |
| batch-02 | TGN-95f53ea02b | Regional development | TGN-95f53ea02b | G000044 Development | 4 |  |
| batch-02 | TGN-2698471219 | Snowball sampling | TGN-2698471219 | G000060 Fieldwork | 3 |  |
| batch-02 | TGN-043f6161e3 | Climatological normal | TGN-043f6161e3 | G000028 Climatology | 3 |  |
| batch-02 | TGN-ffbb6ec1b2 | Compaction (geology) | TGN-ffbb6ec1b2 | G000034 Geology | 5 |  |
| batch-02 | TGN-72bf0efda9 | Export-oriented industrialization | TGN-72bf0efda9 | NAV-dev-theories Development theories and models | 4 |  |
| batch-02 | TGN-da4a495cb6 | Nature tourism | TGN-da4a495cb6 | NAV-tou-types Types of tourism | 3 |  |
| batch-02 | TGN-ff83d0bd8f | Sedimentary structures | TGN-ff83d0bd8f | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-02 | TGN-25639a4866 | Alpine transhumance | TGN-25639a4866 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-02 | TGN-b7c8bea3ac | Aridification | TGN-b7c8bea3ac | G000028 Climatology | 4 |  |
| batch-02 | TGN-8f6e3ad261 | Dual-sector model | TGN-8f6e3ad261 | NAV-dev-theories Development theories and models | 5 |  |
| batch-02 | TGN-5d98ff7011 | Environmental indicator | TGN-5d98ff7011 | G000048 Integrated geography | 3 |  |
| batch-02 | TGN-cc19f469f1 | Gender Empowerment Measure | TGN-cc19f469f1 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-02 | TGN-05ff979f33 | Point source pollution | TGN-05ff979f33 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-02 | TGN-b148981fd0 | Reurbanisation | TGN-b148981fd0 | NAV-urb-change Urbanization and urban change | 3 |  |
| batch-02 | TGN-ed3ed7a0b4 | Alpine föhn | TGN-ed3ed7a0b4 | G000029 Meteorology | 5 |  |
| batch-02 | TGN-1e7cf7689b | Big push model | TGN-1e7cf7689b | NAV-dev-theories Development theories and models | 4 |  |
| batch-02 | TGN-f021e907b3 | Elastic-rebound theory | TGN-f021e907b3 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-02 | TGN-92758446c4 | Ground sample distance | TGN-92758446c4 | G000057 Remote sensing | 3 |  |
| batch-02 | TGN-bf906cb479 | Seismic hazard | TGN-bf906cb479 | NAV-N-6287b86599 Earthquakes and their measurement | 3 |  |
| batch-02 | TGN-2b9bda7eaa | Temporal resolution | TGN-2b9bda7eaa | G000057 Remote sensing | 2 |  |
| batch-02 | TGN-813caa17f1 | Volunteered geographic information | TGN-813caa17f1 | G000056 GIS | 4 |  |
| batch-02 | TGN-a35c200a03 | Collaborative mapping | TGN-a35c200a03 | G000055 Cartography | 1 |  |
| batch-02 | TGN-33c0d052e2 | Economic corridor | TGN-33c0d052e2 | G000041 Economic geography | 5 |  |
| batch-02 | TGN-ee07d0e1a1 | Energy consumption | TGN-ee07d0e1a1 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-02 | TGN-e61fc6a132 | Gelifluction | TGN-e61fc6a132 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-b11232b2e0 | Human population projections | TGN-1f92cff43b | G000039 Population | 10 |  |
| batch-02 | TGN-156474623b | Improved water source | TGN-156474623b | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-02 | TGN-abe47d8e45 | Roundness (geology) | TGN-abe47d8e45 | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-02 | TGN-3b248a6b48 | Rural settlement | TGN-3b248a6b48 | G000038 Human geography | 3 |  |
| batch-02 | TGN-7f36955bc9 | Semi-structured interview | TGN-7f36955bc9 | G000060 Fieldwork | 2 |  |
| batch-02 | TGN-13e9b71aac | Universal Soil Loss Equation | TGN-13e9b71aac | G000033 Soil geography | 3 |  |
| batch-02 | TGN-bf9c5a427d | Adaptive management | TGN-bf9c5a427d | NAV-N-411432ab38 Environmental management instruments | 5 |  |
| batch-02 | TGN-4faaf569ad | Adult mortality | TGN-4faaf569ad | G000039 Population | 1 |  |
| batch-02 | TGN-a1ba97b718 | Assimilative capacity | TGN-a1ba97b718 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-3b9059894a | Attrition (erosion) | TGN-3b9059894a | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-47024bf0c4 | Fragile state | TGN-47024bf0c4 | G000044 Development | 4 |  |
| batch-02 | TGN-00317362f8 | Geothermal activity | TGN-00317362f8 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-02 | TGN-4152f76f43 | Low-velocity zone | TGN-4152f76f43 | G000034 Geology | 3 |  |
| batch-02 | TGN-8a67e32e95 | Maximum sustainable yield | TGN-8a67e32e95 | G000048 Integrated geography | 5 |  |
| batch-02 | TGN-5889a20560 | Poverty map | TGN-5889a20560 | NAV-dev-poverty Poverty and inequality | 4 |  |
| batch-02 | TGN-3baa9395a8 | Push moraine | TGN-3baa9395a8 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-d2a3a01ebd | Resource war | TGN-d2a3a01ebd | G000043 Political geography | 4 |  |
| batch-02 | TGN-e6bbf85fab | River channel migration | TGN-e6bbf85fab | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-b53330b42e | Sinuosity | TGN-b53330b42e | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-b7b0f6727e | Thornthwaite climate classification | TGN-b7b0f6727e | G000028 Climatology | 3 |  |
| batch-02 | TGN-6b6102a8fc | Continental arc | TGN-6b6102a8fc | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-02 | TGN-2a26d08abd | Core city | TGN-2a26d08abd | NAV-urb-systems Urban hierarchy and systems | 3 |  |
| batch-02 | TGN-e523130b3f | Earthquake preparedness | TGN-e523130b3f | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-02 | TGN-31039733c1 | Geopolitik | TGN-31039733c1 | G000043 Political geography | 4 |  |
| batch-02 | TGN-e675caef99 | Image fusion | TGN-e675caef99 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-56eafac0ef | Informal housing | TGN-56eafac0ef | NAV-urb-issues Urban functions and problems | 5 |  |
| batch-02 | TGN-903b5d123f | Pyroclastic fall | TGN-903b5d123f | NAV-N-91eb85885a Volcanism and volcanic products | 2 |  |
| batch-02 | TGN-ec1d97c142 | River rejuvenation | TGN-ec1d97c142 | G000001 Geomorphology | 3 |  |
| batch-02 | TGN-6be336a0a6 | Secondary treatment | TGN-6be336a0a6 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-02 | TGN-b6c3150160 | Soil carbon | TGN-b6c3150160 | G000033 Soil geography | 4 |  |
| batch-02 | TGN-a94a439b45 | Stream load | TGN-a94a439b45 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-a65baaba23 | Backshore | TGN-a65baaba23 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-02 | TGN-d0d9e749c4 | Coupled human–environment system | TGN-d0d9e749c4 | G000048 Integrated geography | 4 |  |
| batch-02 | TGN-0326709bbd | DPSIR | TGN-0326709bbd | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-02 | TGN-2479ab343b | Footloose industry | TGN-2479ab343b | NAV-eco-industry Industry and industrial location | 4 |  |
| batch-02 | TGN-b592271a48 | Groundwater flow | TGN-b592271a48 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-a2ccd7249c | Interflow | TGN-a2ccd7249c | G000030 Hydrology | 4 |  |
| batch-02 | TGN-ae487d9054 | Overurbanization | TGN-ae487d9054 | NAV-urb-change Urbanization and urban change | 5 |  |
| batch-02 | TGN-f2bb49f418 | Peri-urban agriculture | TGN-f2bb49f418 | G000045 Agricultural geography | 5 |  |
| batch-02 | TGN-0f10b2793c | Potentiometric surface | TGN-0f10b2793c | G000030 Hydrology | 3 |  |
| batch-02 | TGN-e5fb656f06 | Push broom scanner | TGN-e5fb656f06 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-d6c1652759 | Residence time | TGN-d6c1652759 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-e1f1bacc92 | River incision | TGN-e1f1bacc92 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-031c7cadb1 | Sheet erosion | TGN-031c7cadb1 | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-4655b6eea1 | Soil salinity control | TGN-4655b6eea1 | G000033 Soil geography | 1 |  |
| batch-02 | TGN-f94381d071 | Tectonic subsidence | TGN-f94381d071 | G000034 Geology | 4 |  |
| batch-02 | TGN-2f10aa8b75 | Vernacular geography | TGN-2f10aa8b75 | G000062 Regional geography | 3 |  |
| batch-02 | TGN-97d85c4fd7 | Weak and strong sustainability | TGN-97d85c4fd7 | NAV-dev-sustainability Sustainable development policy and goals | 4 |  |
| batch-02 | TGN-bee8ff45bf | Autogenic succession | TGN-bee8ff45bf | G000032 Biogeography | 4 |  |
| batch-02 | TGN-82a55ba80e | Ecological goods and services | TGN-82a55ba80e | G000032 Biogeography | 4 |  |
| batch-02 | TGN-df3bd77e47 | Flood forecasting | TGN-df3bd77e47 | G000030 Hydrology | 4 |  |
| batch-02 | TGN-048a9deebc | Global production network | TGN-048a9deebc | G000041 Economic geography | 2 |  |
| batch-02 | TGN-043ac7b53e | Interlocking spur | TGN-043ac7b53e | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-8aa87a4a0d | Morphoclimatic zones | TGN-8aa87a4a0d | G000001 Geomorphology | 4 |  |
| batch-02 | TGN-f3350d9048 | New towns movement | TGN-f3350d9048 | G000042 Urban geography | 2 |  |
| batch-02 | TGN-e5e2f66c68 | Open-pit mining | TGN-e5e2f66c68 | NAV-N-6c08c54cad Geological resources | 3 |  |
| batch-02 | TGN-2ac8638557 | Proximity analysis | TGN-2ac8638557 | G000056 GIS | 4 |  |
| batch-02 | TGN-c90a1b66ee | Rangeland management | TGN-c90a1b66ee | NAV-agr-land-use Agricultural land use and location | 3 |  |
| batch-02 | TGN-c3f87965ab | Threshold population | TGN-c3f87965ab | NAV-urb-systems Urban hierarchy and systems | 4 |  |
| batch-02 | TGN-418f43c70a | Throughfall | TGN-418f43c70a | G000030 Hydrology | 4 |  |
| batch-02 | TGN-005a8a47e0 | Whisk broom scanner | TGN-005a8a47e0 | G000057 Remote sensing | 4 |  |
| batch-02 | TGN-1d3ef2c813 | Zelinsky Model | TGN-1d3ef2c813 | G000039 Population | 3 |  |
| batch-02 | TGN-500129dfd7 | Area source pollution | TGN-500129dfd7 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-02 | TGN-d764bc44bf | Cambic horizon | TGN-d764bc44bf | G000033 Soil geography | 3 |  |
| batch-02 | TGN-81890d0958 | Erodibility | TGN-81890d0958 | G000033 Soil geography | 4 |  |
| batch-02 | TGN-5b1491157e | Indicator bacteria | TGN-5b1491157e | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-02 | TGN-2b4e880378 | Intermediate-depth earthquake | TGN-2b4e880378 | NAV-N-6287b86599 Earthquakes and their measurement | 5 |  |
| batch-02 | TGN-848e74905d | Local multiplier effect | TGN-848e74905d | G000041 Economic geography | 4 |  |
| batch-02 | TGN-54a2c21a44 | Podsolisation | TGN-54a2c21a44 | G000033 Soil geography | 4 |  |
| batch-02 | TGN-804d41c042 | Relative sea level | TGN-804d41c042 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-02 | TGN-295fa981c3 | Site and services | TGN-295fa981c3 | NAV-urb-issues Urban functions and problems | 1 |  |
| batch-02 | TGN-e49f86ec9c | Slope stability | TGN-e49f86ec9c | G000001 Geomorphology | 5 |  |
| batch-02 | TGN-5b91df1a62 | Stemflow | TGN-5b91df1a62 | G000030 Hydrology | 5 |  |
| batch-02 | TGN-f9fb7ad7ed | Step migration | TGN-f9fb7ad7ed | G000039 Population | 4 |  |
| batch-02 | TGN-e6ba87d814 | Tornado intensity | TGN-e6ba87d814 | NAV-e6b5856f92 Storms and cyclones | 2 |  |
| batch-02 | TGN-63e1e59869 | Coastal hazards | TGN-63e1e59869 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-02 | TGN-4de3d67146 | Commuting zone | TGN-4de3d67146 | G000042 Urban geography | 4 |  |
| batch-02 | TGN-d6bbbc4ce8 | Control segment | TGN-d6bbbc4ce8 | G000058 GNSS | 3 |  |
| batch-02 | TGN-91a6e1d474 | Cultural services | TGN-91a6e1d474 | G000032 Biogeography | 2 |  |
| batch-02 | TGN-44e77ce478 | Cyclonic and anticyclonic rotation | TGN-44e77ce478 | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-02 | TGN-3cf2902e91 | Hard engineering | TGN-3cf2902e91 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-02 | TGN-6a4b462409 | Hillslope | TGN-6a4b462409 | G000001 Geomorphology | 2 |  |
| batch-02 | TGN-c2236969cd | Hot spot analysis | TGN-c2236969cd | G000059 Spatial statistics | 2 |  |
| batch-02 | TGN-468705d656 | Inbound tourism | TGN-468705d656 | NAV-tou-visitors Visitor and travel classifications | 2 |  |
| batch-03 | TGN-79151713ab | Least-cost path analysis | TGN-79151713ab | G000056 GIS | 5 |  |
| batch-03 | TGN-760a24f85c | Least-cost theory | TGN-760a24f85c | NAV-eco-industry Industry and industrial location | 2 |  |
| batch-03 | TGN-921809aa07 | Linear dune | TGN-921809aa07 | G000002 Aeolian geomorphology | 2 |  |
| batch-03 | TGN-1aa1d29e19 | Localization and Urbanization Economies | TGN-1aa1d29e19 | G000041 Economic geography | 5 |  |
| batch-03 | TGN-1684ee27f3 | Mitigation hierarchy | TGN-1684ee27f3 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-03 | TGN-6f416bed03 | Old-age dependency ratio | TGN-6f416bed03 | G000039 Population | 4 |  |
| batch-03 | TGN-f4225d78d0 | Outbound tourism | TGN-f4225d78d0 | NAV-tou-visitors Visitor and travel classifications | 3 |  |
| batch-03 | TGN-fd3494b0db | Plot sampling | TGN-fd3494b0db | G000060 Fieldwork | 4 |  |
| batch-03 | TGN-1480947a5b | Polar cell | TGN-1480947a5b | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-03 | TGN-a3fc766912 | Regulating services | TGN-a3fc766912 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-ce3581d236 | Relief map | TGN-ce3581d236 | G000055 Cartography | 3 |  |
| batch-03 | TGN-11852396a9 | Residential segregation | TGN-11852396a9 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-6147d9d0c0 | Rimland theory | TGN-6147d9d0c0 | G000043 Political geography | 5 |  |
| batch-03 | TGN-25a12b6d9d | Salinization | TGN-63beac70db | G000033 Soil geography | 7 |  |
| batch-03 | TGN-7e032e6665 | Secondary city | TGN-7e032e6665 | NAV-urb-systems Urban hierarchy and systems | 5 |  |
| batch-03 | TGN-88d9a8c361 | Stream capacity | TGN-88d9a8c361 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-8bfaeb046b | Stream competency | TGN-8bfaeb046b | G000030 Hydrology | 4 |  |
| batch-03 | TGN-4af84ab5c5 | Stunting | TGN-4af84ab5c5 | NAV-agr-food-security Food security | 4 |  |
| batch-03 | TGN-40b2fb5324 | Supporting services | TGN-40b2fb5324 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-3eafc241e7 | Vital rates | TGN-3eafc241e7 | G000039 Population | 4 |  |
| batch-03 | TGN-15b191c945 | Water, energy and food security nexus | TGN-15b191c945 | G000048 Integrated geography | 3 |  |
| batch-03 | TGN-8d651f8567 | Wind abrasion | TGN-8d651f8567 | G000002 Aeolian geomorphology | 2 |  |
| batch-03 | TGN-6bb5bf2094 | Youth dependency ratio | TGN-6bb5bf2094 | G000039 Population | 4 |  |
| batch-03 | TGN-146b6bc1b6 | Fracking | TGN-5db7d98820 | G000034 Geology | 8 |  |
| batch-03 | TGN-b721fc8ac6 | Ice calving | TGN-b721fc8ac6 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-6ef1b0826b | Maritime transport | TGN-6ef1b0826b | G000041 Economic geography | 4 |  |
| batch-03 | TGN-f85cae2975 | Marine coastal ecosystem | - | held | 0 |  |
| batch-03 | TGN-5071b0f563 | Sedimentary budget | TGN-5e501ddfe7 | G000001 Geomorphology | 7 |  |
| batch-03 | TGN-634dbd253b | Water extraction | TGN-a7a6cbbb5d | G000030 Hydrology | 7 |  |
| batch-03 | TGN-2be9e4f5b2 | Urban microclimate | TGN-2be9e4f5b2 | NAV-core-urb-issues Urban environmental effects | 3 |  |
| batch-03 | TGN-1708813448 | Recycling | TGN-1708813448 | G000048 Integrated geography | 3 |  |
| batch-03 | TGN-88ecee58dd | Biofuel | TGN-88ecee58dd | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-03 | TGN-a8d78c26a1 | Summit | TGN-a8d78c26a1 | G000001 Geomorphology | 5 |  |
| batch-03 | TGN-6230a198f9 | Reclaimed water | TGN-6230a198f9 | G000030 Hydrology | 3 |  |
| batch-03 | TGN-e6a8ed84e0 | Rain garden | TGN-e6a8ed84e0 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-16539ca077 | Efficient energy use | TGN-16539ca077 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-03 | TGN-be63033a01 | Bioturbation | TGN-be63033a01 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-b5c5b21d01 | Permaculture | TGN-b5c5b21d01 | NAV-agr-systems Agricultural systems | 2 |  |
| batch-03 | TGN-e8aeddb4f0 | Green roof | TGN-e8aeddb4f0 | G000042 Urban geography | 3 |  |
| batch-03 | TGN-ff5f8ffc77 | No-till farming | TGN-ff5f8ffc77 | G000045 Agricultural geography | 2 |  |
| batch-03 | TGN-86e23cfc03 | Tide pool | TGN-86e23cfc03 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-2dff0fb8bf | Hypoxia (environmental) | TGN-2dff0fb8bf | NAV-core-pollution Pollution and environmental degradation | 1 |  |
| batch-03 | TGN-921ea62bd4 | Steady-state economy | TGN-921ea62bd4 | G000041 Economic geography | 3 |  |
| batch-03 | TGN-5f18ff9bb6 | Bioretention | TGN-5f18ff9bb6 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-772d0ece7c | Green development | TGN-772d0ece7c | G000041 Economic geography | 4 |  |
| batch-03 | TGN-adb522f836 | Agroecology | TGN-adb522f836 | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-254e9b9f4c | Crust (geology) | TGN-254e9b9f4c | G000034 Geology | 3 |  |
| batch-03 | TGN-9b5002f629 | Rhizosphere | TGN-9b5002f629 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-6a1164b4fd | Polynya | TGN-6a1164b4fd | G000031 Oceanography | 4 |  |
| batch-03 | TGN-069cfea03b | Coastline paradox | TGN-069cfea03b | G000055 Cartography | 4 |  |
| batch-03 | TGN-39e079b156 | Soil structure | TGN-39e079b156 | G000033 Soil geography | 2 |  |
| batch-03 | TGN-20c785d5a0 | Oceanic plateau | TGN-20c785d5a0 | G000034 Geology | 3 |  |
| batch-03 | TGN-e7913ec58f | Liming (soil) | TGN-e7913ec58f | G000033 Soil geography | 5 |  |
| batch-03 | TGN-bc905e134b | Geofence | TGN-bc905e134b | G000056 GIS | 2 |  |
| batch-03 | TGN-cce83f351f | Hardpan | TGN-cce83f351f | G000033 Soil geography | 4 |  |
| batch-03 | TGN-887b6dbb40 | Leaching (agriculture) | TGN-887b6dbb40 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-75fe39c336 | Bight (geography) | TGN-75fe39c336 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-557bdf4b52 | Traverse (surveying) | TGN-557bdf4b52 | G000060 Fieldwork | 5 |  |
| batch-03 | TGN-add494100c | Mixed layer | TGN-add494100c | G000031 Oceanography | 3 |  |
| batch-03 | TGN-260a2e0891 | Modifiable areal unit problem | TGN-260a2e0891 | G000059 Spatial statistics | 4 |  |
| batch-03 | TGN-89042fe87e | Geovisualization | TGN-89042fe87e | G000055 Cartography | 3 |  |
| batch-03 | TGN-7494e4cca1 | Hypermobility (travel) | TGN-7494e4cca1 | G000046 Tourism geography | 4 |  |
| batch-03 | TGN-7b3ffda2ac | Critical geopolitics | TGN-7b3ffda2ac | G000043 Political geography | 4 |  |
| batch-03 | TGN-2f06869250 | Riparian buffer | TGN-2f06869250 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-bc445f763a | Land change modeling | TGN-bc445f763a | G000056 GIS | 4 |  |
| batch-03 | TGN-e49ebef713 | Participatory GIS | TGN-e49ebef713 | G000056 GIS | 1 |  |
| batch-03 | TGN-c3215b7909 | Farm | TGN-c3215b7909 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-03 | TGN-1cdda02736 | Pasture | TGN-1cdda02736 | G000045 Agricultural geography | 2 |  |
| batch-03 | TGN-deb7dc5b4a | Consumerism | TGN-deb7dc5b4a | G000041 Economic geography | 3 |  |
| batch-03 | TGN-a51bf593de | Haze | TGN-a51bf593de | G000029 Meteorology | 4 |  |
| batch-03 | TGN-508b61bc1e | Ranch | TGN-508b61bc1e | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-161ba0f221 | Rhumb line | TGN-161ba0f221 | G000055 Cartography | 4 |  |
| batch-03 | TGN-74b31d8426 | Ecovillage | TGN-74b31d8426 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-08a3fad415 | Ice pellets | TGN-08a3fad415 | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| batch-03 | TGN-f97ff791dd | Population decline | TGN-f97ff791dd | G000039 Population | 2 |  |
| batch-03 | TGN-58947f61f1 | Inclinometer | TGN-58947f61f1 | G000060 Fieldwork | 2 |  |
| batch-03 | TGN-801fed21a2 | Rogue wave | TGN-801fed21a2 | G000031 Oceanography | 2 |  |
| batch-03 | TGN-f44a836417 | Weather radar | TGN-f44a836417 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-d058311f73 | Biochar | TGN-d058311f73 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-936bf3556b | Neritic zone | TGN-936bf3556b | G000031 Oceanography | 4 |  |
| batch-03 | TGN-675e469df5 | Climate sensitivity | TGN-675e469df5 | G000028 Climatology | 5 |  |
| batch-03 | TGN-1d8a1d46a4 | Geopositioning | TGN-1d8a1d46a4 | G000058 GNSS | 5 |  |
| batch-03 | TGN-6b50b81ea4 | Riparian zone | TGN-6b50b81ea4 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-e3c7196343 | Squall line | TGN-e3c7196343 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-03 | TGN-f773c9c75d | Appropriate technology | TGN-f773c9c75d | G000044 Development | 4 |  |
| batch-03 | TGN-dc839d2864 | Environmental geology | TGN-dc839d2864 | G000034 Geology | 4 |  |
| batch-03 | TGN-95b3bce67f | Palsa | TGN-95b3bce67f | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-677a68930e | Permanent wilting point | TGN-677a68930e | G000033 Soil geography | 4 |  |
| batch-03 | TGN-f719d6787a | Tunnel valley | TGN-f719d6787a | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-cb2f1fcb91 | Muskeg | TGN-cb2f1fcb91 | G000033 Soil geography | 3 |  |
| batch-03 | TGN-6f202ef33d | Durable good | TGN-6f202ef33d | G000041 Economic geography | 5 |  |
| batch-03 | TGN-9bb87596d6 | Rill | TGN-9bb87596d6 | G000001 Geomorphology | 5 |  |
| batch-03 | TGN-d48682f1b4 | Biological pump | TGN-d48682f1b4 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-9a0d484301 | Ocean heat content | TGN-9a0d484301 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-6d328dbc2e | Environmental planning | TGN-6d328dbc2e | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-03 | TGN-c947b478fb | Ecological sanitation | TGN-c947b478fb | G000042 Urban geography | 4 |  |
| batch-03 | TGN-5935e8cfb8 | Woody plant encroachment | TGN-5935e8cfb8 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-32f696733b | Orthometric height | TGN-32f696733b | G000055 Cartography | 3 |  |
| batch-03 | TGN-0b2272cc2c | Rangeland | TGN-0b2272cc2c | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-b8ab251173 | Buffer strip | TGN-b8ab251173 | G000045 Agricultural geography | 1 |  |
| batch-03 | TGN-6d130d3304 | Low-impact development (U.S. and Canada) | TGN-6d130d3304 | G000030 Hydrology | 3 |  |
| batch-03 | TGN-de0d9f9d1f | Urban flooding | TGN-de0d9f9d1f | NAV-core-urb-issues Urban environmental effects | 4 |  |
| batch-03 | TGN-b4073e657e | Blue roof | TGN-b4073e657e | G000042 Urban geography | 2 |  |
| batch-03 | TGN-d63d69132f | Interdecadal Pacific oscillation | TGN-d63d69132f | G000028 Climatology | 4 |  |
| batch-03 | TGN-0e927d650d | Reconciliation ecology | TGN-0e927d650d | G000032 Biogeography | 4 |  |
| batch-03 | TGN-4933457044 | Cuspate foreland | TGN-4933457044 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-6e7f489d80 | Flash drought | TGN-6e7f489d80 | G000028 Climatology | 4 |  |
| batch-03 | TGN-b47ed3d01a | Green alley | TGN-b47ed3d01a | G000042 Urban geography | 4 |  |
| batch-03 | TGN-ac203d4408 | Mesovortex | TGN-ac203d4408 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-03 | TGN-393e0be29b | Modifiable temporal unit problem | TGN-393e0be29b | G000059 Spatial statistics | 4 |  |
| batch-03 | TGN-0823b44638 | Ocean stratification | TGN-0823b44638 | G000031 Oceanography | 5 |  |
| batch-03 | TGN-a9e9433520 | Water remote sensing | TGN-a9e9433520 | G000057 Remote sensing | 4 |  |
| batch-03 | TGN-69d7030e33 | Dryland salinity | TGN-69d7030e33 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-d73e9edead | Neighborhood effect averaging problem | TGN-d73e9edead | G000059 Spatial statistics | 4 |  |
| batch-03 | TGN-ac9550de26 | Uncertain geographic context problem | TGN-ac9550de26 | G000059 Spatial statistics | 4 |  |
| batch-03 | TGN-5d9c113b57 | Town | TGN-5d9c113b57 | G000042 Urban geography | 2 |  |
| batch-03 | TGN-572f80160d | Mountain pass | TGN-572f80160d | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-d5ffb218bc | Cape (geography) | TGN-d5ffb218bc | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-4d0656fe9f | Biotope | TGN-4d0656fe9f | G000032 Biogeography | 1 |  |
| batch-03 | TGN-633bb5228c | Nitrous oxide | TGN-633bb5228c | G000029 Meteorology | 4 |  |
| batch-03 | TGN-c5dfce4942 | Tillage | TGN-c5dfce4942 | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-03 | TGN-e71e6d1beb | Theodolite | TGN-e71e6d1beb | G000060 Fieldwork | 2 |  |
| batch-03 | TGN-1a3b0c788f | Craton | TGN-1a3b0c788f | G000034 Geology | 4 |  |
| batch-03 | TGN-b40ea8ed60 | Littoral zone | TGN-b40ea8ed60 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-4af4d92dac | Noctilucent cloud | TGN-4af4d92dac | G000029 Meteorology | 4 |  |
| batch-03 | TGN-92b6a72216 | Water purification | TGN-92b6a72216 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-03 | TGN-d4bdb18d81 | Cultured meat | TGN-d4bdb18d81 | G000045 Agricultural geography | 5 |  |
| batch-03 | TGN-7cc4730af2 | Externality | TGN-7cc4730af2 | G000041 Economic geography | 3 |  |
| batch-03 | TGN-9654834e2c | Heath | TGN-9654834e2c | G000032 Biogeography | 4 |  |
| batch-03 | TGN-98992b2d7a | Graupel | TGN-98992b2d7a | NAV-64d6053a0e Clouds and precipitation | 2 |  |
| batch-03 | TGN-e76dbc6ece | Phenology | TGN-e76dbc6ece | G000032 Biogeography | 3 |  |
| batch-03 | TGN-de605a2538 | Afrotropical realm | TGN-de605a2538 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-7950133891 | Biological pest control | TGN-7950133891 | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-3f30e57595 | Cogeneration | TGN-3f30e57595 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-03 | TGN-76caa72ff6 | Bioremediation | TGN-76caa72ff6 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-03 | TGN-1ba81ca881 | Cloudburst | TGN-1ba81ca881 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-bce17fd807 | Supercell | TGN-bce17fd807 | NAV-e6b5856f92 Storms and cyclones | 3 |  |
| batch-03 | TGN-1e926ac89a | Agritourism | TGN-1e926ac89a | NAV-tou-types Types of tourism | 3 |  |
| batch-03 | TGN-b1aa789357 | Geoengineering | TGN-b1aa789357 | G000028 Climatology | 5 |  |
| batch-03 | TGN-f75e639e75 | Nautical chart | TGN-f75e639e75 | G000055 Cartography | 1 |  |
| batch-03 | TGN-10762ef7e0 | Snowball Earth | TGN-10762ef7e0 | NAV-N-a4aea3e92c Earth formation and early evolution | 4 |  |
| batch-03 | TGN-02600dddc7 | Australasian realm | TGN-02600dddc7 | G000032 Biogeography | 2 |  |
| batch-03 | TGN-c4cdf9d90b | Benthic zone | TGN-c4cdf9d90b | G000031 Oceanography | 4 |  |
| batch-03 | TGN-5d4c803708 | Fen | TGN-5d4c803708 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-7bbd88804b | Radiosonde | TGN-7bbd88804b | G000029 Meteorology | 4 |  |
| batch-03 | TGN-42aebe0881 | Thalweg | TGN-42aebe0881 | G000001 Geomorphology | 2 |  |
| batch-03 | TGN-360aed4467 | Gazetteer | TGN-360aed4467 | G000055 Cartography | 5 |  |
| batch-03 | TGN-e735ddacee | Land bridge | TGN-e735ddacee | G000032 Biogeography | 4 |  |
| batch-03 | TGN-1584e267be | Wildlife corridor | TGN-1584e267be | G000032 Biogeography | 4 |  |
| batch-03 | TGN-c182a9bc85 | Cold wave | TGN-c182a9bc85 | G000029 Meteorology | 5 |  |
| batch-03 | TGN-e1bdc7f555 | Darcy's law | TGN-e1bdc7f555 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-1075ce8f1c | Photic zone | TGN-1075ce8f1c | G000031 Oceanography | 4 |  |
| batch-03 | TGN-9c36386af3 | Urban design | TGN-9c36386af3 | G000042 Urban geography | 2 |  |
| batch-03 | TGN-5f1f48fed5 | Cold seep | TGN-5f1f48fed5 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-627be60c9b | Health geography | TGN-627be60c9b | G000038 Human geography | 3 |  |
| batch-03 | TGN-e6e693ce8d | Antarctic realm | TGN-e6e693ce8d | G000032 Biogeography | 4 |  |
| batch-03 | TGN-fa561eb29f | Geotagging | TGN-fa561eb29f | G000056 GIS | 2 |  |
| batch-03 | TGN-b1dd5ab01c | Greywater | TGN-b1dd5ab01c | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-03 | TGN-b564b28da1 | Hydrometeorology | TGN-b564b28da1 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-a45a0541e4 | Participant observation | TGN-a45a0541e4 | G000060 Fieldwork | 3 |  |
| batch-03 | TGN-9e1cb13490 | Wind chill | TGN-9e1cb13490 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-32522d16cf | Arroyo (watercourse) | TGN-32522d16cf | G000030 Hydrology | 4 |  |
| batch-03 | TGN-0eb93bd5de | Bocage | TGN-0eb93bd5de | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-0ccfebe5b7 | Mesocyclone | TGN-0ccfebe5b7 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-7899cfc902 | Phreatic zone | TGN-7899cfc902 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-0dc3d3c15d | Polyculture | TGN-0dc3d3c15d | NAV-agr-systems Agricultural systems | 5 |  |
| batch-03 | TGN-530f8483b9 | Saddle (landform) | TGN-530f8483b9 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-b9c5daa8e9 | Local food | TGN-b9c5daa8e9 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-03 | TGN-a52359aaed | Anoxic event | TGN-a52359aaed | G000034 Geology | 4 |  |
| batch-03 | TGN-7d376c716b | Desire path | TGN-7d376c716b | G000042 Urban geography | 2 |  |
| batch-03 | TGN-a50fa12199 | Gleysol | TGN-a50fa12199 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-afda4861e6 | Dome (geology) | TGN-afda4861e6 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-f144a00fda | Foothills | TGN-f144a00fda | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-1cccef736a | Baroclinity | TGN-1cccef736a | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-03 | TGN-aed82346b3 | Potential temperature | TGN-aed82346b3 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-e4a4bfd21f | Greenstone belt | TGN-e4a4bfd21f | G000034 Geology | 4 |  |
| batch-03 | TGN-8dd1b6012f | Revegetation | TGN-8dd1b6012f | G000032 Biogeography | 4 |  |
| batch-03 | TGN-6da5cdfd7d | Atmospheric river | TGN-6da5cdfd7d | G000029 Meteorology | 3 |  |
| batch-03 | TGN-d769f76acd | Billabong | TGN-d769f76acd | G000030 Hydrology | 4 |  |
| batch-03 | TGN-d351cbd02e | Blowhole (geology) | TGN-d351cbd02e | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-03 | TGN-a8523f9a0f | Sastrugi | TGN-a8523f9a0f | G000002 Aeolian geomorphology | 3 |  |
| batch-03 | TGN-f555be24db | Slum tourism | TGN-f555be24db | NAV-tou-types Types of tourism | 1 |  |
| batch-03 | TGN-2acd312aaa | Water level | TGN-2acd312aaa | G000030 Hydrology | 4 |  |
| batch-03 | TGN-c7223fa552 | Fast ice | TGN-c7223fa552 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-8452e60e0f | Hydraulic conductivity | TGN-8452e60e0f | G000030 Hydrology | 2 |  |
| batch-03 | TGN-3ba70663b7 | Meteotsunami | TGN-3ba70663b7 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-caa51a5a7c | Pycnocline | TGN-caa51a5a7c | G000031 Oceanography | 3 |  |
| batch-03 | TGN-2bd83fccf6 | Sea state | TGN-2bd83fccf6 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-71952002ae | Hogback (geology) | TGN-71952002ae | G000001 Geomorphology | 5 |  |
| batch-03 | TGN-1454ab0806 | Waste-to-energy | TGN-1454ab0806 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-03 | TGN-08ad350e5a | Food desert | TGN-08ad350e5a | G000042 Urban geography | 5 |  |
| batch-03 | TGN-9b67840a94 | Passive solar building design | TGN-9b67840a94 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-03 | TGN-a1021a89f5 | Derecho | TGN-a1021a89f5 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-03 | TGN-f04cf1db4c | Mesoscale convective system | TGN-f04cf1db4c | G000029 Meteorology | 3 |  |
| batch-03 | TGN-9b40e37e9d | Moulin (geomorphology) | TGN-9b40e37e9d | G000001 Geomorphology | 1 |  |
| batch-03 | TGN-8b079ba58c | River engineering | TGN-8b079ba58c | G000030 Hydrology | 5 |  |
| batch-03 | TGN-4301a84982 | Check dam | TGN-4301a84982 | G000030 Hydrology | 5 |  |
| batch-03 | TGN-4e2c4c6da1 | Leaf area index | TGN-4e2c4c6da1 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-9727aa690f | Rock glacier | TGN-9727aa690f | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-0d651e38c2 | Erosion control | TGN-0d651e38c2 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-f09ec68b76 | Fjard | TGN-f09ec68b76 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-de2d8ca6b4 | Forest dieback | TGN-de2d8ca6b4 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-ea51c6c876 | Sponge city | TGN-ea51c6c876 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-158dc09477 | Sustainable food system | TGN-158dc09477 | G000045 Agricultural geography | 5 |  |
| batch-03 | TGN-21d2d0a2b4 | Capillary fringe | TGN-21d2d0a2b4 | G000030 Hydrology | 2 |  |
| batch-03 | TGN-948fcd7dd7 | Outflow boundary | TGN-948fcd7dd7 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-40b1fefbf0 | Quick clay | TGN-40b1fefbf0 | G000033 Soil geography | 3 |  |
| batch-03 | TGN-5d62d62819 | Detention basin | TGN-5d62d62819 | G000030 Hydrology | 1 |  |
| batch-03 | TGN-976ca5ff66 | Eco-industrial park | TGN-976ca5ff66 | NAV-eco-industry Industry and industrial location | 2 |  |
| batch-03 | TGN-054b67e5fc | Plat | TGN-054b67e5fc | G000055 Cartography | 1 |  |
| batch-03 | TGN-ec1c8facda | Talik | TGN-ec1c8facda | G000030 Hydrology | 4 |  |
| batch-03 | TGN-231344fa19 | Beach ridge | TGN-231344fa19 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-876ca68505 | Conservation agriculture | TGN-876ca68505 | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-53db3c2278 | Hydrographic survey | TGN-53db3c2278 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-9885162f6f | Lynchet | TGN-9885162f6f | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-157c980ba4 | Cold-core low | TGN-157c980ba4 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-947b25297b | Grease ice | TGN-947b25297b | G000031 Oceanography | 2 |  |
| batch-03 | TGN-59f6425712 | Land development | TGN-59f6425712 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-69485f4b68 | Sustainability measurement | TGN-69485f4b68 | G000048 Integrated geography | 4 |  |
| batch-03 | TGN-9f62459388 | Cloud feedback | TGN-9f62459388 | G000028 Climatology | 5 |  |
| batch-03 | TGN-66e315b91b | Physiographic province | TGN-66e315b91b | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-6ee214a450 | Semicircular bund | TGN-6ee214a450 | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-0a2c50f916 | Surf zone | TGN-0a2c50f916 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-d3290ad500 | Zero population growth | TGN-d3290ad500 | G000039 Population | 2 |  |
| batch-03 | TGN-c724cda290 | Barachois | TGN-c724cda290 | NAV-3069c38c69 Coastal processes and landforms | 1 |  |
| batch-03 | TGN-b33fb7bad2 | Duricrust | TGN-b33fb7bad2 | G000033 Soil geography | 3 |  |
| batch-03 | TGN-44f4ae532e | Ecosystem management | TGN-44f4ae532e | G000032 Biogeography | 3 |  |
| batch-03 | TGN-1f711d7dd1 | Strandflat | TGN-1f711d7dd1 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-03 | TGN-8c1fd97a29 | Surface irrigation | TGN-8c1fd97a29 | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-14fc45700c | Wind profiler | TGN-14fc45700c | G000029 Meteorology | 4 |  |
| batch-03 | TGN-643f9560cd | Fall line | TGN-643f9560cd | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-2d58b76034 | Hydric soil | TGN-2d58b76034 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-098c7126a4 | Pit crater | TGN-098c7126a4 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-03 | TGN-8574d34fa8 | Ecodistrict | TGN-8574d34fa8 | G000042 Urban geography | 1 |  |
| batch-03 | TGN-d527eb76f4 | Specific storage | TGN-d527eb76f4 | G000030 Hydrology | 2 |  |
| batch-03 | TGN-0773d0c9e5 | Ferrallitisation | TGN-0773d0c9e5 | G000033 Soil geography | 3 |  |
| batch-03 | TGN-9d9e8c45db | Open range | TGN-9d9e8c45db | G000045 Agricultural geography | 5 |  |
| batch-03 | TGN-e3d496be85 | Soil survey | TGN-e3d496be85 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-421d8814e8 | Vertical exaggeration | TGN-421d8814e8 | G000055 Cartography | 3 |  |
| batch-03 | TGN-df625db9a3 | Beach cusps | TGN-df625db9a3 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-03 | TGN-dcbc12f1c8 | Dynamic topography | TGN-dcbc12f1c8 | G000034 Geology | 3 |  |
| batch-03 | TGN-bd1e18a941 | Fortress conservation | TGN-bd1e18a941 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-c641ab7046 | Ordnance datum | TGN-c641ab7046 | G000055 Cartography | 3 |  |
| batch-03 | TGN-e4108c973f | Forebulge | TGN-e4108c973f | G000034 Geology | 4 |  |
| batch-03 | TGN-556a37a365 | Human impact on river systems | TGN-556a37a365 | G000030 Hydrology | 3 |  |
| batch-03 | TGN-1a79730316 | Lithalsa | TGN-1a79730316 | G000001 Geomorphology | 2 |  |
| batch-03 | TGN-0662f7e92a | Soil-adjusted vegetation index | TGN-0662f7e92a | G000057 Remote sensing | 3 |  |
| batch-03 | TGN-f97821fa36 | Spindrift | TGN-f97821fa36 | G000031 Oceanography | 2 |  |
| batch-03 | TGN-ed1fa30025 | Time to first fix | TGN-ed1fa30025 | G000056 GIS | 4 |  |
| batch-03 | TGN-e6ab7982fa | Baseline (surveying) | TGN-e6ab7982fa | G000060 Fieldwork | 2 |  |
| batch-03 | TGN-3888a2bae7 | Normalized difference water index | TGN-3888a2bae7 | G000057 Remote sensing | 3 |  |
| batch-03 | TGN-48e1ad8467 | Hill | TGN-48e1ad8467 | G000001 Geomorphology | 2 |  |
| batch-03 | TGN-3e9295d063 | Public transport | TGN-3e9295d063 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-286a904b0b | Horticulture | TGN-286a904b0b | G000045 Agricultural geography | 5 |  |
| batch-03 | TGN-2badc7ff2b | Neoliberalism | TGN-2badc7ff2b | G000044 Development | 4 |  |
| batch-03 | TGN-f3681d8bf1 | Halo (optical phenomenon) | TGN-f3681d8bf1 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-b31babe479 | Hydroponics | TGN-b31babe479 | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-6b90838515 | Pumice | TGN-6b90838515 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-03 | TGN-1c82e5994a | Annexation | TGN-1c82e5994a | G000043 Political geography | 5 |  |
| batch-03 | TGN-6bab1f2d7c | Neighbourhood | TGN-6bab1f2d7c | G000042 Urban geography | 4 |  |
| batch-03 | TGN-74f0cd3774 | Drizzle | TGN-74f0cd3774 | NAV-64d6053a0e Clouds and precipitation | 5 |  |
| batch-03 | TGN-e87bfaebeb | Magnetosphere | TGN-e87bfaebeb | G000027 Physical geography | 5 |  |
| batch-03 | TGN-5ea60cc471 | Vapor pressure | TGN-5ea60cc471 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-4a6ce72eb5 | Ravine | TGN-4a6ce72eb5 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-1d89489340 | Viticulture | TGN-1d89489340 | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-a5f1abfded | Massif | TGN-a5f1abfded | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-2ecad9c80d | Customs union | TGN-2ecad9c80d | G000041 Economic geography | 4 |  |
| batch-03 | TGN-79fd079ea8 | Highland | TGN-79fd079ea8 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-9fd0a5551b | Holarctic realm | TGN-9fd0a5551b | G000032 Biogeography | 5 |  |
| batch-03 | TGN-ebf98d945a | Maar | TGN-ebf98d945a | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-03 | TGN-87c83dd202 | Quicksand | TGN-87c83dd202 | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-03 | TGN-014272492e | Plant breeding | TGN-014272492e | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-03 | TGN-4defedd02f | Balkanization | TGN-4defedd02f | G000043 Political geography | 4 |  |
| batch-03 | TGN-bbdf30e36b | Mulch | TGN-bbdf30e36b | NAV-agr-crops Crops and agricultural biotechnology | 3 |  |
| batch-03 | TGN-ea10850099 | Silviculture | TGN-ea10850099 | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-2374ddf33e | Structural geology | TGN-2374ddf33e | G000034 Geology | 4 |  |
| batch-03 | TGN-93fc6d6a7d | Tidal bore | TGN-93fc6d6a7d | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-03 | TGN-b51ea3c667 | Engineering geology | TGN-b51ea3c667 | G000034 Geology | 1 |  |
| batch-03 | TGN-ad111f300d | Ophiolite | TGN-ad111f300d | G000034 Geology | 4 |  |
| batch-03 | TGN-1917f4f0a4 | Competition (biology) | TGN-1917f4f0a4 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-055a42d11e | Industrial agriculture | TGN-055a42d11e | NAV-agr-systems Agricultural systems | 4 |  |
| batch-03 | TGN-3cec0fff9b | Medical tourism | TGN-3cec0fff9b | NAV-tou-types Types of tourism | 3 |  |
| batch-03 | TGN-e615ba2d04 | Outcrop | TGN-e615ba2d04 | G000034 Geology | 4 |  |
| batch-03 | TGN-a45443fa6a | Human ecology | TGN-a45443fa6a | G000038 Human geography | 4 |  |
| batch-03 | TGN-8cb80d77ac | Horse latitudes | TGN-8cb80d77ac | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-03 | TGN-1215341f55 | Volcanic plug | TGN-1215341f55 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-03 | TGN-1caa213936 | Alidade | TGN-1caa213936 | G000060 Fieldwork | 4 |  |
| batch-03 | TGN-c76dc12b67 | Alpine tundra | TGN-c76dc12b67 | G000032 Biogeography | 5 |  |
| batch-03 | TGN-4f9d6525b2 | Aphotic zone | TGN-4f9d6525b2 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-19e38b6cd2 | Crepuscular rays | TGN-19e38b6cd2 | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-03 | TGN-5d1fdc6fee | Environmental justice | TGN-5d1fdc6fee | G000038 Human geography | 4 |  |
| batch-03 | TGN-048be3092d | Lenticular cloud | TGN-048be3092d | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| batch-03 | TGN-a03ab7bcb3 | Forest steppe | TGN-a03ab7bcb3 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-fb4cf89701 | Intensive animal farming | TGN-fb4cf89701 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-03 | TGN-0986c74112 | Shrubland | TGN-0986c74112 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-692d9b00e3 | Unconformity | TGN-692d9b00e3 | G000034 Geology | 5 |  |
| batch-03 | TGN-e4ed85a9aa | Diamond dust | TGN-e4ed85a9aa | G000029 Meteorology | 3 |  |
| batch-03 | TGN-abde0bc4a1 | Dolomite (rock) | TGN-abde0bc4a1 | NAV-772bf8bad8 Rocks and the rock cycle | 3 |  |
| batch-03 | TGN-889ed9f02a | Gallery forest | TGN-889ed9f02a | G000032 Biogeography | 4 |  |
| batch-03 | TGN-d1ec3379ce | Lava tube | TGN-d1ec3379ce | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-03 | TGN-a2b0922715 | Manganese nodule | TGN-a2b0922715 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-62f611d26f | Squall | TGN-62f611d26f | NAV-e6b5856f92 Storms and cyclones | 1 |  |
| batch-03 | TGN-ec41974efb | Submarine canyon | TGN-ec41974efb | G000031 Oceanography | 3 |  |
| batch-03 | TGN-d8695cafc3 | Coppicing | TGN-d8695cafc3 | G000032 Biogeography | 1 |  |
| batch-03 | TGN-f2b9b0dbb2 | Diapir | TGN-f2b9b0dbb2 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-666759756e | Hoodoo (geology) | TGN-666759756e | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-4156c4c30f | Intergenerational equity | TGN-4156c4c30f | G000048 Integrated geography | 4 |  |
| batch-03 | TGN-123a7f2fcc | Platform (geology) | TGN-123a7f2fcc | G000034 Geology | 4 |  |
| batch-03 | TGN-eb5989c9da | Regenerative agriculture | TGN-eb5989c9da | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-a50ee4a95a | Sill (geology) | TGN-a50ee4a95a | G000034 Geology | 4 |  |
| batch-03 | TGN-ea460005b3 | Stream gauge | TGN-ea460005b3 | G000030 Hydrology | 2 |  |
| batch-03 | TGN-6729292f6d | Subterranean river | TGN-6729292f6d | G000030 Hydrology | 4 |  |
| batch-03 | TGN-ab54302d4e | Windbreak | TGN-ab54302d4e | G000045 Agricultural geography | 4 |  |
| batch-03 | TGN-19be62e342 | Fossil water | TGN-19be62e342 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-9ed99e75a9 | Benchmark (surveying) | TGN-9ed99e75a9 | G000060 Fieldwork | 3 |  |
| batch-03 | TGN-8ea97bb4f8 | Doab | TGN-8ea97bb4f8 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-91330cc5f1 | Ecological restoration | TGN-91330cc5f1 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-b7394217d2 | Biofilter | TGN-b7394217d2 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-03 | TGN-ade3d0d27a | Endonym and exonym | TGN-ade3d0d27a | G000040 Cultural geography | 4 |  |
| batch-03 | TGN-808b0c7d1b | Promontory | TGN-808b0c7d1b | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-ea04d61efd | Salient (geography) | TGN-ea04d61efd | G000043 Political geography | 2 |  |
| batch-03 | TGN-619b6be9e4 | Spur (topography) | TGN-619b6be9e4 | G000001 Geomorphology | 2 |  |
| batch-03 | TGN-8d927eded6 | Community-supported agriculture | TGN-8d927eded6 | G000045 Agricultural geography | 2 |  |
| batch-03 | TGN-634f37d9f0 | Lake-effect snow | TGN-634f37d9f0 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-2c5efd1be3 | Marine snow | TGN-2c5efd1be3 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-60b6ea3992 | Megatsunami | TGN-60b6ea3992 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-03 | TGN-a783ec1870 | Numerical weather prediction | TGN-a783ec1870 | G000029 Meteorology | 5 |  |
| batch-03 | TGN-43b69c1fcf | Polar desert | TGN-43b69c1fcf | G000028 Climatology | 1 |  |
| batch-03 | TGN-12011248b1 | Terra preta | TGN-12011248b1 | G000033 Soil geography | 3 |  |
| batch-03 | TGN-142333b04f | Volcanic belt | TGN-142333b04f | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-03 | TGN-2002c0b93a | Turbidite | TGN-2002c0b93a | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-03 | TGN-a4344017d1 | Gale | TGN-a4344017d1 | G000029 Meteorology | 5 |  |
| batch-03 | TGN-59f2ae7b9e | Hydrothermal circulation | TGN-59f2ae7b9e | G000034 Geology | 3 |  |
| batch-03 | TGN-5971381615 | Ice storm | TGN-5971381615 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-26e1b1158b | Core sample | TGN-26e1b1158b | G000060 Fieldwork | 4 |  |
| batch-03 | TGN-9bdca64a6b | Dry lake | TGN-9bdca64a6b | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-874225522a | Eluvium | TGN-874225522a | G000033 Soil geography | 3 |  |
| batch-03 | TGN-8db30c32aa | Blockfield | TGN-8db30c32aa | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-292c6f8b76 | Climate finance | TGN-292c6f8b76 | G000028 Climatology | 5 |  |
| batch-03 | TGN-ba8700403e | Convective available potential energy | TGN-ba8700403e | G000029 Meteorology | 3 |  |
| batch-03 | TGN-771ec2e532 | Cordillera | TGN-771ec2e532 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-a6ef937d39 | Endorheic lake | TGN-a6ef937d39 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-2094ead4ca | Groyne | TGN-2094ead4ca | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-03 | TGN-73a51e8dc2 | Jökulhlaup | TGN-73a51e8dc2 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-cd25611214 | Polar low | TGN-cd25611214 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-339d039d67 | Subtropical cyclone | TGN-339d039d67 | NAV-e6b5856f92 Storms and cyclones | 5 |  |
| batch-03 | TGN-346f35d121 | Vadose zone | TGN-346f35d121 | G000030 Hydrology | 5 |  |
| batch-03 | TGN-eb77e03231 | Aerial survey | TGN-eb77e03231 | G000057 Remote sensing | 3 |  |
| batch-03 | TGN-943e7991bc | Chorology | TGN-943e7991bc | G000062 Regional geography | 2 |  |
| batch-03 | TGN-58582d7c1b | Chott | TGN-58582d7c1b | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-3f03da78de | Clear-air turbulence | TGN-3f03da78de | G000029 Meteorology | 2 |  |
| batch-03 | TGN-511c142a07 | Ecosystem engineer | TGN-511c142a07 | G000032 Biogeography | 3 |  |
| batch-03 | TGN-2501c672b7 | Oceanian realm | TGN-2501c672b7 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-ca7e1fa5e3 | Pocket park | TGN-ca7e1fa5e3 | G000042 Urban geography | 5 |  |
| batch-03 | TGN-eaeec88968 | Solonetz | TGN-eaeec88968 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-e1632c846e | Anabranch | TGN-e1632c846e | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-ba1b21697e | Edge effects | TGN-ba1b21697e | G000032 Biogeography | 4 |  |
| batch-03 | TGN-82aedbae88 | Foreland basin | TGN-82aedbae88 | G000034 Geology | 3 |  |
| batch-03 | TGN-9a43088d86 | Geopotential | TGN-9a43088d86 | G000034 Geology | 3 |  |
| batch-03 | TGN-824a17cdd0 | Sky island | TGN-824a17cdd0 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-3233baf981 | Tafoni | TGN-3233baf981 | G000001 Geomorphology | 5 |  |
| batch-03 | TGN-d92d2bbfff | Barotropic fluid | TGN-d92d2bbfff | NAV-clim-circulation Atmospheric circulation | 5 |  |
| batch-03 | TGN-a18b109036 | Bioprospecting | TGN-a18b109036 | G000032 Biogeography | 4 |  |
| batch-03 | TGN-9308d7d429 | Cultural ecology | TGN-9308d7d429 | G000040 Cultural geography | 4 |  |
| batch-03 | TGN-800ad70f6b | Mesoscale meteorology | TGN-800ad70f6b | G000029 Meteorology | 3 |  |
| batch-03 | TGN-178d91a8f7 | White flight | TGN-178d91a8f7 | G000042 Urban geography | 3 |  |
| batch-03 | TGN-fda9b67cb1 | Amphidromic point | TGN-fda9b67cb1 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-3b003e1874 | Bidirectional reflectance distribution function | TGN-3b003e1874 | G000057 Remote sensing | 5 |  |
| batch-03 | TGN-d398083998 | Brinicle | TGN-d398083998 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-902b6cc8df | Defile (geography) | TGN-902b6cc8df | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-41bd88108a | Tissot's indicatrix | TGN-41bd88108a | G000055 Cartography | 3 |  |
| batch-03 | TGN-e81a0e556b | Bergschrund | TGN-e81a0e556b | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-d29190111c | Geodetic control network | TGN-d29190111c | G000054 Geographical techniques | 5 |  |
| batch-03 | TGN-870b463197 | Needle ice | TGN-870b463197 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-21dc459020 | Non-timber forest product | TGN-21dc459020 | NAV-agr-land-use Agricultural land use and location | 2 |  |
| batch-03 | TGN-8a1e4c3ca7 | Nor'easter | TGN-8a1e4c3ca7 | G000029 Meteorology | 5 |  |
| batch-03 | TGN-d35f0e234b | Plane table | TGN-d35f0e234b | G000060 Fieldwork | 5 |  |
| batch-03 | TGN-5f3bf29a4f | Choke point | TGN-5f3bf29a4f | G000043 Political geography | 4 |  |
| batch-03 | TGN-7ee492d69a | Tensiometer (soil science) | TGN-7ee492d69a | G000033 Soil geography | 4 |  |
| batch-03 | TGN-a8f7e852af | Agricultural biodiversity | TGN-a8f7e852af | G000045 Agricultural geography | 3 |  |
| batch-03 | TGN-08c8b634dc | Alvar | TGN-08c8b634dc | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-9f0d136136 | Calanque | TGN-9f0d136136 | NAV-3069c38c69 Coastal processes and landforms | 1 |  |
| batch-03 | TGN-e5b725ae6d | Center-pivot irrigation | TGN-e5b725ae6d | G000045 Agricultural geography | 2 |  |
| batch-03 | TGN-44429dfb40 | Heliotrope (instrument) | TGN-44429dfb40 | G000060 Fieldwork | 3 |  |
| batch-03 | TGN-c9ae79e0ac | Mogote | TGN-c9ae79e0ac | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-e5f39dbd0e | Soil conditioner | TGN-e5f39dbd0e | G000033 Soil geography | 4 |  |
| batch-03 | TGN-72f8e8f41c | Water column | TGN-72f8e8f41c | G000031 Oceanography | 4 |  |
| batch-03 | TGN-7d3fde346b | Abyssal fan | TGN-7d3fde346b | G000031 Oceanography | 4 |  |
| batch-03 | TGN-70cef6d93a | Carbonate compensation depth | TGN-70cef6d93a | G000031 Oceanography | 4 |  |
| batch-03 | TGN-2cb6dd66a5 | Chemocline | TGN-2cb6dd66a5 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-17b7216289 | Exfoliation joint | TGN-17b7216289 | G000001 Geomorphology | 2 |  |
| batch-03 | TGN-2de2c1c577 | Holdridge life zones | TGN-2de2c1c577 | G000032 Biogeography | 5 |  |
| batch-03 | TGN-08e4fa1b95 | Hook echo | TGN-08e4fa1b95 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-4fba28eabd | Internal wave | TGN-4fba28eabd | G000031 Oceanography | 4 |  |
| batch-03 | TGN-57bb44fea2 | Landscape urbanism | TGN-57bb44fea2 | G000042 Urban geography | 4 |  |
| batch-03 | TGN-7a51fad94c | Leptosol | TGN-7a51fad94c | G000033 Soil geography | 5 |  |
| batch-03 | TGN-5488aa9910 | Lithospheric flexure | TGN-5488aa9910 | G000034 Geology | 3 |  |
| batch-03 | TGN-f4f933db81 | Quasi-biennial oscillation | TGN-f4f933db81 | G000028 Climatology | 5 |  |
| batch-03 | TGN-390790d769 | Research interview | TGN-390790d769 | G000060 Fieldwork | 5 |  |
| batch-03 | TGN-3f8a386c22 | Significant wave height | TGN-3f8a386c22 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-2da7a0c678 | Xeriscaping | TGN-2da7a0c678 | G000042 Urban geography | 3 |  |
| batch-03 | TGN-249536fe01 | Bow echo | TGN-249536fe01 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-942d713d8c | Freezing drizzle | TGN-942d713d8c | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| batch-03 | TGN-5d82c901e5 | Guy Stewart Callendar | TGN-5d82c901e5 | G000028 Climatology | 3 |  |
| batch-03 | TGN-7ca8d33339 | Integrated farming | TGN-7ca8d33339 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-03 | TGN-6fc5a68e34 | Lysocline | TGN-6fc5a68e34 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-113039690a | Antarctic oscillation | TGN-113039690a | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-03 | TGN-bfc8bb7b31 | Anthrosol | TGN-bfc8bb7b31 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-f4d945fc65 | Forearc | TGN-f4d945fc65 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-03 | TGN-2cee377e2d | Geophysical survey | TGN-2cee377e2d | G000060 Fieldwork | 5 |  |
| batch-03 | TGN-45d43c44e0 | Green gross domestic product | TGN-45d43c44e0 | NAV-dev-sustainability Sustainable development policy and goals | 3 |  |
| batch-03 | TGN-471d23b625 | Interferometric synthetic-aperture radar | TGN-471d23b625 | G000057 Remote sensing | 3 |  |
| batch-03 | TGN-a938b83ead | Macroregion | TGN-a938b83ead | G000062 Regional geography | 4 |  |
| batch-03 | TGN-b21724386d | Seawater greenhouse | TGN-b21724386d | G000031 Oceanography | 4 |  |
| batch-03 | TGN-7da6a0d0b3 | Security community | TGN-7da6a0d0b3 | G000043 Political geography | 4 |  |
| batch-03 | TGN-efdaf40d99 | Soil morphology | TGN-efdaf40d99 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-1b60f7ebee | Sustainable fishery | TGN-1b60f7ebee | G000031 Oceanography | 5 |  |
| batch-03 | TGN-486add437c | Tuya | TGN-486add437c | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-d8d09061f4 | Fracture zone | TGN-d8d09061f4 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-03 | TGN-e19f46b90d | Gustnado | TGN-e19f46b90d | G000029 Meteorology | 4 |  |
| batch-03 | TGN-21df6eb8ad | Landspout | TGN-21df6eb8ad | NAV-e6b5856f92 Storms and cyclones | 3 |  |
| batch-03 | TGN-fadf4b20a6 | Marine heatwave | TGN-fadf4b20a6 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-27bc9100b6 | Oxygen minimum zone | TGN-27bc9100b6 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-0468cc452b | Pollution haven hypothesis | TGN-0468cc452b | G000041 Economic geography | 4 |  |
| batch-03 | TGN-fbce88346f | Strath | TGN-fbce88346f | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-cd3c04b412 | Yedoma | TGN-cd3c04b412 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-ead1f000e7 | Acid sulfate soil | TGN-ead1f000e7 | G000033 Soil geography | 2 |  |
| batch-03 | TGN-fc7e0ed3be | Anticyclogenesis | TGN-fc7e0ed3be | G000029 Meteorology | 4 |  |
| batch-03 | TGN-9d7d1ae994 | Environmental flow | TGN-9d7d1ae994 | G000030 Hydrology | 4 |  |
| batch-03 | TGN-bd0782d838 | Marine clay | TGN-bd0782d838 | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-03 | TGN-d1eaa8abef | Mesoscale convective complex | TGN-d1eaa8abef | G000029 Meteorology | 5 |  |
| batch-03 | TGN-4adc9c07e9 | Ocean surface topography | TGN-4adc9c07e9 | G000031 Oceanography | 4 |  |
| batch-03 | TGN-5b1d37520c | Pyroclastic shield | TGN-5b1d37520c | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-03 | TGN-d18164ebfd | Skyglow | TGN-d18164ebfd | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-03 | TGN-cdfe82d8d1 | Bulk Richardson number | TGN-cdfe82d8d1 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-12d3a54f91 | Environmental statistics | TGN-12d3a54f91 | G000059 Spatial statistics | 2 |  |
| batch-03 | TGN-c0667da1d5 | Frontogenesis | TGN-c0667da1d5 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-8683cf06d5 | Frontolysis | TGN-8683cf06d5 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-0bc5c8b4e3 | Heat burst | TGN-0bc5c8b4e3 | G000029 Meteorology | 2 |  |
| batch-03 | TGN-b6c6c30aad | Holistic management (agriculture) | TGN-b6c6c30aad | NAV-agr-systems Agricultural systems | 3 |  |
| batch-03 | TGN-fe15a41f9f | Parklet | TGN-fe15a41f9f | G000042 Urban geography | 4 |  |
| batch-03 | TGN-fe9ff34d95 | Radio occultation | TGN-fe9ff34d95 | G000057 Remote sensing | 4 |  |
| batch-03 | TGN-d4f0f52022 | Soil respiration | TGN-d4f0f52022 | G000033 Soil geography | 4 |  |
| batch-03 | TGN-e57090bce1 | DBZ (meteorology) | TGN-e57090bce1 | G000029 Meteorology | 3 |  |
| batch-03 | TGN-f678442163 | Erosion surface | TGN-f678442163 | G000001 Geomorphology | 4 |  |
| batch-03 | TGN-70c4bd7730 | Gulch | TGN-70c4bd7730 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-09b49a2452 | Harris–Todaro model | TGN-09b49a2452 | NAV-dev-theories Development theories and models | 4 |  |
| batch-03 | TGN-19dbd9d2bd | Hemerochory | TGN-19dbd9d2bd | G000032 Biogeography | 2 |  |
| batch-03 | TGN-2da20deb8c | Hydrological model | TGN-2da20deb8c | G000030 Hydrology | 4 |  |
| batch-03 | TGN-210ba16fed | Life zone | TGN-210ba16fed | G000032 Biogeography | 4 |  |
| batch-03 | TGN-7f6e5dcf61 | Strip farming | TGN-7f6e5dcf61 | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-03 | TGN-81871824a8 | Urban metabolism | TGN-81871824a8 | NAV-urb-issues Urban functions and problems | 3 |  |
| batch-03 | TGN-55cfaeeed6 | Wind gap | TGN-55cfaeeed6 | G000001 Geomorphology | 3 |  |
| batch-03 | TGN-931fa888a4 | Bench (geology) | TGN-931fa888a4 | G000001 Geomorphology | 5 |  |
| batch-03 | TGN-d7012aa53f | Capping inversion | TGN-d7012aa53f | G000029 Meteorology | 4 |  |
| batch-03 | TGN-d0d6d776f2 | Debt-for-nature swap | TGN-d0d6d776f2 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-03 | TGN-ae6ec613e8 | Dew point depression | TGN-ae6ec613e8 | G000029 Meteorology | 4 |  |
| batch-03 | TGN-b1239c56f4 | Electoral boundary delimitation | TGN-b1239c56f4 | G000043 Political geography | 5 |  |
| batch-03 | TGN-dd19f98875 | Front (oceanography) | TGN-dd19f98875 | G000031 Oceanography | 3 |  |
| batch-03 | TGN-42c781596c | Ground blizzard | TGN-42c781596c | G000029 Meteorology | 3 |  |
| batch-03 | TGN-be7c6580be | Shrub–steppe | TGN-be7c6580be | G000032 Biogeography | 4 |  |
| batch-03 | TGN-a44e674d86 | Spatial econometrics | TGN-a44e674d86 | G000059 Spatial statistics | 4 |  |
| batch-03 | TGN-ad739433bf | Sustainable diet | TGN-ad739433bf | G000045 Agricultural geography | 4 |  |
| batch-04 | TGN-2169e6d188 | Tourist city | TGN-2169e6d188 | NAV-tou-setting Tourism by setting | 4 |  |
| batch-04 | TGN-ef2af646de | Wind gradient | TGN-ef2af646de | G000029 Meteorology | 5 |  |
| batch-04 | TGN-7b216a1887 | Available water capacity | TGN-7b216a1887 | G000033 Soil geography | 3 |  |
| batch-04 | TGN-8f8dabf791 | Contract farming | TGN-8f8dabf791 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-04 | TGN-174e685e67 | Energy quality | TGN-174e685e67 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-04 | TGN-80d9118c86 | Expansive clay | TGN-80d9118c86 | G000033 Soil geography | 1 |  |
| batch-04 | TGN-fd26657572 | GNSS reflectometry | TGN-fd26657572 | G000058 GNSS | 4 |  |
| batch-04 | TGN-a2e59e469c | Lacustrine plain | TGN-a2e59e469c | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-04 | TGN-4a218bf39a | Ocean deoxygenation | TGN-4a218bf39a | G000031 Oceanography | 4 |  |
| batch-04 | TGN-76ebd715bc | Pacific–North American teleconnection pattern | TGN-76ebd715bc | G000028 Climatology | 4 |  |
| batch-04 | TGN-ff2c4b16e8 | Raindrop size distribution | TGN-ff2c4b16e8 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-9e9f59cd5d | Sustainability metrics and indices | TGN-9e9f59cd5d | G000048 Integrated geography | 5 |  |
| batch-04 | TGN-66cf0e7d3e | Tornado debris signature | TGN-66cf0e7d3e | NAV-e6b5856f92 Storms and cyclones | 5 |  |
| batch-04 | TGN-575724f933 | Backswamp | TGN-575724f933 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-a1625b85a7 | Bornhardt | TGN-a1625b85a7 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-f0b57a5ed8 | Cadastral surveying | TGN-f0b57a5ed8 | G000054 Geographical techniques | 4 |  |
| batch-04 | TGN-a1249f50fc | Cryoplanation | TGN-a1249f50fc | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-1f1309a0e6 | Grassland degradation | TGN-1f1309a0e6 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-25ed05a719 | Hemispherical photography | TGN-25ed05a719 | G000057 Remote sensing | 3 |  |
| batch-04 | TGN-67532fbdfb | Huff model | TGN-67532fbdfb | G000041 Economic geography | 4 |  |
| batch-04 | TGN-4374c6ea04 | Locally unwanted land use | TGN-4374c6ea04 | G000042 Urban geography | 5 |  |
| batch-04 | TGN-dfb8fa74b9 | Megafan | TGN-dfb8fa74b9 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-b88ecfd6f1 | Micro-irrigation | TGN-b88ecfd6f1 | NAV-agr-systems Agricultural systems | 3 |  |
| batch-04 | TGN-ad5b167a38 | South Pacific convergence zone | TGN-ad5b167a38 | G000028 Climatology | 4 |  |
| batch-04 | TGN-7d7934df1e | Spring bloom | TGN-7d7934df1e | G000031 Oceanography | 2 |  |
| batch-04 | TGN-4de29db4d3 | Subtropical Indian Ocean Dipole | TGN-4de29db4d3 | G000028 Climatology | 3 |  |
| batch-04 | TGN-9b50486709 | Web GIS | TGN-9b50486709 | G000056 GIS | 3 |  |
| batch-04 | TGN-2b7d28088f | Wildland–urban interface | TGN-2b7d28088f | G000042 Urban geography | 4 |  |
| batch-04 | TGN-4c00b6c7fa | Bounded weak echo region | TGN-4c00b6c7fa | G000029 Meteorology | 3 |  |
| batch-04 | TGN-92cb6e15a6 | Claypan | TGN-92cb6e15a6 | G000033 Soil geography | 5 |  |
| batch-04 | TGN-3359ab1caa | Drawdown (hydrology) | TGN-3359ab1caa | G000030 Hydrology | 3 |  |
| batch-04 | TGN-9beb9e1c5e | Flood bypass | TGN-9beb9e1c5e | G000030 Hydrology | 1 |  |
| batch-04 | TGN-cb1e4f8f1b | Humus form | TGN-cb1e4f8f1b | G000033 Soil geography | 4 |  |
| batch-04 | TGN-31177c133f | Hydrophobic soil | TGN-31177c133f | G000033 Soil geography | 1 |  |
| batch-04 | TGN-2ab2390d11 | Kame delta | TGN-2ab2390d11 | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-04 | TGN-d9edb64f8f | Neutral density | TGN-d9edb64f8f | G000031 Oceanography | 3 |  |
| batch-04 | TGN-7f2df59714 | Pansharpening | TGN-7f2df59714 | NAV-25d995b18b Imagery interpretation and processing | 3 |  |
| batch-04 | TGN-2145c4b3a3 | Pedometric mapping | TGN-2145c4b3a3 | G000033 Soil geography | 5 |  |
| batch-04 | TGN-d0f9bcfb9c | People-centered development | TGN-d0f9bcfb9c | NAV-dev-theories Development theories and models | 3 |  |
| batch-04 | TGN-a31dcf0b42 | Quantitative precipitation estimation | TGN-a31dcf0b42 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-7666f37029 | Stormwater harvesting | TGN-7666f37029 | G000030 Hydrology | 3 |  |
| batch-04 | TGN-a3040cbaa1 | Tilth | TGN-a3040cbaa1 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-64f8fee75d | Civic agriculture | TGN-64f8fee75d | G000045 Agricultural geography | 4 |  |
| batch-04 | TGN-6cc74e9e32 | Convective storm detection | TGN-6cc74e9e32 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-db6a30e698 | Dale (landform) | TGN-db6a30e698 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-b35317bd83 | Geojurisprudence | TGN-b35317bd83 | G000043 Political geography | 3 |  |
| batch-04 | TGN-98d2aa4779 | Groundwater contamination by pharmaceuticals | TGN-98d2aa4779 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-48b47916f7 | Natural resource valuation | TGN-48b47916f7 | NAV-N-6c08c54cad Geological resources | 3 |  |
| batch-04 | TGN-a0cd92c5c7 | Nubbin (landform) | TGN-a0cd92c5c7 | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-610b087937 | Pfafstetter Coding System | TGN-610b087937 | G000030 Hydrology | 2 |  |
| batch-04 | TGN-379eb1c498 | Quantitative precipitation forecast | TGN-379eb1c498 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-8d8105ceaa | Radiometric calibration | TGN-8d8105ceaa | NAV-25d995b18b Imagery interpretation and processing | 2 |  |
| batch-04 | TGN-60da10cf0f | Seafloor depth versus age | TGN-60da10cf0f | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-04 | TGN-4218312dc2 | Spatial heterogeneity | TGN-4218312dc2 | G000059 Spatial statistics | 4 |  |
| batch-04 | TGN-ed760cfe59 | Water pan | TGN-ed760cfe59 | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-c959fb4443 | Wind setup | TGN-c959fb4443 | G000031 Oceanography | 2 |  |
| batch-04 | TGN-5b7a18e5fc | Yazoo stream | TGN-5b7a18e5fc | G000030 Hydrology | 2 |  |
| batch-04 | TGN-5672f70fb1 | Brickearth | TGN-5672f70fb1 | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-04 | TGN-98044b9fc5 | Etchplain | TGN-98044b9fc5 | G000001 Geomorphology | 2 |  |
| batch-04 | TGN-cc8e5f3368 | Metes and bounds | TGN-cc8e5f3368 | G000055 Cartography | 4 |  |
| batch-04 | TGN-10d90c8fa3 | Tropical Atlantic SST Dipole | TGN-10d90c8fa3 | G000028 Climatology | 3 |  |
| batch-04 | TGN-f4beb9af58 | Typography (cartography) | TGN-f4beb9af58 | G000055 Cartography | 4 |  |
| batch-04 | TGN-c5f7422a4f | Cardinal direction | TGN-c5f7422a4f | G000055 Cartography | 1 |  |
| batch-04 | TGN-cdcbf5eac2 | Birth control | TGN-cdcbf5eac2 | G000039 Population | 5 |  |
| batch-04 | TGN-d27ca6c0da | Coral | TGN-d27ca6c0da | G000032 Biogeography | 3 |  |
| batch-04 | TGN-b454109993 | Street | TGN-b454109993 | G000042 Urban geography | 2 |  |
| batch-04 | TGN-ddf50f508c | Zenith | TGN-ddf50f508c | G000057 Remote sensing | 2 |  |
| batch-04 | TGN-5b88a71c46 | Toponymy | TGN-5b88a71c46 | G000040 Cultural geography | 4 |  |
| batch-04 | TGN-ac2321e8ad | Fodder | TGN-ac2321e8ad | G000045 Agricultural geography | 4 |  |
| batch-04 | TGN-bd2d0279be | Adsorption | TGN-bd2d0279be | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-04 | TGN-13a492588f | Gravitational field | TGN-13a492588f | G000034 Geology | 3 |  |
| batch-04 | TGN-4470959426 | Cultivar | TGN-4470959426 | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-04 | TGN-28d54f8c74 | Sirocco | TGN-28d54f8c74 | G000029 Meteorology | 2 |  |
| batch-04 | TGN-d8265232a6 | Specific heat capacity | TGN-d8265232a6 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-04 | TGN-5755bf0bd5 | Biodiesel | TGN-5755bf0bd5 | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-04 | TGN-6e111cd419 | Marl | TGN-6e111cd419 | G000034 Geology | 3 |  |
| batch-04 | TGN-87a4e05e6f | Subtropics | TGN-87a4e05e6f | G000028 Climatology | 2 |  |
| batch-04 | TGN-a1f9f7f024 | Travertine | TGN-a1f9f7f024 | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-04 | TGN-bb8000c4f0 | Turbulence | TGN-bb8000c4f0 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-225c4c5a46 | Regression analysis | TGN-225c4c5a46 | G000059 Spatial statistics | 4 |  |
| batch-04 | TGN-62ce103700 | Thermal energy | TGN-62ce103700 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-04 | TGN-0a85158397 | Cadastre | TGN-0a85158397 | G000043 Political geography | 1 |  |
| batch-04 | TGN-a4b961a63c | Lebensraum | TGN-a4b961a63c | G000043 Political geography | 5 |  |
| batch-04 | TGN-8edbef8c1d | Qanat | TGN-8edbef8c1d | G000030 Hydrology | 3 |  |
| batch-04 | TGN-bdcf9ce7bc | Rodinia | TGN-bdcf9ce7bc | G000034 Geology | 4 |  |
| batch-04 | TGN-8f0691e5b1 | Ball lightning | TGN-8f0691e5b1 | G000029 Meteorology | 2 |  |
| batch-04 | TGN-5e89349bfb | Camping | TGN-5e89349bfb | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-f61ea99046 | Gaia hypothesis | TGN-f61ea99046 | G000048 Integrated geography | 3 |  |
| batch-04 | TGN-42f9f867a4 | Neotropical realm | TGN-42f9f867a4 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-5018c2176b | Harmattan | TGN-5018c2176b | G000028 Climatology | 4 |  |
| batch-04 | TGN-8c695919e3 | Space tourism | TGN-8c695919e3 | NAV-tou-types Types of tourism | 3 |  |
| batch-04 | TGN-4f728b34e0 | Autarky | TGN-4f728b34e0 | G000041 Economic geography | 3 |  |
| batch-04 | TGN-c21b7aaab0 | Decomposition | TGN-c21b7aaab0 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-823619e079 | Governance | TGN-823619e079 | G000043 Political geography | 2 |  |
| batch-04 | TGN-4bdf481c9b | Light rail | TGN-4bdf481c9b | G000042 Urban geography | 2 |  |
| batch-04 | TGN-ceafb16fac | Soft power | TGN-ceafb16fac | G000043 Political geography | 4 |  |
| batch-04 | TGN-5547c354f7 | Biodegradation | TGN-5547c354f7 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-04 | TGN-5469ca868e | Bus rapid transit | TGN-5469ca868e | G000042 Urban geography | 4 |  |
| batch-04 | TGN-cbe5e6fdf4 | Cloud forest | TGN-cbe5e6fdf4 | G000032 Biogeography | 5 |  |
| batch-04 | TGN-d9be8dfbea | Bentonite | TGN-d9be8dfbea | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-04 | TGN-c5d98f41a1 | Paleomagnetism | TGN-c5d98f41a1 | G000034 Geology | 3 |  |
| batch-04 | TGN-15f86c051e | Average | TGN-15f86c051e | G000059 Spatial statistics | 3 |  |
| batch-04 | TGN-2e3ca16dc7 | Before Present | TGN-2e3ca16dc7 | G000034 Geology | 3 |  |
| batch-04 | TGN-ef8a216169 | Cosmopolitan distribution | TGN-ef8a216169 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-2d27e81df5 | Condominium (international law) | TGN-2d27e81df5 | G000043 Political geography | 4 |  |
| batch-04 | TGN-84adaa26a2 | Dutch disease | TGN-84adaa26a2 | G000041 Economic geography | 4 |  |
| batch-04 | TGN-153eecf0ce | Energy conversion efficiency | TGN-153eecf0ce | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-04 | TGN-e48d459481 | Ethanol fuel | TGN-e48d459481 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-04 | TGN-45f05f2a61 | Public space | TGN-45f05f2a61 | G000042 Urban geography | 3 |  |
| batch-04 | TGN-e8ed88f1c8 | Virga | TGN-e8ed88f1c8 | NAV-64d6053a0e Clouds and precipitation | 4 |  |
| batch-04 | TGN-329cb42f26 | Regionalism (politics) | TGN-329cb42f26 | G000043 Political geography | 4 |  |
| batch-04 | TGN-1968f2afca | Resort | TGN-1968f2afca | NAV-tou-setting Tourism by setting | 3 |  |
| batch-04 | TGN-6266302fce | Volcanic bomb | TGN-6266302fce | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-04 | TGN-96255a11f3 | Fata Morgana (mirage) | TGN-96255a11f3 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-135271e5bb | Green flash | TGN-135271e5bb | G000029 Meteorology | 2 |  |
| batch-04 | TGN-9546028ac8 | Aquaponics | TGN-9546028ac8 | G000045 Agricultural geography | 5 |  |
| batch-04 | TGN-b7d40a0491 | Cryovolcano | TGN-b7d40a0491 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-04 | TGN-7357efc0a4 | Energy storage | TGN-7357efc0a4 | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-04 | TGN-e47ece4fb8 | Shear stress | TGN-e47ece4fb8 | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-f43070e498 | Detritivore | TGN-f43070e498 | G000032 Biogeography | 5 |  |
| batch-04 | TGN-0e9e354253 | Fracture | TGN-0e9e354253 | G000034 Geology | 5 |  |
| batch-04 | TGN-5256a2e599 | Latifundium | TGN-5256a2e599 | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-04 | TGN-ee37907cf9 | Tepui | TGN-ee37907cf9 | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-c5cdc395f8 | Terra nullius | TGN-c5cdc395f8 | G000043 Political geography | 2 |  |
| batch-04 | TGN-84ce3034af | Bed and breakfast | TGN-84ce3034af | NAV-tou-system Tourism system and supply | 4 |  |
| batch-04 | TGN-5423cfede2 | Bergmann's rule | TGN-5423cfede2 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-c0c22f5291 | Cultural imperialism | TGN-c0c22f5291 | G000040 Cultural geography | 4 |  |
| batch-04 | TGN-7f5d122d15 | Grand Tour | TGN-7f5d122d15 | NAV-tou-types Types of tourism | 3 |  |
| batch-04 | TGN-d19eb30eaf | Orography | TGN-d19eb30eaf | G000001 Geomorphology | 2 |  |
| batch-04 | TGN-c336f911e0 | Polar stratospheric cloud | TGN-c336f911e0 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-29ee8822ff | Biostratigraphy | TGN-29ee8822ff | G000034 Geology | 4 |  |
| batch-04 | TGN-ea32eb2707 | Commuter town | TGN-ea32eb2707 | G000042 Urban geography | 4 |  |
| batch-04 | TGN-6fdf7d2230 | Flocculation | TGN-6fdf7d2230 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-2870ba3118 | Principal component analysis | TGN-2870ba3118 | G000059 Spatial statistics | 4 |  |
| batch-04 | TGN-1e01ef0820 | Simoom | TGN-1e01ef0820 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-d484797e7a | Stateless nation | TGN-d484797e7a | G000043 Political geography | 4 |  |
| batch-04 | TGN-7d9ff4f0de | Visibility | TGN-7d9ff4f0de | G000029 Meteorology | 4 |  |
| batch-04 | TGN-671402d6b7 | Barograph | TGN-671402d6b7 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-d859c6c496 | Biodynamic agriculture | TGN-d859c6c496 | G000045 Agricultural geography | 3 |  |
| batch-04 | TGN-fc71116f14 | Light pillar | TGN-fc71116f14 | G000029 Meteorology | 1 |  |
| batch-04 | TGN-2646b10891 | Air quality index | TGN-2646b10891 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-98a42c23c1 | Arcology | TGN-98a42c23c1 | G000042 Urban geography | 4 |  |
| batch-04 | TGN-00b9714b37 | Biological hazard | TGN-00b9714b37 | G000027 Physical geography | 4 |  |
| batch-04 | TGN-5756c16b51 | Gravimetry | TGN-5756c16b51 | G000034 Geology | 3 |  |
| batch-04 | TGN-d9cc75ddff | Limestone pavement | TGN-d9cc75ddff | G000001 Geomorphology | 1 |  |
| batch-04 | TGN-ad4a32bae1 | Pyranometer | TGN-ad4a32bae1 | NAV-5d7b4465e4 Radiation and the atmosphere | 1 |  |
| batch-04 | TGN-b1c8ccbb96 | Asylum seeker | TGN-b1c8ccbb96 | G000039 Population | 5 |  |
| batch-04 | TGN-563b3835f1 | Client state | TGN-563b3835f1 | G000043 Political geography | 4 |  |
| batch-04 | TGN-1dc5679816 | Concretion | TGN-1dc5679816 | G000034 Geology | 4 |  |
| batch-04 | TGN-d6155c50f9 | Dunite | TGN-d6155c50f9 | G000034 Geology | 3 |  |
| batch-04 | TGN-0c7aeee1de | Limnic eruption | TGN-0c7aeee1de | NAV-N-a00a7b001d Endogenic hazards and processes | 4 |  |
| batch-04 | TGN-f3c7cd82cc | River island | TGN-f3c7cd82cc | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-4ac8538f2b | Rural tourism | TGN-4ac8538f2b | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-86e5c7d9ee | Spa town | TGN-86e5c7d9ee | NAV-tou-setting Tourism by setting | 4 |  |
| batch-04 | TGN-b6b52cb47d | Sprite (lightning) | TGN-b6b52cb47d | G000029 Meteorology | 3 |  |
| batch-04 | TGN-77682e4cf8 | Allen's rule | TGN-77682e4cf8 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-e36af16bc5 | Geomagnetic reversal | TGN-e36af16bc5 | G000034 Geology | 4 |  |
| batch-04 | TGN-a8155da8d8 | Kerogen | TGN-a8155da8d8 | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-04 | TGN-5df8ad9e14 | Osmotic power | TGN-5df8ad9e14 | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-04 | TGN-3746f39889 | Threatened species | TGN-3746f39889 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-6a9ba84228 | Cloud condensation nuclei | TGN-6a9ba84228 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-bcb9c8b4d3 | Deterrence theory | TGN-bcb9c8b4d3 | G000043 Political geography | 4 |  |
| batch-04 | TGN-aecc49c153 | Grade (slope) | TGN-aecc49c153 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-7ddde63da7 | Optical depth | TGN-7ddde63da7 | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-04 | TGN-f60d32e0aa | Wadati–Benioff zone | TGN-f60d32e0aa | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-04 | TGN-558e4e74de | Gasification | TGN-558e4e74de | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-04 | TGN-57aa552fea | Hardiness zone | TGN-57aa552fea | G000032 Biogeography | 3 |  |
| batch-04 | TGN-da6a25f770 | Historic preservation | TGN-da6a25f770 | G000042 Urban geography | 3 |  |
| batch-04 | TGN-2f093938d6 | Riparian forest | TGN-2f093938d6 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-cfcfbc8620 | Deep sea mining | TGN-cfcfbc8620 | G000031 Oceanography | 5 |  |
| batch-04 | TGN-94f3bcd567 | Mammatus cloud | TGN-94f3bcd567 | NAV-64d6053a0e Clouds and precipitation | 6 |  |
| batch-04 | TGN-5fded774fa | Bathypelagic zone | TGN-5fded774fa | G000031 Oceanography | 5 |  |
| batch-04 | TGN-deb2446755 | Mariculture | TGN-deb2446755 | G000031 Oceanography | 3 |  |
| batch-04 | TGN-b1dc075693 | Offshore financial centre | TGN-b1dc075693 | G000041 Economic geography | 2 |  |
| batch-04 | TGN-019491bb78 | Sapropel | TGN-019491bb78 | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-04 | TGN-d0da79ddd4 | Solonchak | TGN-d0da79ddd4 | G000033 Soil geography | 3 |  |
| batch-04 | TGN-96c064b9f3 | Sulfur cycle | TGN-96c064b9f3 | G000027 Physical geography | 3 |  |
| batch-04 | TGN-9de98c5389 | Vorticity | TGN-9de98c5389 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-5ff446e4b9 | Aulacogen | TGN-5ff446e4b9 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-04 | TGN-2206dd90bf | Equirectangular projection | TGN-2206dd90bf | G000055 Cartography | 3 |  |
| batch-04 | TGN-e08e57447b | Joint (geology) | TGN-e08e57447b | G000034 Geology | 4 |  |
| batch-04 | TGN-04f13784d5 | Oxygen cycle | TGN-04f13784d5 | G000027 Physical geography | 3 |  |
| batch-04 | TGN-773ff711d8 | Three-field system | TGN-773ff711d8 | G000045 Agricultural geography | 3 |  |
| batch-04 | TGN-494fcdd45c | Bowen's reaction series | TGN-494fcdd45c | G000034 Geology | 5 |  |
| batch-04 | TGN-9e5b19d865 | Fault block | TGN-9e5b19d865 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-723581edc7 | Hydraulic head | TGN-723581edc7 | G000030 Hydrology | 3 |  |
| batch-04 | TGN-7687fc6f7e | Mie scattering | TGN-7687fc6f7e | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-04 | TGN-0083aeb4d7 | Political ecology | TGN-0083aeb4d7 | G000043 Political geography | 3 |  |
| batch-04 | TGN-e72fc2f14c | Ecumenopolis | TGN-e72fc2f14c | G000042 Urban geography | 3 |  |
| batch-04 | TGN-d0e41e7222 | Foliation (geology) | TGN-d0e41e7222 | G000034 Geology | 5 |  |
| batch-04 | TGN-153b02a31c | Food sovereignty | TGN-153b02a31c | G000045 Agricultural geography | 2 |  |
| batch-04 | TGN-e8a9113297 | Jacob's staff | TGN-e8a9113297 | G000060 Fieldwork | 2 |  |
| batch-04 | TGN-c975e58713 | Levelling | TGN-c975e58713 | G000054 Geographical techniques | 3 |  |
| batch-04 | TGN-f972e3023e | Agglomerate | TGN-f972e3023e | G000034 Geology | 1 |  |
| batch-04 | TGN-6db921d447 | Arcus cloud | TGN-6db921d447 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-e092e9a503 | Doppler radar | TGN-e092e9a503 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-398f534854 | Lessepsian migration | TGN-398f534854 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-5cdb800813 | Megathrust earthquake | TGN-5cdb800813 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-04 | TGN-8ce4236b41 | Refugium (population biology) | TGN-8ce4236b41 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-c7ce8cdcd5 | Secchi disk | TGN-c7ce8cdcd5 | G000030 Hydrology | 1 |  |
| batch-04 | TGN-8728468b17 | Sensible heat | TGN-8728468b17 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-e4168c67b4 | Subsoil | TGN-e4168c67b4 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-bc186e5aa5 | Terrane | TGN-bc186e5aa5 | G000034 Geology | 3 |  |
| batch-04 | TGN-189c427089 | Zud | TGN-189c427089 | G000028 Climatology | 4 |  |
| batch-04 | TGN-69a09d21d2 | Biological carbon fixation | TGN-69a09d21d2 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-b47696fa7d | Hadal zone | TGN-b47696fa7d | G000031 Oceanography | 4 |  |
| batch-04 | TGN-67a0e7ce73 | Heat dome | TGN-67a0e7ce73 | G000029 Meteorology | 2 |  |
| batch-04 | TGN-6a43a328b6 | Kuznets curve | TGN-6a43a328b6 | G000044 Development | 4 |  |
| batch-04 | TGN-2ee56597d3 | Market garden | TGN-2ee56597d3 | G000045 Agricultural geography | 5 |  |
| batch-04 | TGN-4667a6afa1 | Phytochorion | TGN-4667a6afa1 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-3df4b477de | Sea organ | TGN-3df4b477de | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-ad9086c1d1 | Suffosion | TGN-ad9086c1d1 | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-021026d0cb | Earth-centered, Earth-fixed coordinate system | TGN-021026d0cb | G000058 GNSS | 3 |  |
| batch-04 | TGN-04bd184095 | Explosive cyclogenesis | TGN-04bd184095 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-04 | TGN-d765e8dddd | Marine isotope stages | TGN-d765e8dddd | G000028 Climatology | 5 |  |
| batch-04 | TGN-f7d9c4baa2 | Mineral spring | TGN-f7d9c4baa2 | G000030 Hydrology | 3 |  |
| batch-04 | TGN-07495f1a54 | Mollweide projection | TGN-07495f1a54 | G000055 Cartography | 4 |  |
| batch-04 | TGN-29481bd7b0 | Serac | TGN-29481bd7b0 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-a24f17091f | Wood industry | TGN-a24f17091f | NAV-eco-industry Industry and industrial location | 3 |  |
| batch-04 | TGN-f01404b6ae | Accretionary wedge | TGN-f01404b6ae | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 1 |  |
| batch-04 | TGN-2bc509f4f7 | Basic needs | TGN-2bc509f4f7 | NAV-dev-poverty Poverty and inequality | 4 |  |
| batch-04 | TGN-935c140958 | Diatreme | TGN-935c140958 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-04 | TGN-03a4d273aa | Expanding Earth | TGN-03a4d273aa | G000034 Geology | 4 |  |
| batch-04 | TGN-b77332bc3e | Heckscher–Ohlin model | TGN-b77332bc3e | G000041 Economic geography | 4 |  |
| batch-04 | TGN-e69aee7f29 | Historical demography | TGN-e69aee7f29 | G000039 Population | 3 |  |
| batch-04 | TGN-6519ef3812 | Mammoth steppe | TGN-6519ef3812 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-866ad14ca3 | Mandala (political model) | TGN-866ad14ca3 | G000043 Political geography | 4 |  |
| batch-04 | TGN-8b51fe72e7 | Triple junction | TGN-8b51fe72e7 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-04 | TGN-a170a8a68e | Wet-bulb temperature | TGN-a170a8a68e | G000029 Meteorology | 3 |  |
| batch-04 | TGN-0ad845718d | Abrupt climate change | TGN-0ad845718d | G000028 Climatology | 2 |  |
| batch-04 | TGN-82dd2cdf36 | Block (meteorology) | TGN-82dd2cdf36 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-04 | TGN-a78190c078 | Border barrier | TGN-a78190c078 | G000043 Political geography | 4 |  |
| batch-04 | TGN-e08498e9e1 | Complex volcano | TGN-e08498e9e1 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-04 | TGN-80b02ae676 | Degree day | TGN-80b02ae676 | G000028 Climatology | 4 |  |
| batch-04 | TGN-f861c7528d | Lysimeter | TGN-f861c7528d | G000030 Hydrology | 3 |  |
| batch-04 | TGN-13af35bb1e | Offshore wind power | TGN-13af35bb1e | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-04 | TGN-707e49fb05 | Parapatric speciation | TGN-707e49fb05 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-5c363104d5 | Somma volcano | TGN-5c363104d5 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-04 | TGN-a9feb18c5d | Stevenson screen | TGN-a9feb18c5d | G000029 Meteorology | 4 |  |
| batch-04 | TGN-3567377760 | X band | TGN-3567377760 | G000057 Remote sensing | 4 |  |
| batch-04 | TGN-a394ec6c0d | Dioptra | TGN-a394ec6c0d | G000060 Fieldwork | 4 |  |
| batch-04 | TGN-033ca18dbd | Gnomonic projection | TGN-033ca18dbd | G000055 Cartography | 4 |  |
| batch-04 | TGN-a194b89dbf | Milky seas effect | TGN-a194b89dbf | G000031 Oceanography | 3 |  |
| batch-04 | TGN-df1da0dcd0 | Monocline | TGN-df1da0dcd0 | G000001 Geomorphology | 2 |  |
| batch-04 | TGN-127729ccd0 | Anoxic waters | TGN-127729ccd0 | G000031 Oceanography | 3 |  |
| batch-04 | TGN-eaba6b2d1c | Blueschist | TGN-eaba6b2d1c | NAV-772bf8bad8 Rocks and the rock cycle | 2 |  |
| batch-04 | TGN-8f1b6064ee | Capillary wave | TGN-8f1b6064ee | G000031 Oceanography | 3 |  |
| batch-04 | TGN-6b2d82148c | Carbon dioxide removal | TGN-6b2d82148c | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-04 | TGN-0c72f5d532 | Groma (surveying) | TGN-0c72f5d532 | G000060 Fieldwork | 4 |  |
| batch-04 | TGN-8185d904ca | Low-energy building | TGN-8185d904ca | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-04 | TGN-56d3fa5aec | Population size | TGN-56d3fa5aec | G000039 Population | 4 |  |
| batch-04 | TGN-25b8d733fa | Radiative transfer | TGN-25b8d733fa | NAV-5d7b4465e4 Radiation and the atmosphere | 4 |  |
| batch-04 | TGN-b20e84cc1b | Sunshine duration | TGN-b20e84cc1b | G000029 Meteorology | 2 |  |
| batch-04 | TGN-fcf6ae82e1 | Third place | TGN-fcf6ae82e1 | G000040 Cultural geography | 4 |  |
| batch-04 | TGN-06d66a738b | Water gap | TGN-06d66a738b | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-71648dd8c0 | Waypoint | TGN-71648dd8c0 | G000058 GNSS | 2 |  |
| batch-04 | TGN-a9784ea8fe | Biomineralization | TGN-a9784ea8fe | G000034 Geology | 4 |  |
| batch-04 | TGN-f1343de480 | Body-relative directions | TGN-f1343de480 | G000054 Geographical techniques | 4 |  |
| batch-04 | TGN-f852ff641b | Dansgaard–Oeschger event | TGN-f852ff641b | G000028 Climatology | 4 |  |
| batch-04 | TGN-0a38ba9fa1 | Debt-trap diplomacy | TGN-0a38ba9fa1 | G000043 Political geography | 2 |  |
| batch-04 | TGN-9aae9fb633 | Floor area ratio | TGN-9aae9fb633 | NAV-urb-structure Urban land use and internal structure | 1 |  |
| batch-04 | TGN-618ff4240e | Hypsometry | TGN-618ff4240e | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-f31aef87cb | Linear city (Soria design) | TGN-f31aef87cb | G000042 Urban geography | 4 |  |
| batch-04 | TGN-c8466f605b | Madden–Julian oscillation | TGN-c8466f605b | G000028 Climatology | 4 |  |
| batch-04 | TGN-0dfb107f08 | Open-field system | TGN-0dfb107f08 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-04 | TGN-87458fd19c | Pileus (meteorology) | TGN-87458fd19c | NAV-64d6053a0e Clouds and precipitation | 3 |  |
| batch-04 | TGN-8783860132 | Rendzina | TGN-8783860132 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-674d4608d9 | Wind gust | TGN-674d4608d9 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-781fd96e8b | Biofouling | TGN-781fd96e8b | G000031 Oceanography | 3 |  |
| batch-04 | TGN-ab7c9bd9db | Caliche | TGN-ab7c9bd9db | G000033 Soil geography | 4 |  |
| batch-04 | TGN-815bd92647 | Cloud base | TGN-815bd92647 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-823f4263a9 | Evergreen forest | TGN-823f4263a9 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-0c3bb29692 | Funnel cloud | TGN-0c3bb29692 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-04 | TGN-7af802e8e1 | Haversine formula | TGN-7af802e8e1 | G000055 Cartography | 3 |  |
| batch-04 | TGN-55f94ea8fd | Oligotroph | TGN-55f94ea8fd | G000030 Hydrology | 3 |  |
| batch-04 | TGN-874eec3ee0 | Paleosol | TGN-874eec3ee0 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-68ac982196 | Winkel tripel projection | TGN-68ac982196 | G000055 Cartography | 1 |  |
| batch-04 | TGN-7346a858d9 | Carbon leakage | TGN-7346a858d9 | NAV-N-411432ab38 Environmental management instruments | 5 |  |
| batch-04 | TGN-8a64b90f94 | Cloud physics | TGN-8a64b90f94 | G000029 Meteorology | 2 |  |
| batch-04 | TGN-1ee9e4adf1 | Eddy (fluid dynamics) | TGN-1ee9e4adf1 | G000031 Oceanography | 3 |  |
| batch-04 | TGN-ae2ca588ab | Genuine progress indicator | TGN-ae2ca588ab | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-04 | TGN-165e0b37d1 | Makhtesh | TGN-165e0b37d1 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-17efd4073c | Nivation | TGN-17efd4073c | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-5fdb37e520 | Riffle | TGN-5fdb37e520 | G000001 Geomorphology | 2 |  |
| batch-04 | TGN-ca294b05ca | Suspended solids | TGN-ca294b05ca | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-f1b199c09a | TORRO scale | TGN-f1b199c09a | G000029 Meteorology | 3 |  |
| batch-04 | TGN-10b0997132 | Bradyseism | TGN-10b0997132 | NAV-N-a00a7b001d Endogenic hazards and processes | 2 |  |
| batch-04 | TGN-7473a62d90 | Brunt–Väisälä frequency | TGN-7473a62d90 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-7bda8d6f62 | Cambisol | TGN-7bda8d6f62 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-3270076736 | Centuriation | TGN-3270076736 | G000042 Urban geography | 5 |  |
| batch-04 | TGN-15002328ba | Dambo | TGN-15002328ba | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-9b91bc8300 | Lightning detector | TGN-9b91bc8300 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-6684f51ee1 | Spatial data infrastructure | TGN-6684f51ee1 | G000056 GIS | 3 |  |
| batch-04 | TGN-d7067609c7 | Adakite | TGN-d7067609c7 | G000034 Geology | 3 |  |
| batch-04 | TGN-0f88e61b9b | Carbon-to-nitrogen ratio | TGN-0f88e61b9b | G000033 Soil geography | 3 |  |
| batch-04 | TGN-5f0294fd37 | Castellanus | TGN-5f0294fd37 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-2c91ab8ece | Cryoseism | TGN-2c91ab8ece | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-8528974bdd | Danxia landform | TGN-8528974bdd | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-a0513da2cf | Dropstone | TGN-a0513da2cf | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-04 | TGN-1b095e67d1 | Embodied energy | TGN-1b095e67d1 | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-04 | TGN-747cdb0804 | Equatorial bulge | TGN-747cdb0804 | G000034 Geology | 5 |  |
| batch-04 | TGN-b3799b9a23 | Geodetic astronomy | TGN-b3799b9a23 | G000054 Geographical techniques | 4 |  |
| batch-04 | TGN-18e6ffccb2 | International Terrestrial Reference System and Frame | TGN-18e6ffccb2 | G000058 GNSS | 1 |  |
| batch-04 | TGN-943df06a52 | Partition (politics) | TGN-943df06a52 | G000043 Political geography | 4 |  |
| batch-04 | TGN-961ed15df6 | Rapid intensification | TGN-961ed15df6 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-04 | TGN-71ce06b9d2 | Regional economics | TGN-71ce06b9d2 | G000041 Economic geography | 4 |  |
| batch-04 | TGN-0506c3e7ef | SOFAR channel | TGN-0506c3e7ef | G000031 Oceanography | 4 |  |
| batch-04 | TGN-da92bfb4d8 | Seasonal thermal energy storage | TGN-da92bfb4d8 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-04 | TGN-3afde49334 | Staycation | TGN-3afde49334 | G000046 Tourism geography | 5 |  |
| batch-04 | TGN-dea9ac7d7e | Alder carr | TGN-dea9ac7d7e | G000032 Biogeography | 1 |  |
| batch-04 | TGN-602ad3b1e7 | Alternative tourism | TGN-602ad3b1e7 | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-6b8776a0e8 | Beaufort Gyre | TGN-6b8776a0e8 | G000031 Oceanography | 4 |  |
| batch-04 | TGN-8e0f1bdf65 | Bioerosion | TGN-8e0f1bdf65 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-de1e36f50f | Carr (landform) | TGN-de1e36f50f | G000001 Geomorphology | 1 |  |
| batch-04 | TGN-060f28d0c9 | Clapotis | TGN-060f28d0c9 | G000031 Oceanography | 4 |  |
| batch-04 | TGN-0d3439c8d8 | Dip slope | TGN-0d3439c8d8 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-5bf87c43b6 | Dual economy | TGN-5bf87c43b6 | NAV-dev-theories Development theories and models | 3 |  |
| batch-04 | TGN-f7ad8521e9 | Energy system | TGN-f7ad8521e9 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-04 | TGN-087bd97554 | Interfluve | TGN-087bd97554 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-469c41d720 | Literary tourism | TGN-469c41d720 | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-bdbc43ebdc | Luvisol | TGN-bdbc43ebdc | G000033 Soil geography | 4 |  |
| batch-04 | TGN-5da5c32af8 | Oceanic dispersal | TGN-5da5c32af8 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-d28262e0e0 | Plasticulture | TGN-d28262e0e0 | G000045 Agricultural geography | 4 |  |
| batch-04 | TGN-2b1c746e82 | River cruise | TGN-2b1c746e82 | NAV-tou-types Types of tourism | 3 |  |
| batch-04 | TGN-05e698ec27 | Saprolite | TGN-05e698ec27 | G000034 Geology | 3 |  |
| batch-04 | TGN-d6987913e1 | Seasonal tropical forest | TGN-d6987913e1 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-54bb7640bf | Accessible tourism | TGN-54bb7640bf | G000046 Tourism geography | 3 |  |
| batch-04 | TGN-74902c4f4f | Acrisol | TGN-74902c4f4f | G000033 Soil geography | 4 |  |
| batch-04 | TGN-adb4e4ffbf | Arc measurement | TGN-adb4e4ffbf | G000054 Geographical techniques | 3 |  |
| batch-04 | TGN-678f4f232f | Convective inhibition | TGN-678f4f232f | G000029 Meteorology | 4 |  |
| batch-04 | TGN-cfa00ebd9c | Cross sea | TGN-cfa00ebd9c | G000031 Oceanography | 4 |  |
| batch-04 | TGN-d3ff0f3ab8 | Dissolved organic carbon | TGN-d3ff0f3ab8 | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-04 | TGN-dfb5776f00 | Energy poverty and cooking | TGN-dfb5776f00 | G000044 Development | 5 |  |
| batch-04 | TGN-1bd45cb86f | Environmental security | TGN-1bd45cb86f | G000043 Political geography | 3 |  |
| batch-04 | TGN-f5481e59c1 | Fluvisol | TGN-f5481e59c1 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-cb14759af3 | Freshet | TGN-cb14759af3 | G000030 Hydrology | 5 |  |
| batch-04 | TGN-8c96de1fe9 | Geological hazard | TGN-8c96de1fe9 | G000034 Geology | 3 |  |
| batch-04 | TGN-9d4dd3446a | Iron fertilization | TGN-9d4dd3446a | G000031 Oceanography | 4 |  |
| batch-04 | TGN-3c9f78d711 | Palmer drought index | TGN-3c9f78d711 | G000028 Climatology | 2 |  |
| batch-04 | TGN-f241c3cdf4 | Pantropical | TGN-f241c3cdf4 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-afd27cac97 | Profundal zone | TGN-afd27cac97 | G000030 Hydrology | 3 |  |
| batch-04 | TGN-ce04577dab | Seep | TGN-ce04577dab | G000034 Geology | 4 |  |
| batch-04 | TGN-c9e0c4b4da | Tellurocracy | TGN-c9e0c4b4da | G000043 Political geography | 4 |  |
| batch-04 | TGN-da05b60146 | Wall cloud | TGN-da05b60146 | NAV-e6b5856f92 Storms and cyclones | 3 |  |
| batch-04 | TGN-704a8bfc82 | Adventive plant | TGN-704a8bfc82 | G000032 Biogeography | 1 |  |
| batch-04 | TGN-068f1a70d9 | Archaeological tourism | TGN-068f1a70d9 | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-3454e1ba93 | Calc-alkaline magma series | TGN-3454e1ba93 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-04 | TGN-2662a1b8cd | Chine | TGN-2662a1b8cd | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-04 | TGN-0c52d100c5 | Eötvös effect | TGN-0c52d100c5 | G000034 Geology | 3 |  |
| batch-04 | TGN-e4243a0b93 | Forest–savanna mosaic | TGN-e4243a0b93 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-282adbf8c3 | Frontier market | TGN-282adbf8c3 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-04 | TGN-aeb539db82 | Garden tourism | TGN-aeb539db82 | NAV-tou-types Types of tourism | 1 |  |
| batch-04 | TGN-e20301da62 | Hornito | TGN-e20301da62 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-04 | TGN-cf1097f3f2 | Humin | TGN-cf1097f3f2 | G000033 Soil geography | 3 |  |
| batch-04 | TGN-cf507736c6 | Multicellular thunderstorm | TGN-cf507736c6 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-d3cb97ee43 | Outburst flood | TGN-d3cb97ee43 | G000030 Hydrology | 4 |  |
| batch-04 | TGN-87883c8c27 | Placemaking | TGN-87883c8c27 | G000042 Urban geography | 3 |  |
| batch-04 | TGN-1c379db06a | Prebisch–Singer hypothesis | TGN-1c379db06a | NAV-dev-theories Development theories and models | 4 |  |
| batch-04 | TGN-873aea2591 | Rebound effect (conservation) | TGN-873aea2591 | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-04 | TGN-6e9a0b337f | Skew-T log-P diagram | TGN-6e9a0b337f | G000029 Meteorology | 4 |  |
| batch-04 | TGN-b193c8a1d0 | Tephigram | TGN-b193c8a1d0 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-9ff33aad53 | Van der Grinten projection | TGN-9ff33aad53 | G000055 Cartography | 5 |  |
| batch-04 | TGN-e55283c157 | Construction surveying | TGN-e55283c157 | G000054 Geographical techniques | 3 |  |
| batch-04 | TGN-3e61edfed6 | Dreikanter | TGN-3e61edfed6 | G000002 Aeolian geomorphology | 3 |  |
| batch-04 | TGN-24ea006e52 | Energy demand management | TGN-24ea006e52 | G000041 Economic geography | 2 |  |
| batch-04 | TGN-440c7b229e | Hack's law | TGN-440c7b229e | G000030 Hydrology | 3 |  |
| batch-04 | TGN-15117fa890 | Interbasin transfer | TGN-15117fa890 | G000030 Hydrology | 2 |  |
| batch-04 | TGN-d93d0820a6 | Lithometeor | TGN-d93d0820a6 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-8a5fa2a873 | Marine layer | TGN-8a5fa2a873 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-1f962b520a | Melt pond | TGN-1f962b520a | G000027 Physical geography | 4 |  |
| batch-04 | TGN-7d905ac982 | Nautical tourism | TGN-7d905ac982 | NAV-tou-types Types of tourism | 2 |  |
| batch-04 | TGN-24283464f7 | Radio spectrum pollution | TGN-24283464f7 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-04 | TGN-f4214b0867 | Regosol | TGN-f4214b0867 | G000033 Soil geography | 5 |  |
| batch-04 | TGN-b6df37a03f | Runoff curve number | TGN-b6df37a03f | G000030 Hydrology | 3 |  |
| batch-04 | TGN-9ce0fedd28 | Spheroidal weathering | TGN-9ce0fedd28 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-71ca7072da | Strike and dip | TGN-71ca7072da | G000034 Geology | 1 |  |
| batch-04 | TGN-d8be93c759 | Transpression | TGN-d8be93c759 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-04 | TGN-a7c86ecbb2 | Wetted perimeter | TGN-a7c86ecbb2 | G000030 Hydrology | 4 |  |
| batch-04 | TGN-14b7449190 | Alpine lake | TGN-14b7449190 | G000001 Geomorphology | 5 |  |
| batch-04 | TGN-9e3ec67a3f | Bolson | TGN-9e3ec67a3f | G000001 Geomorphology | 2 |  |
| batch-04 | TGN-f3db0dca89 | Carolina bays | TGN-f3db0dca89 | G000001 Geomorphology | 3 |  |
| batch-04 | TGN-f455bb1c2f | Extreme event attribution | TGN-f455bb1c2f | G000028 Climatology | 2 |  |
| batch-04 | TGN-befae438f9 | Graphometer | TGN-befae438f9 | G000060 Fieldwork | 5 |  |
| batch-04 | TGN-4a7d8abcfa | Gyrotheodolite | TGN-4a7d8abcfa | G000060 Fieldwork | 5 |  |
| batch-04 | TGN-60aa3466f2 | Harmonic tremor | TGN-60aa3466f2 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-04 | TGN-6d87b4b918 | Hydrodynamic scour | TGN-6d87b4b918 | G000030 Hydrology | 3 |  |
| batch-04 | TGN-76b14c31ee | Lavaka | TGN-76b14c31ee | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-e580ca196b | Lessivage | TGN-e580ca196b | G000033 Soil geography | 5 |  |
| batch-04 | TGN-401b9019ac | Megadrought | TGN-401b9019ac | G000028 Climatology | 3 |  |
| batch-04 | TGN-eea99b033e | Music tourism | TGN-eea99b033e | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-e5d6f5096a | Nutation | TGN-e5d6f5096a | G000027 Physical geography | 2 |  |
| batch-04 | TGN-284aa69706 | Post-tropical cyclone | TGN-284aa69706 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-04 | TGN-7e096199de | Precipitable water | TGN-7e096199de | G000029 Meteorology | 3 |  |
| batch-04 | TGN-fc0f5c9400 | Psamment | TGN-fc0f5c9400 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-8fb0bca054 | Smart tourism | TGN-8fb0bca054 | NAV-tou-development Tourism development | 3 |  |
| batch-04 | TGN-cec5120db0 | Void ratio | TGN-cec5120db0 | G000033 Soil geography | 2 |  |
| batch-04 | TGN-bf0abec08c | Abyssal hill | TGN-bf0abec08c | G000031 Oceanography | 4 |  |
| batch-04 | TGN-6a8e8189f1 | Aggregate (geology) | TGN-6a8e8189f1 | G000034 Geology | 3 |  |
| batch-04 | TGN-2dcef4c484 | Beta plane | TGN-2dcef4c484 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-0002440945 | Carbonate platform | TGN-0002440945 | G000034 Geology | 5 |  |
| batch-04 | TGN-c4fa5b92da | City proper | TGN-c4fa5b92da | G000042 Urban geography | 4 |  |
| batch-04 | TGN-14da3aac20 | East African mangroves | TGN-14da3aac20 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-d58667bc9a | Ecological classification | TGN-d58667bc9a | G000032 Biogeography | 5 |  |
| batch-04 | TGN-d05f6458df | Economic restructuring | TGN-d05f6458df | G000041 Economic geography | 5 |  |
| batch-04 | TGN-4e51dce027 | Genealogy tourism | TGN-4e51dce027 | NAV-tou-types Types of tourism | 5 |  |
| batch-04 | TGN-b089de8586 | Gunter's chain | TGN-b089de8586 | G000060 Fieldwork | 2 |  |
| batch-04 | TGN-a37bacf183 | Gypsisol | TGN-a37bacf183 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-a73d3c970a | Hummock | TGN-a73d3c970a | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-dee6d4c601 | Hydrosere | TGN-dee6d4c601 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-10ef0c09b0 | Lifted index | TGN-10ef0c09b0 | G000029 Meteorology | 3 |  |
| batch-04 | TGN-96c0cd6c42 | Massenerhebung effect | TGN-96c0cd6c42 | G000028 Climatology | 3 |  |
| batch-04 | TGN-49d6df7248 | Polar wander | TGN-49d6df7248 | G000034 Geology | 5 |  |
| batch-04 | TGN-cadb3d8378 | Reverse geocoding | TGN-cadb3d8378 | G000056 GIS | 4 |  |
| batch-04 | TGN-b07072cd0c | Airy wave theory | TGN-b07072cd0c | G000031 Oceanography | 4 |  |
| batch-04 | TGN-00327eb74f | Andesite line | TGN-00327eb74f | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-04 | TGN-03358769b4 | Assarting | TGN-03358769b4 | G000045 Agricultural geography | 3 |  |
| batch-04 | TGN-f4694bf271 | Bridge scour | TGN-f4694bf271 | G000030 Hydrology | 5 |  |
| batch-04 | TGN-9024891c60 | Dissected plateau | TGN-9024891c60 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-78d5152be4 | Ensemble forecasting | TGN-78d5152be4 | G000029 Meteorology | 4 |  |
| batch-04 | TGN-b096aedb6b | Entrainment (meteorology) | TGN-b096aedb6b | G000029 Meteorology | 4 |  |
| batch-04 | TGN-c94ef5c123 | Geodesics on an ellipsoid | TGN-c94ef5c123 | G000055 Cartography | 5 |  |
| batch-04 | TGN-9fc7456748 | Hydropedology | TGN-9fc7456748 | G000033 Soil geography | 2 |  |
| batch-04 | TGN-f21897ff01 | Langmuir circulation | TGN-f21897ff01 | G000031 Oceanography | 3 |  |
| batch-04 | TGN-88913f1848 | Malpaís (landform) | TGN-88913f1848 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-04 | TGN-bd5d6ff790 | Sea-level curve | TGN-bd5d6ff790 | G000031 Oceanography | 2 |  |
| batch-04 | TGN-f9131ace8c | Simple Features | TGN-f9131ace8c | G000056 GIS | 3 |  |
| batch-04 | TGN-31e6fe39d6 | Steep coast | TGN-31e6fe39d6 | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-04 | TGN-3407ef1c0d | Strand plain | TGN-3407ef1c0d | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-04 | TGN-35c486c07e | Syrt | TGN-35c486c07e | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-90f686ba16 | TEX86 | TGN-90f686ba16 | G000028 Climatology | 2 |  |
| batch-04 | TGN-f278886da6 | Taylor column | TGN-f278886da6 | G000031 Oceanography | 3 |  |
| batch-04 | TGN-e15b56c87d | Undertow (water waves) | TGN-e15b56c87d | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-04 | TGN-755d72c963 | Visiting friends and relatives | TGN-755d72c963 | NAV-tou-types Types of tourism | 4 |  |
| batch-04 | TGN-992f520894 | Wave base | TGN-992f520894 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-04 | TGN-18e7605317 | Aerobic digestion | TGN-18e7605317 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-1253c31595 | Animated mapping | TGN-1253c31595 | G000055 Cartography | 4 |  |
| batch-04 | TGN-bd9cedb046 | Business improvement district | TGN-bd9cedb046 | G000042 Urban geography | 4 |  |
| batch-04 | TGN-22ae23affa | Cnoidal wave | TGN-22ae23affa | G000031 Oceanography | 4 |  |
| batch-04 | TGN-e7577658c8 | Crisis mapping | TGN-e7577658c8 | G000055 Cartography | 2 |  |
| batch-04 | TGN-6f268dac8e | Deficit irrigation | TGN-6f268dac8e | NAV-agr-systems Agricultural systems | 3 |  |
| batch-04 | TGN-0ac1de1588 | Digital soil mapping | TGN-0ac1de1588 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-c572fde1f2 | Earth's crustal evolution | TGN-c572fde1f2 | G000034 Geology | 2 |  |
| batch-04 | TGN-b7e7cdc126 | Facts on the ground | TGN-b7e7cdc126 | G000043 Political geography | 2 |  |
| batch-04 | TGN-c2620f471a | Functional zoning | TGN-c2620f471a | G000042 Urban geography | 4 |  |
| batch-04 | TGN-f09045d186 | Geodimeter | TGN-f09045d186 | G000060 Fieldwork | 2 |  |
| batch-04 | TGN-98b21c88a6 | Granite dome | TGN-98b21c88a6 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-a17d1bb8b2 | Gross reproduction rate | TGN-a17d1bb8b2 | G000039 Population | 3 |  |
| batch-04 | TGN-0c61cf8792 | Half-graben | TGN-0c61cf8792 | G000034 Geology | 3 |  |
| batch-04 | TGN-7259eee7b5 | Hydraulic roughness | TGN-7259eee7b5 | G000030 Hydrology | 4 |  |
| batch-04 | TGN-04a75eadcb | Isochrone map | TGN-04a75eadcb | G000055 Cartography | 4 |  |
| batch-04 | TGN-495e86d0ef | Isotope hydrology | TGN-495e86d0ef | G000030 Hydrology | 3 |  |
| batch-04 | TGN-f8947be7cc | Linear referencing | TGN-f8947be7cc | G000056 GIS | 5 |  |
| batch-04 | TGN-b801a8634d | Lixisol | TGN-b801a8634d | G000033 Soil geography | 1 |  |
| batch-04 | TGN-7b3edb44fb | Lunitidal interval | TGN-7b3edb44fb | G000031 Oceanography | 4 |  |
| batch-04 | TGN-201edd3599 | Macropore | TGN-201edd3599 | G000033 Soil geography | 4 |  |
| batch-04 | TGN-010a681f3f | Nitisol | TGN-010a681f3f | G000033 Soil geography | 4 |  |
| batch-04 | TGN-b95e4c5339 | Pacific Meridional Mode | TGN-b95e4c5339 | G000028 Climatology | 4 |  |
| batch-04 | TGN-de7d5c2182 | Planation surface | TGN-de7d5c2182 | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-04 | TGN-b15f762f40 | Preston curve | TGN-b15f762f40 | G000044 Development | 4 |  |
| batch-04 | TGN-eca620789f | Rear-inflow jet | TGN-eca620789f | G000029 Meteorology | 4 |  |
| batch-04 | TGN-f1afdc7e71 | Rhumbline network | TGN-f1afdc7e71 | G000055 Cartography | 4 |  |
| batch-04 | TGN-e55ad89879 | Salt fingering | TGN-e55ad89879 | G000031 Oceanography | 5 |  |
| batch-04 | TGN-c8cf03b913 | Seasonal human migration | TGN-c8cf03b913 | G000039 Population | 3 |  |
| batch-04 | TGN-227e427e80 | Spatial ecology | TGN-227e427e80 | G000032 Biogeography | 4 |  |
| batch-04 | TGN-bd0f4e5032 | Spatial justice | TGN-bd0f4e5032 | G000042 Urban geography | 5 |  |
| batch-04 | TGN-6963a03d16 | Species distribution modelling | TGN-6963a03d16 | G000032 Biogeography | 3 |  |
| batch-04 | TGN-bf5e607a58 | Station model | TGN-bf5e607a58 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-890d7569d0 | Stokes drift | TGN-890d7569d0 | G000031 Oceanography | 4 |  |
| batch-04 | TGN-735e4b6555 | Superficial deposits | TGN-735e4b6555 | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-04 | TGN-03d0e24ca0 | Technosol | TGN-03d0e24ca0 | G000033 Soil geography | 5 |  |
| batch-04 | TGN-84b26761b5 | Thirlwall's Law | TGN-84b26761b5 | G000044 Development | 2 |  |
| batch-04 | TGN-252c149e52 | Topophilia | TGN-252c149e52 | G000040 Cultural geography | 2 |  |
| batch-04 | TGN-0c5d7a0349 | Tornadogenesis | TGN-0c5d7a0349 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-04 | TGN-206cc5c014 | Vlei | TGN-206cc5c014 | G000030 Hydrology | 5 |  |
| batch-04 | TGN-16257cfc78 | Wake low | TGN-16257cfc78 | G000029 Meteorology | 5 |  |
| batch-04 | TGN-da938158cd | American polyconic projection | TGN-da938158cd | G000055 Cartography | 4 |  |
| batch-04 | TGN-fd68fa1941 | Bottom water | TGN-fd68fa1941 | G000031 Oceanography | 2 |  |
| batch-04 | TGN-62e8a38800 | Census tract | TGN-62e8a38800 | G000039 Population | 3 |  |
| batch-04 | TGN-d1a25abc46 | Colored dissolved organic matter | TGN-d1a25abc46 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-04 | TGN-e589f1d4c0 | Combe | TGN-e589f1d4c0 | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-2065df1bee | Crevasse splay | TGN-2065df1bee | G000001 Geomorphology | 4 |  |
| batch-04 | TGN-bb07455732 | Cross-border region | TGN-bb07455732 | G000043 Political geography | 4 |  |
| batch-04 | TGN-87c778a36e | Dark earth | TGN-87c778a36e | G000033 Soil geography | 4 |  |
| batch-05 | TGN-e5b68eb13a | Dasymetric map | TGN-e5b68eb13a | G000055 Cartography | 3 |  |
| batch-05 | TGN-25373dc01e | Development-induced displacement | TGN-25373dc01e | G000044 Development | 5 |  |
| batch-05 | TGN-6f9819dc3d | Differential optical absorption spectroscopy | TGN-6f9819dc3d | G000057 Remote sensing | 4 |  |
| batch-05 | TGN-b9365f5982 | Ecological light pollution | TGN-b9365f5982 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-05 | TGN-ebddc63a9f | Fajã | TGN-ebddc63a9f | NAV-3069c38c69 Coastal processes and landforms | 1 |  |
| batch-05 | TGN-7cf187d34c | Hobby farm | TGN-7cf187d34c | NAV-agr-systems Agricultural systems | 2 |  |
| batch-05 | TGN-a8b2e3c79a | Knowledge spillover | TGN-a8b2e3c79a | G000041 Economic geography | 3 |  |
| batch-05 | TGN-ba91f7a54c | Mallín | TGN-ba91f7a54c | G000032 Biogeography | 4 |  |
| batch-05 | TGN-db768d1a49 | Ocean color | TGN-db768d1a49 | G000057 Remote sensing | 2 |  |
| batch-05 | TGN-3adee2a616 | Ocean general circulation model | TGN-3adee2a616 | G000031 Oceanography | 5 |  |
| batch-05 | TGN-74579c3b19 | Pedocal | TGN-74579c3b19 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-f4c42314eb | Penman–Monteith equation | TGN-f4c42314eb | G000030 Hydrology | 4 |  |
| batch-05 | TGN-5c30a25a54 | Resource productivity | TGN-5c30a25a54 | G000041 Economic geography | 2 |  |
| batch-05 | TGN-ba9a14ef1b | River plume | TGN-ba9a14ef1b | G000031 Oceanography | 3 |  |
| batch-05 | TGN-ceeb701955 | Source–sink dynamics | TGN-ceeb701955 | G000032 Biogeography | 5 |  |
| batch-05 | TGN-ca6d0e3aaa | Stage (hydrology) | TGN-2acd312aaa | G000030 Hydrology | 4 |  |
| batch-05 | TGN-d83b61d45e | Subtropical front | TGN-d83b61d45e | G000031 Oceanography | 4 |  |
| batch-05 | TGN-76adfa9d1d | Temperature–salinity diagram | TGN-76adfa9d1d | G000031 Oceanography | 3 |  |
| batch-05 | TGN-b472bafedb | Trim line | TGN-b472bafedb | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-9576878978 | Wind stress | TGN-9576878978 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-e34c4af10b | Zoom town | TGN-e34c4af10b | G000042 Urban geography | 3 |  |
| batch-05 | TGN-201a2aa675 | Boomburb | TGN-201a2aa675 | G000042 Urban geography | 4 |  |
| batch-05 | TGN-b81962d5ee | Bruun rule | TGN-b81962d5ee | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-05 | TGN-7feab8d0ae | Börde | TGN-7feab8d0ae | G000033 Soil geography | 4 |  |
| batch-05 | TGN-ac6678700c | Cabbeling | TGN-ac6678700c | G000031 Oceanography | 5 |  |
| batch-05 | TGN-5df8d0a44e | Ciénega | TGN-5df8d0a44e | G000030 Hydrology | 4 |  |
| batch-05 | TGN-fef986b8bf | Cliff-top dune | TGN-fef986b8bf | G000002 Aeolian geomorphology | 3 |  |
| batch-05 | TGN-5cb2657171 | Coulee | TGN-5cb2657171 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-959631e827 | Dematerialization (economics) | TGN-959631e827 | NAV-dev-sustainability Sustainable development policy and goals | 3 |  |
| batch-05 | TGN-67e722ae34 | Discrete global grid | TGN-67e722ae34 | G000056 GIS | 4 |  |
| batch-05 | TGN-610ad035c1 | Earth's critical zone | TGN-610ad035c1 | G000027 Physical geography | 3 |  |
| batch-05 | TGN-1b9b8d2c08 | Edge wave | TGN-1b9b8d2c08 | G000031 Oceanography | 2 |  |
| batch-05 | TGN-3baa89159e | Ethnoburb | TGN-3baa89159e | G000042 Urban geography | 5 |  |
| batch-05 | TGN-aae4ce8f7b | Fellfield | TGN-aae4ce8f7b | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-6af40ac221 | Geary's C | TGN-6af40ac221 | G000059 Spatial statistics | 3 |  |
| batch-05 | TGN-ab91466769 | Geomagnetic latitude | TGN-ab91466769 | G000027 Physical geography | 3 |  |
| batch-05 | TGN-e214868a23 | Groundwater discharge | TGN-e214868a23 | G000030 Hydrology | 2 |  |
| batch-05 | TGN-d858a8c211 | Groundwater remediation | TGN-d858a8c211 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-1c46122383 | Gut (coastal geography) | TGN-1c46122383 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-05 | TGN-1ecc875554 | Halal tourism | TGN-1ecc875554 | NAV-tou-types Types of tourism | 1 |  |
| batch-05 | TGN-b552467660 | Homoclinal ridge | TGN-b552467660 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-4b22211766 | Honeycomb weathering | TGN-4b22211766 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-94a9c6e9c8 | Hydrogeomorphology | TGN-94a9c6e9c8 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-5d12919654 | Inner core super-rotation | TGN-5d12919654 | G000034 Geology | 3 |  |
| batch-05 | TGN-f0acfca055 | Intensity-duration-frequency curve | TGN-f0acfca055 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-c3196d01cb | Kosher tourism | TGN-c3196d01cb | NAV-tou-types Types of tourism | 2 |  |
| batch-05 | TGN-c4c21802a8 | Losing stream | TGN-c4c21802a8 | G000030 Hydrology | 5 |  |
| batch-05 | TGN-18538d3e5e | Mamelon (volcanology) | TGN-18538d3e5e | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-05 | TGN-e2a1762615 | Park system | TGN-e2a1762615 | G000042 Urban geography | 3 |  |
| batch-05 | TGN-b18a8856a8 | Pedalfer | TGN-b18a8856a8 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-a3561b01fe | Permanent vegetative cover | TGN-a3561b01fe | G000033 Soil geography | 2 |  |
| batch-05 | TGN-edf2a0fd9d | Population fragmentation | TGN-edf2a0fd9d | G000032 Biogeography | 3 |  |
| batch-05 | TGN-3761039433 | Resource intensity | TGN-3761039433 | G000041 Economic geography | 5 |  |
| batch-05 | TGN-7d15dd1bec | Routing (hydrology) | TGN-7d15dd1bec | G000030 Hydrology | 3 |  |
| batch-05 | TGN-6add1897ef | Secondary circulation | TGN-6add1897ef | G000030 Hydrology | 3 |  |
| batch-05 | TGN-e31c56b1f4 | Serpentine soil | TGN-e31c56b1f4 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-fc3bcfd32b | Soil aggregate stability | TGN-fc3bcfd32b | G000033 Soil geography | 2 |  |
| batch-05 | TGN-308433521a | Thermal infrared spectroscopy | TGN-308433521a | G000057 Remote sensing | 5 |  |
| batch-05 | TGN-28faf82139 | Till plain | TGN-28faf82139 | G000001 Geomorphology | 2 |  |
| batch-05 | TGN-c9041435fe | Winterbourne (stream) | TGN-c9041435fe | G000030 Hydrology | 4 |  |
| batch-05 | TGN-636116aefa | Azonal | TGN-636116aefa | G000033 Soil geography | 4 |  |
| batch-05 | TGN-f2e91adca1 | Bevameter | TGN-f2e91adca1 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-189bfda45f | Bioirrigation | TGN-189bfda45f | G000033 Soil geography | 1 |  |
| batch-05 | TGN-a789d8b42a | Cluster theory | TGN-a789d8b42a | G000041 Economic geography | 4 |  |
| batch-05 | TGN-096841e198 | Conservative temperature | TGN-096841e198 | G000031 Oceanography | 2 |  |
| batch-05 | TGN-88db2a27bd | Critical habitat | TGN-88db2a27bd | G000032 Biogeography | 5 |  |
| batch-05 | TGN-699e239454 | Daily urban system | TGN-699e239454 | NAV-urb-systems Urban hierarchy and systems | 2 |  |
| batch-05 | TGN-7303738220 | Descending reflectivity core | TGN-7303738220 | G000029 Meteorology | 3 |  |
| batch-05 | TGN-8ea5c87747 | Exclusionary zoning | TGN-8ea5c87747 | G000042 Urban geography | 4 |  |
| batch-05 | TGN-a02eac026d | Ferricrete | TGN-a02eac026d | G000033 Soil geography | 3 |  |
| batch-05 | TGN-8fe7333190 | Geographical cluster | TGN-8fe7333190 | G000059 Spatial statistics | 3 |  |
| batch-05 | TGN-ccf56644a9 | Hail spike | TGN-ccf56644a9 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-c541e3599b | Head/tail breaks | TGN-c541e3599b | G000059 Spatial statistics | 5 |  |
| batch-05 | TGN-68ed96ecb5 | Headwall | TGN-68ed96ecb5 | G000001 Geomorphology | 2 |  |
| batch-05 | TGN-b37e6ed4b1 | Honeypot (tourism) | TGN-b37e6ed4b1 | NAV-tou-types Types of tourism | 5 |  |
| batch-05 | TGN-50c9590921 | Hyperconcentrated flow | TGN-50c9590921 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-31741aa15e | ICES Statistical Rectangles | TGN-31741aa15e | G000055 Cartography | 3 |  |
| batch-05 | TGN-0480505c1b | Initial point | TGN-0480505c1b | G000055 Cartography | 1 |  |
| batch-05 | TGN-0ca1dbc66a | Knoll (oceanography) | TGN-0ca1dbc66a | G000031 Oceanography | 4 |  |
| batch-05 | TGN-d6de5c698c | Labor market area | TGN-d6de5c698c | G000041 Economic geography | 2 |  |
| batch-05 | TGN-fdfbd4700a | Land Suitability classification | TGN-fdfbd4700a | NAV-agr-land-use Agricultural land use and location | 4 |  |
| batch-05 | TGN-cf2c8149b1 | Littoral cone | TGN-cf2c8149b1 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-05 | TGN-5556d2db71 | Location-allocation | TGN-5556d2db71 | G000056 GIS | 3 |  |
| batch-05 | TGN-b702b25131 | Mode water | TGN-b702b25131 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-f5305c7465 | Nepheloid layer | TGN-f5305c7465 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-6be6bd9185 | Nonconforming use | TGN-6be6bd9185 | G000042 Urban geography | 2 |  |
| batch-05 | TGN-f93d53338d | Oligosaprobe | TGN-f93d53338d | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-05 | TGN-4f7da5ff45 | Photochemical Reflectance Index | TGN-4f7da5ff45 | G000057 Remote sensing | 4 |  |
| batch-05 | TGN-9c5e391649 | Rubbersheeting | TGN-9c5e391649 | G000056 GIS | 3 |  |
| batch-05 | TGN-0879e19122 | Sand sheet | TGN-0879e19122 | G000002 Aeolian geomorphology | 3 |  |
| batch-05 | TGN-0e7bf1522a | Seafloor massive sulfide deposits | TGN-0e7bf1522a | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-05 | TGN-fc45083e51 | Sulfate-methane transition zone | TGN-fc45083e51 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-9f543d781b | Tasseled cap transformation | TGN-9f543d781b | G000057 Remote sensing | 5 |  |
| batch-05 | TGN-c9e921d615 | Thermal subsidence | TGN-c9e921d615 | G000034 Geology | 4 |  |
| batch-05 | TGN-85eca5ca89 | Travel to work area | TGN-85eca5ca89 | G000042 Urban geography | 4 |  |
| batch-05 | TGN-4a0d78594d | Urban bias | TGN-4a0d78594d | G000044 Development | 4 |  |
| batch-05 | TGN-bc8a724b47 | Visual hierarchy | TGN-bc8a724b47 | G000055 Cartography | 4 |  |
| batch-05 | TGN-e338f4345a | Warm core ring | TGN-e338f4345a | G000031 Oceanography | 1 |  |
| batch-05 | TGN-3a8567c16a | Washboard moraine | TGN-3a8567c16a | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-d0e1411675 | Wave run-up | TGN-d0e1411675 | G000031 Oceanography | 3 |  |
| batch-05 | TGN-f034519781 | Wetland classification | TGN-f034519781 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-082d7fcf38 | Assisted gene flow | TGN-082d7fcf38 | G000032 Biogeography | 2 |  |
| batch-05 | TGN-601c7e8ac9 | Backward advantage | TGN-601c7e8ac9 | NAV-dev-theories Development theories and models | 4 |  |
| batch-05 | TGN-157cb643d2 | Barrier layer (oceanography) | TGN-157cb643d2 | G000031 Oceanography | 3 |  |
| batch-05 | TGN-9670ca29d7 | Base-richness | TGN-9670ca29d7 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-fc742a8125 | Benthic boundary layer | TGN-fc742a8125 | G000031 Oceanography | 2 |  |
| batch-05 | TGN-9976f84dbf | Biogenous ooze | TGN-9976f84dbf | G000031 Oceanography | 5 |  |
| batch-05 | TGN-2c2f610f09 | Cambering | TGN-2c2f610f09 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-1e56e11899 | Circumferentor | TGN-1e56e11899 | G000060 Fieldwork | 4 |  |
| batch-05 | TGN-8369f7d73f | City region | TGN-8369f7d73f | G000042 Urban geography | 5 |  |
| batch-05 | TGN-6798c1afe5 | F-plane | TGN-6798c1afe5 | G000031 Oceanography | 2 |  |
| batch-05 | TGN-f6fa203181 | Fen-meadow | TGN-f6fa203181 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-d2fb02502c | Figure-ground (cartography) | TGN-d2fb02502c | G000055 Cartography | 5 |  |
| batch-05 | TGN-f05cbcffa2 | Flared slope | TGN-f05cbcffa2 | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-47098c2c8b | Flux melting | TGN-47098c2c8b | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-d4ab0927e6 | Full spectral imaging | TGN-d4ab0927e6 | G000057 Remote sensing | 2 |  |
| batch-05 | TGN-cacdc8365e | Geometric networks | TGN-cacdc8365e | G000056 GIS | 4 |  |
| batch-05 | TGN-e53e71e76e | Geopolitical imagination | TGN-e53e71e76e | G000043 Political geography | 4 |  |
| batch-05 | TGN-5c55a89c07 | Groundwater sapping | TGN-5c55a89c07 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-d358105b94 | Gypcrust | TGN-d358105b94 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-e41c2f8b31 | Halosere | TGN-e41c2f8b31 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-c60cd9fb41 | Inclusionary zoning | TGN-c60cd9fb41 | G000042 Urban geography | 3 |  |
| batch-05 | TGN-3d8ebeac9d | Map communication model | TGN-3d8ebeac9d | G000055 Cartography | 4 |  |
| batch-05 | TGN-be77e64b00 | Marginal ice zone | TGN-be77e64b00 | G000031 Oceanography | 3 |  |
| batch-05 | TGN-629688f86d | Maximum-value composite procedure | TGN-629688f86d | G000057 Remote sensing | 4 |  |
| batch-05 | TGN-571e33e057 | Megathermal | TGN-571e33e057 | G000028 Climatology | 4 |  |
| batch-05 | TGN-289a9a6af0 | Narrow cold-frontal rainband | TGN-289a9a6af0 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-765fdea9f7 | Oceanic deserts | TGN-765fdea9f7 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-839f2878a9 | Private city | TGN-839f2878a9 | G000042 Urban geography | 2 |  |
| batch-05 | TGN-b775049ad9 | Propagating rift | TGN-b775049ad9 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 2 |  |
| batch-05 | TGN-9fd00ff6a4 | Satellite surface salinity | TGN-9fd00ff6a4 | G000057 Remote sensing | 2 |  |
| batch-05 | TGN-1330902b35 | Spatial decision support system | TGN-1330902b35 | G000056 GIS | 3 |  |
| batch-05 | TGN-0b713c44cd | Spice (oceanography) | TGN-0b713c44cd | G000031 Oceanography | 4 |  |
| batch-05 | TGN-8304dd7798 | Telecoupling | TGN-8304dd7798 | G000048 Integrated geography | 4 |  |
| batch-05 | TGN-e41813b99e | Torrid zone | TGN-e41813b99e | G000028 Climatology | 5 |  |
| batch-05 | TGN-bc11418d3d | United Nations Framework Classification for Resources | TGN-bc11418d3d | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-05 | TGN-3a59217439 | Volcano tourism | TGN-3a59217439 | NAV-tou-types Types of tourism | 1 |  |
| batch-05 | TGN-c10d76c9a4 | Transport | TGN-c10d76c9a4 | G000041 Economic geography | 5 |  |
| batch-05 | TGN-c29c948b2e | Official language | TGN-c29c948b2e | G000040 Cultural geography | 3 |  |
| batch-05 | TGN-93949a5066 | Dialect | TGN-93949a5066 | G000040 Cultural geography | 5 |  |
| batch-05 | TGN-3749c8439c | Storm | TGN-3749c8439c | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-05 | TGN-195443fc2f | Referendum | TGN-195443fc2f | G000043 Political geography | 3 |  |
| batch-05 | TGN-4824ecb13c | Multilingualism | TGN-4824ecb13c | G000040 Cultural geography | 4 |  |
| batch-05 | TGN-3d46ab6faf | Dependent territory | TGN-3d46ab6faf | G000043 Political geography | 4 |  |
| batch-05 | TGN-18535f0cf0 | Mirage | TGN-18535f0cf0 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-ea442aad20 | Omnivore | TGN-ea442aad20 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-96f024b43f | Predation | TGN-96f024b43f | G000032 Biogeography | 4 |  |
| batch-05 | TGN-2fdc681cd3 | Pliocene | TGN-2fdc681cd3 | G000034 Geology | 2 |  |
| batch-05 | TGN-d36a3e4aaa | Apsis | TGN-d36a3e4aaa | NAV-0e9971f861 Satellites and orbits | 1 |  |
| batch-05 | TGN-d64df7ba1a | Heat capacity | TGN-d64df7ba1a | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-05 | TGN-acef9c91d8 | Cuisine | TGN-acef9c91d8 | G000040 Cultural geography | 4 |  |
| batch-05 | TGN-7ddf33ca4e | Free market | TGN-7ddf33ca4e | G000041 Economic geography | 4 |  |
| batch-05 | TGN-ea65cce884 | Subculture | TGN-ea65cce884 | G000040 Cultural geography | 5 |  |
| batch-05 | TGN-5c5190264c | Electoral district | TGN-5c5190264c | G000043 Political geography | 3 |  |
| batch-05 | TGN-e03673c718 | Palearctic realm | TGN-e03673c718 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-973ddf3438 | Electoral system | TGN-973ddf3438 | G000043 Political geography | 4 |  |
| batch-05 | TGN-9ffefb933e | Decentralization | TGN-9ffefb933e | G000043 Political geography | 4 |  |
| batch-05 | TGN-a19e25a787 | Proportional representation | TGN-a19e25a787 | G000043 Political geography | 5 |  |
| batch-05 | TGN-66a67957ed | International waters | - | held | 0 |  |
| batch-05 | TGN-0e6cbbcb39 | Vegetable oil | TGN-0e6cbbcb39 | NAV-agr-crops Crops and agricultural biotechnology | 5 |  |
| batch-05 | TGN-8061795005 | Speciation | TGN-8061795005 | G000032 Biogeography | 5 |  |
| batch-05 | TGN-4c57c6cadc | Capillary action | TGN-4c57c6cadc | G000030 Hydrology | 3 |  |
| batch-05 | TGN-3cb40ddc05 | Kimberlite | TGN-3cb40ddc05 | G000034 Geology | 5 |  |
| batch-05 | TGN-261155fd2b | Root vegetable | TGN-261155fd2b | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-05 | TGN-90512eaf4f | Geosynchronous orbit | TGN-90512eaf4f | NAV-0e9971f861 Satellites and orbits | 4 |  |
| batch-05 | TGN-eea30862e8 | Pegmatite | TGN-eea30862e8 | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-05 | TGN-9a545cc4e7 | River source | TGN-9a545cc4e7 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-4682524efd | Nearctic realm | TGN-4682524efd | G000032 Biogeography | 4 |  |
| batch-05 | TGN-7df1d7d931 | Ethnic nationalism | TGN-7df1d7d931 | G000043 Political geography | 3 |  |
| batch-05 | TGN-c78d8e3444 | Nuclear family | TGN-c78d8e3444 | G000040 Cultural geography | 4 |  |
| batch-05 | TGN-fcad00363b | Halophyte | TGN-fcad00363b | G000032 Biogeography | 4 |  |
| batch-05 | TGN-47949c5cde | Suzerainty | TGN-47949c5cde | G000043 Political geography | 4 |  |
| batch-05 | TGN-2787be6ea9 | Amphibolite | TGN-2787be6ea9 | G000034 Geology | 3 |  |
| batch-05 | TGN-c692828166 | Boulder | TGN-c692828166 | NAV-geo-sediment Sediments and their properties | 5 |  |
| batch-05 | TGN-2e3a93fe50 | Crystal system | TGN-2e3a93fe50 | G000034 Geology | 3 |  |
| batch-05 | TGN-f3d489bf98 | Liman (landform) | TGN-f3d489bf98 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-05 | TGN-6557be92e9 | Siltstone | TGN-6557be92e9 | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-05 | TGN-40f2ef0219 | Rime ice | TGN-40f2ef0219 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-7b6fc5071a | Lithology | TGN-7b6fc5071a | G000034 Geology | 3 |  |
| batch-05 | TGN-7a90c1218c | North magnetic pole | TGN-7a90c1218c | G000055 Cartography | 5 |  |
| batch-05 | TGN-41b861dfde | Pumped-storage hydroelectricity | TGN-41b861dfde | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-05 | TGN-cc8d08f0f6 | City block | TGN-cc8d08f0f6 | G000042 Urban geography | 2 |  |
| batch-05 | TGN-2295260a78 | Color depth | TGN-2295260a78 | G000057 Remote sensing | 3 |  |
| batch-05 | TGN-2a03bb9ebb | Eclogite | TGN-2a03bb9ebb | G000034 Geology | 4 |  |
| batch-05 | TGN-8ed9b15935 | Supercooling | TGN-8ed9b15935 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-91e7ebc378 | Facies | TGN-91e7ebc378 | G000034 Geology | 3 |  |
| batch-05 | TGN-b0c774b7ca | Ignimbrite | TGN-b0c774b7ca | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-6324c5ee6f | Pillow lava | TGN-6324c5ee6f | NAV-N-91eb85885a Volcanism and volcanic products | 2 |  |
| batch-05 | TGN-44ead89809 | Structural basin | TGN-44ead89809 | G000034 Geology | 4 |  |
| batch-05 | TGN-065b8ad05d | Ecotype | TGN-065b8ad05d | G000032 Biogeography | 4 |  |
| batch-05 | TGN-b0d085fddd | Proxemics | TGN-b0d085fddd | G000040 Cultural geography | 5 |  |
| batch-05 | TGN-7089276a5a | Clausius–Clapeyron relation | TGN-7089276a5a | G000029 Meteorology | 3 |  |
| batch-05 | TGN-6d23fe4841 | Deep sea | TGN-6d23fe4841 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-c51836be90 | First-past-the-post voting | TGN-c51836be90 | G000043 Political geography | 5 |  |
| batch-05 | TGN-9942eb6a1a | Planned community | TGN-9942eb6a1a | G000042 Urban geography | 2 |  |
| batch-05 | TGN-880c600dea | NIMBY | TGN-880c600dea | G000043 Political geography | 3 |  |
| batch-05 | TGN-21ea11e0e9 | Oceanic basin | TGN-21ea11e0e9 | G000031 Oceanography | 5 |  |
| batch-05 | TGN-5438c31263 | Thermal | TGN-5438c31263 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-b71a0bc3ba | Varve | TGN-b71a0bc3ba | NAV-geo-sediment Sediments and their properties | 2 |  |
| batch-05 | TGN-3a847ef4c4 | Molasse | TGN-3a847ef4c4 | G000034 Geology | 4 |  |
| batch-05 | TGN-ea7023d48c | Sedimentary basin | TGN-ea7023d48c | G000034 Geology | 3 |  |
| batch-05 | TGN-14dcaaf354 | Adventure travel | TGN-14dcaaf354 | NAV-tou-types Types of tourism | 2 |  |
| batch-05 | TGN-1c9d534160 | Child mortality | TGN-1c9d534160 | NAV-dev-indicators Development indicators and country groups | 5 |  |
| batch-05 | TGN-3a4e1e27c7 | Common land | TGN-3a4e1e27c7 | G000045 Agricultural geography | 4 |  |
| batch-05 | TGN-417d176ee8 | Hydrometry | TGN-417d176ee8 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-4c132aae92 | Single market | TGN-4c132aae92 | G000041 Economic geography | 4 |  |
| batch-05 | TGN-9be95c4e43 | Energy policy | TGN-9be95c4e43 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-05 | TGN-f26910935e | Equatorial Counter Current | TGN-f26910935e | G000031 Oceanography | 4 |  |
| batch-05 | TGN-394317fdcf | Taxicab geometry | TGN-394317fdcf | G000056 GIS | 4 |  |
| batch-05 | TGN-d9e77de5a0 | Blue hole | TGN-d9e77de5a0 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-5bce66edfb | Stereographic projection | TGN-5bce66edfb | G000055 Cartography | 4 |  |
| batch-05 | TGN-984a98cbb0 | Territorial integrity | TGN-984a98cbb0 | G000043 Political geography | 4 |  |
| batch-05 | TGN-32ab106c1f | Delaunay triangulation | TGN-32ab106c1f | G000056 GIS | 3 |  |
| batch-05 | TGN-cae3542021 | Pyrheliometer | TGN-cae3542021 | NAV-5d7b4465e4 Radiation and the atmosphere | 1 |  |
| batch-05 | TGN-da074f83e8 | Banded iron formation | TGN-da074f83e8 | NAV-772bf8bad8 Rocks and the rock cycle | 3 |  |
| batch-05 | TGN-b0a1640899 | Trace fossil | TGN-b0a1640899 | G000034 Geology | 4 |  |
| batch-05 | TGN-e7c243fad0 | Cay | TGN-e7c243fad0 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-05 | TGN-40b216bebb | Hard power | TGN-40b216bebb | G000043 Political geography | 1 |  |
| batch-05 | TGN-6c577247eb | Lee waves | TGN-6c577247eb | G000029 Meteorology | 3 |  |
| batch-05 | TGN-69a2f391df | Magnetic anomaly | TGN-69a2f391df | G000034 Geology | 2 |  |
| batch-05 | TGN-8fe5828b99 | Rewilding | TGN-8fe5828b99 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-83a433556c | Strict nature reserve | TGN-83a433556c | G000032 Biogeography | 4 |  |
| batch-05 | TGN-f987d165b3 | Alkalinity | TGN-f987d165b3 | NAV-N-3a35828875 Water quality and pollution | 1 |  |
| batch-05 | TGN-50f90f353e | Manning formula | TGN-50f90f353e | G000030 Hydrology | 4 |  |
| batch-05 | TGN-5b851a98f0 | Metapopulation | TGN-5b851a98f0 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-6b5efeb000 | Temperature gradient | TGN-6b5efeb000 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-37542e0a11 | Cleavage (geology) | TGN-37542e0a11 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-f54d72311e | Epeirogenic movement | TGN-f54d72311e | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-d6f062b292 | Epilimnion | TGN-d6f062b292 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-c952a94a0b | Geoeconomics | TGN-c952a94a0b | G000041 Economic geography | 4 |  |
| batch-05 | TGN-54178ba676 | Natalism | TGN-54178ba676 | G000039 Population | 5 |  |
| batch-05 | TGN-76d7a6a4fc | Obduction | TGN-76d7a6a4fc | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 2 |  |
| batch-05 | TGN-1ad096838b | Runaway greenhouse effect | TGN-1ad096838b | G000028 Climatology | 2 |  |
| batch-05 | TGN-45fb5920ec | Sabkha | TGN-45fb5920ec | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-0c1409b696 | Aggradation | TGN-0c1409b696 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-db529fd4a3 | Microfiltration | TGN-db529fd4a3 | G000030 Hydrology | 1 |  |
| batch-05 | TGN-64c707f7fd | Parasitic cone | TGN-64c707f7fd | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-05 | TGN-d7bd21fea2 | Conrad discontinuity | TGN-d7bd21fea2 | G000034 Geology | 4 |  |
| batch-05 | TGN-d3473fae48 | Fecundity | TGN-d3473fae48 | G000039 Population | 5 |  |
| batch-05 | TGN-c272c2de05 | Forest-tundra | TGN-c272c2de05 | G000032 Biogeography | 5 |  |
| batch-05 | TGN-786250c792 | Human Poverty Index | TGN-786250c792 | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-05 | TGN-40df621809 | Hypolimnion | TGN-40df621809 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-35d5f8fe4c | Mélange | TGN-35d5f8fe4c | G000034 Geology | 3 |  |
| batch-05 | TGN-2ca51e0d73 | Igneous differentiation | TGN-2ca51e0d73 | NAV-772bf8bad8 Rocks and the rock cycle | 5 |  |
| batch-05 | TGN-5b99fcbe5f | Aphanite | TGN-5b99fcbe5f | G000034 Geology | 1 |  |
| batch-05 | TGN-09d33e9154 | Nonfood crop | TGN-09d33e9154 | G000045 Agricultural geography | 4 |  |
| batch-05 | TGN-82030ec8f3 | Right to the city | TGN-82030ec8f3 | NAV-urb-issues Urban functions and problems | 3 |  |
| batch-05 | TGN-476505e395 | Archaeophyte | TGN-476505e395 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-c349c0bc3a | Entrepôt | TGN-c349c0bc3a | G000041 Economic geography | 2 |  |
| batch-05 | TGN-04b7ebd518 | Lambert azimuthal equal-area projection | TGN-04b7ebd518 | G000055 Cartography | 4 |  |
| batch-05 | TGN-e1cb98862b | Phreatomagmatic eruption | TGN-e1cb98862b | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-310498cb8a | Phylogeography | TGN-310498cb8a | G000032 Biogeography | 5 |  |
| batch-05 | TGN-9527a03b1a | Backwater (river) | TGN-9527a03b1a | G000030 Hydrology | 3 |  |
| batch-05 | TGN-02d01b521a | Capability approach | TGN-02d01b521a | NAV-dev-theories Development theories and models | 2 |  |
| batch-05 | TGN-52c9093041 | Fluid parcel | TGN-52c9093041 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-90c56903ab | Geographical centre | TGN-90c56903ab | G000059 Spatial statistics | 4 |  |
| batch-05 | TGN-9f8ab0d757 | Landslide dam | TGN-9f8ab0d757 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-3886585aa8 | Spatial database | TGN-3886585aa8 | G000056 GIS | 1 |  |
| batch-05 | TGN-54a71340a1 | Sports tourism | TGN-54a71340a1 | NAV-tou-types Types of tourism | 2 |  |
| batch-05 | TGN-7066d97d7e | Census town | TGN-7066d97d7e | G000042 Urban geography | 4 |  |
| batch-05 | TGN-1c0b3bdba8 | Circumboreal Region | TGN-1c0b3bdba8 | G000032 Biogeography | 5 |  |
| batch-05 | TGN-a30adac65b | Demersal zone | TGN-a30adac65b | G000031 Oceanography | 4 |  |
| batch-05 | TGN-692df50f8c | Development town | TGN-692df50f8c | G000042 Urban geography | 3 |  |
| batch-05 | TGN-23e54729b2 | Genetic erosion | TGN-23e54729b2 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-6c5d79dfd6 | Image registration | TGN-6c5d79dfd6 | G000057 Remote sensing | 3 |  |
| batch-05 | TGN-18d30e095c | Quadtree | TGN-18d30e095c | G000056 GIS | 6 |  |
| batch-05 | TGN-5b8ebe7494 | Satellite geodesy | TGN-5b8ebe7494 | G000057 Remote sensing | 2 |  |
| batch-05 | TGN-9b2ee24275 | Suture (geology) | TGN-9b2ee24275 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-05 | TGN-94da7eb4dd | Tenant farmer | TGN-94da7eb4dd | G000045 Agricultural geography | 3 |  |
| batch-05 | TGN-322e113acc | Variogram | TGN-322e113acc | G000059 Spatial statistics | 3 |  |
| batch-05 | TGN-88ffbe1ddc | Azimuthal equidistant projection | TGN-88ffbe1ddc | G000055 Cartography | 1 |  |
| batch-05 | TGN-e7f3e8fbf3 | Dead ice | TGN-e7f3e8fbf3 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-bb8a953be1 | Geodiversity | TGN-bb8a953be1 | G000034 Geology | 4 |  |
| batch-05 | TGN-9b32a06d5c | Ordinary least squares | TGN-9b32a06d5c | G000059 Spatial statistics | 3 |  |
| batch-05 | TGN-cc6215b129 | Preferential trading area | TGN-cc6215b129 | G000041 Economic geography | 4 |  |
| batch-05 | TGN-539b786853 | Albers projection | TGN-539b786853 | G000055 Cartography | 1 |  |
| batch-05 | TGN-bdcbb33d6a | Arctic front | TGN-bdcbb33d6a | G000029 Meteorology | 3 |  |
| batch-05 | TGN-b227bdafc0 | Forest restoration | TGN-b227bdafc0 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-f0f474023e | Land and water hemispheres | TGN-f0f474023e | G000027 Physical geography | 4 |  |
| batch-05 | TGN-b87d809552 | Lineament | TGN-b87d809552 | G000034 Geology | 5 |  |
| batch-05 | TGN-ae626f70d3 | Rootless cone | TGN-ae626f70d3 | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-0347755264 | Saharan air layer | TGN-0347755264 | G000029 Meteorology | 3 |  |
| batch-05 | TGN-04fb7ab816 | Shear zone | TGN-04fb7ab816 | G000034 Geology | 4 |  |
| batch-05 | TGN-5697ff51f8 | Supralittoral zone | TGN-5697ff51f8 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-05 | TGN-2146aed566 | Cobble (geology) | TGN-2146aed566 | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-05 | TGN-2d0f6ef98b | Creolization | TGN-2d0f6ef98b | NAV-cul-change Cultural diffusion and change | 3 |  |
| batch-05 | TGN-d72b749baa | Equilibrium level | TGN-d72b749baa | G000029 Meteorology | 5 |  |
| batch-05 | TGN-bf95f4927c | Gains from trade | TGN-bf95f4927c | G000041 Economic geography | 3 |  |
| batch-05 | TGN-aec6cb4802 | Lacustrine deposits | TGN-aec6cb4802 | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-05 | TGN-301ea7ae88 | Neighbourhood unit | TGN-301ea7ae88 | G000042 Urban geography | 3 |  |
| batch-05 | TGN-d180a7fe67 | Slow sand filter | TGN-d180a7fe67 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-05 | TGN-4bc367022f | Thermodynamic diagrams | TGN-4bc367022f | G000029 Meteorology | 4 |  |
| batch-05 | TGN-091e5c63d9 | Ecological island | TGN-091e5c63d9 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-8b1f16660a | Geopotential height | TGN-8b1f16660a | G000029 Meteorology | 5 |  |
| batch-05 | TGN-e9e84e7e49 | Ground source heat pump | TGN-e9e84e7e49 | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-05 | TGN-f788a11d4d | High water mark | TGN-f788a11d4d | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-05 | TGN-f736b520c7 | Hyporheic zone | TGN-f736b520c7 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-92ffee8899 | Interplate earthquake | TGN-92ffee8899 | NAV-N-6287b86599 Earthquakes and their measurement | 2 |  |
| batch-05 | TGN-5a2fd790d6 | Multiple-criteria decision analysis | TGN-5a2fd790d6 | G000056 GIS | 3 |  |
| batch-05 | TGN-cdbed82dbe | Pyroclastic surge | TGN-cdbed82dbe | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-3718b68f74 | Revetment | TGN-3718b68f74 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-05 | TGN-756a4954f7 | Soil map | TGN-756a4954f7 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-1d790e3d85 | State formation | TGN-1d790e3d85 | G000043 Political geography | 5 |  |
| batch-05 | TGN-951db521e3 | Fission track dating | TGN-951db521e3 | G000034 Geology | 3 |  |
| batch-05 | TGN-5dcb2ab1b6 | Humic substance | TGN-5dcb2ab1b6 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-a23dd2d2b3 | Loop Current | TGN-a23dd2d2b3 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-886163cb88 | Open-channel flow | TGN-886163cb88 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-23a93d91f2 | Pan evaporation | TGN-23a93d91f2 | G000030 Hydrology | 5 |  |
| batch-05 | TGN-372fd39fdd | Progradation | TGN-372fd39fdd | G000001 Geomorphology | 2 |  |
| batch-05 | TGN-a65e7e24b9 | Pyrgeometer | TGN-a65e7e24b9 | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-05 | TGN-5b66825c4e | River Continuum Concept | TGN-5b66825c4e | G000030 Hydrology | 4 |  |
| batch-05 | TGN-901c8f9be6 | Tsunami earthquake | TGN-901c8f9be6 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-05 | TGN-175b946f09 | Aitoff projection | TGN-175b946f09 | G000055 Cartography | 3 |  |
| batch-05 | TGN-e2b9dba90e | Alkali soil | TGN-e2b9dba90e | G000033 Soil geography | 4 |  |
| batch-05 | TGN-6d2c9434a7 | Arctic haze | TGN-6d2c9434a7 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-056178de5a | Diamictite | TGN-056178de5a | G000034 Geology | 3 |  |
| batch-05 | TGN-35db94b43e | Hanging glacier | TGN-35db94b43e | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-967b66ccb3 | Hyetograph | TGN-967b66ccb3 | G000030 Hydrology | 2 |  |
| batch-05 | TGN-176a20e02c | Intermittent river | TGN-176a20e02c | G000030 Hydrology | 3 |  |
| batch-05 | TGN-d7f072398d | Altitudinal migration | TGN-d7f072398d | G000032 Biogeography | 4 |  |
| batch-05 | TGN-bb032f67da | Bowen ratio | TGN-bb032f67da | G000029 Meteorology | 5 |  |
| batch-05 | TGN-c7955f75de | Deep-focus earthquake | TGN-c7955f75de | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-05 | TGN-00ea6efd2f | Ecological network | TGN-00ea6efd2f | G000032 Biogeography | 4 |  |
| batch-05 | TGN-66d41e3e33 | Flowstone | TGN-66d41e3e33 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-5b700c45e2 | Fold and thrust belt | TGN-5b700c45e2 | G000034 Geology | 4 |  |
| batch-05 | TGN-938d6b41ba | Ground segment | TGN-938d6b41ba | G000058 GNSS | 3 |  |
| batch-05 | TGN-1a30269790 | Monogenetic volcanic field | TGN-1a30269790 | NAV-N-91eb85885a Volcanism and volcanic products | 5 |  |
| batch-05 | TGN-f769b6d507 | Multivariate interpolation | TGN-f769b6d507 | G000059 Spatial statistics | 4 |  |
| batch-05 | TGN-e546c6790b | Nowcasting (meteorology) | TGN-e546c6790b | G000029 Meteorology | 2 |  |
| batch-05 | TGN-23805d6b10 | Palaeochannel | TGN-23805d6b10 | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-e5e0a35dd9 | Rapoport's rule | TGN-e5e0a35dd9 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-23bc2b3225 | Solum | TGN-23bc2b3225 | G000033 Soil geography | 4 |  |
| batch-05 | TGN-bedb595a14 | Water year | TGN-bedb595a14 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-81788f7a91 | Aquifer test | TGN-81788f7a91 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-1b635ce9e9 | Biological soil crust | TGN-1b635ce9e9 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-e3f2196905 | Biotic potential | TGN-e3f2196905 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-efae738f30 | Common external tariff | TGN-efae738f30 | G000041 Economic geography | 3 |  |
| batch-05 | TGN-04e84eb358 | Diamicton | TGN-04e84eb358 | G000034 Geology | 4 |  |
| batch-05 | TGN-382b478a31 | Dry line | TGN-382b478a31 | G000029 Meteorology | 4 |  |
| batch-05 | TGN-3cf4eaca9e | Flyway | TGN-3cf4eaca9e | G000032 Biogeography | 1 |  |
| batch-05 | TGN-1f021fc4d7 | Geomorphometry | TGN-1f021fc4d7 | G000056 GIS | 3 |  |
| batch-05 | TGN-4b5a5e09d0 | Mineral dust | TGN-4b5a5e09d0 | G000002 Aeolian geomorphology | 4 |  |
| batch-05 | TGN-d3b0863cc0 | Plural society | TGN-d3b0863cc0 | G000040 Cultural geography | 4 |  |
| batch-05 | TGN-84b1c67797 | Weber problem | TGN-84b1c67797 | G000041 Economic geography | 4 |  |
| batch-05 | TGN-e86430f943 | Competence (geology) | TGN-e86430f943 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-2d2772f43e | Dike swarm | TGN-2d2772f43e | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-05 | TGN-a27bbfa479 | Dye tracing | TGN-a27bbfa479 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-696e24ebb9 | Economic base analysis | TGN-696e24ebb9 | G000041 Economic geography | 4 |  |
| batch-05 | TGN-4597a43a9c | Effective porosity | TGN-4597a43a9c | G000030 Hydrology | 4 |  |
| batch-05 | TGN-c05f7bd7d7 | Mima mounds | TGN-c05f7bd7d7 | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-1e9aae5482 | Nabkha | TGN-1e9aae5482 | G000002 Aeolian geomorphology | 3 |  |
| batch-05 | TGN-0772de252b | Peak coal | TGN-0772de252b | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-05 | TGN-20a92088b0 | Postdevelopment theory | TGN-20a92088b0 | NAV-dev-theories Development theories and models | 4 |  |
| batch-05 | TGN-3498f714af | Resource rent | TGN-6c7fbf4c81 | G000041 Economic geography | 3 |  |
| batch-05 | TGN-6296d9aa51 | Shear strength (soil) | TGN-6296d9aa51 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-2f618c84b9 | Zonal and meridional flow | TGN-2f618c84b9 | G000028 Climatology | 2 |  |
| batch-05 | TGN-c0e9cdafdb | Aquifer storage and recovery | TGN-c0e9cdafdb | G000030 Hydrology | 3 |  |
| batch-05 | TGN-4c37a4e976 | Arctic–alpine | TGN-4c37a4e976 | G000032 Biogeography | 5 |  |
| batch-05 | TGN-aa8eb01ee8 | Basin and range topography | TGN-aa8eb01ee8 | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-05 | TGN-d2cdddb8f2 | Bedform | TGN-d2cdddb8f2 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-083223deb7 | Country rock (geology) | TGN-083223deb7 | G000034 Geology | 5 |  |
| batch-05 | TGN-dc8640e0ed | Customary land | TGN-dc8640e0ed | G000043 Political geography | 4 |  |
| batch-05 | TGN-a78f09fdce | Flow net | TGN-a78f09fdce | G000030 Hydrology | 4 |  |
| batch-05 | TGN-3d25ff4ce5 | International strait | TGN-3d25ff4ce5 | G000043 Political geography | 3 |  |
| batch-05 | TGN-a79d8f91ca | Lateral eruption | TGN-a79d8f91ca | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-05 | TGN-5e1a66c682 | Lewis turning point | TGN-5e1a66c682 | NAV-dev-theories Development theories and models | 4 |  |
| batch-05 | TGN-1b91bd2776 | Mantle wedge | TGN-1b91bd2776 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 5 |  |
| batch-05 | TGN-d196bc95bb | Pelagic red clay | TGN-d196bc95bb | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-05 | TGN-2850ea428c | Rating curve | TGN-2850ea428c | G000030 Hydrology | 3 |  |
| batch-05 | TGN-7c52ffbf92 | Tropical Warm Pool | TGN-7c52ffbf92 | G000028 Climatology | 3 |  |
| batch-05 | TGN-9c33d9c82d | Chenier | TGN-9c33d9c82d | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-05 | TGN-ba89d70ba4 | Cirque glacier | TGN-ba89d70ba4 | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-7903164311 | Crustal recycling | TGN-7903164311 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-05 | TGN-92d8938785 | Customs and monetary union | TGN-92d8938785 | G000041 Economic geography | 2 |  |
| batch-05 | TGN-526ebc925c | Cut-off low | TGN-526ebc925c | G000029 Meteorology | 2 |  |
| batch-05 | TGN-655dbaff4f | Demic diffusion | TGN-655dbaff4f | NAV-cul-change Cultural diffusion and change | 4 |  |
| batch-05 | TGN-c41f4b10cc | Hemipelagic sediment | TGN-c41f4b10cc | NAV-geo-sediment Sediments and their properties | 5 |  |
| batch-05 | TGN-61f8207cf1 | Idealized greenhouse model | TGN-61f8207cf1 | G000028 Climatology | 3 |  |
| batch-05 | TGN-08b8598cb7 | Lee shore | TGN-08b8598cb7 | G000031 Oceanography | 4 |  |
| batch-05 | TGN-51b9508f03 | Oblique Mercator projection | TGN-51b9508f03 | G000055 Cartography | 2 |  |
| batch-05 | TGN-c2611b9fdb | Patch dynamics | TGN-c2611b9fdb | G000032 Biogeography | 4 |  |
| batch-05 | TGN-e00a2651ee | Plate reconstruction | TGN-e00a2651ee | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-05 | TGN-f0ff5a1c40 | Pre-modern human migration | TGN-f0ff5a1c40 | G000039 Population | 3 |  |
| batch-05 | TGN-758ee40353 | Reverse osmosis plant | TGN-758ee40353 | NAV-N-3a35828875 Water quality and pollution | 1 |  |
| batch-05 | TGN-2eaa7ed2ce | Scarp retreat | TGN-2eaa7ed2ce | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-0037296e81 | Site-based conservation | TGN-0037296e81 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-357f6b2a4c | Staff gauge | TGN-357f6b2a4c | G000030 Hydrology | 4 |  |
| batch-05 | TGN-c2c57a00fb | Surface rupture | TGN-c2c57a00fb | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-05 | TGN-deeb5ec679 | Taxon cycle | TGN-deeb5ec679 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-16b1bac46f | Western European marriage pattern | TGN-16b1bac46f | G000039 Population | 3 |  |
| batch-05 | TGN-47e4b23b88 | Asymmetric valley | TGN-47e4b23b88 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-eea26a8934 | Chronosequence | TGN-eea26a8934 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-0c270853c8 | Convertible husbandry | TGN-0c270853c8 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-05 | TGN-1dcd3a4cd3 | Gap analysis (conservation) | TGN-1dcd3a4cd3 | G000056 GIS | 4 |  |
| batch-05 | TGN-fdafab13d6 | Global cultural flows | TGN-fdafab13d6 | G000040 Cultural geography | 2 |  |
| batch-05 | TGN-0a6f9c5c04 | Homocline | TGN-0a6f9c5c04 | G000034 Geology | 3 |  |
| batch-05 | TGN-8bd3d6f44b | Panbiogeography | TGN-8bd3d6f44b | G000032 Biogeography | 5 |  |
| batch-05 | TGN-c72b015640 | Paraglacial | TGN-c72b015640 | G000001 Geomorphology | 5 |  |
| batch-05 | TGN-dc1a0a65d7 | SWAT model | TGN-dc1a0a65d7 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-65557ec717 | Slaking (geology) | TGN-65557ec717 | G000034 Geology | 2 |  |
| batch-05 | TGN-dc9cf32327 | South Atlantic Convergence Zone | TGN-dc9cf32327 | G000028 Climatology | 4 |  |
| batch-05 | TGN-e31140de0d | Subduction erosion | TGN-e31140de0d | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-05 | TGN-8be209fc2f | Substitution principle (sustainability) | TGN-8be209fc2f | NAV-dev-sustainability Sustainable development policy and goals | 4 |  |
| batch-05 | TGN-17e9db418e | Tillage erosion | TGN-17e9db418e | G000033 Soil geography | 5 |  |
| batch-05 | TGN-d477d230b5 | Tilted block faulting | TGN-d477d230b5 | G000034 Geology | 3 |  |
| batch-05 | TGN-fe04b9a314 | Trend surface analysis | TGN-fe04b9a314 | G000059 Spatial statistics | 3 |  |
| batch-05 | TGN-9596e66eca | Vernacular culture | TGN-9596e66eca | G000040 Cultural geography | 2 |  |
| batch-05 | TGN-67a4f66763 | Backdoor cold front | TGN-67a4f66763 | G000029 Meteorology | 1 |  |
| batch-05 | TGN-4b148369b9 | Biogeomorphology | TGN-4b148369b9 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-b109f5cf4a | Cold-air damming | TGN-b109f5cf4a | G000029 Meteorology | 3 |  |
| batch-05 | TGN-bdf63c951f | Deprivation index | TGN-bdf63c951f | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-05 | TGN-35f67e43d7 | Flat slab subduction | TGN-35f67e43d7 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 3 |  |
| batch-05 | TGN-e5ffd15be7 | Head (hydrology) | TGN-e5ffd15be7 | G000030 Hydrology | 3 |  |
| batch-05 | TGN-ad723f9422 | Intraplate deformation | TGN-ad723f9422 | NAV-N-8edd1c2484 Plate tectonics and plate boundaries | 4 |  |
| batch-05 | TGN-9fb26a2237 | Landscape evolution model | TGN-9fb26a2237 | NAV-geo-landforms Landforms and landscapes | 3 |  |
| batch-05 | TGN-6582dccd52 | Milkshed | TGN-6582dccd52 | NAV-agr-land-use Agricultural land use and location | 5 |  |
| batch-05 | TGN-dafef4f993 | Misfit stream | TGN-dafef4f993 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-cefd74fdca | Neoendemism | TGN-cefd74fdca | G000032 Biogeography | 4 |  |
| batch-05 | TGN-e1e1b415f2 | Overwash | TGN-e1e1b415f2 | NAV-3069c38c69 Coastal processes and landforms | 5 |  |
| batch-05 | TGN-eefaf6d61b | Peripheral nationalism | TGN-eefaf6d61b | G000043 Political geography | 4 |  |
| batch-05 | TGN-f699e49a27 | Sag pond | TGN-f699e49a27 | G000001 Geomorphology | 1 |  |
| batch-05 | TGN-4b2cebc2d3 | Scroll plain | TGN-4b2cebc2d3 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-0b8cdb4794 | Sector collapse | TGN-0b8cdb4794 | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-05 | TGN-1662476fe8 | Standardised Precipitation Evapotranspiration Index | TGN-1662476fe8 | G000028 Climatology | 4 |  |
| batch-05 | TGN-6aaf1f9248 | Thermal inertia | TGN-6aaf1f9248 | G000057 Remote sensing | 5 |  |
| batch-05 | TGN-bb090e94f8 | AASHTO Soil Classification System | TGN-bb090e94f8 | G000033 Soil geography | 3 |  |
| batch-05 | TGN-009c4dcdcd | Abyssal channel | TGN-009c4dcdcd | G000031 Oceanography | 4 |  |
| batch-05 | TGN-80685ebf41 | Acequia | TGN-80685ebf41 | NAV-agr-land-use Agricultural land use and location | 2 |  |
| batch-05 | TGN-aabe94a0df | Advanced oxidation process | TGN-aabe94a0df | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-05 | TGN-a01cbe9c54 | Aeolianite | TGN-a01cbe9c54 | G000034 Geology | 2 |  |
| batch-05 | TGN-80cf22eb76 | Aerial archaeology | TGN-80cf22eb76 | G000057 Remote sensing | 4 |  |
| batch-05 | TGN-5302d9981b | Aerial roof markings | TGN-5302d9981b | G000057 Remote sensing | 2 |  |
| batch-05 | TGN-8a3c34733d | Agricultural diversification | TGN-8a3c34733d | NAV-agr-systems Agricultural systems | 3 |  |
| batch-05 | TGN-8b3761b72d | Air pollution dispersion modeling | TGN-8b3761b72d | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-05 | TGN-4d426c98cc | Air pollution measurement | TGN-4d426c98cc | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-05 | TGN-1795f09562 | Air source heat pump | TGN-1795f09562 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-05 | TGN-b53370d777 | Air stagnation | TGN-b53370d777 | G000029 Meteorology | 3 |  |
| batch-05 | TGN-388e386033 | Airborne wind energy | TGN-388e386033 | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-05 | TGN-d8d6a90839 | Alas (geography) | TGN-d8d6a90839 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-99c4e27d7b | Albite | TGN-99c4e27d7b | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-05 | TGN-8f9aeb82e3 | Alcove (landform) | TGN-8f9aeb82e3 | G000001 Geomorphology | 3 |  |
| batch-05 | TGN-1ac8eab943 | All-inclusive resort | TGN-1ac8eab943 | NAV-tou-setting Tourism by setting | 2 |  |
| batch-05 | TGN-ee228f0eff | Allee effect | TGN-ee228f0eff | G000032 Biogeography | 4 |  |
| batch-05 | TGN-9607aaaf66 | Allelopathic | TGN-9607aaaf66 | G000032 Biogeography | 3 |  |
| batch-05 | TGN-e9a4a96b17 | Allochthon | TGN-e9a4a96b17 | G000034 Geology | 4 |  |
| batch-05 | TGN-e5f4aa8af1 | Allodial title | TGN-e5f4aa8af1 | G000043 Political geography | 1 |  |
| batch-05 | TGN-8f267a87b8 | Allogenic succession | TGN-8f267a87b8 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-0b2e13e486 | Amba (landform) | TGN-0b2e13e486 | G000001 Geomorphology | 4 |  |
| batch-05 | TGN-54e13939e8 | Ammonia pollution | TGN-54e13939e8 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-05 | TGN-051705c18b | Amygdule | TGN-051705c18b | G000034 Geology | 3 |  |
| batch-05 | TGN-b1975ee1a2 | Anatexis | TGN-b1975ee1a2 | G000034 Geology | 5 |  |
| batch-05 | TGN-c47c66d891 | Ancestral domain | TGN-c47c66d891 | G000043 Political geography | 4 |  |
| batch-05 | TGN-1017039e4c | Anglicisation (linguistics) | TGN-1017039e4c | NAV-cul-change Cultural diffusion and change | 5 |  |
| batch-05 | TGN-fd896f583f | Animism | TGN-fd896f583f | NAV-cul-religion Geography of religion | 4 |  |
| batch-05 | TGN-4f01474437 | Annular tropical cyclone | TGN-4f01474437 | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-05 | TGN-72ba59d473 | Anthropophyte | TGN-72ba59d473 | G000032 Biogeography | 1 |  |
| batch-05 | TGN-4eb3992de0 | Antitropical distribution | TGN-4eb3992de0 | G000032 Biogeography | 4 |  |
| batch-05 | TGN-241fd2dfc3 | Apophyte | TGN-241fd2dfc3 | G000032 Biogeography | 2 |  |
| batch-05 | TGN-3d97ee197f | Apparent polar wander | TGN-3d97ee197f | G000034 Geology | 4 |  |
| batch-05 | TGN-757a9e0d97 | Aquatic biomonitoring | TGN-757a9e0d97 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-05 | TGN-d43627e09f | Aquifer susceptibility | TGN-d43627e09f | G000030 Hydrology | 3 |  |
| batch-05 | TGN-41ee199a9a | Aquifer thermal energy storage | TGN-41ee199a9a | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-05 | TGN-5e692954fd | Argillic alteration | TGN-5e692954fd | G000034 Geology | 4 |  |
| batch-05 | TGN-11a29aa3ec | Argo float | TGN-11a29aa3ec | G000031 Oceanography | 4 |  |
| batch-05 | TGN-37ffa7915d | Arkose | TGN-37ffa7915d | G000034 Geology | 4 |  |
| batch-05 | TGN-e166bea516 | Armadillo projection | TGN-e166bea516 | G000055 Cartography | 3 |  |
| batch-05 | TGN-b1fc5d10fc | Armor (hydrology) | TGN-b1fc5d10fc | G000030 Hydrology | 4 |  |
| batch-05 | TGN-c4482483d3 | Armourstone | TGN-c4482483d3 | G000030 Hydrology | 4 |  |
| batch-05 | TGN-acf2bb8cfa | Aryk | TGN-acf2bb8cfa | G000045 Agricultural geography | 2 |  |
| batch-05 | TGN-d4b50896b8 | Asa Gray disjunction | TGN-d4b50896b8 | G000032 Biogeography | 2 |  |
| batch-05 | TGN-5533e46d23 | Asian brown cloud | TGN-5533e46d23 | G000029 Meteorology | 3 |  |
| batch-05 | TGN-9799eeadd4 | Asiatic Low | TGN-9799eeadd4 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-05 | TGN-cdfae072ec | Assisted GPS | TGN-cdfae072ec | G000058 GNSS | 4 |  |
| batch-05 | TGN-375ade01ef | Assisted migration | TGN-375ade01ef | G000032 Biogeography | 3 |  |
| batch-05 | TGN-fb146adc0a | Associated petroleum gas | TGN-fb146adc0a | NAV-N-6c08c54cad Geological resources | 4 |  |
| batch-05 | TGN-0544803c20 | Astrotourism | TGN-0544803c20 | NAV-tou-types Types of tourism | 3 |  |
| batch-05 | TGN-5ef11e1b49 | Austerity urbanism | TGN-5ef11e1b49 | G000042 Urban geography | 4 |  |
| batch-05 | TGN-c793464767 | AuthaGraph projection | TGN-c793464767 | G000055 Cartography | 4 |  |
| batch-05 | TGN-a399aeb397 | Automotive city | TGN-a399aeb397 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-bd1f758533 | Autotroph | TGN-bd1f758533 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-63d6a20798 | Back-to-back house | TGN-63d6a20798 | G000042 Urban geography | 2 |  |
| batch-06 | TGN-ff407d0e18 | Backpacker | TGN-ff407d0e18 | NAV-tou-types Types of tourism | 4 |  |
| batch-06 | TGN-b0962623e2 | Bakun upwelling index | TGN-b0962623e2 | G000031 Oceanography | 4 |  |
| batch-06 | TGN-8a36b2cfa8 | Balanced flow | TGN-8a36b2cfa8 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-06 | TGN-71413e1de3 | Baroclinic instability | TGN-71413e1de3 | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-06 | TGN-dfda88304b | Basal sliding | TGN-dfda88304b | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-3dee40e6b4 | Base saturation | TGN-3dee40e6b4 | G000033 Soil geography | 3 |  |
| batch-06 | TGN-e5e194d20f | Basement (geology) | TGN-e5e194d20f | G000034 Geology | 4 |  |
| batch-06 | TGN-8ac7a7f817 | Bathythermograph | TGN-8ac7a7f817 | G000031 Oceanography | 4 |  |
| batch-06 | TGN-05a655accd | Bayhead | TGN-05a655accd | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-06 | TGN-922e5da8e4 | Bazaar | TGN-922e5da8e4 | G000041 Economic geography | 3 |  |
| batch-06 | TGN-5b1f856821 | Beachrock | TGN-5b1f856821 | NAV-772bf8bad8 Rocks and the rock cycle | 5 |  |
| batch-06 | TGN-1cecf16a60 | Bed material load | TGN-1cecf16a60 | G000001 Geomorphology | 2 |  |
| batch-06 | TGN-b95fd3ecbb | Bedrock river | TGN-b95fd3ecbb | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-134d31b444 | Beer–Lambert law | TGN-134d31b444 | G000057 Remote sensing | 2 |  |
| batch-06 | TGN-3b14a48800 | Berg wind | TGN-3b14a48800 | G000029 Meteorology | 4 |  |
| batch-06 | TGN-3207bbc941 | Bessel ellipsoid | TGN-3207bbc941 | G000055 Cartography | 4 |  |
| batch-06 | TGN-0fdc7e2551 | Biennial bearing | TGN-0fdc7e2551 | G000045 Agricultural geography | 5 |  |
| batch-06 | TGN-c93ac8bc0c | Bimodal volcanism | TGN-c93ac8bc0c | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-06 | TGN-a7b4aff623 | Bioconcentration | TGN-a7b4aff623 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-06 | TGN-df122e1c80 | Biodiversity offsetting | TGN-df122e1c80 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-06 | TGN-d2bcea090f | Bioenergy with carbon capture and storage | TGN-d2bcea090f | G000028 Climatology | 3 |  |
| batch-06 | TGN-d579a1a2d6 | Biofertilizer | TGN-d579a1a2d6 | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-93e261cc00 | Biofilm | TGN-93e261cc00 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-06 | TGN-6665de423e | Biofortification | TGN-6665de423e | G000045 Agricultural geography | 4 |  |
| batch-06 | TGN-e18b51ed02 | Bioherm | TGN-e18b51ed02 | G000034 Geology | 2 |  |
| batch-06 | TGN-8711f2ed3c | Biological pollution | TGN-8711f2ed3c | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-6a517a8549 | Biomass gasification | TGN-6a517a8549 | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-06 | TGN-295866d7f7 | Biomedical waste | TGN-295866d7f7 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-a219551d8c | Biometeorology | TGN-a219551d8c | G000029 Meteorology | 5 |  |
| batch-06 | TGN-be3d9f1522 | Biopitting | TGN-be3d9f1522 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-afae24145e | Biosaline agriculture | TGN-afae24145e | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-20b7512d29 | Biosand filter | TGN-20b7512d29 | NAV-N-3a35828875 Water quality and pollution | 2 |  |
| batch-06 | TGN-688b1cf872 | Biostratinomy | TGN-688b1cf872 | G000034 Geology | 4 |  |
| batch-06 | TGN-c70b106b21 | Biotechnology | TGN-c70b106b21 | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-06 | TGN-47c63cc607 | Biotic index | TGN-47c63cc607 | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-06 | TGN-11bf31201c | Biotic interchange | TGN-11bf31201c | G000032 Biogeography | 4 |  |
| batch-06 | TGN-2e88da774f | Biotic pump | TGN-2e88da774f | G000028 Climatology | 4 |  |
| batch-06 | TGN-19f203f53c | Biotic stress | TGN-19f203f53c | G000032 Biogeography | 4 |  |
| batch-06 | TGN-73352b0eb8 | Biotite | TGN-73352b0eb8 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-06 | TGN-033c7b0edf | Biotone | TGN-033c7b0edf | G000032 Biogeography | 4 |  |
| batch-06 | TGN-6881043fd2 | Bird migration | TGN-6881043fd2 | G000032 Biogeography | 5 |  |
| batch-06 | TGN-dfe473dd52 | Birth dearth | TGN-dfe473dd52 | G000039 Population | 3 |  |
| batch-06 | TGN-50ceee19c6 | Blue revolution | TGN-50ceee19c6 | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-7985211dad | Bonne projection | TGN-7985211dad | G000055 Cartography | 4 |  |
| batch-06 | TGN-ce92a900ae | Borehole | TGN-ce92a900ae | G000034 Geology | 3 |  |
| batch-06 | TGN-207d97ed6f | Boudinage | TGN-207d97ed6f | G000034 Geology | 5 |  |
| batch-06 | TGN-c78fa8a89d | Bouguer anomaly | TGN-c78fa8a89d | G000034 Geology | 3 |  |
| batch-06 | TGN-b2716f1858 | Boutique hotel | TGN-b2716f1858 | G000046 Tourism geography | 1 |  |
| batch-06 | TGN-17f5c097a4 | Box canyon | TGN-17f5c097a4 | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-3797d6a1a8 | Brain circulation | TGN-3797d6a1a8 | G000039 Population | 4 |  |
| batch-06 | TGN-756d591abf | Breast-shaped hill | TGN-756d591abf | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-18081c2a0e | Brewer–Dobson circulation | TGN-18081c2a0e | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-06 | TGN-dd5bb89dde | Brightness temperature | TGN-dd5bb89dde | G000057 Remote sensing | 3 |  |
| batch-06 | TGN-9b3ef91ce8 | Brine | TGN-9b3ef91ce8 | G000031 Oceanography | 4 |  |
| batch-06 | TGN-7fa1576433 | Bubnoff unit | TGN-7fa1576433 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-a316b3717f | Buffalo wallow | TGN-a316b3717f | G000001 Geomorphology | 2 |  |
| batch-06 | TGN-89e287987b | Burgage | TGN-89e287987b | G000042 Urban geography | 2 |  |
| batch-06 | TGN-8790317ab2 | Buried rupture earthquake | TGN-8790317ab2 | NAV-N-6287b86599 Earthquakes and their measurement | 4 |  |
| batch-06 | TGN-676cdf8170 | C3 & C4 plants | TGN-676cdf8170 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-6c499114f0 | Calcite | TGN-6c499114f0 | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-06 | TGN-b1ea206d88 | Calima (Saharan sand) | TGN-b1ea206d88 | G000029 Meteorology | 2 |  |
| batch-06 | TGN-af2328e337 | Calorific value | TGN-af2328e337 | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-06 | TGN-2264c44cd8 | Caprock | TGN-2264c44cd8 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-7e125fe209 | Car-free city | TGN-7e125fe209 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-c8d3424b19 | Carbon tariff | TGN-c8d3424b19 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-06 | TGN-d7e1c253c0 | Carbonatite | TGN-d7e1c253c0 | G000034 Geology | 4 |  |
| batch-06 | TGN-20094e848a | Carceral geography | TGN-20094e848a | G000043 Political geography | 4 |  |
| batch-06 | TGN-d6948a0c7a | Carrier phase | TGN-d6948a0c7a | G000058 GNSS | 2 |  |
| batch-06 | TGN-deca2c359d | Carse | TGN-deca2c359d | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-cb6e26363a | Catch crop | TGN-cb6e26363a | G000045 Agricultural geography | 4 |  |
| batch-06 | TGN-089995257a | Catchment hydrology | TGN-089995257a | G000030 Hydrology | 5 |  |
| batch-06 | TGN-a4565f3c43 | Catchwater drain | TGN-a4565f3c43 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-e29db923e2 | Ceiling (cloud) | TGN-e29db923e2 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-6851177972 | Cellular automaton | TGN-6851177972 | G000056 GIS | 4 |  |
| batch-06 | TGN-48667903f4 | Cellulosic ethanol | TGN-48667903f4 | NAV-N-6fb41e0ac2 Energy and heat | 1 |  |
| batch-06 | TGN-c2b3b0d73a | Central peak | TGN-c2b3b0d73a | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-2e8bfa24e8 | Certified Emission Reduction | TGN-2e8bfa24e8 | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-06 | TGN-540742424f | Cheluviation | TGN-540742424f | G000033 Soil geography | 4 |  |
| batch-06 | TGN-230d19ad49 | Chionophile | TGN-230d19ad49 | G000032 Biogeography | 5 |  |
| batch-06 | TGN-6bf4f625bd | Chlorinated hydrocarbon | TGN-6bf4f625bd | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-06 | TGN-3257aa9b91 | Circumpolar distribution | TGN-3257aa9b91 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-239f354f27 | Clarifier | TGN-239f354f27 | NAV-N-3a35828875 Water quality and pollution | 1 |  |
| batch-06 | TGN-3a9e394304 | Class A pan | TGN-3a9e394304 | G000029 Meteorology | 4 |  |
| batch-06 | TGN-4ad362d374 | Clathrate hydrate | TGN-4ad362d374 | G000034 Geology | 3 |  |
| batch-06 | TGN-1d40ddb91f | Climate ensemble | TGN-1d40ddb91f | G000028 Climatology | 4 |  |
| batch-06 | TGN-4f568f19fb | Climate gentrification | TGN-4f568f19fb | G000042 Urban geography | 3 |  |
| batch-06 | TGN-18df798732 | Closed system | TGN-18df798732 | G000067 Core concepts | 4 |  |
| batch-06 | TGN-5786b729dc | Cloud street | TGN-5786b729dc | G000029 Meteorology | 4 |  |
| batch-06 | TGN-ac539b92e0 | Colatitude | TGN-ac539b92e0 | G000055 Cartography | 4 |  |
| batch-06 | TGN-541f3fa979 | Cold pool | TGN-541f3fa979 | G000029 Meteorology | 4 |  |
| batch-06 | TGN-17f121c3c5 | Coliform bacteria | TGN-17f121c3c5 | NAV-N-3a35828875 Water quality and pollution | 6 |  |
| batch-06 | TGN-c3b86189d4 | Columnar jointing | TGN-c3b86189d4 | G000034 Geology | 3 |  |
| batch-06 | TGN-114ff92641 | Community forestry | TGN-114ff92641 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-06 | TGN-19465542e6 | Community separator | TGN-19465542e6 | G000042 Urban geography | 2 |  |
| batch-06 | TGN-528891647f | Community-based conservation | TGN-528891647f | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-06 | TGN-23d387d1d2 | Company town | TGN-23d387d1d2 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-6f669c81f1 | Complex crater | TGN-6f669c81f1 | G000001 Geomorphology | 5 |  |
| batch-06 | TGN-54b7f90c75 | Complex system | TGN-54b7f90c75 | G000067 Core concepts | 4 |  |
| batch-06 | TGN-bc6f9a36fe | Compressed air energy storage | TGN-bc6f9a36fe | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-06 | TGN-c0c86af08e | Concentrated animal feeding operation | TGN-c0c86af08e | NAV-agr-systems Agricultural systems | 4 |  |
| batch-06 | TGN-b776bf2b58 | Concentrated solar power | TGN-b776bf2b58 | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-06 | TGN-e530bd7044 | Conchoidal | TGN-e530bd7044 | G000034 Geology | 4 |  |
| batch-06 | TGN-96d4ae1c18 | Congestion pricing | TGN-96d4ae1c18 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-77efa54a0a | Conical hill | TGN-77efa54a0a | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-a30c944ef6 | Conjunctive use | TGN-a30c944ef6 | G000030 Hydrology | 2 |  |
| batch-06 | TGN-81ff41187d | Consolidation (soil) | TGN-81ff41187d | G000033 Soil geography | 4 |  |
| batch-06 | TGN-39e19fb8d7 | Contourite | TGN-39e19fb8d7 | G000031 Oceanography | 3 |  |
| batch-06 | TGN-b14fa3e1e2 | Cool roof | TGN-b14fa3e1e2 | G000042 Urban geography | 3 |  |
| batch-06 | TGN-8411ca9cfb | Coral sand | TGN-8411ca9cfb | NAV-geo-sediment Sediments and their properties | 4 |  |
| batch-06 | TGN-181596db3c | Cotidal line | TGN-181596db3c | G000031 Oceanography | 1 |  |
| batch-06 | TGN-8157dc0fc9 | Critical load | TGN-8157dc0fc9 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-940ab90795 | Crocodile cracking | TGN-940ab90795 | G000033 Soil geography | 2 |  |
| batch-06 | TGN-dbf3aae076 | Cross-boundary subsidy | TGN-dbf3aae076 | G000032 Biogeography | 5 |  |
| batch-06 | TGN-084a252eb7 | Crosswind | TGN-084a252eb7 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-57375a0acb | Cryogenian | TGN-57375a0acb | G000034 Geology | 2 |  |
| batch-06 | TGN-29009ccf13 | Crystal habit | TGN-29009ccf13 | G000034 Geology | 3 |  |
| batch-06 | TGN-f44af61c65 | Crystallinity | TGN-f44af61c65 | G000034 Geology | 1 |  |
| batch-06 | TGN-e49176f9ae | Cupola (cave formation) | TGN-e49176f9ae | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-03ebb7d1f8 | Cutans | TGN-03ebb7d1f8 | G000033 Soil geography | 4 |  |
| batch-06 | TGN-040b683d88 | Cyclic steps | TGN-040b683d88 | G000001 Geomorphology | 2 |  |
| batch-06 | TGN-c046d5a553 | Cyclic succession | TGN-c046d5a553 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-a670c89751 | Darcy–Weisbach equation | TGN-a670c89751 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-c6f9bc3950 | Dark diversity | TGN-c6f9bc3950 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-5fd80fd838 | Dead mall | TGN-5fd80fd838 | G000042 Urban geography | 2 |  |
| batch-06 | TGN-7d9501b195 | Defaunation | TGN-7d9501b195 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-96d8524a57 | Defensible space theory | TGN-96d8524a57 | G000042 Urban geography | 2 |  |
| batch-06 | TGN-24b3f5c61c | Defluoridation | TGN-24b3f5c61c | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-06 | TGN-8faf517ff4 | Deltaic lobe | TGN-8faf517ff4 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-fad59f6169 | Demolition by neglect | TGN-fad59f6169 | G000042 Urban geography | 3 |  |
| batch-06 | TGN-18265368b3 | Denominator data | TGN-18265368b3 | G000059 Spatial statistics | 4 |  |
| batch-06 | TGN-cb4b2d702e | Designed landscape | TGN-cb4b2d702e | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-4d3dc84d50 | Destination management | TGN-4d3dc84d50 | NAV-tou-development Tourism development | 4 |  |
| batch-06 | TGN-7c9aa871a4 | Deterritorialization | TGN-7c9aa871a4 | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-8a2fc03b61 | Developmental state | TGN-8a2fc03b61 | G000044 Development | 4 |  |
| batch-06 | TGN-f4fee80f52 | Diatomite | TGN-f4fee80f52 | G000034 Geology | 4 |  |
| batch-06 | TGN-0a828ded48 | Dietary energy supply | TGN-0a828ded48 | NAV-agr-food-security Food security | 1 |  |
| batch-06 | TGN-dd23fb0d87 | Disease ecology | TGN-dd23fb0d87 | G000032 Biogeography | 5 |  |
| batch-06 | TGN-47c172ffbe | Disease vector | TGN-47c172ffbe | G000032 Biogeography | 3 |  |
| batch-06 | TGN-a9b2d4c956 | Disinfection by-product | TGN-a9b2d4c956 | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-06 | TGN-5775518b83 | Disneyfication | TGN-5775518b83 | G000046 Tourism geography | 4 |  |
| batch-06 | TGN-3daf7370c0 | Dissolved inorganic carbon | TGN-3daf7370c0 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-06 | TGN-1bd96fc562 | Distributed energy | TGN-1bd96fc562 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-5264b25f2e | District heating | TGN-5264b25f2e | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-06 | TGN-9a5f0df9e8 | Diverse economies | TGN-9a5f0df9e8 | G000041 Economic geography | 3 |  |
| batch-06 | TGN-dd4338f1f3 | Domino theory | TGN-dd4338f1f3 | G000043 Political geography | 3 |  |
| batch-06 | TGN-e70c2dd397 | Doughnut economics | TGN-e70c2dd397 | G000044 Development | 3 |  |
| batch-06 | TGN-7e49def3cc | Downcycling | TGN-7e49def3cc | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-06 | TGN-f7057fd358 | Draft animal | TGN-f7057fd358 | NAV-agr-systems Agricultural systems | 2 |  |
| batch-06 | TGN-a276af6a17 | Dreiseithof | TGN-a276af6a17 | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-f9b83daeec | Droplet | TGN-f9b83daeec | G000029 Meteorology | 2 |  |
| batch-06 | TGN-a983708fc8 | Drosscape | TGN-a983708fc8 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-1c807ff5d6 | Dupuit–Forchheimer assumption | TGN-1c807ff5d6 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-62bae4b3a9 | Dynamic agroforestry | TGN-62bae4b3a9 | NAV-agr-systems Agricultural systems | 2 |  |
| batch-06 | TGN-0aee44f576 | Dystrophic lake | TGN-0aee44f576 | G000030 Hydrology | 3 |  |
| batch-06 | TGN-c991b729c7 | E-commerce | TGN-c991b729c7 | G000041 Economic geography | 3 |  |
| batch-06 | TGN-d30cc76f5d | EIO-LCA | TGN-d30cc76f5d | NAV-N-411432ab38 Environmental management instruments | 5 |  |
| batch-06 | TGN-a53a349625 | Eclogitization | TGN-a53a349625 | G000034 Geology | 4 |  |
| batch-06 | TGN-6a3b7ba303 | Economic rent | TGN-6a3b7ba303 | G000041 Economic geography | 4 |  |
| batch-06 | TGN-a2c3709ed1 | Ecosystem metabolism | TGN-a2c3709ed1 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-6e617bff28 | Eddy covariance | TGN-6e617bff28 | G000028 Climatology | 3 |  |
| batch-06 | TGN-b38ed76827 | Education Index | TGN-b38ed76827 | NAV-dev-indicators Development indicators and country groups | 4 |  |
| batch-06 | TGN-a6aa4ba1ef | Effective stress | TGN-a6aa4ba1ef | G000034 Geology | 3 |  |
| batch-06 | TGN-f90e71e3c3 | Electrodialysis | TGN-f90e71e3c3 | G000030 Hydrology | 5 |  |
| batch-06 | TGN-3f16469b3c | Embedded emissions | TGN-3f16469b3c | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-2e86505fc6 | Emissions intensity | TGN-2e86505fc6 | NAV-core-pollution Pollution and environmental degradation | 2 |  |
| batch-06 | TGN-5802735642 | Endangered language | - | held | 0 |  |
| batch-06 | TGN-277ddae4f4 | Endocrine disruptor | TGN-277ddae4f4 | NAV-core-pollution Pollution and environmental degradation | 5 |  |
| batch-06 | TGN-b06dddf3ff | Endosphere | TGN-b06dddf3ff | NAV-core-spheres Earth spheres | 3 |  |
| batch-06 | TGN-ab1dfb3c5f | Energy carrier | TGN-ab1dfb3c5f | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-680e27d599 | Energy elasticity | TGN-680e27d599 | G000041 Economic geography | 3 |  |
| batch-06 | TGN-a5b625b67f | Energy flux | TGN-a5b625b67f | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-06 | TGN-546dec27fd | Energy supply | TGN-546dec27fd | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-14d4a34675 | Enotourism | TGN-14d4a34675 | NAV-tou-types Types of tourism | 2 |  |
| batch-06 | TGN-960ae1cf8e | Environmental monitoring | TGN-960ae1cf8e | NAV-N-411432ab38 Environmental management instruments | 4 |  |
| batch-06 | TGN-57f1d0a316 | Ephemeris | TGN-57f1d0a316 | NAV-0e9971f861 Satellites and orbits | 4 |  |
| batch-06 | TGN-69a4b4585d | Equifinality | TGN-69a4b4585d | G000027 Physical geography | 3 |  |
| batch-06 | TGN-1636105cfc | Ethnic conflict | TGN-1636105cfc | G000043 Political geography | 3 |  |
| batch-06 | TGN-b8cd01d977 | Eugeosyncline | TGN-b8cd01d977 | G000034 Geology | 3 |  |
| batch-06 | TGN-f7ca689645 | Euhedral | TGN-f7ca689645 | G000034 Geology | 4 |  |
| batch-06 | TGN-e7f603cb3d | Euler–Lotka equation | TGN-e7f603cb3d | G000039 Population | 4 |  |
| batch-06 | TGN-c849f30d25 | Euroregion | TGN-c849f30d25 | G000043 Political geography | 5 |  |
| batch-06 | TGN-82f4efdd9b | Euryhaline | TGN-82f4efdd9b | G000032 Biogeography | 3 |  |
| batch-06 | TGN-85e6693cd3 | Evaporation pan | TGN-85e6693cd3 | G000030 Hydrology | 5 |  |
| batch-06 | TGN-7baf130159 | Excess mortality | TGN-7baf130159 | G000039 Population | 4 |  |
| batch-06 | TGN-de609fb63a | Exhumation (geology) | TGN-de609fb63a | G000034 Geology | 4 |  |
| batch-06 | TGN-01356b43ee | Exner equation | TGN-01356b43ee | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-b6b474592f | Experiential travel | TGN-b6b474592f | NAV-tou-types Types of tourism | 3 |  |
| batch-06 | TGN-3e50427d76 | Extended continental shelf | TGN-3e50427d76 | G000031 Oceanography | 1 |  |
| batch-06 | TGN-58cef9b3a2 | Extinction debt | TGN-58cef9b3a2 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-7724fa957b | Extractivism | TGN-7724fa957b | G000044 Development | 4 |  |
| batch-06 | TGN-7d83c3f4ce | Extraterritoriality | TGN-7d83c3f4ce | G000043 Political geography | 2 |  |
| batch-06 | TGN-5d1c964ef4 | Extreme environment | TGN-5d1c964ef4 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-3048b6dca9 | Facilitation cascade | TGN-3048b6dca9 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-92e6a0f183 | Fairy circle (arid grass formation) | TGN-92e6a0f183 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-74a716abba | False sunrise | TGN-74a716abba | G000029 Meteorology | 3 |  |
| batch-06 | TGN-b5c782ada1 | False sunset | TGN-b5c782ada1 | G000029 Meteorology | 5 |  |
| batch-06 | TGN-b58c837ba4 | Family farm | TGN-b58c837ba4 | NAV-agr-systems Agricultural systems | 5 |  |
| batch-06 | TGN-49beefea5c | Faubourg | TGN-49beefea5c | NAV-urb-structure Urban land use and internal structure | 2 |  |
| batch-06 | TGN-dc67395ef6 | Feeder bluff | TGN-dc67395ef6 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-06 | TGN-5212e4ccc9 | Feldman–Mahalanobis model | TGN-5212e4ccc9 | NAV-dev-theories Development theories and models | 4 |  |
| batch-06 | TGN-8b48eb4b75 | Feldmark | TGN-8b48eb4b75 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-a3b502dd65 | Felsite | TGN-a3b502dd65 | G000034 Geology | 3 |  |
| batch-06 | TGN-faefb62bb5 | Feral cat | TGN-faefb62bb5 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-ca93124daa | Fiber crop | TGN-ca93124daa | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-0bd161e042 | Financialization | TGN-0bd161e042 | G000041 Economic geography | 4 |  |
| batch-06 | TGN-f056419036 | Fishery | TGN-f056419036 | G000041 Economic geography | 4 |  |
| batch-06 | TGN-8c2982cde7 | Flaring | TGN-8c2982cde7 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-68839cce52 | Flattening | TGN-68839cce52 | G000055 Cartography | 4 |  |
| batch-06 | TGN-69ccf86134 | Flexible specialization | TGN-69ccf86134 | NAV-eco-industry Industry and industrial location | 3 |  |
| batch-06 | TGN-bcd0c9e8c4 | Floating solar | TGN-bcd0c9e8c4 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-0d90019103 | Flood pulse concept | TGN-0d90019103 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-45ece08d24 | Flood risk assessment | TGN-45ece08d24 | G000027 Physical geography | 5 |  |
| batch-06 | TGN-06b8968fc4 | Floriculture | TGN-06b8968fc4 | G000045 Agricultural geography | 4 |  |
| batch-06 | TGN-5aad093fa4 | Focus group | TGN-5aad093fa4 | G000060 Fieldwork | 4 |  |
| batch-06 | TGN-faabe94092 | Food swamp | TGN-faabe94092 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-9929b4aee8 | Food tourism | TGN-9929b4aee8 | NAV-tou-types Types of tourism | 1 |  |
| batch-06 | TGN-801111671a | Forb | TGN-801111671a | G000032 Biogeography | 4 |  |
| batch-06 | TGN-a275d6ed1e | Formazine | TGN-a275d6ed1e | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-06 | TGN-22ccc65aa0 | Free-market environmentalism | TGN-22ccc65aa0 | G000043 Political geography | 2 |  |
| batch-06 | TGN-cab4c25d29 | Frost boil | TGN-cab4c25d29 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-d7c4bfe8a5 | Froth flotation | TGN-d7c4bfe8a5 | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-06 | TGN-019c956890 | Froude number | TGN-019c956890 | G000030 Hydrology | 2 |  |
| batch-06 | TGN-804f6f8c72 | Frozen fog | - | held | 0 |  |
| batch-06 | TGN-a273995659 | Fuel cell | TGN-a273995659 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-211ce4f094 | Fuel tax | TGN-211ce4f094 | NAV-N-411432ab38 Environmental management instruments | 3 |  |
| batch-06 | TGN-65f6350587 | Fugitive emissions | TGN-65f6350587 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-24664fcbeb | Fulgurite | TGN-24664fcbeb | G000034 Geology | 4 |  |
| batch-06 | TGN-b5163b0620 | Furrow irrigation | TGN-b5163b0620 | G000045 Agricultural geography | 2 |  |
| batch-06 | TGN-1b15fd63b5 | Fusion power | TGN-1b15fd63b5 | NAV-N-6fb41e0ac2 Energy and heat | 5 |  |
| batch-06 | TGN-3be804ab9e | Föhn cloud | TGN-3be804ab9e | G000029 Meteorology | 1 |  |
| batch-06 | TGN-cffb0cf324 | GMWL | TGN-cffb0cf324 | G000030 Hydrology | 3 |  |
| batch-06 | TGN-34a4487199 | GNSS jamming | TGN-34a4487199 | G000058 GNSS | 1 |  |
| batch-06 | TGN-3bb4d32ea0 | GNSS spoofing | TGN-3bb4d32ea0 | G000058 GNSS | 3 |  |
| batch-06 | TGN-02f5dae835 | Gabion | TGN-02f5dae835 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-b2464742da | Gap (landform) | TGN-b2464742da | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-554537bc03 | Garnet | TGN-554537bc03 | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-06 | TGN-e20be6ad58 | Gavelkind | TGN-e20be6ad58 | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-b25f6b2f66 | Geest | TGN-b25f6b2f66 | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-fc957cb5b4 | Genius loci | TGN-fc957cb5b4 | G000040 Cultural geography | 5 |  |
| batch-06 | TGN-a7441de0db | Geobotanical prospecting | TGN-a7441de0db | G000034 Geology | 3 |  |
| batch-06 | TGN-5fa0c12b4a | Geochore | TGN-5fa0c12b4a | G000048 Integrated geography | 2 |  |
| batch-06 | TGN-0216eb1a39 | Geodispersal | TGN-0216eb1a39 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-7b8b116615 | Geometallurgy | TGN-7b8b116615 | NAV-0b7c962554 Mineral properties and deposits | 2 |  |
| batch-06 | TGN-5cfa909b65 | Geopiety | TGN-5cfa909b65 | G000040 Cultural geography | 3 |  |
| batch-06 | TGN-5111e71705 | Geostrategy | TGN-5111e71705 | G000043 Political geography | 4 |  |
| batch-06 | TGN-9fecc3de3d | Germanosphere | TGN-9fecc3de3d | G000040 Cultural geography | 2 |  |
| batch-06 | TGN-8909f04d7e | Germplasm | TGN-8909f04d7e | NAV-agr-crops Crops and agricultural biotechnology | 1 |  |
| batch-06 | TGN-73dfd5cb31 | Getis-Ord General G | TGN-73dfd5cb31 | G000059 Spatial statistics | 2 |  |
| batch-06 | TGN-67db20954d | Glamping | TGN-67db20954d | NAV-tou-types Types of tourism | 3 |  |
| batch-06 | TGN-4da6328117 | Global atmospheric electrical circuit | TGN-4da6328117 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-649382f42c | Gloger's rule | TGN-649382f42c | G000032 Biogeography | 4 |  |
| batch-06 | TGN-b63f86cad7 | Gnamma | TGN-b63f86cad7 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-473728a0bb | Goldich dissolution series | TGN-473728a0bb | G000034 Geology | 5 |  |
| batch-06 | TGN-193f9a3f48 | Golets (geography) | TGN-193f9a3f48 | G000001 Geomorphology | 5 |  |
| batch-06 | TGN-326e5ec809 | Governmentality | TGN-326e5ec809 | G000043 Political geography | 4 |  |
| batch-06 | TGN-25e50a7216 | Graded shoreline | TGN-25e50a7216 | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-06 | TGN-083b0171bf | Granitoid | TGN-083b0171bf | G000034 Geology | 4 |  |
| batch-06 | TGN-f65a45d7ca | Granoblastic | TGN-f65a45d7ca | G000034 Geology | 4 |  |
| batch-06 | TGN-5ab6e7dae1 | Granodiorite | TGN-5ab6e7dae1 | G000034 Geology | 4 |  |
| batch-06 | TGN-c59e6f3e09 | Gravity wave | TGN-c59e6f3e09 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-aa2a8c5a12 | Graywacke | TGN-aa2a8c5a12 | G000034 Geology | 3 |  |
| batch-06 | TGN-8a6cb45444 | Grazing pressure | TGN-8a6cb45444 | G000045 Agricultural geography | 4 |  |
| batch-06 | TGN-2206794078 | Green wall | TGN-2206794078 | G000042 Urban geography | 5 |  |
| batch-06 | TGN-4dbde1f8e3 | Greyfield land | TGN-4dbde1f8e3 | G000042 Urban geography | 5 |  |
| batch-06 | TGN-e1ee1bd0d8 | Greyzem | TGN-e1ee1bd0d8 | G000033 Soil geography | 4 |  |
| batch-06 | TGN-0c8bda2317 | Gross enrolment ratio | TGN-0c8bda2317 | NAV-dev-indicators Development indicators and country groups | 3 |  |
| batch-06 | TGN-356f1d0b2e | Growth management | TGN-356f1d0b2e | G000042 Urban geography | 4 |  |
| batch-06 | TGN-54241a3d00 | Guild (ecology) | TGN-54241a3d00 | G000032 Biogeography | 5 |  |
| batch-06 | TGN-24855778ac | Hacienda | TGN-24855778ac | G000045 Agricultural geography | 4 |  |
| batch-06 | TGN-cd49878e65 | Hagenhufendorf | TGN-cd49878e65 | G000038 Human geography | 4 |  |
| batch-06 | TGN-34ab554132 | Haloclasty | TGN-34ab554132 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-438b45c0d9 | Harrod–Domar model | TGN-438b45c0d9 | NAV-dev-theories Development theories and models | 3 |  |
| batch-06 | TGN-67bfdba9b1 | Hayford ellipsoid | TGN-67bfdba9b1 | G000055 Cartography | 3 |  |
| batch-06 | TGN-5a8ea0e0ac | Heat lightning | TGN-5a8ea0e0ac | G000029 Meteorology | 4 |  |
| batch-06 | TGN-a337e34fb7 | Heat map | TGN-a337e34fb7 | G000055 Cartography | 2 |  |
| batch-06 | TGN-1f493dfce3 | Heimat | TGN-1f493dfce3 | G000040 Cultural geography | 2 |  |
| batch-06 | TGN-90bf16b5cc | Heinrich event | TGN-90bf16b5cc | G000028 Climatology | 5 |  |
| batch-06 | TGN-57ab8cd70c | Heirloom plant | TGN-57ab8cd70c | NAV-agr-crops Crops and agricultural biotechnology | 2 |  |
| batch-06 | TGN-a2d8830c53 | Helm Wind | TGN-a2d8830c53 | G000028 Climatology | 5 |  |
| batch-06 | TGN-89ae660e98 | Helmert transformation | TGN-89ae660e98 | G000055 Cartography | 4 |  |
| batch-06 | TGN-20e22c3be9 | Hemiboreal | TGN-20e22c3be9 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-eb533c6d97 | Herbicide resistance | TGN-eb533c6d97 | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-06 | TGN-5e1b3f513e | Herfindahl–Hirschman index | TGN-5e1b3f513e | G000041 Economic geography | 3 |  |
| batch-06 | TGN-19fa02381c | Heterotopia (space) | TGN-19fa02381c | G000040 Cultural geography | 2 |  |
| batch-06 | TGN-1bb9e87e20 | Hiking | TGN-1bb9e87e20 | NAV-tou-types Types of tourism | 3 |  |
| batch-06 | TGN-363ab8e1b3 | Hill farming | TGN-363ab8e1b3 | NAV-agr-systems Agricultural systems | 4 |  |
| batch-06 | TGN-a0435cb29d | Historical region | TGN-a0435cb29d | G000062 Regional geography | 4 |  |
| batch-06 | TGN-5f48c2d6db | Holiday home | TGN-5f48c2d6db | NAV-tou-types Types of tourism | 2 |  |
| batch-06 | TGN-65c5b55d75 | Holoplankton | TGN-65c5b55d75 | G000031 Oceanography | 3 |  |
| batch-06 | TGN-11255724fd | Homeland | TGN-11255724fd | G000043 Political geography | 1 |  |
| batch-06 | TGN-46be40cf7a | Homestay | TGN-46be40cf7a | NAV-tou-types Types of tourism | 3 |  |
| batch-06 | TGN-347ca596e0 | Hotine oblique Mercator projection | TGN-347ca596e0 | G000055 Cartography | 2 |  |
| batch-06 | TGN-6e3a16264f | Humidex | TGN-6e3a16264f | G000029 Meteorology | 5 |  |
| batch-06 | TGN-5bc2e39795 | Hyaloclastite | TGN-5bc2e39795 | G000034 Geology | 4 |  |
| batch-06 | TGN-378513bef5 | Hydraulic diameter | TGN-378513bef5 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-1a1b3ce542 | Hydraulic mining | TGN-1a1b3ce542 | G000034 Geology | 2 |  |
| batch-06 | TGN-49cbd4169f | Hydroclimatology | TGN-49cbd4169f | G000028 Climatology | 2 |  |
| batch-06 | TGN-b4a9503493 | Hyperbolic growth | TGN-b4a9503493 | G000039 Population | 3 |  |
| batch-06 | TGN-43068ff2cc | Hypersaline lake | TGN-43068ff2cc | G000030 Hydrology | 4 |  |
| batch-06 | TGN-a2d8503310 | Ideoscape | TGN-a2d8503310 | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-41c83746a1 | Igapó | TGN-41c83746a1 | G000032 Biogeography | 1 |  |
| batch-06 | TGN-fe8668853d | Incorporated town | TGN-fe8668853d | G000042 Urban geography | 3 |  |
| batch-06 | TGN-37d39c24aa | Indigenous planning | TGN-37d39c24aa | G000042 Urban geography | 3 |  |
| batch-06 | TGN-8a52dd0cee | Indonesia–Malaysia–Thailand Growth Triangle | TGN-8a52dd0cee | G000041 Economic geography | 4 |  |
| batch-06 | TGN-6c8d7b5cd9 | Infill development | TGN-6c8d7b5cd9 | G000042 Urban geography | 3 |  |
| batch-06 | TGN-4518fb07e4 | Interdunal wetland | TGN-4518fb07e4 | G000002 Aeolian geomorphology | 4 |  |
| batch-06 | TGN-dae5e6cd83 | Intermodal freight transport | TGN-dae5e6cd83 | G000041 Economic geography | 1 |  |
| batch-06 | TGN-9a322c1358 | Intervention prices | TGN-9a322c1358 | G000045 Agricultural geography | 2 |  |
| batch-06 | TGN-9312265196 | Intra-industry trade | TGN-9312265196 | G000041 Economic geography | 4 |  |
| batch-06 | TGN-895148f41e | Inverse synthetic-aperture radar | TGN-895148f41e | G000057 Remote sensing | 5 |  |
| batch-06 | TGN-7e0e657d29 | Ionospheric delay | TGN-7e0e657d29 | G000058 GNSS | 1 |  |
| batch-06 | TGN-0b5f9ab2ba | Iron cycle | TGN-0b5f9ab2ba | G000027 Physical geography | 3 |  |
| batch-06 | TGN-5e9824ef89 | Isodrosotherm | TGN-5e9824ef89 | G000029 Meteorology | 2 |  |
| batch-06 | TGN-e44b6c1eb0 | Isogon (meteorology) | TGN-e44b6c1eb0 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-fd84e114bf | Isohume | TGN-fd84e114bf | G000029 Meteorology | 1 |  |
| batch-06 | TGN-8253f23838 | Isolation index | TGN-8253f23838 | G000059 Spatial statistics | 3 |  |
| batch-06 | TGN-97a65760b9 | Isolume | TGN-97a65760b9 | G000029 Meteorology | 3 |  |
| batch-06 | TGN-b4293767f9 | Isovist | TGN-b4293767f9 | G000056 GIS | 3 |  |
| batch-06 | TGN-fbb530fa55 | Join count statistic | TGN-fbb530fa55 | G000059 Spatial statistics | 3 |  |
| batch-06 | TGN-f072839ed2 | Just-in-time manufacturing | TGN-f072839ed2 | NAV-eco-industry Industry and industrial location | 2 |  |
| batch-06 | TGN-ad84848148 | Juvenile water | TGN-ad84848148 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-fbf21cffab | Jōkamachi | TGN-fbf21cffab | G000042 Urban geography | 3 |  |
| batch-06 | TGN-72e64d43f8 | Kampong | TGN-72e64d43f8 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-837c435e84 | Karst window | TGN-837c435e84 | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-e64496e376 | Keplerian elements | TGN-e64496e376 | NAV-0e9971f861 Satellites and orbits | 3 |  |
| batch-06 | TGN-e4cf5442d7 | Land capability classification | TGN-e4cf5442d7 | G000033 Soil geography | 3 |  |
| batch-06 | TGN-c38891553c | Land grant | TGN-c38891553c | G000043 Political geography | 2 |  |
| batch-06 | TGN-ff11afbaa5 | Land titling | TGN-ff11afbaa5 | G000045 Agricultural geography | 3 |  |
| batch-06 | TGN-4122d4f395 | Landesque capital | TGN-4122d4f395 | NAV-agr-land-use Agricultural land use and location | 2 |  |
| batch-06 | TGN-051bf77dee | Landflucht | TGN-051bf77dee | G000039 Population | 4 |  |
| batch-06 | TGN-9c06db015b | Landrace | TGN-9c06db015b | NAV-agr-crops Crops and agricultural biotechnology | 3 |  |
| batch-06 | TGN-1cd068b85c | Late industrialisation | TGN-1cd068b85c | NAV-dev-theories Development theories and models | 4 |  |
| batch-06 | TGN-4bf4aec5b3 | Lateritic nickel ore deposits | TGN-4bf4aec5b3 | NAV-0b7c962554 Mineral properties and deposits | 5 |  |
| batch-06 | TGN-5778a48c25 | Leapfrog development | TGN-5778a48c25 | G000042 Urban geography | 2 |  |
| batch-06 | TGN-540c98ab58 | Leisure | TGN-540c98ab58 | NAV-tou-foundations Tourism foundations | 3 |  |
| batch-06 | TGN-7378e54612 | Level spreader | TGN-7378e54612 | G000001 Geomorphology | 3 |  |
| batch-06 | TGN-ad2589d1da | Lift irrigation | TGN-ad2589d1da | G000045 Agricultural geography | 2 |  |
| batch-06 | TGN-f45b166605 | Lime softening | TGN-f45b166605 | G000030 Hydrology | 3 |  |
| batch-06 | TGN-e432ee96ea | Limiting similarity | TGN-e432ee96ea | G000032 Biogeography | 5 |  |
| batch-06 | TGN-b4e77f5a7a | Limnetic zone | TGN-b4e77f5a7a | G000030 Hydrology | 4 |  |
| batch-06 | TGN-fe239bd9c0 | Line source | TGN-fe239bd9c0 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-44675ecd6c | Linguistic geography | TGN-44675ecd6c | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-7a9c384c2b | Linguistic landscape | TGN-7a9c384c2b | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-f0ee1c9105 | Liquefied natural gas | TGN-f0ee1c9105 | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-06 | TGN-3fdf902969 | Lithosere | TGN-3fdf902969 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-80fa2856c1 | Lithotope | TGN-80fa2856c1 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-351531268b | Log wind profile | TGN-351531268b | G000029 Meteorology | 5 |  |
| batch-06 | TGN-91d13578a0 | Looming and similar refraction phenomena | TGN-91d13578a0 | G000029 Meteorology | 4 |  |
| batch-06 | TGN-3f56ab8f37 | Lorenz energy cycle | TGN-3f56ab8f37 | G000028 Climatology | 4 |  |
| batch-06 | TGN-566924d212 | Low-head hydro power | TGN-566924d212 | NAV-N-6fb41e0ac2 Energy and heat | 4 |  |
| batch-06 | TGN-86aae7e1f7 | Low-tide elevation | TGN-86aae7e1f7 | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-06 | TGN-e585682d2c | Lower plane bed | TGN-e585682d2c | G000001 Geomorphology | 2 |  |
| batch-06 | TGN-7c90ab3d1a | Loximuthal projection | TGN-7c90ab3d1a | G000055 Cartography | 3 |  |
| batch-06 | TGN-ca4378df1b | Lugeon | TGN-ca4378df1b | G000030 Hydrology | 4 |  |
| batch-06 | TGN-e5f09231f0 | MIRAB | TGN-e5f09231f0 | G000044 Development | 4 |  |
| batch-06 | TGN-f20f5a26ad | Macroburst | TGN-f20f5a26ad | NAV-e6b5856f92 Storms and cyclones | 4 |  |
| batch-06 | TGN-672db474f0 | Magmatic underplating | TGN-672db474f0 | G000034 Geology | 5 |  |
| batch-06 | TGN-fefafdee6c | Magnetite | TGN-fefafdee6c | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-06 | TGN-22b99448cf | Maldevelopment | TGN-22b99448cf | NAV-dev-theories Development theories and models | 3 |  |
| batch-06 | TGN-15467ca80f | Manhattanization | TGN-15467ca80f | G000042 Urban geography | 2 |  |
| batch-06 | TGN-b6554eddb1 | Mansionization | TGN-b6554eddb1 | G000042 Urban geography | 4 |  |
| batch-06 | TGN-bb5da2dde4 | Marae | TGN-bb5da2dde4 | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-f241d2a2bb | Marine reserve | TGN-f241d2a2bb | G000031 Oceanography | 4 |  |
| batch-06 | TGN-ddabfb1d93 | Marriage migration | TGN-ddabfb1d93 | G000039 Population | 5 |  |
| batch-06 | TGN-a404c786cb | Material criticality | TGN-a404c786cb | NAV-N-6c08c54cad Geological resources | 5 |  |
| batch-06 | TGN-bc53215cd3 | Matrilineal belt | TGN-bc53215cd3 | G000040 Cultural geography | 4 |  |
| batch-06 | TGN-58947ebc8f | Matrix (geology) | TGN-58947ebc8f | NAV-geo-sediment Sediments and their properties | 3 |  |
| batch-06 | TGN-e3d183ed65 | Mean radiant temperature | TGN-e3d183ed65 | G000028 Climatology | 4 |  |
| batch-06 | TGN-3565d1ee2b | Median center | TGN-3565d1ee2b | G000059 Spatial statistics | 3 |  |
| batch-06 | TGN-f6a76bfc11 | Medical Waste Tracking Act | TGN-f6a76bfc11 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-06 | TGN-f6b7338eb6 | Meltwater channel | TGN-f6b7338eb6 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-f897d08e12 | Mesic habitat | TGN-f897d08e12 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-372c548c83 | Mesopause | TGN-372c548c83 | G000029 Meteorology | 5 |  |
| batch-06 | TGN-a4e7a1f388 | Metropolitan agriculture | TGN-a4e7a1f388 | NAV-agr-land-use Agricultural land use and location | 1 |  |
| batch-06 | TGN-49205c84c3 | Microatoll | TGN-49205c84c3 | G000031 Oceanography | 4 |  |
| batch-06 | TGN-64a32a3319 | Microdistrict | TGN-64a32a3319 | NAV-core-urb-structure Urban land-use zones | 4 |  |
| batch-06 | TGN-fed5ade720 | Microflotation | TGN-fed5ade720 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-06 | TGN-8adfa4771a | Microfossil | TGN-8adfa4771a | G000034 Geology | 3 |  |
| batch-06 | TGN-2da9f3e8dc | Micropollutant | TGN-2da9f3e8dc | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-06 | TGN-96e30fa680 | Microregion | TGN-96e30fa680 | G000062 Regional geography | 2 |  |
| batch-06 | TGN-76b1f94296 | Microwave radiometer | TGN-76b1f94296 | G000057 Remote sensing | 4 |  |
| batch-06 | TGN-0f3b52fff1 | Migmatite | TGN-0f3b52fff1 | G000034 Geology | 4 |  |
| batch-06 | TGN-c8e4999418 | Mini-supercell | TGN-c8e4999418 | NAV-e6b5856f92 Storms and cyclones | 1 |  |
| batch-06 | TGN-492f74e357 | Minifundio | TGN-492f74e357 | NAV-agr-land-use Agricultural land use and location | 3 |  |
| batch-06 | TGN-4201d3849e | Minimum viable population | TGN-4201d3849e | G000032 Biogeography | 4 |  |
| batch-06 | TGN-c005c60e50 | Min–max normalization | TGN-c005c60e50 | G000059 Spatial statistics | 2 |  |
| batch-06 | TGN-9d04ddc3c7 | Missing women | TGN-9d04ddc3c7 | G000039 Population | 4 |  |
| batch-06 | TGN-2bfe69743d | Model output statistics | TGN-2bfe69743d | G000029 Meteorology | 4 |  |
| batch-06 | TGN-46ddfbd6de | Moder humus | TGN-46ddfbd6de | G000033 Soil geography | 5 |  |
| batch-06 | TGN-d4c358ec8f | Mofetta | TGN-d4c358ec8f | NAV-N-91eb85885a Volcanism and volcanic products | 3 |  |
| batch-06 | TGN-c7535b9f1f | Moisture advection | TGN-c7535b9f1f | G000029 Meteorology | 3 |  |
| batch-06 | TGN-10502f82b0 | Moisture recycling | TGN-10502f82b0 | G000030 Hydrology | 3 |  |
| batch-06 | TGN-b484b4d76b | Monzonite | TGN-b484b4d76b | NAV-772bf8bad8 Rocks and the rock cycle | 5 |  |
| batch-06 | TGN-fae6b4cc1d | Mor humus | TGN-fae6b4cc1d | G000033 Soil geography | 3 |  |
| batch-06 | TGN-b5e2ac349e | Mouth bar | TGN-b5e2ac349e | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-825bcca00b | Mulch-till | TGN-825bcca00b | NAV-agr-systems Agricultural systems | 3 |  |
| batch-06 | TGN-30a2778593 | Multivariate map | TGN-30a2778593 | G000055 Cartography | 4 |  |
| batch-06 | TGN-62249a73e8 | Municipal annexation | TGN-62249a73e8 | G000042 Urban geography | 3 |  |
| batch-06 | TGN-b1917f637e | NPZ model | TGN-b1917f637e | G000031 Oceanography | 4 |  |
| batch-06 | TGN-0fdeef900d | Nacreous cloud | TGN-0fdeef900d | G000029 Meteorology | 2 |  |
| batch-06 | TGN-c2b34606c6 | Nash–Sutcliffe model efficiency coefficient | TGN-c2b34606c6 | G000030 Hydrology | 4 |  |
| batch-06 | TGN-0de5793528 | Natrocarbonatite | TGN-0de5793528 | G000034 Geology | 5 |  |
| batch-06 | TGN-3ccb96d73c | Naturalisation (biology) | TGN-3ccb96d73c | G000032 Biogeography | 4 |  |
| batch-06 | TGN-352879ea74 | Near-threatened species | TGN-352879ea74 | G000032 Biogeography | 3 |  |
| batch-06 | TGN-338ed3f62d | Nearest-neighbor interpolation | TGN-338ed3f62d | G000056 GIS | 3 |  |
| batch-06 | TGN-c0aa1c3d9a | Nemoral | TGN-c0aa1c3d9a | G000032 Biogeography | 3 |  |
| batch-06 | TGN-b21fc017ac | Nephanalysis | TGN-b21fc017ac | G000029 Meteorology | 5 |  |
| batch-06 | TGN-5bcbc38535 | Nephelinite | TGN-5bcbc38535 | G000034 Geology | 2 |  |
| batch-06 | TGN-e20b58c58d | Net ecosystem production | TGN-e20b58c58d | G000032 Biogeography | 5 |  |
| batch-06 | TGN-aca20678b8 | Neuston | TGN-aca20678b8 | G000031 Oceanography | 4 |  |
| batch-06 | TGN-94d730c60a | New Age Orientalism | TGN-94d730c60a | G000040 Cultural geography | 3 |  |
| batch-06 | TGN-07493b01d2 | New production | TGN-07493b01d2 | G000031 Oceanography | 3 |  |
| batch-06 | TGN-f343380fb1 | Niche construction | TGN-f343380fb1 | G000032 Biogeography | 4 |  |
| batch-06 | TGN-59aea645fe | Nilas | TGN-59aea645fe | G000031 Oceanography | 3 |  |
| batch-06 | TGN-1306d6c180 | Niveo-aeolian deposition | TGN-1306d6c180 | G000002 Aeolian geomorphology | 4 |  |
| batch-06 | TGN-5121ad4d68 | Nodule (geology) | TGN-5121ad4d68 | G000034 Geology | 4 |  |
| batch-06 | TGN-15b378e93a | Noise (environmental) | TGN-15b378e93a | NAV-core-pollution Pollution and environmental degradation | 1 |  |
| batch-06 | TGN-fa24818974 | Non-ferrous metals | TGN-fa24818974 | NAV-0b7c962554 Mineral properties and deposits | 1 |  |
| batch-06 | TGN-4053d2b973 | Non-volcanic passive margins | TGN-4053d2b973 | G000034 Geology | 5 |  |
| batch-06 | TGN-4bdcf3958a | Nonlinear tides | TGN-4bdcf3958a | G000031 Oceanography | 3 |  |
| batch-06 | TGN-8138e28676 | North Pacific Oscillation | TGN-8138e28676 | G000028 Climatology | 3 |  |
| batch-06 | TGN-f8c21973ad | Ocean fertilization | TGN-f8c21973ad | G000031 Oceanography | 2 |  |
| batch-06 | TGN-9021a3fd35 | Octant projection | TGN-9021a3fd35 | G000055 Cartography | 1 |  |
| batch-06 | TGN-2995730cfb | Offshore freshened groundwater | TGN-2995730cfb | G000030 Hydrology | 3 |  |
| batch-06 | TGN-9be7587355 | Oil palm | TGN-9be7587355 | G000045 Agricultural geography | 2 |  |
| batch-06 | TGN-7aa5fd1a58 | Okhotsk High | TGN-7aa5fd1a58 | NAV-clim-circulation Atmospheric circulation | 3 |  |
| batch-06 | TGN-f27eda0d1a | Okta | TGN-f27eda0d1a | G000029 Meteorology | 4 |  |
| batch-06 | TGN-fdda15424b | Ombrotrophic | TGN-fdda15424b | G000032 Biogeography | 1 |  |
| batch-06 | TGN-b5c5f824ef | One-commodity country | TGN-b5c5f824ef | G000041 Economic geography | 4 |  |
| batch-06 | TGN-9a13267bbe | One-dimensional Saint-Venant equations | TGN-9a13267bbe | G000030 Hydrology | 3 |  |
| batch-06 | TGN-ef9e84a6f4 | Ontology | TGN-ef9e84a6f4 | G000056 GIS | 2 |  |
| batch-06 | TGN-75fb8f845e | Ore mineral | TGN-75fb8f845e | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-06 | TGN-a821074085 | Ortelius oval projection | TGN-a821074085 | G000055 Cartography | 4 |  |
| batch-06 | TGN-10402c9a91 | Overdeepening | TGN-10402c9a91 | G000001 Geomorphology | 4 |  |
| batch-06 | TGN-d9d1b26327 | Pacific Centennial Oscillation | TGN-d9d1b26327 | G000028 Climatology | 3 |  |
| batch-06 | TGN-3008be3c70 | Panchromatic film | TGN-3008be3c70 | G000057 Remote sensing | 3 |  |
| batch-07 | TGN-da541d3db8 | Parhelia (phenomenon) | TGN-da541d3db8 | G000029 Meteorology | 2 |  |
| batch-07 | TGN-401dd632d6 | Passport-free zone | TGN-401dd632d6 | G000043 Political geography | 4 |  |
| batch-07 | TGN-e00c493e83 | Patina | TGN-e00c493e83 | G000001 Geomorphology | 1 |  |
| batch-07 | TGN-59f0bc2e72 | Pay as you throw | TGN-59f0bc2e72 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-07 | TGN-90e1a0522e | Ped | TGN-90e1a0522e | G000033 Soil geography | 5 |  |
| batch-07 | TGN-89bb28ce6c | Pedotope | TGN-89bb28ce6c | G000033 Soil geography | 2 |  |
| batch-07 | TGN-18d4252b7b | Perennial grain | TGN-18d4252b7b | NAV-agr-crops Crops and agricultural biotechnology | 3 |  |
| batch-07 | TGN-1e1fd462bd | Perlite | TGN-1e1fd462bd | G000034 Geology | 4 |  |
| batch-07 | TGN-681d764e8f | Personal rapid transit | TGN-681d764e8f | G000042 Urban geography | 1 |  |
| batch-07 | TGN-ef063b2f1d | Pervious surface | TGN-ef063b2f1d | G000030 Hydrology | 3 |  |
| batch-07 | TGN-db5e7ff7d3 | Petroleum politics | TGN-db5e7ff7d3 | G000043 Political geography | 5 |  |
| batch-07 | TGN-a1bec1aaf6 | Phantom border | TGN-a1bec1aaf6 | G000043 Political geography | 4 |  |
| batch-07 | TGN-1a0a23826c | Photo elicitation | TGN-1a0a23826c | G000060 Fieldwork | 4 |  |
| batch-07 | TGN-595c7e9da2 | Photosynthetically active radiation | TGN-595c7e9da2 | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-07 | TGN-4851b9b241 | Photovoice | TGN-4851b9b241 | G000060 Fieldwork | 3 |  |
| batch-07 | TGN-929e88fcb4 | Phreatic line | TGN-929e88fcb4 | G000030 Hydrology | 5 |  |
| batch-07 | TGN-8b49c31720 | Piazza | TGN-8b49c31720 | G000042 Urban geography | 3 |  |
| batch-07 | TGN-945457c648 | Pictorial maps | TGN-945457c648 | G000055 Cartography | 1 |  |
| batch-07 | TGN-7fd3715a6b | Pidgin | TGN-7fd3715a6b | G000040 Cultural geography | 4 |  |
| batch-07 | TGN-665e6b384b | Piper diagram | TGN-665e6b384b | G000030 Hydrology | 4 |  |
| batch-07 | TGN-2f7afa207e | Planck's law | TGN-2f7afa207e | NAV-5d7b4465e4 Radiation and the atmosphere | 5 |  |
| batch-07 | TGN-b0786c6904 | Plietesials | TGN-b0786c6904 | G000028 Climatology | 3 |  |
| batch-07 | TGN-2af223f93d | Polar night | TGN-2af223f93d | G000028 Climatology | 4 |  |
| batch-07 | TGN-f38fcc9a6f | Political demography | TGN-f38fcc9a6f | G000039 Population | 4 |  |
| batch-07 | TGN-397d6d894e | Political globalization | TGN-397d6d894e | G000043 Political geography | 3 |  |
| batch-07 | TGN-ca3866e4f5 | Polyhaline | TGN-ca3866e4f5 | G000031 Oceanography | 5 |  |
| batch-07 | TGN-d04b5b4974 | Polyhedral map projection | TGN-d04b5b4974 | G000055 Cartography | 3 |  |
| batch-07 | TGN-6c420ea978 | Ponor | TGN-6c420ea978 | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-0a1165f4a8 | Population cycle | TGN-0a1165f4a8 | G000039 Population | 2 |  |
| batch-07 | TGN-2544acd61a | Population economics | TGN-2544acd61a | G000039 Population | 3 |  |
| batch-07 | TGN-36ddca5629 | Pork cycle | TGN-36ddca5629 | G000041 Economic geography | 3 |  |
| batch-07 | TGN-d3bdc160c6 | Postharvest | TGN-d3bdc160c6 | NAV-agr-food-security Food security | 4 |  |
| batch-07 | TGN-5260445dd4 | Postnationalism | TGN-5260445dd4 | G000043 Political geography | 3 |  |
| batch-07 | TGN-b004c46e08 | Potable | TGN-b004c46e08 | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-07 | TGN-62dcadb18a | Poultry farming | TGN-62dcadb18a | G000045 Agricultural geography | 2 |  |
| batch-07 | TGN-4bbd67ac88 | Precision livestock farming | TGN-4bbd67ac88 | G000045 Agricultural geography | 4 |  |
| batch-07 | TGN-60313325bd | Proglacial river | TGN-60313325bd | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-60dad4389c | Prograde metamorphism | TGN-60dad4389c | G000034 Geology | 2 |  |
| batch-07 | TGN-a0b5929c6c | Protalus rampart | TGN-a0b5929c6c | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-044c006928 | Proto-city | TGN-044c006928 | G000042 Urban geography | 2 |  |
| batch-07 | TGN-b8ee99d1cf | Proto-globalization | TGN-b8ee99d1cf | G000041 Economic geography | 4 |  |
| batch-07 | TGN-92d12ee94d | Protolith | TGN-92d12ee94d | G000034 Geology | 4 |  |
| batch-07 | TGN-d8d06160e4 | Pseudocereal | TGN-d8d06160e4 | G000045 Agricultural geography | 4 |  |
| batch-07 | TGN-c025327dc9 | Pseudolite | TGN-c025327dc9 | G000058 GNSS | 5 |  |
| batch-07 | TGN-d38a13b5e3 | Psychrometrics | TGN-d38a13b5e3 | G000029 Meteorology | 4 |  |
| batch-07 | TGN-0783d0dd66 | Pueblo | TGN-0783d0dd66 | G000040 Cultural geography | 3 |  |
| batch-07 | TGN-4f28e249f6 | Purposive sampling | TGN-4f28e249f6 | G000060 Fieldwork | 2 |  |
| batch-07 | TGN-55cc1ea90e | Puy | TGN-55cc1ea90e | NAV-N-91eb85885a Volcanism and volcanic products | 4 |  |
| batch-07 | TGN-aea70651a4 | Pygmy forest | TGN-aea70651a4 | G000032 Biogeography | 3 |  |
| batch-07 | TGN-1f47d7b1d1 | Pyrocumulus | TGN-1f47d7b1d1 | G000029 Meteorology | 3 |  |
| batch-07 | TGN-f4d9c767be | Pyroxene | TGN-f4d9c767be | NAV-0b7c962554 Mineral properties and deposits | 4 |  |
| batch-07 | TGN-5251849db8 | Quota sampling | TGN-5251849db8 | G000060 Fieldwork | 2 |  |
| batch-07 | TGN-852b40e329 | Radar cross section | TGN-852b40e329 | G000057 Remote sensing | 4 |  |
| batch-07 | TGN-1d81e5ad7b | Radar scatterometer | TGN-1d81e5ad7b | G000057 Remote sensing | 3 |  |
| batch-07 | TGN-a0cbc0826d | Radioactive contamination | TGN-a0cbc0826d | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-07 | TGN-e1654884e9 | Radioactive waste | TGN-e1654884e9 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-07 | TGN-2cc20ecc03 | Radiometry | TGN-2cc20ecc03 | G000057 Remote sensing | 4 |  |
| batch-07 | TGN-be92181dff | Recreational diving tourism | TGN-be92181dff | NAV-tou-types Types of tourism | 5 |  |
| batch-07 | TGN-1ca1d9e735 | Rectangular polyconic projection | TGN-1ca1d9e735 | G000055 Cartography | 5 |  |
| batch-07 | TGN-85546761b5 | Redevelopment | TGN-85546761b5 | G000042 Urban geography | 5 |  |
| batch-07 | TGN-29f4cc2e97 | Redistricting | TGN-29f4cc2e97 | G000043 Political geography | 4 |  |
| batch-07 | TGN-83f81bc155 | Reflective surfaces (climate engineering) | TGN-83f81bc155 | G000028 Climatology | 4 |  |
| batch-07 | TGN-b734af9387 | Refugee camp | TGN-b734af9387 | G000039 Population | 5 |  |
| batch-07 | TGN-f3e41d9a65 | Regional organization | TGN-f3e41d9a65 | G000043 Political geography | 4 |  |
| batch-07 | TGN-fb5faa4e50 | Replacement migration | TGN-fb5faa4e50 | G000039 Population | 4 |  |
| batch-07 | TGN-60fbdcc224 | Resource efficiency | TGN-60fbdcc224 | G000041 Economic geography | 3 |  |
| batch-07 | TGN-8ed797c52a | Rhizofiltration | TGN-8ed797c52a | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-07 | TGN-624c99d593 | Road ecology | TGN-624c99d593 | G000032 Biogeography | 5 |  |
| batch-07 | TGN-ca46fa6c48 | Rooftop slum | TGN-ca46fa6c48 | NAV-urb-issues Urban functions and problems | 5 |  |
| batch-07 | TGN-9680b6dc3e | Rosgen Stream Classification | TGN-9680b6dc3e | G000030 Hydrology | 5 |  |
| batch-07 | TGN-33b79ed124 | Rossmo's formula | TGN-33b79ed124 | G000059 Spatial statistics | 3 |  |
| batch-07 | TGN-d363751406 | Rural-Urban gradient | TGN-d363751406 | G000042 Urban geography | 4 |  |
| batch-07 | TGN-95e9e6a01b | Salt storm | TGN-95e9e6a01b | G000002 Aeolian geomorphology | 4 |  |
| batch-07 | TGN-eab308f980 | Sapric | TGN-eab308f980 | G000033 Soil geography | 4 |  |
| batch-07 | TGN-0f2f56efe3 | Satellite-derived bathymetry | TGN-0f2f56efe3 | G000057 Remote sensing | 4 |  |
| batch-07 | TGN-b850526764 | Schmidt hammer | TGN-b850526764 | G000060 Fieldwork | 4 |  |
| batch-07 | TGN-f966dbab0c | Sea loch | TGN-f966dbab0c | NAV-3069c38c69 Coastal processes and landforms | 2 |  |
| batch-07 | TGN-a2572f38bf | Sea surface microlayer | TGN-a2572f38bf | G000031 Oceanography | 4 |  |
| batch-07 | TGN-376b4f8414 | Seagrass | TGN-376b4f8414 | G000032 Biogeography | 5 |  |
| batch-07 | TGN-0ea0efaf81 | Seismic reflection | TGN-0ea0efaf81 | G000034 Geology | 2 |  |
| batch-07 | TGN-a1c56eb412 | Semivariogram | TGN-a1c56eb412 | G000059 Spatial statistics | 3 |  |
| batch-07 | TGN-9e82748a8b | Separatism | TGN-9e82748a8b | G000043 Political geography | 5 |  |
| batch-07 | TGN-9b89861072 | Sequence stratigraphy | TGN-9b89861072 | G000034 Geology | 5 |  |
| batch-07 | TGN-767d6f0be1 | Sewerage | TGN-767d6f0be1 | NAV-N-3a35828875 Water quality and pollution | 3 |  |
| batch-07 | TGN-d1c1f0c9d8 | Sharp power | TGN-d1c1f0c9d8 | G000043 Political geography | 3 |  |
| batch-07 | TGN-a2715d085b | Shatterbelt | TGN-a2715d085b | G000043 Political geography | 3 |  |
| batch-07 | TGN-9523ff6470 | Shift-share | TGN-9523ff6470 | G000041 Economic geography | 4 |  |
| batch-07 | TGN-9bdf1bbdfb | Shophouse | TGN-9bdf1bbdfb | G000042 Urban geography | 2 |  |
| batch-07 | TGN-91a98cb5a7 | Single-room occupancy | TGN-91a98cb5a7 | G000042 Urban geography | 4 |  |
| batch-07 | TGN-dee445c8b4 | Sinocentrism | TGN-dee445c8b4 | G000040 Cultural geography | 5 |  |
| batch-07 | TGN-9b3ea9e686 | Sister city | TGN-9b3ea9e686 | G000043 Political geography | 4 |  |
| batch-07 | TGN-f1a7bdcd04 | Size–frequency distribution | TGN-f1a7bdcd04 | G000059 Spatial statistics | 1 |  |
| batch-07 | TGN-020f449ab4 | Skid row | TGN-020f449ab4 | G000042 Urban geography | 3 |  |
| batch-07 | TGN-3a2e9ccfff | Slow tourism | TGN-3a2e9ccfff | NAV-tou-types Types of tourism | 4 |  |
| batch-07 | TGN-ac47a72cc2 | Small state | TGN-ac47a72cc2 | G000043 Political geography | 5 |  |
| batch-07 | TGN-b0394729cb | Soil bulk density | TGN-b0394729cb | G000033 Soil geography | 5 |  |
| batch-07 | TGN-5c0efa730b | Soil sampling | TGN-5c0efa730b | G000033 Soil geography | 3 |  |
| batch-07 | TGN-87c8e63818 | Solar Radiation Management | TGN-87c8e63818 | G000028 Climatology | 4 |  |
| batch-07 | TGN-c6a2b6631d | Solar thermal collector | TGN-c6a2b6631d | NAV-N-6fb41e0ac2 Energy and heat | 3 |  |
| batch-07 | TGN-33629865ca | Solow–Swan model | TGN-33629865ca | NAV-dev-theories Development theories and models | 3 |  |
| batch-07 | TGN-5a68c73299 | Source rock | TGN-5a68c73299 | G000034 Geology | 4 |  |
| batch-07 | TGN-3a7c256e1b | Space syntax | TGN-3a7c256e1b | G000042 Urban geography | 3 |  |
| batch-07 | TGN-d0c9233778 | Space-oblique Mercator projection | TGN-d0c9233778 | G000055 Cartography | 1 |  |
| batch-07 | TGN-8c99a04efa | Spatial mismatch | TGN-8c99a04efa | G000042 Urban geography | 4 |  |
| batch-07 | TGN-46cef30a2a | Spatial network | TGN-46cef30a2a | G000059 Spatial statistics | 2 |  |
| batch-07 | TGN-04847613fc | Species pool | TGN-04847613fc | G000032 Biogeography | 4 |  |
| batch-07 | TGN-e22bf9f51b | Specific ultraviolet absorbance | TGN-e22bf9f51b | NAV-N-3a35828875 Water quality and pollution | 4 |  |
| batch-07 | TGN-3e5dd1db90 | Spring line settlement | TGN-3e5dd1db90 | G000042 Urban geography | 4 |  |
| batch-07 | TGN-464ddafa9f | Spur and groove formation | TGN-464ddafa9f | NAV-3069c38c69 Coastal processes and landforms | 3 |  |
| batch-07 | TGN-5910e91d39 | Stage–discharge relation | TGN-5910e91d39 | G000030 Hydrology | 2 |  |
| batch-07 | TGN-a1cbf7f69f | Standard temperature and pressure | TGN-a1cbf7f69f | G000029 Meteorology | 4 |  |
| batch-07 | TGN-4597363fb6 | Standard time | TGN-4597363fb6 | G000067 Core concepts | 3 |  |
| batch-07 | TGN-fc00191e1b | Standing crop | TGN-fc00191e1b | G000032 Biogeography | 2 |  |
| batch-07 | TGN-9f156fcce7 | Standing wave | TGN-9f156fcce7 | G000031 Oceanography | 5 |  |
| batch-07 | TGN-f38253b3ef | State-building | TGN-f38253b3ef | G000043 Political geography | 2 |  |
| batch-07 | TGN-d99fa74d0a | Statistical hydrology | TGN-d99fa74d0a | G000030 Hydrology | 2 |  |
| batch-07 | TGN-e494bca284 | Stiff diagram | TGN-e494bca284 | G000030 Hydrology | 4 |  |
| batch-07 | TGN-6c945a937b | Sting jet | TGN-6c945a937b | NAV-e6b5856f92 Storms and cyclones | 3 |  |
| batch-07 | TGN-292ceb2bc9 | Stochastic patch occupancy models | TGN-292ceb2bc9 | G000032 Biogeography | 2 |  |
| batch-07 | TGN-7ca81e9192 | Stream power | TGN-7ca81e9192 | G000030 Hydrology | 4 |  |
| batch-07 | TGN-79f6716fb9 | Street hierarchy | TGN-79f6716fb9 | G000042 Urban geography | 3 |  |
| batch-07 | TGN-6181e73608 | Street network | TGN-6181e73608 | G000042 Urban geography | 3 |  |
| batch-07 | TGN-2b3b6a54b7 | Structure from motion | TGN-2b3b6a54b7 | G000057 Remote sensing | 3 |  |
| batch-07 | TGN-64b90934f9 | Subak (irrigation) | TGN-64b90934f9 | G000045 Agricultural geography | 4 |  |
| batch-07 | TGN-6ef3aa6c8e | Subglacial lake | TGN-6ef3aa6c8e | G000027 Physical geography | 2 |  |
| batch-07 | TGN-9827920c45 | Summit accordance | TGN-9827920c45 | G000001 Geomorphology | 1 |  |
| batch-07 | TGN-bd8c3885c9 | Sunglint | TGN-bd8c3885c9 | G000057 Remote sensing | 3 |  |
| batch-07 | TGN-f5d544e79b | Surface energy | TGN-f5d544e79b | NAV-N-6fb41e0ac2 Energy and heat | 2 |  |
| batch-07 | TGN-39cacc0494 | Surge (glacier) | TGN-39cacc0494 | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-abe9518613 | Survivance | TGN-abe9518613 | G000040 Cultural geography | 5 |  |
| batch-07 | TGN-1f39a34f17 | Syenite | TGN-1f39a34f17 | G000034 Geology | 5 |  |
| batch-07 | TGN-1c471abd7b | Sympatric speciation | TGN-1c471abd7b | G000032 Biogeography | 4 |  |
| batch-07 | TGN-260c5e2032 | Syntaxis (geology) | TGN-260c5e2032 | G000034 Geology | 3 |  |
| batch-07 | TGN-ee6e47772a | Sídlisko | TGN-ee6e47772a | G000042 Urban geography | 3 |  |
| batch-07 | TGN-598b769e90 | Takir (soil) | TGN-598b769e90 | G000033 Soil geography | 4 |  |
| batch-07 | TGN-93f6196c17 | Taskscape | TGN-93f6196c17 | G000040 Cultural geography | 5 |  |
| batch-07 | TGN-c8b7488500 | Taxocene | TGN-c8b7488500 | G000032 Biogeography | 2 |  |
| batch-07 | TGN-2d76846afd | Technopole | TGN-2d76846afd | G000041 Economic geography | 4 |  |
| batch-07 | TGN-008afa1cf5 | Tektite | TGN-008afa1cf5 | G000034 Geology | 4 |  |
| batch-07 | TGN-811f4a5f76 | Teletsunami | TGN-811f4a5f76 | G000031 Oceanography | 4 |  |
| batch-07 | TGN-7feaa6ffa5 | Tempestite | TGN-7feaa6ffa5 | G000034 Geology | 5 |  |
| batch-07 | TGN-927180f226 | Tenacity (mineralogy) | TGN-927180f226 | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-07 | TGN-6caecffb06 | Tenement | TGN-6caecffb06 | G000042 Urban geography | 4 |  |
| batch-07 | TGN-991fb3e461 | Terra fusca | TGN-991fb3e461 | G000033 Soil geography | 3 |  |
| batch-07 | TGN-6c4fa9bb13 | Terra rosa (soil) | TGN-6c4fa9bb13 | G000033 Soil geography | 4 |  |
| batch-07 | TGN-f25fb448ce | Terrorism | TGN-f25fb448ce | G000043 Political geography | 1 |  |
| batch-07 | TGN-40e86b3e7b | Tessellated pavement | TGN-40e86b3e7b | NAV-3069c38c69 Coastal processes and landforms | 4 |  |
| batch-07 | TGN-8137a13083 | Thaw lake | TGN-8137a13083 | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-392b53eca9 | Theme park | TGN-392b53eca9 | G000046 Tourism geography | 2 |  |
| batch-07 | TGN-12894a79e1 | Third World | TGN-12894a79e1 | G000044 Development | 3 |  |
| batch-07 | TGN-71b2fc79e3 | Tholeiitic magma series | TGN-71b2fc79e3 | G000034 Geology | 4 |  |
| batch-07 | TGN-65f8be615c | Tied aid | TGN-65f8be615c | G000044 Development | 4 |  |
| batch-07 | TGN-87987eb7eb | Timeshare | TGN-87987eb7eb | G000046 Tourism geography | 3 |  |
| batch-07 | TGN-570797e029 | Total electron content | TGN-570797e029 | G000058 GNSS | 5 |  |
| batch-07 | TGN-648572c6f3 | Tramp species | TGN-648572c6f3 | G000032 Biogeography | 4 |  |
| batch-07 | TGN-4087783430 | Transfer station (waste management) | TGN-4087783430 | NAV-core-pollution Pollution and environmental degradation | 4 |  |
| batch-07 | TGN-5564406980 | Transmissivity | TGN-5564406980 | G000030 Hydrology | 3 |  |
| batch-07 | TGN-3234c7051d | Transverse aeolian ridges | TGN-3234c7051d | G000002 Aeolian geomorphology | 2 |  |
| batch-07 | TGN-1ed6e6e175 | Trap crop | TGN-1ed6e6e175 | NAV-agr-crops Crops and agricultural biotechnology | 4 |  |
| batch-07 | TGN-3b0738f04a | Tribe | TGN-3b0738f04a | G000040 Cultural geography | 5 |  |
| batch-07 | TGN-00f14f814a | Tropospheric delay | TGN-00f14f814a | G000058 GNSS | 4 |  |
| batch-07 | TGN-d95f44195e | Two-line element set | TGN-d95f44195e | NAV-0e9971f861 Satellites and orbits | 3 |  |
| batch-07 | TGN-c32c35a712 | Two-step floating catchment area method | TGN-c32c35a712 | G000059 Spatial statistics | 3 |  |
| batch-07 | TGN-6319f7671e | Ultrafiltration | TGN-6319f7671e | NAV-N-3a35828875 Water quality and pollution | 5 |  |
| batch-07 | TGN-6fb94fe398 | Ultramafic | TGN-6fb94fe398 | NAV-772bf8bad8 Rocks and the rock cycle | 4 |  |
| batch-07 | TGN-9712ad91ce | Umbrella effect (ecology) | TGN-9712ad91ce | G000032 Biogeography | 4 |  |
| batch-07 | TGN-4b95c85984 | Unambiguous acquisition | TGN-4b95c85984 | G000058 GNSS | 3 |  |
| batch-07 | TGN-ffd1925ca6 | Unauthorised arrival | TGN-ffd1925ca6 | G000039 Population | 3 |  |
| batch-07 | TGN-0181f3c839 | Underemployment | TGN-0181f3c839 | G000041 Economic geography | 4 |  |
| batch-07 | TGN-ef2751027a | Underwater mineral extraction | TGN-ef2751027a | NAV-0b7c962554 Mineral properties and deposits | 5 |  |
| batch-07 | TGN-59acb8d3cb | Uneconomic growth | TGN-59acb8d3cb | NAV-dev-theories Development theories and models | 4 |  |
| batch-07 | TGN-a94ec48b84 | Unitary urbanism | TGN-a94ec48b84 | G000042 Urban geography | 1 |  |
| batch-07 | TGN-3aec3c1221 | Untied aid | TGN-3aec3c1221 | G000044 Development | 5 |  |
| batch-07 | TGN-d31a567873 | Urban flight | TGN-d31a567873 | NAV-urb-change Urbanization and urban change | 3 |  |
| batch-07 | TGN-a279200cd6 | Vertical disintegration | TGN-a279200cd6 | G000041 Economic geography | 3 |  |
| batch-07 | TGN-df2a42fde4 | Vincenty's formulae | TGN-df2a42fde4 | G000055 Cartography | 4 |  |
| batch-07 | TGN-b766b477b0 | Vog | TGN-b766b477b0 | NAV-core-pollution Pollution and environmental degradation | 3 |  |
| batch-07 | TGN-ca55c5ad12 | Voluntourism | TGN-ca55c5ad12 | NAV-tou-types Types of tourism | 3 |  |
| batch-07 | TGN-5a9a2f0644 | Vortex | TGN-5a9a2f0644 | G000029 Meteorology | 4 |  |
| batch-07 | TGN-054a202757 | Wagner VI projection | TGN-054a202757 | G000055 Cartography | 4 |  |
| batch-07 | TGN-257fa006aa | Walker constellation | TGN-257fa006aa | NAV-0e9971f861 Satellites and orbits | 2 |  |
| batch-07 | TGN-475e257a08 | Wartenberg's coefficient | TGN-475e257a08 | G000059 Spatial statistics | 3 |  |
| batch-07 | TGN-7b75117d00 | Wash load | TGN-7b75117d00 | G000030 Hydrology | 5 |  |
| batch-07 | TGN-24ab4db425 | Water potential | TGN-24ab4db425 | G000033 Soil geography | 4 |  |
| batch-07 | TGN-233510365d | Waterman butterfly projection | TGN-233510365d | G000055 Cartography | 4 |  |
| batch-07 | TGN-b4c1385885 | Wavelet | TGN-b4c1385885 | G000057 Remote sensing | 4 |  |
| batch-07 | TGN-940735461e | Web Map Service | TGN-940735461e | G000056 GIS | 4 |  |
| batch-07 | TGN-027d5135ba | Weedy species | TGN-027d5135ba | G000032 Biogeography | 3 |  |
| batch-07 | TGN-f091ce1fee | Welfare colonialism | TGN-f091ce1fee | G000043 Political geography | 2 |  |
| batch-07 | TGN-6e11e45ec1 | Westerly wind burst | TGN-6e11e45ec1 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-07 | TGN-f6bb874bf6 | Western Mediterranean oscillation | TGN-f6bb874bf6 | G000028 Climatology | 5 |  |
| batch-07 | TGN-2167e1e95b | Western disturbance | TGN-2167e1e95b | G000029 Meteorology | 3 |  |
| batch-07 | TGN-76beffce21 | Westernization | TGN-76beffce21 | NAV-cul-change Cultural diffusion and change | 5 |  |
| batch-07 | TGN-78e879b5ed | Wet-bulb globe temperature | TGN-78e879b5ed | G000029 Meteorology | 2 |  |
| batch-07 | TGN-04c7835536 | Wetland conservation | TGN-04c7835536 | G000032 Biogeography | 3 |  |
| batch-07 | TGN-5091b8640f | Wide-area motion imagery | TGN-5091b8640f | G000057 Remote sensing | 2 |  |
| batch-07 | TGN-a982559999 | Wind profile power law | TGN-a982559999 | G000029 Meteorology | 5 |  |
| batch-07 | TGN-975bf8d8d2 | Wind ripple | TGN-975bf8d8d2 | G000002 Aeolian geomorphology | 1 |  |
| batch-07 | TGN-1d9a656c81 | Wind run | TGN-1d9a656c81 | G000029 Meteorology | 4 |  |
| batch-07 | TGN-d4f8df38b4 | Windstreak | TGN-d4f8df38b4 | G000002 Aeolian geomorphology | 4 |  |
| batch-07 | TGN-6bb7074454 | Wing dam | TGN-6bb7074454 | G000030 Hydrology | 4 |  |
| batch-07 | TGN-9f6a557601 | Winkel projection | TGN-9f6a557601 | G000055 Cartography | 4 |  |
| batch-07 | TGN-d6a3c7d4dc | Winkler titration | TGN-d6a3c7d4dc | G000030 Hydrology | 3 |  |
| batch-07 | TGN-4059d20a56 | Witness hill | TGN-4059d20a56 | G000001 Geomorphology | 3 |  |
| batch-07 | TGN-23c1136493 | Wombling | TGN-23c1136493 | G000059 Spatial statistics | 4 |  |
| batch-07 | TGN-85cd314b52 | Woonerf | TGN-85cd314b52 | G000042 Urban geography | 3 |  |
| batch-07 | TGN-0434985db2 | Worm cast | TGN-0434985db2 | G000033 Soil geography | 4 |  |
| batch-07 | TGN-56dc1f0ed5 | X-ray diffraction | TGN-56dc1f0ed5 | G000034 Geology | 3 |  |
| batch-07 | TGN-2a2e1fbfe3 | X-ray fluorescence | TGN-2a2e1fbfe3 | G000034 Geology | 3 |  |
| batch-07 | TGN-8fb6529def | Xenolith | TGN-8fb6529def | G000034 Geology | 3 |  |
| batch-07 | TGN-79657f6e67 | Xerosere | TGN-79657f6e67 | G000032 Biogeography | 4 |  |
| batch-07 | TGN-0232f1614e | Yoga tourism | TGN-0232f1614e | NAV-tou-types Types of tourism | 5 |  |
| batch-07 | TGN-55ee9926f2 | Zanja | TGN-55ee9926f2 | G000030 Hydrology | 4 |  |
| batch-07 | TGN-0a5de74960 | Zero-curtain effect | TGN-0a5de74960 | G000033 Soil geography | 3 |  |
| batch-07 | TGN-814889f831 | Zircon | TGN-814889f831 | NAV-0b7c962554 Mineral properties and deposits | 3 |  |
| batch-07 | TGN-6e0e499d59 | Zonal flow | TGN-6e0e499d59 | NAV-clim-circulation Atmospheric circulation | 4 |  |
| batch-07 | TGN-7463a6d160 | Zooplankton | TGN-7463a6d160 | G000031 Oceanography | 3 |  |
| batch-07 | TGN-c9555d4287 | Zungenbecken | TGN-c9555d4287 | G000001 Geomorphology | 4 |  |
| batch-07 | TGN-900ca27204 | Ñadi | TGN-900ca27204 | G000033 Soil geography | 4 |  |
