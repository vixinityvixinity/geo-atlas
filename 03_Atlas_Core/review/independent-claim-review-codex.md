# TGeo Atlas independent scientific review

Completed December 12, 2026. This review covers the 679 claims and 150 separate scientific findings in the 569-concept snapshot pinned to PR #58 commit `e6c99deec4cc077d5cf3c49cdf6673b3b950f1e0`. The claims attach directly to 136 registry subject IDs, in part because broad concepts carry claims about more specific topics. [PR #58](https://github.com/vixinityvixinity/geo-atlas/pull/58) · [Pinned snapshot](https://github.com/vixinityvixinity/geo-atlas/tree/e6c99deec4cc077d5cf3c49cdf6673b3b950f1e0) · [Issue #57 and preliminary methodology](https://github.com/vixinityvixinity/geo-atlas/issues/57#issuecomment-7644226394)

| Reviewed set | Coverage | Supported | Corrected | Wrong | Unsure |
|---|---:|---:|---:|---:|---:|
| Claims | 679 / 679 | 384 | 163 | 8 | 124 |
| Scientific findings | 150 / 150 | 140 | 2 | 0 | 8 |
| PR #58 evidence claims, included above | 156 / 156 | 28 | 12 | 4 | 112 |

For a claim, **supported** means the scientific assertion is defensible as interpreted in the explanation. **Corrected** indicates that precision, scope or wording needs a substantive change. **Wrong** indicates a materially false central assertion or date. **Unsure** identifies a question for which essential evidence or context was unavailable. For a scientific finding, the verdict evaluates the existing finding text. In either set, the record's scope indicates when the claim also concerns the contents of a particular source page.

The canonical Windows workspace and textbook scans were inaccessible. Every record has scan status `not_inspected`. The [machine-readable results](independent-claim-review-codex.json) contain a verdict, original statement hash, explanation, references where needed and replacement wording where applicable for every record. They also contain locators for unresolved and scan-dependent material. The source registry contains 408 distinct reference URLs. Production datasets and permanent identifiers are outside the review changes.

## Materially wrong claims

