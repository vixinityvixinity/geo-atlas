# Combined candidate: items for independent review

Every acceptance so far is Claude review, not independent. Nothing is merged or ingested; all IDs are reserved only.

Combined: 268 concepts and 181 links (196 and 144 new over production Core).

## Flagged passages (not used as evidence)

- `HUM-01-p0082-x005`: animism passage continues on p83, which was not scan-checked
- `HUM-01-p0082-x006`: animism passage continues on p83, which was not scan-checked
- `HUM-02-p0008-x006`: jali screens attributed to a Hindu rule; normally described as Indo-Islamic
- `HUM-02-p0044-x002`: Oceania grouped with less-developed regions; machinery ranking conflicts with fig. 3.7
- `HUM-02-p0063-x006`: numeric fragment contradicted by the same page's map
- `HUM-03-p0068-x004`: fig. 6.6 caption says 2019; the data are 2018
- `HUM-04-p0002-x005`: false figure: 2 C warming per decade

## Quarantined links (17)

- `ENR-0b86a9d733` pull factor contributes_to G000047 (backlog-population): reviewer uncertain: Quarantined. p.218 describes pull toward suburbs, intra-urban relocation; the Migration link rests on the Lima table (p.16), not scan-verified here, and Migration (G000047) is the demographic concept. Link to Suburbanization already exists (HUM-03-p0040-xr01).
- `ENR-149fa6265f` walled village is_type_of clustered settlement (pilot-development-settlement): an endpoint is not admitted
- `ENR-1e90187572` Hinduism exemplifies Polytheism (backlog-culture): reviewer uncertain: Hinduism is not simply polytheistic, so it is a poor exemplar.
- `ENR-2ea023ea91` Industrial competition contributes_to Urbanization in LEDC (pilot-development-settlement): an endpoint is not admitted
- `ENR-3a6b81743f` G000047 contributes_to population growth (backlog-population): reviewer uncertain: Quarantined. The p.192 passage says rural-urban migration drives rapid URBAN population growth; migration moves people and does not raise total population, so the edge to a general 'population growth' node is imprecise. Retarget to an urban-population-growth / urbanization concept.
- `ENR-436cff6e86` peak land value intersection part_of Central business district (pilot-development-settlement): an endpoint is not admitted
- `ENR-476b3c0505` semi-nomadic herding is_type_of livestock raising (backlog-agriculture): reviewer uncertain: herding-subsistence: the textbook lists seminomadic herding as a type of SUBSISTENCE livestock raising. Retarget to subsistence livestock raising (TGP-dba7291eba) before admitting.
- `ENR-55e08fa092` Urbanization curve associated_with G000044 (pilot-development-settlement): change not applied: The textbook does relate the curve to economic development (p.192), but the endpoint Development (G000044) is a discipline-type node, so an association to it adds almost no information, and the claim 'explained in phases of development' is really about the country groups. Replace with an association to Development country groups (the curve is read by LLEDC/LEDC/NICs/MEDC phases, items p0014-x009 and p0015-x001), keeping the cross-branch link from Urban geography to Development. Cross-passage 0.35 relevance for the existing target; 'explanatory' overstated. / change not applied: Relevance 'explanatory' is overstated for a discipline-level endpoint (the self-review itself calls Development 'broad context'); retarget to Development country groups as in the flagged case. Cross-passage 0.35 for the current target.
- `ENR-6866fdfe20` threshold population part_of Central place theory (pilot-development-settlement): an endpoint is not admitted
- `ENR-89a886767f` Sport event tourism concept is_type_of sport tourism (backlog-tourism): reviewer uncertain: Type error: the staged node is an event-led urban development strategy, not a form of sport tourism. Relabel or split before linking.
- `ENR-a73a465617` G000052 contributes_to ecotourism (backlog-tourism): reviewer uncertain: Only support is HUM-04-p0002-x005, which carries an admitted false figure (2 C per decade, Fact Audit HUM-04-p0002-c01) and speaks of interest in ecotourism, not a causal contribution to it.
- `ENR-a943cc77fe` Animism occurs_in Insular Pacific oceanic culture area (backlog-culture): reviewer uncertain: The Pacific passage calls animism worship of gods (Fact Audit HUM-02-p0028-c01) and the Animism concept is held.
- `ENR-c68877f992` push factor contributes_to G000047 (backlog-population): reviewer uncertain: Quarantined. p.217 push factors are about leaving the CBD; the Migration link is not stated there. Link to central-city decline exists (HUM-03-p0039-xr01).
- `ENR-ea304edfeb` primitive herding is_type_of livestock raising (backlog-agriculture): reviewer uncertain: herding-subsistence: the textbook lists nomadic herding as a type of SUBSISTENCE livestock raising. Retarget to subsistence livestock raising (TGP-dba7291eba) before admitting.
- `HUM-01-p0082-xr02` Animism associated_with Traditional or tribal religion (backlog-culture): an endpoint is not admitted
- `HUM-02-p0007-xr01` religious cultural landscape associated_with Culture (backlog-culture): an endpoint is not admitted
- `HUM-02-p0012-xr01` Consumption exemplifies globalization (backlog-economic): reviewer uncertain: Endpoint Consumption is quarantined; keep the passage as evidence of cultural globalization.

