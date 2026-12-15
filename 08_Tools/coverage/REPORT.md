# Coverage gap audit: iGeo syllabus against Core

Core commit `b7046d56`, 571 concepts. Sources: the official [test guidelines](https://geoolympiad.org/wp-content/uploads/2025/04/Test-Guidelines-revised-2025.pdf) and 14 written-test papers (2012-2026) from geoolympiad.org.

Topics were listed and matched by model calls, not by a human or an independent scientific review. Textbook hits are exact Thai-term searches of unverified OCR text, so they can miss pages.

**Weight:** 2 if listed in guidelines + 1 per paper 2021-2026, 0.5 per earlier paper.

## Counts

| Theme | Covered | Thin | Missing |
|---|---|---|---|
| climate and climate change | 7 | 17 | 36 |
| hazards and hazard management | 8 | 6 | 20 |
| resources and resource management | 1 | 5 | 29 |
| environmental geography and sustainable development | 1 | 4 | 19 |
| landforms, landscapes and land use | 7 | 9 | 38 |
| agricultural geography and food problems | 2 | 3 | 11 |
| population and population change | 2 | 1 | 16 |
| economic geography and globalization | 0 | 1 | 20 |
| development geography and spatial inequality | 0 | 1 | 10 |
| urban geography, urban renewal and urban planning | 1 | 5 | 14 |
| tourism and tourism management | 0 | 1 | 9 |
| cultural geography and regional identities | 0 | 0 | 6 |
| **All topics** | 29 | 53 | 228 |

## Ranked gaps (top 60; all in coverage.json)

| # | Topic | Theme | Weight | Papers | Status | Textbook |
|---|---|---|---|---|---|---|
| 1 | Global warming | climate and climate change | 7.5 | 10 | thin, G000052 has no description | 5 read pages mention it |
| 2 | Sustainable development | environmental geography and sustainable development | 7.0 | 10 | thin, G000053 has no claims | 5 read pages mention it |
| 3 | Deforestation | resources and resource management | 6.0 | 8 | missing | 1 read pages mention it |
| 4 | Land degradation | resources and resource management | 6.0 | 8 | missing, nearest G000674 Soil degradation | not found |
| 5 | Tourist carrying capacity | tourism and tourism management | 5.5 | 7 | missing | not found |
| 6 | Greenhouse effect | climate and climate change | 5.0 | 6 | missing | 4 read pages mention it |
| 7 | Mass tourism | tourism and tourism management | 5.0 | 6 | thin, G000399 has no description or claims | 2 read pages mention it |
| 8 | Renewable energy | resources and resource management | 5.0 | 7 | thin, G000497 has no description | 13 read pages mention it |
| 9 | Albedo | climate and climate change | 4.5 | 6 | missing, nearest G000728 Surface reflection | 3 read pages mention it |
| 10 | Drainage basin | resources and resource management | 4.5 | 6 | missing, nearest G000030 Hydrology | 4 read pages mention it |
| 11 | Ecosystem services | environmental geography and sustainable development | 4.5 | 6 | missing | not found |
| 12 | Ice-albedo feedback | climate and climate change | 4.5 | 6 | missing | not found |
| 13 | Urban sustainability | urban geography, urban renewal and urban planning | 4.5 | 5 | missing, nearest G000042 Urban geography | not found |
| 14 | Desertification | environmental geography and sustainable development | 4.0 | 5 | thin, G000326 has no claims | 3 read pages mention it |
| 15 | Globalisation | economic geography and globalization | 4.0 | 6 | missing | 21 read pages mention it |
| 16 | Irrigation | agricultural geography and food problems | 4.0 | 5 | missing | 5 read pages mention it |
| 17 | Sustainable transport | environmental geography and sustainable development | 4.0 | 5 | missing, nearest G000053 Sustainability | not found |
| 18 | Transboundary water resources | resources and resource management | 4.0 | 5 | missing | not found |
| 19 | Urban planning | urban geography, urban renewal and urban planning | 4.0 | 5 | thin, G000660 has no claims | 4 read pages mention it |
| 20 | Aridity index | climate and climate change | 3.5 | 4 | missing, nearest G000668 Climate classification | not found |
| 21 | Climate-smart agriculture | agricultural geography and food problems | 3.5 | 4 | missing, nearest G000045 Agricultural geography | not found |
| 22 | Coastal deposition | landforms, landscapes and land use | 3.5 | 5 | missing, nearest G000598 Marine depositional landform | not found |
| 23 | Coastal erosion | landforms, landscapes and land use | 3.5 | 5 | thin, G000651 has no description or claims | 2 read pages mention it |
| 24 | Environmental impact of transport | environmental geography and sustainable development | 3.5 | 4 | missing, nearest G000484 Environmental problem | not found |
| 25 | Fossil fuel | resources and resource management | 3.5 | 4 | missing, nearest G000730 Crude oil | 8 read pages mention it |
| 26 | Hydroelectric power | resources and resource management | 3.5 | 4 | missing, nearest G000497 Renewable energy | not found |
| 27 | River erosion and deposition | landforms, landscapes and land use | 3.5 | 5 | missing, nearest G000626 Stream erosion | not found |
| 28 | Socio-economic impacts of development | development geography and spatial inequality | 3.5 | 5 | missing, nearest G000044 Development | not found |
| 29 | Soil salinization | resources and resource management | 3.5 | 4 | missing, nearest G000674 Soil degradation | not found |
| 30 | Undernourishment | agricultural geography and food problems | 3.5 | 4 | missing, nearest G000495 Malnutrition | not found |
| 31 | Climate change adaptation | climate and climate change | 3.0 | 4 | missing, nearest G000052 Climate change | not found |
| 32 | Climate classification | climate and climate change | 3.0 | 4 | thin, G000668 has no claims | 4 read pages mention it |
| 33 | Climatograph | climate and climate change | 3.0 | 5 | missing | not found |
| 34 | Disaster risk reduction | hazards and hazard management | 3.0 | 5 | missing, nearest G000485 Disaster management | not found |
| 35 | Ecotourism | tourism and tourism management | 3.0 | 4 | missing | 3 read pages mention it |
| 36 | Global atmospheric circulation | climate and climate change | 3.0 | 4 | missing, nearest G000693 Pressure belt | not found |
| 37 | Green infrastructure | urban geography, urban renewal and urban planning | 3.0 | 3 | missing, nearest G000660 Urban planning | not found |
| 38 | Greenhouse gas | climate and climate change | 3.0 | 3 | missing, nearest G000052 Climate change | 11 read pages mention it |
| 39 | Impervious surface | urban geography, urban renewal and urban planning | 3.0 | 3 | missing, nearest G000573 infiltration | not found |
| 40 | International trade | economic geography and globalization | 3.0 | 4 | missing | 12 read pages mention it |
| 41 | Longshore drift | landforms, landscapes and land use | 3.0 | 4 | missing | not found |
| 42 | Natural hazard | hazards and hazard management | 3.0 | 5 | thin, G000318 has no claims | 29 read pages mention it |
| 43 | Polar climate | climate and climate change | 3.0 | 4 | thin, G000594 has no claims | 1 read pages mention it |
| 44 | Prevailing winds | climate and climate change | 3.0 | 4 | missing, nearest G000003 Wind | 1 read pages mention it |
| 45 | Water security | resources and resource management | 3.0 | 4 | missing | not found |
| 46 | Water-sensitive urban design | urban geography, urban renewal and urban planning | 3.0 | 3 | missing, nearest G000660 Urban planning | not found |
| 47 | Wildfire | hazards and hazard management | 3.0 | 3 | missing, nearest G000318 Hazard | 9 read pages mention it |
| 48 | Coral reef | environmental geography and sustainable development | 2.5 | 3 | missing | unread: TECH-02-p0046 |
| 49 | Energy conservation | resources and resource management | 2.5 | 3 | missing | 1 read pages mention it |
| 50 | Energy security | resources and resource management | 2.5 | 3 | thin, G000315 has no claims | 1 read pages mention it |
| 51 | Evapotranspiration | climate and climate change | 2.5 | 3 | thin, G000764 has no claims | 1 read pages mention it |
| 52 | Fluvial transport | landforms, landscapes and land use | 2.5 | 4 | missing | not found |
| 53 | Freight transport | economic geography and globalization | 2.5 | 3 | missing | 4 read pages mention it |
| 54 | Groundwater | resources and resource management | 2.5 | 3 | thin, G000563 has no claims | unread: TECH-02-p0077 |
| 55 | Intensive and extensive farming | agricultural geography and food problems | 2.5 | 3 | missing | not found |
| 56 | Least developed countries | development geography and spatial inequality | 2.5 | 3 | missing, nearest G000044 Development | 2 read pages mention it |
| 57 | Meander | landforms, landscapes and land use | 2.5 | 3 | missing | not found |
| 58 | Overgrazing | agricultural geography and food problems | 2.5 | 3 | missing | not found |
| 59 | Population growth | population and population change | 2.5 | 4 | missing, nearest G000039 Population | 7 read pages mention it |
| 60 | Positive feedback | climate and climate change | 2.5 | 3 | missing, nearest G000071 System | not found |

## Unread textbook pages

755 of 826 pages have been read by an extraction run; 71 have not. Ranges mentioning a gap topic:

Of 281 gap topics, 9 have their Thai term on an unread page, 88 only on already-read pages, and 184 were not found by this search.

| Volume | PDF pages | Headings | Gap topics mentioned |
|---|---|---|---|
| TECH-02 | 52-81 | บทที่ 6
งานภาคสนาม; 3.1.1 การกำหนดขนาดตัวอย่าง (รลทple รize) บ่อยครั้งที่ผูวิจัยมักจะถา; 3.1.2
ที่สำคัญ 2 ประการ คือ | Atmospheric pressure, Groundwater, Lake, Land use |
| TECH-02 | 34-50 | บทที่ 5
ระบบกำหนดตำแหน่งบนโลก; 2.1 ส่วนอวกาศ; 6.2 โครงการวิจัยในรัฐมอนแทนา (Moทtลทล) สหรัฐอเมริกา บันทึกตำแหน่ง | Coral reef, Epidemic, Infectious disease |
| TECH-02 | 83-106 | 7.1 สรุปผลการศึกษา (summary of the main findings); บทที่ 7
เทคนิคการวิเคราะห์ข้อมูล; 1.1 ฮิสโตแกรม รูปหลายเหลี่ยมของความถี่ และความถี่สะสม (histoฐrams | Megacity, Population pyramid |

## Cost

$0.421 of the $2.00 cap (claude-haiku-5-5 $0.123, claude-sonnet-5-5 $0.298).