| Claim | Independent finding |
|---|---|
| C000092 · Desertification | Land degradation in drylands is the defining process. Expansion of existing deserts is a different concept. [UNCCD](https://www.unccd.int/unccd-faq) |
| C000119 · Proto-Earth | Gravitational accretion built the early Earth. Heating followed and accompanied growth. [NASA](https://science.nasa.gov/earth/facts/) |
| C000135 · Agenda 21 | The action plan was adopted at the 1992 Rio Earth Summit. The stated 1991–1999 interval is unsupported. [UN DESA](https://sdgs.un.org/publications/agenda21) |
| C000234 · Dumping at sea | The claim presents historical disposal practices as generally current. International agreements and national rules restrict ocean dumping. [IMO](https://www.imo.org/en/mediacentre/meetingsummaries/pages/lclp-default.aspx) · [US EPA](https://www.epa.gov/laws-regulations/summary-marine-protection-research-and-sanctuaries-act) |
| C000590 · Axial tilt | The approximately 23.4° tilt is measured from the normal to Earth's orbital plane. Geographic north is defined by Earth's rotation axis. [NASA](https://science.nasa.gov/earth/facts/) |
| C000596 · Tarlay earthquake | The earthquake occurred on 24 March 2011 local time. USGS reports Mw 6.9, and UN-Habitat reports 6.8. [USGS](https://earthquake.usgs.gov/earthquakes/eventpage/usp000hyfx) · [UN-Habitat](https://unhabitatmyanmar.org/wp-content/uploads/2015/03/Shelter-Assessment-Shan-State-Earthquake-Affected-Areas.pdf#page=8) |
| C000597 · Mae Lao earthquake | The catalogued event occurred on 5 May 2014. The specific ground deformation example requires its photograph or field locator. [USGS](https://earthquake.usgs.gov/earthquakes/eventpage/usb000qack) |
| C000629 · Typhoon Haiyan | Haiyan hit the central Philippines on 8 November 2013 local time. Wind speeds, surge heights and early casualty counts each need the relevant agency, site or report date. [NOAA-hosted State of the Climate report](https://repository.library.noaa.gov/view/noaa/17468/noaa_17468_DS1.pdf#page=129) |

## Recurring errors and unresolved cases

| Pattern | Representative records |
|---|---|
| Fixed thresholds or classifications applied outside their conventions | C000487, C000505, C000509 and C000511 compress Köppen–Geiger rules. C000297 and C000560 omit USDA soil diagnostic criteria. [Köppen–Geiger Table 1](https://www.nature.com/articles/s41597-023-02549-6) · [USDA Keys to Soil Taxonomy](https://www.nrcs.usda.gov/sites/default/files/2022-09/Keys-to-Soil-Taxonomy.pdf) |
| Simplified mechanisms or overbroad causal assertions | C000634 treats loess as desert sand dust. C000391 attributes breaking to elliptical particle orbits. C000458 emphasizes ash where stratospheric sulfate dominates sustained volcanic cooling. [USGS eolian sediments](https://www.usgs.gov/publications/eolian-sediments-0) · [NPS coastal processes](https://home.nps.gov/articles/coastal-processes-erosion.htm) · [USGS volcanoes and climate](https://www.usgs.gov/programs/VHP/volcanoes-can-affect-climate) |
| Measures and units confused with the phenomenon measured | C000344 needs the COD oxygen equivalent and scope. C000472 needs rupture area, slip and rigidity for moment magnitude. C000123 describes personal literacy rather than a rate. [EPA COD method](https://www.epa.gov/sites/default/files/2015-08/documents/method_410-3_1978.pdf#page=2) · [USGS earthquake magnitude](https://www.usgs.gov/programs/earthquake-hazards/earthquake-magnitude-energy-release-and-shaking-intensity) · [UNESCO literacy rate](https://databrowser.uis.unesco.org/resources/glossary/2245) |
| Figure and caption claims require the source | C000622, C000631, C000645 and C000725 assert specific table cells, imagery, map classes or symbols. The general concepts can be checked independently. The visual contents remain unresolved. |

Of the 124 unsure claims, 116 are primarily scan-dependent and seven combine independently checkable science with missing visual or source context. The remaining claim, C000678, provides tsunami occurrence percentages without a dated catalog, a denominator or unambiguous regional categories. All eight unsure scientific findings also need source material, including the icon grid in HUM-02-p0102-c02 and the legend and plotted data checks in HUM-03-p0008-c02. The JSON supplies record-level issues and source-page locators. C000647 illustrates a partial external match: CIRES documents the Greenland station network, while the claimed temperature change, time window and meaning of the depicted area are unresolved. [CIRES annual report](https://cires.colorado.edu/api/files/sites/default/files/2022-10/CIRES_Annual_Report_FY08.pdf#page=53)

## Pilot and triage

The deterministic pilot covered 54 claims and all six new reference-work findings. The allocation among the 54 claims was 18 evidence records, 12 claims chosen for concept connectivity, 12 additional high-risk claims, six medium-risk controls and six low-risk controls. Topic diversity broke ties within strata. Connectivity used typed relationship degree and claim count as available proxies.

The pilot produced 37 supported verdicts, 13 corrections, two materially wrong claims and eight unsure verdicts. The initial high-risk tier captured both wrong claims and eight of the 13 corrections, including the atmospheric reference finding. Two initially low-risk records needed corrections, and one medium-risk figure description needed the scan. Written-out counts, implicit mechanisms, abbreviations for figure captions and formal climate class codes were added to the rules for the remaining queue. Scientific review could also promote any individual record whose risk warranted it.

Triage verified the raw Git blob hashes for the pinned inputs. It grouped statements by primary topic and concept and checked duplicates by NFC-normalized, whitespace-normalized statement plus subject and related ID, with separate namespaces for claims and findings. All 679 claim groups and 150 finding groups were unique on that definition. Similar statements could share source research. Each retained its original ID and an exact SHA-256 hash of the original UTF-8 statement. The adjusted automated claim queue was 98 low, 263 medium and 318 high; the final review applied high-risk treatment to 332 claims.

## Usage and reproduction

| Measure | Result |
|---|---|
| Measured coverage | 829 judgments in 17 checkpoint batches |
| Exact ChatGPT token telemetry | Unavailable |
| Pilot planning estimate | 30,300–90,200 tokens |
| Full claim-set planning estimate from adjusted triage | 329,950–977,300 tokens for the 679 claims |

These are planning ranges from issue #57 applied to the selected groups, using 100–250 tokens for low risk, 250–600 for medium and 800–2,500 for high. The estimates exclude variable model reasoning and tool overhead. The full claim estimate also excludes the findings. Source reuse and batching reduce repetition, so these ranges do not measure consumption.

Run the review script with the PR #58 snapshot in a separate checkout with the original Git line endings. The review branch is based on `main`, so its own Core directory is a different snapshot.

```bash
git fetch origin refs/pull/58/head
git -c core.autocrlf=false worktree add --detach ../tgeo-review-input e6c99deec4cc077d5cf3c49cdf6673b3b950f1e0
python -B 08_Tools/review/independent_claim_review.py --data ../tgeo-review-input/03_Atlas_Core/data stats
python -B 08_Tools/review/independent_claim_review.py --data ../tgeo-review-input/03_Atlas_Core/data queue --limit 25
python -B 08_Tools/review/independent_claim_review.py --data ../tgeo-review-input/03_Atlas_Core/data export --require-complete
```

The queue skips existing judgments. The [checkpoints](checkpoints) bind judgments to the pinned snapshot, representative ID group and statement hashes. Export validates unique coverage, reference membership and source requirements for high-risk supported records and all corrections or rejections. An unsure judgment records the missing evidence rather than inheriting the earlier verdict.
