Flag 1
Concept: G000525 Duration
Atlas says: "Duration --modulates (variable to affected process)--> Irrigation"
Problem: Relationship R000845 links Duration (G000525) to Irrigation (G000816) with type modulates. It was judged an improper connection. The justification looks like a template, and the link may use the irrigation sense of duration, meaning how long water is applied, rather than how long a hazard lasts. That explanation is unverified.
Should be: unsure
Source: none
Confidence: medium

Flag 2
Concept: G000519 Areal extent
Atlas says: "Area is the measure of a region's size on a surface, and it is the two-dimensional analogue of the length of a curve or the volume of a solid."
Problem: Relationship R004249 says Areal extent (G000519) measures Large igneous province (G001211). It was flagged as an improper connection.
Should be: unsure
Source: none
Confidence: medium

Flag 3
Concept: G000519 Areal extent
Atlas says: "Area is the measure of a region's size on a surface, and it is the two-dimensional analogue of the length of a curve or the volume of a solid. The area of a plane region refers to a flat shape, while surface area refers to the area of an open surface or the boundary of a three-dimensional object. Area is measured by comparing a shape to squares of a fixed size, and the standard SI unit is the square metre (m2), the area of a square with sides one metre long. Simple shapes such as triangles, rectangles and circles have well-known area formulas, polygons can be divided into triangles, and shapes with curved boundaries usually require calculus."
Problem: The description is about geometric area in general, not the area a hazard covers. It was flagged as improper wording. The textbook claim recorded with it says areal extent is the size of the area a hazard covers, from a small area such as an avalanche chute to continental scale.
Should be: Areal extent is the size of the area a hazard covers, from small areas such as an avalanche chute to continental scale.
Source: none
Confidence: medium

Flag 4
Concept: G000523 Spatial dispersion
Atlas says: "Spatial dispersion refers to the arrangement of a phenomenon across the Earth's surface. A graphical display of this distribution serves as an important tool in geographical and environmental statistics to summarize raw data or reflect complex data analysis. Different aspects of a phenomenon can be shown in a single display by using various colors to represent differences."
Problem: The description is about graphical display of distributions, not how hazard locations are spread across the area considered. It was flagged as improper wording, the same kind of problem as Flag 3. The textbook claim recorded with it says spatial dispersion is the distribution of hazard locations across the area considered, which may have a very high density of events in some places.
Should be: Spatial dispersion is the distribution of hazard locations across the area considered, which may have a very high density of events in some places.
Source: none
Confidence: medium

Flag 6
Concept: G000485 Disaster management
Atlas says: "Activities are generally categorized into preparedness, response, mitigation, and recovery to prevent disasters or reduce their harmful impacts."
Problem: The four stages appear only as text in this description. None exists as its own concept. The stages were flagged as missing concepts that should be connected to hazards. There is no direct link between Disaster management (G000485) and Hazard (G000318). The existing links are R000604, Speed of onset modulates Disaster management, and R000605, Duration modulates Disaster management.
Should be: unsure
Source: none
Confidence: medium

Flag 7
Concept: G000485 Disaster management
Atlas says: "Activities are generally categorized into preparedness, response, mitigation, and recovery to prevent disasters or reduce their harmful impacts."
Problem: A proposed structure is that Disaster management has four stage concepts under it, and those four stages link to each other. The proposed cycle order is mitigation, preparedness, response, recovery, while this description lists preparedness, response, mitigation, recovery. It is still open whether a direct Hazard to Disaster management link is wanted, and whether R000604 or R000605 should be removed.
Should be: unsure
Source: none
Confidence: low

Flag 8
Concept: G000565 Hazard magnitude
Atlas says: "Hazard magnitude is the size of the energy or of the event, for example wind intensity on the Beaufort scale."
Problem: There is no standalone concept labelled simply Intensity. Speed of onset (G000545) says "until it reaches its peak intensity" and Hazard magnitude mentions wind intensity, but neither defines intensity. Hazard magnitude sits under Hazard in navigation, but there is no direct relationship from Hazard to Hazard magnitude. The proposal is a general Intensity concept connected to Hazard magnitude, Earthquake intensity (G000433), and the Intensity-duration-frequency curve (G003054).
Should be: unsure
Source: none
Confidence: low

Flag 9
Concept: G000485 Disaster management
Atlas says: "Activities are generally categorized into preparedness, response, mitigation, and recovery to prevent disasters or reduce their harmful impacts."
Problem: This repeats the gap in Flags 6 and 7: mitigation, preparedness, response, and recovery were flagged for inclusion as concept nodes. No stage definitions were agreed. Whether the description's stage order should be corrected was not decided.
Should be: unsure
Source: none
Confidence: low