## Quarantined concepts (17)

A concept held in one scope as a duplicate of an admitted one is not listed.

- `TGP-01da68b793` Traditional or tribal religion (backlog-culture): reviewer uncertain: Held with animism: its only claim runs onto the unchecked p83 text. / claim ENRC-HUM-01-p0082-x005 uncertain: Held: the passage continues onto p83 and that continuation is not scan-checked (animism definition).
- `TGP-0da9ab6adb` Consumption (backlog-economic): reviewer uncertain: Quarantined (consumption-evidence). Consumption is a real economic-geography concept, but its only evidence is one passage on global food and consumer culture, which evidences globalization of culture, not consumption itself. Index-only until a passage defines consumption; keep the item as globalization evidence.
- `TGP-12406d5286` Recreational business district (pilot-development-settlement): claim ENRC-HUM-03-p0063-x001 quotation does not match the scan
- `TGP-2a23105a99` peak land value intersection (pilot-development-settlement): reviewer uncertain: Two problems. (1) Type 'concept' is the fallback type; the node is a specific location (a point within the CBD core), which the entity definition ('kind of place') covers, so use entity. (2) English 'peak land value intersection' and Thai 'สี่แยกที่เข้าถึงได้สะดวกที่สุด' (most accessible intersection) are not the same thing; the scan (p.215) gives the Thai as the gloss of the English, and Fig 5.10 labels the CBD peak 'peak land value intersection'. The item has an admitted Fact Audit correction. The Thai label must be reconciled with the English (e.g. land-value wording, with the textbook phrase as an alias) before production. Marked uncertain because the exact Thai wording is unresolved. / claim ENRC-HUM-03-p0037-x004 quotation does not match the scan
- `TGP-50415177ca` Sea stack (backlog-other): reviewer uncertain: Quarantined. Sea stack is a real coastal landform but the Thai label โขดทะเล rests only on a matching exercise without answer key; confirm the Thai term against a reliable source, then place under coast/Geomorphology (coastal-landforms). / claim ENRC-HUM-03-p0076-x006 uncertain: Concept is real (sea stack, a coastal erosional landform); same exercise page, no answer key, Thai label not confirmable from the textbook.
- `TGP-592b01aa95` Sea arch (backlog-other): reviewer uncertain: Quarantined. Same as sea stack: concept fine, printed Thai term looks misprinted and the label โค้งทะเล is unconfirmed (coastal-landforms). / claim ENRC-HUM-03-p0076-x005 uncertain: Concept is real (sea arch, a coastal erosional landform) and the reader pass matched the exercise term, but the matching exercise has no answer key and prints ซุ้มหินทรายฝั่ง (likely a misprint of ชายฝั่ง). The Thai label cannot be confirmed from the textbook.
- `TGP-710eca7e25` Zionism (backlog-political): reviewer uncertain: Zionism is a political movement, not a bare 'concept'; the editorial case on its type is held and no scope owns the Zionism / Jewish dispersal cluster. Quarantined until the owner or ChatGPT decides the type and the owning scope.
- `TGP-75ac9d9205` Secularism (backlog-culture): reviewer uncertain: secularism-label: admit only after relabelling to 'Irreligion'.
- `TGP-80caa3b63f` Language family (backlog-culture): reviewer uncertain: language-family-evidence: the only item is about lingua francas. Remap to a Lingua franca concept or find language-family evidence.
- `TGP-99151ede3a` Animism (backlog-culture): reviewer uncertain: Animism held: definition not scan-checked. / claim ENRC-HUM-01-p0082-x006 uncertain: Held: the animism definition continues onto p83 and is not scan-checked.
- `TGP-b2350e6af5` Industrial competition (backlog-economic): reviewer uncertain: Quarantined (industrial-competition-link). The passage is one cause in a list of LEDC urbanization causes (cheap mass-produced imports displace local handicrafts). As a standalone node the label is misleading (economics uses it for rivalry among firms). Treat like its sibling Improved communications: index-only, carried as evidence of the pilot's LEDC urbanization causes.
- `TGP-b33888ae55` Culture (backlog-culture): reviewer uncertain: The only claim is about colonial influence in Africa and does not evidence the general concept Culture.
- `TGP-bcf294fca2` international organizations (backlog-political): reviewer uncertain: Entity fits and Thai is the textbook's term, but its only quote carries an unverified numeric fragment (see claim ENRC-HUM-02-p0063-x006) and the regional-groupings / international-organizations placement case is held. Quarantined. / claim ENRC-HUM-02-p0063-x006 uncertain: The quotation opens mid-sentence with a figure ('this continent imports about 2 in 3 of world imports') that the textbook's own map on the same page contradicts (Europe is 38% of world imports, $6.85 trillion). The gloss (EU membership gives bargaining power and free movement of labour) rests on the following sentence, but the printed fragment carries an unverified numeric statement, so the quote is not clean.
- `TGP-c1f4381e84` Classical theory (pilot-development-settlement): claim ENRC-HUM-02-p0087-x001 uncertain: Quote text matches the scan but ends on 'ในที่สุด', which on the page leads the omitted next clause, so the ending is borderline; also Smith and Millar are linked to the four-stage theory while Ferguson's link is weaker and 'economists' is loose.
- `TGP-cd2d1c3d59` threshold population (pilot-development-settlement): reviewer uncertain: Variable and placement fit; the Thai label 'ระดับทรงตัว' is exactly the textbook's term on p.200, but I could not verify it as a standard geography term (usual renderings of threshold population differ), so it is flagged uncertain for a Thai-term check.
- `TGP-d8ca561fda` environment (backlog-other): reviewer uncertain: Quarantined. One passage on sustainable fishing is thin evidence for a general 'environment' concept and it has no link. Recommend index-only until more passages support it (environment-evidence). / claim ENRC-HUM-02-p0049-x001 uncertain: Reader pass: population growth bears on sustainable fishing and environmental impact. Supports the gloss only for that use; one passage is thin evidence for a general 'environment' concept (environment-evidence).
- `TGP-e6e13d7ba2` walled village (pilot-development-settlement, backlog-other): claim ENRC-HUM-02-p0002-x001 uncertain: Quote matches item 4) on the scan and the walled-village definition is sound, but I could not independently verify the specific Tigris-Euphrates steppe-attack example, so it is quarantined. / reviewer uncertain: Quarantined here as a duplicate: walled village is already quarantined in the pilot (steppe-attack example unverified). / claim ENRC-HUM-02-p0002-x001 uncertain: Same as the pilot quarantine: the walled-village definition is sound but the specific Tigris-Euphrates steppe-attack example is not independently verified.

## Shared labels or aliases (check for duplicates)

- none

## Open decisions

- Node type for religions, activities and practices (currently `concept` or `phenomenon`), and the ontology placements.
- Owner of Zionism / Jewish dispersal.
- Retargets proposed but not applied: migration to urban growth; two herding links to subsistence livestock raising.
- Relabel proposed but not applied: the sport event node (an urban development strategy).
- Corrected wording is attached to each affected concept as `corrections`; the claim text itself stays on the workspace.