Flag 10
Concept: G000318 Hazard
Atlas says: "Hazards can be classified by causing actor (natural or anthropogenic), by physical nature (for example biological or chemical), or by type of damage (for example health or environmental hazard), and these classes are not mutually exclusive."
Problem: The description mentions classification, but there is no concept for a hazard classification scheme or for hazard types as categories, such as natural hazard, anthropogenic hazard, or chemical hazard. Some type-like concepts exist elsewhere, including Biological hazard (G002672), Geological hazard (G002865), Seismic hazard (G001987), Volcanic hazard (G001767), and Coastal hazards (G002068).
Should be: unsure
Source: none
Confidence: low

Flag 11
Concept: G001274 Behavioral geography
Atlas says: "Behavioral geography is an approach to human geography that examines human behavior by separating it into different parts. It uses the methods and assumptions of behaviorism to determine the cognitive processes involved in an individual's perception of, and response to, their environment. Behavioral geographers focus on the cognitive processes underlying spatial reasoning, decision making and behavior, including environmental perception, wayfinding and the construction of cognitive maps. It is described as a branch of human science that studies cognitive processes and their response to the environment through behaviorism."
Problem: The description does not mention hazards or how people respond to them. The only link is R001267, Behavioral geography is_type_of Human geography. There is no link to Hazard (G000318), Vulnerability (G000312), or Disaster risk (G000049).
Should be: unsure
Source: none
Confidence: low

Flag 12
Concept: G000318 Hazard
Atlas says: "Hazards can be classified by causing actor (natural or anthropogenic), by physical nature (for example biological or chemical), or by type of damage (for example health or environmental hazard), and these classes are not mutually exclusive."
Problem: None of the three ways of classifying hazards, and none of the classes under them except Biological hazard (G002672), exists as a concept. Biological hazard has no links. This names the three classification schemes specifically; Flag 10 covers hazard types in general.
Should be: unsure
Source: none
Confidence: low

Flag 13
Concept: G000318 Hazard
Atlas says: "Climate hazards such as wildfires, floods, droughts and sea level rise stem from climate-related events and can combine with other hazards, as when heat combines with poor air quality, to result in compound event losses."
Problem: The textbook groups climate-related hazards as tropical cyclones, local storms, heat waves, flash floods, and drought, and geological hazards as earthquakes, tsunami, and landslides. Neither group exists as a concept under Hazard. Geological hazard (G002865) exists under Geology but is not linked to Hazard. Tropical cyclone (G000454), Heat wave (G000552), Earthquake (G000770), Tsunami (G000324), and Landslide (G000332) have no direct link to Hazard. Flash flood (R001421) and Drought (R000912) are linked as types of Hazard. There is no single concept matching local storms; Storm (G003150) is under Weather.
Should be: unsure
Source: none
Confidence: low

Flag 14
Concept: G000318 Hazard
Atlas says: "Climate hazards such as wildfires, floods, droughts and sea level rise stem from climate-related events and can combine with other hazards, as when heat combines with poor air quality, to result in compound event losses."
Problem: There is no concept for compound hazard or cascading hazard. The description mentions compound events only. The textbook was said to confuse compound with cascading; its exact wording was not recorded. In the study notes, compound means hazards or drivers occurring together, and cascading means one hazard triggering the next.
Should be: unsure
Source: none
Confidence: low

Flag 15
Concept: G000505 Flood
Atlas says: "A flood is an overflow of water that submerges land that is usually dry. Floods can be caused by the overflow of water bodies like rivers or lakes, or by human changes to the environment such as deforestation and removal of wetlands. Climate change also influences flooding by intensifying the water cycle and causing sea level rise, which leads to more intense floods and increased flood risk."
Problem: Hydrological main events discussed were flood, landslide, and wave action. There is no concept labelled hydrological hazard. Flood (G000505) has no direct link to Hazard, though Flash flood does. Landslide (G000332) does not separate wet from dry mass movement and has no direct link to Hazard. There is no concept labelled wave action. Mass movement (G000866) has no description. Which specific gap was meant was not stated, so these were listed for judgment.
Should be: unsure
Source: none
Confidence: low

Flag 16
Concept: G000866 Mass movement
Atlas says: ""
Problem: There is no concept labelled pore water pressure. Pore pressure is mentioned inside Effective stress (G003646), Sediment cohesion (G000018), and Quicksand (G002339). Effective stress is not linked to Mass movement or Landslide. Mass movement still has no description. This was not a decision on whether a new concept should be added.
Should be: unsure
Source: none
Confidence: low

Flag 17
Concept: G000586 Tornado
Atlas says: "A tornado, also known as a twister, is a rapidly rotating column of air that extends vertically from the surface of the Earth to the base of a cumulonimbus or cumulus cloud. These phenomena are often visible as a condensation funnel originating from the cloud base with a cloud of rotating debris and dust close to the ground. Tornadoes can generate high wind speeds capable of destroying structures and can occur on every continent."
Problem: Tornado formation was flagged as needing a diagram. Suggested contents include the supercell and mesocyclone, the forward-flank and rear-flank downdrafts, the hook echo, the wall cloud, the funnel reaching the ground, and waterspouts and landspouts as related forms. Supercell (G002207) and Hook echo (G002459) have no descriptions. There is no concept labelled rear-flank downdraft or forward-flank downdraft. The diagram contents were left for judgment.
Should be: unsure
Source: none
Confidence: low

Flag 18
Concept: G000608 Hailstorm
Atlas says: "A hailstorm occurs when strong air updrafts, which can reach about 45,000 feet, freeze water droplets into ice that falls as hail. Hail is solid precipitation made of balls or irregular lumps of ice (hailstones), usually 5 mm to 15 cm across, and it is produced by cumulonimbus in thunderstorms with strong upward air motion."
Problem: Hailstone growth was flagged as needing a diagram. The description does not cover wet and dry growth, ice layers, or the path through the storm. Hail spike (G003081) has no description. The diagram contents were left for judgment.
Should be: unsure
Source: none
Confidence: low

Flag 19
Concept: G000318 Hazard
Atlas says: "Hazards can be classified by causing actor (natural or anthropogenic), by physical nature (for example biological or chemical), or by type of damage (for example health or environmental hazard), and these classes are not mutually exclusive."
Problem: There is no concept labelled meteorological hazard, convective storm, extratropical storm, or extreme temperature. Closest matches are Thunderstorm (G000724), Extratropical cyclone (G000443), Heat wave (G000552), and Cold wave (G002219). Fog (G000386) and Tropical cyclone (G000454) do exist under those names.
Should be: unsure
Source: none
Confidence: low

Flag 20
Concept: G002219 Cold wave
Atlas says: ""
Problem: These meteorological entries discussed in study have no description: Cold wave (G002219), Post-tropical cyclone (G002919), Subtropical cyclone (G002412), Supercell (G002207), Mesoscale convective system (G002263), and Mesoscale convective complex (G002497). What the descriptions should say was not decided.
Should be: unsure
Source: none
Confidence: low

Flag 21
Concept: G000318 Hazard
Atlas says: "A hazard differs from a disaster: an earthquake is the hazard, whereas the 1906 San Francisco earthquake disaster was the highly harmful impact on a society that followed it."
Problem: Thunderstorm (G000724), Extratropical cyclone (G000443), Tropical cyclone (G000454), Fog (G000386), Heat wave (G000552), Cold wave (G002219), and Storm surge (G000762) have no direct relationship to Hazard. Drought and Wildfire are linked as types of Hazard. Storm surge exists and is not a missing concept.
Should be: unsure
Source: none
Confidence: low

Flag 22
Concept: G000332 Landslide
Atlas says: "Landslides, also known as landslips, rockslips, rockfalls, mudslides, mudslips or rockslides, are several forms of mass wasting that may include a wide range of ground movements."
Problem: Earlier landslide and mass-movement gaps were not flagged at the time. There is no concept labelled slide, translational slide, planar slide, block slide, lateral spread, fall, topple, or debris flow. Slump (geology) (G001537), Mass movement (G000866), Soil liquefaction (G000987), Solifluction (G000894), and Gelifluction (G001993) have no descriptions. Solifluction, Avalanche (G000901), and Lahar (G001316) are not linked directly to Mass movement. Mudflow (G000378) mentions debris flow but there is no debris flow concept.
Should be: unsure
Source: none
Confidence: low

Flag 23
Concept: G000840 Wildfire
Atlas says: ""
Problem: Wildfire has no description, though it is linked as a type of Hazard (R000872). Glacial lake outburst flood (G001696) has no direct link to Hazard. There is no concept labelled agricultural drought, meteorological drought, hydrological drought, or socioeconomic drought. Drought (G000880) exists. Megadrought (G002916) has no description.
Should be: unsure
Source: none
Confidence: low

Flag 24
Concept: G002672 Biological hazard
Atlas says: "A biological hazard, or biohazard, is a biological substance that poses a threat to the health of living organisms, primarily humans. It could include a sample of a microorganism, virus or toxin that can adversely affect human health, or a substance harmful to other living beings. The term and its symbol are generally used as a warning so that those potentially exposed will know to take precautions. The biohazard symbol was developed in 1966 by Charles Baldwin and is used to label biological materials carrying a significant health risk, including viral samples and used hypodermic needles."
Problem: Biological hazard describes laboratory biohazards and the biohazard symbol, not the biological hazard group of animal incident, disease, and insect infestation. It has no relationships. There is no concept labelled animal incident or insect infestation. Epidemic (G000951) has no link to Hazard. Infectious disease (G000921) and Zoonotic disease (G001000) have no descriptions and no link to Hazard. There is no concept labelled impact as an extraterrestrial hazard, airburst, or space weather.
Should be: unsure
Source: none
Confidence: low

Flag 25
Concept: G001954 Early warning system
Atlas says: ""
Problem: Early warning system has no description. Its only link is R003819, depends_on Climate change, and it is not linked to Hazard or Disaster management. Levee (G001136) has no description; R001130 says Levee exemplifies Vulnerability. There is no concept labelled hazard adjustment. Behavioral geography is already Flag 11 and is not repeated as a new gap.
Should be: unsure
Source: none
Confidence: low
