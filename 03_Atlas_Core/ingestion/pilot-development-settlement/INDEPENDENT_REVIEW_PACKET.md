# Independent review packet: pilot-development-settlement

Everything here was accepted or drafted by Claude acting as lead, as provisional self-review. Production ingestion admits none of it until an independent reviewer (ChatGPT or the owner) decides it. Nothing was written to Core, no permanent ID was allocated (reserved numbers are shown for reference) and the snapshot was not activated.

Decisions to give: 54 claims, 8 flagged cases, 57 further nodes, 45 relationship strength judgments. Answer in `review-decisions-template.json` (same ids); `ingest_plan.py check-review` verifies it is complete.

**Public copy.** Source quotations and scan images are not in the repository. The full packet (`REVIEW_PACKET.md` with quotes, transcripts and scan images) is in the project files and on the workspace under `controller-runs/ingestion-claims-pilot/review-packet/`.

## 1. Draft evidence claims (54)

One textbook claim per new concept. Question for each: does the quotation match the scan, does the statement say what the textbook says, and what is the scientific verdict (approved, corrected or rejected)? A claim whose item has an admitted Fact Audit correction cannot be approved as is.

### ENRC-HUM-01-p0090-x001

- Concept: clustered settlement / การตั้งถิ่นฐานแบบรวมกลุ่ม (TGP-9694924b8e, reserved G000105, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `d67dde848c036cb4`
- Textbook gloss: One of the two main forms of rural settlement; its villages take five forms, shown in Fig 2.14.
- Source: HUM-V01 PDF p.90, printed p.72; locator 5.2.1, rural settlement paragraph

### ENRC-HUM-01-p0090-x002

- Concept: dispersed settlement / การตั้งถิ่นฐานแบบกระจาย (TGP-a9b3931f65, reserved G000106, type phenomenon)
- Subject (nearest Core concept): G000038; claim sha256 `a15e8444ce7c3da1`
- Textbook gloss: The second of the two main forms of rural settlement, set against cluster settlement.
- Source: HUM-V01 PDF p.90, printed p.72; locator 5.2.1, rural settlement paragraph

### ENRC-HUM-01-p0090-x004

- Concept: linear village / หมู่บ้านแนวยาว (TGP-591e092525, reserved G000093, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `1c44eab14b69414e`
- Textbook gloss: Houses stand in a continuous row along a road or stream, with farmland behind the village; shown in Fig 2.14(a) and Fig 2.15.
- Source: HUM-V01 PDF p.90, printed p.72; locator item 1) under the cluster settlement heading

### ENRC-HUM-02-p0001-x001

- Concept: irregular cluster village / หมู่บ้านรวมกลุ่มไม่เป็นระเบียบ (TGP-c25073f7ee, reserved G000113, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `38f91fc2a6f76683`
- Textbook gloss: Houses grouped irregularly with no fixed pattern, with cropland or grazing land around the village.
- Source: HUM-V02 PDF p.1, printed p.73; locator merged OCR lines HUM-02-p0001 2,5

### ENRC-HUM-02-p0001-x003

- Concept: round village / หมู่บ้านรูปวงกลม (TGP-8191b11a49, reserved G000098, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `a5817db09d5a972f`
- Textbook gloss: Houses ring an open central space used as public space or church site; in East Africa often a communal cattle pen.
- Source: HUM-V02 PDF p.1, printed p.73; locator merged OCR lines HUM-02-p0001 13,14,15

### ENRC-HUM-02-p0002-x001

- Concept: walled village / หมู่บ้านที่มีกำแพงล้อมรอบ (TGP-e6e13d7ba2, reserved G000125, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `b6790374d460ec86`
- Textbook gloss: Fort-like village enclosed by walls against intrusion by other groups, such as Tigris-Euphrates villages defending against steppe peoples.
- Source: HUM-V02 PDF p.2, printed p.74; locator merged OCR lines HUM-02-p0002 1,2,3

### ENRC-HUM-02-p0002-x003

- Concept: grid village / หมู่บ้านผังตารางกริด (TGP-c0f28a2ba5, reserved G000111, type entity)
- Subject (nearest Core concept): G000038; claim sha256 `9c8e2c9f108df6e9`
- Textbook gloss: Streets cross in a grid with houses lined along them; described as a modern 20th-century village form.
- Source: HUM-V02 PDF p.2, printed p.74; locator merged OCR lines HUM-02-p0002 7,8,9
- Flags: needs_correction_verdict
- Editorial status: source record only; Fact Audit admitted a correction, so the verdict must be `corrected` with a finding.

### ENRC-HUM-02-p0055-x003

- Concept: Urban growth / การเติบโตของเมือง (TGP-11e76aa4b6, reserved G000080, type process)
- Subject (nearest Core concept): G000042; claim sha256 `ad48dc801aedb338`
- Textbook gloss: New kinds of town arose, such as mining towns, heavy industry and energy centres and transport nodes; industrial cities grew fast through markets, investment, trade links and utilities
- Source: HUM-V02 PDF p.55, printed p.127; locator merged OCR lines HUM-02-p0055 7,8,9,10

### ENRC-HUM-02-p0056-x003

- Concept: Central place theory / ทฤษฎีแหล่งกลาง (TGP-bdff6599e5, reserved G000110, type theory)
- Subject (nearest Core concept): G000042; claim sha256 `66eee301418d0150`
- Textbook gloss: Christaller 1933 explains most profitable trade and service locations; a central place is a market centre drawing surrounding people.
- Source: HUM-V02 PDF p.56, printed p.128; locator merged OCR lines HUM-02-p0056 15,16,17,18,19

### ENRC-HUM-02-p0086-x003

- Concept: Development country groups / กลุ่มประเทศตามระดับการพัฒนา (TGP-475c73c8fd, reserved G000091, type classification)
- Subject (nearest Core concept): G000044; claim sha256 `aaba3da5b30eeb99`
- Textbook gloss: Late 1940s-1950s concept with terms like developed, underdeveloped, backward, developing; Western aid programmes began.
- Source: HUM-V02 PDF p.86, printed p.158; locator merged OCR lines HUM-02-p0086 21,22,23,24,25,26

### ENRC-HUM-02-p0087-x001

- Concept: Classical theory / กลุ่มทฤษฎีคลาสสิก (TGP-c1f4381e84, reserved G000112, type theory)
- Subject (nearest Core concept): G000044; claim sha256 `f25898397da216cd`
- Textbook gloss: Late-18th-century economists (Smith, Ferguson, Millar): society moves from hunting-gathering to pastoralism, settled agriculture, then commerce.
- Source: HUM-V02 PDF p.87, printed p.159; locator merged OCR lines HUM-02-p0087 2,3,4,5,6,7,8,9,10

### ENRC-HUM-02-p0087-x003

- Concept: Modernization theory / ทฤษฎีการทำให้ทันสมัย (TGP-cebfb80f23, reserved G000118, type theory)
- Subject (nearest Core concept): G000044; claim sha256 `e3934c4b8427e4cd`
- Textbook gloss: Backward societies follow developed countries via industrialization and mechanization; it failed in many countries due to differing conditions.
- Source: HUM-V02 PDF p.87, printed p.159; locator merged OCR lines HUM-02-p0087 34,35,36,37,38,39,40,41,42,43,44

### ENRC-HUM-02-p0088-x002

- Concept: Theory of imperialism / ทฤษฎีจักรวรรดินิยม (TGP-e1a16ae57e, reserved G000122, type theory)
- Subject (nearest Core concept): G000044; claim sha256 `6505bb98dd05ffb4`
- Textbook gloss: Marxist-derived: capitalism survives by colonizing other countries as markets, raw materials and labour sources.
- Source: HUM-V02 PDF p.88, printed p.160; locator merged OCR lines HUM-02-p0088 14,15,16,17,18,19

### ENRC-HUM-02-p0089-x008

- Concept: Dependency theory / ทฤษฎีพึ่งพิง (TGP-641966a7c8, reserved G000094, type theory)
- Subject (nearest Core concept): G000044; claim sha256 `95b2b5f0cf340894`
- Textbook gloss: Economic and social development or underdevelopment in developing countries is set by external domination by more powerful countries through exchange relations
- Source: HUM-V02 PDF p.89, printed p.161; locator merged OCR lines HUM-02-p0089 20,21,22,23,24

### ENRC-HUM-02-p0089-x010

- Concept: North-South model / ตัวแบบการพัฒนาเหนือ-ใต้ (TGP-d592d1ea93, reserved G000120, type model)
- Subject (nearest Core concept): G000044; claim sha256 `d1141575d87d0d76`
- Textbook gloss: Explains trade relations between developed Northern-hemisphere countries and developing Southern-hemisphere countries
- Source: HUM-V02 PDF p.89, printed p.161; locator merged OCR lines HUM-02-p0089 24,25,26,27,28

### ENRC-HUM-02-p0090-x003

- Concept: Core-periphery model / ตัวแบบการพัฒนาพื้นที่แกนและชายขอบ (TGP-b31415d495, reserved G000108, type model)
- Subject (nearest Core concept): G000044; claim sha256 `4904558d118e847d`
- Textbook gloss: Under dependency theory, a core of high development becomes the economic centre; the less developed periphery supplies raw materials and labour and buys core goods
- Source: HUM-V02 PDF p.90, printed p.162; locator merged OCR lines HUM-02-p0090 21,22,23,24,25,26,27

### ENRC-HUM-02-p0091-x003

- Concept: Spatial inequality / ความเหลื่อมล้ำเชิงพื้นที่ (TGP-727d475c77, reserved G000095, type phenomenon)
- Subject (nearest Core concept): G000044; claim sha256 `8484c971c0b183b9`
- Textbook gloss: Between core and periphery countries it grows over time
- Source: HUM-V02 PDF p.91, printed p.163; locator merged OCR lines HUM-02-p0091 18,19

### ENRC-HUM-02-p0092-x002

- Concept: Theory of satisfaction of basic needs / ทฤษฎีความพึงพอใจในความต้องการพื้นฐาน (TGP-95753ffb02, reserved G000104, type theory)
- Subject (nearest Core concept): G000044; claim sha256 `10eb89d76ceb4a1e`
- Textbook gloss: Stresses basic human needs: food, health, housing, education, work, social security and rights such as participation in decisions
- Source: HUM-V02 PDF p.92, printed p.164; locator merged OCR lines HUM-02-p0092 10,12,13,14

### ENRC-HUM-02-p0092-x004

- Concept: Sustainable development / การพัฒนาอย่างยั่งยืน (TGP-f5d1d76f94, reserved G000128, type concept)
- Subject (nearest Core concept): G000044; claim sha256 `9b55e396dab237e8`
- Textbook gloss: Basic needs theory is the source of the sustainable development concept
- Source: HUM-V02 PDF p.92, printed p.164; locator merged OCR lines HUM-02-p0092 19,21

### ENRC-HUM-02-p0094-x001

- Concept: Measuring development / การวัดระดับการพัฒนา (TGP-2e35f5dd1a, reserved G000088, type technique)
- Subject (nearest Core concept): G000044; claim sha256 `aefa233c7e227791`
- Textbook gloss: Geographers and development scholars study indicators, economic and social, to understand development levels of areas, regions and countries
- Source: HUM-V02 PDF p.94, printed p.166; locator merged OCR lines HUM-02-p0094 2,3,4,6

### ENRC-HUM-03-p0011-x006

- Concept: Megacity / เมกะซิตี (TGP-874d8819c3, reserved G000101, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `9dbe98ac60179dc5`
- Textbook gloss: Source defines megacity as a city with more than 10 million inhabitants
- Source: HUM-V03 PDF p.11, printed p.189; locator merged OCR lines HUM-03-p0011 32,33; HUM-03-p0012 1,2,3 (continuation page, scan checked)

### ENRC-HUM-03-p0013-x003

- Concept: Four-stage urban development in MEDC / ลำดับพัฒนาการเมืองใน MEDC (TGP-ac5d9baada, reserved G000107, type model)
- Subject (nearest Core concept): G000042; claim sha256 `8d8b426b1cd75055`
- Textbook gloss: Source says MEDC cities pass through four stages of development and change (Pacione 2009)
- Source: HUM-V03 PDF p.13, printed p.191; locator merged OCR lines HUM-03-p0013 28,29,30,31

### ENRC-HUM-03-p0013-x004

- Concept: Urbanization / การกลายเป็นเมือง (TGP-7cd7b54e30, reserved G000097, type process)
- Subject (nearest Core concept): G000042; claim sha256 `1a5322b34bcd1e2e`
- Textbook gloss: Urban population rises as society shifts from farming to industry; rural labour drawn to factories in city centre
- Source: HUM-V03 PDF p.13, printed p.191; locator merged OCR lines HUM-03-p0013 32,33,34,35,36,37

### ENRC-HUM-03-p0013-x005

- Concept: Suburbanization / การเติบโตของเขตชานเมือง (TGP-2161b50558, reserved G000083, type process)
- Subject (nearest Core concept): G000042; claim sha256 `591789e27894d404`
- Textbook gloss: Arises from crowded inner cities plus mass transit such as trams and trains, causing rapid suburb expansion
- Source: HUM-V03 PDF p.13, printed p.191; locator merged OCR lines HUM-03-p0013 38,39,40

### ENRC-HUM-03-p0014-x001

- Concept: Counterurbanization / การถ่วงความเป็นเมือง (TGP-e440f6c30a, reserved G000123, type process)
- Subject (nearest Core concept): G000042; claim sha256 `bcce0e40e21f3e18`
- Textbook gloss: Population leaves the city for suburbs or countryside, making urban-rural boundaries hard to draw; also called disurbanization
- Source: HUM-V03 PDF p.14, printed p.192; locator merged OCR lines HUM-03-p0014 3,4,5,6,7
- Reader flagged an uncertain reading; see the full packet.

### ENRC-HUM-03-p0014-x002

- Concept: Re-urbanization / การกลับเข้าสู่เมือง (TGP-89cb60ac84, reserved G000102, type process)
- Subject (nearest Core concept): G000042; claim sha256 `b0b3ce6d21734252`
- Textbook gloss: Government urban renewal policies cause people to move back into the city
- Source: HUM-V03 PDF p.14, printed p.192; locator merged OCR lines HUM-03-p0014 9,10

### ENRC-HUM-03-p0014-x003

- Concept: Urbanization in LEDC / การทำให้เป็นเมืองใน LEDC (TGP-12da9fee93, reserved G000082, type process)
- Subject (nearest Core concept): G000042; claim sha256 `75fe8e46c96222ef`
- Textbook gloss: LEDC urban population grows by sudden leaps, unlike gradual MEDC development, from several main factors
- Source: HUM-V03 PDF p.14, printed p.192; locator merged OCR lines HUM-03-p0014 11,12,13

### ENRC-HUM-03-p0014-x008

- Concept: Urbanization curve / เส้นโค้งการทำให้เป็นเมือง (TGP-ed4b9240da, reserved G000126, type model)
- Subject (nearest Core concept): G000042; claim sha256 `5916d65f275b9623`
- Textbook gloss: S-shaped curve relating level of urbanization (y) to economic development level (x)
- Source: HUM-V03 PDF p.14, printed p.192; locator merged OCR lines HUM-03-p0014 34,35,36,37

### ENRC-HUM-03-p0015-x002

- Concept: Newly industrialized countries / ประเทศอุตสาหกรรมใหม่ (TGP-dd9d35bf66, reserved G000121, type entity)
- Subject (nearest Core concept): G000044; claim sha256 `05e9a2af71be95d8`
- Textbook gloss: Some LEDCs whose economic structure is changing toward industrial country status
- Source: HUM-V03 PDF p.15, printed p.193; locator merged OCR lines HUM-03-p0015 47,48,49

### ENRC-HUM-03-p0017-x002

- Concept: resort town / เมืองพักตากอากาศ (TGP-0a9eb91b2a, reserved G000079, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `5176817f18758152`
- Textbook gloss: Resort towns lie by the sea or in scenic or historic areas, with hotels and recreation
- Source: HUM-V03 PDF p.17, printed p.195; locator merged OCR lines HUM-03-p0017 13,14,15

### ENRC-HUM-03-p0017-x003

- Concept: port town / เมืองท่า (TGP-fabb6ec2d2, reserved G000131, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `e4f562333acbe9db`
- Textbook gloss: Port towns sit in deep bays or river mouths on flat land for buildings and warehouses, and may be near industry
- Source: HUM-V03 PDF p.17, printed p.195; locator merged OCR lines HUM-03-p0017 15,16,17,18

### ENRC-HUM-03-p0017-x004

- Concept: rank-size rule / กฎลำดับ-ขนาดของเมือง (TGP-ccd835ee42, reserved G000116, type model)
- Subject (nearest Core concept): G000042; claim sha256 `264538cd54e0c14c`
- Textbook gloss: Cities ranked from largest to smallest by population fall into continuous or discontinuous size patterns
- Source: HUM-V03 PDF p.17, printed p.195; locator merged OCR lines HUM-03-p0017 23,28,30

### ENRC-HUM-03-p0017-x007

- Concept: urban function / หน้าที่ของเมือง (TGP-4d2f508c0a, reserved G000092, type classification)
- Subject (nearest Core concept): G000042; claim sha256 `af89914b241ae7cf`
- Textbook gloss: Cities differ in function and size and are scattered irregularly; section covers function, rank-size, hierarchy and theories
- Source: HUM-V03 PDF p.17, printed p.195; locator merged OCR lines HUM-03-p0017 2,3,4,5

### ENRC-HUM-03-p0019-x002

- Concept: Primate city / เอกนคร (TGP-d064abb1f2, reserved G000119, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `ab6650d162624e9d`
- Textbook gloss: Jefferson (1939) 'Law of the Primate City': in many countries the 2nd city is, as printed, tens of times smaller; a rank-1 city at least twice the 2nd is a primate city
- Source: HUM-V03 PDF p.19, printed p.197; locator merged OCR lines HUM-03-p0019 5,6,7,8

### ENRC-HUM-03-p0019-x006

- Concept: settlement hierarchy / ลำดับชั้นการตั้งถิ่นฐาน (TGP-24dc953f58, reserved G000084, type classification)
- Subject (nearest Core concept): G000042; claim sha256 `dc9e14ab5f5e465f`
- Textbook gloss: Higher-rank settlements have more people and more goods and services, and are fewer; low-rank ones are numerous
- Source: HUM-V03 PDF p.19, printed p.197; locator merged OCR lines HUM-03-p0019 19,20,21,22,23

### ENRC-HUM-03-p0022-x002

- Concept: threshold population / ระดับทรงตัว (TGP-cd2d1c3d59, reserved G000117, type variable)
- Subject (nearest Core concept): G000042; claim sha256 `9bc3e195e74e67d9`
- Textbook gloss: Minimum sales or customers needed for a shop to survive without loss
- Source: HUM-V03 PDF p.22, printed p.200; locator merged OCR lines HUM-03-p0022 22,23,24

### ENRC-HUM-03-p0022-x003

- Concept: range of goods / พิสัยของสินค้า (TGP-7594964b0f, reserved G000096, type variable)
- Subject (nearest Core concept): G000042; claim sha256 `0f5d58cae3264806`
- Textbook gloss: Greatest distance or time customers will travel to buy goods
- Source: HUM-V03 PDF p.22, printed p.200; locator merged OCR lines HUM-03-p0022 25,26

### ENRC-HUM-03-p0022-x004

- Concept: sphere of influence / เขตอิทธิพล (TGP-f628998512, reserved G000129, type region)
- Subject (nearest Core concept): G000042; claim sha256 `bbb5018a22067ba3`
- Textbook gloss: Higher-rank settlements supply more goods, so wider service area; also called trade area or service area
- Source: HUM-V03 PDF p.22, printed p.200; locator merged OCR lines HUM-03-p0022 27,29,30,31,32,33

### ENRC-HUM-03-p0022-x006

- Concept: order of goods and services / ระดับของสินค้าและบริการ (TGP-c9977861d8, reserved G000114, type classification)
- Subject (nearest Core concept): G000042; claim sha256 `3eb336d8ffaf1de4`
- Textbook gloss: Small towns have low order necessity goods; large cities add high order specialty or luxury goods
- Source: HUM-V03 PDF p.22, printed p.200; locator merged OCR lines HUM-03-p0022 9,10,11,12,13,14,15,16,17,18,19

### ENRC-HUM-03-p0031-x002

- Concept: location rent / ค่าเช่าที่ดิน (TGP-e589622d61, reserved G000124, type variable)
- Subject (nearest Core concept): G000042; claim sha256 `e14d23421a773cfc`
- Textbook gloss: Location rent is profit per unit of land. Activities compete by bidding for city-centre land, which has the highest accessibility and cost.
- Source: HUM-V03 PDF p.31, printed p.209; locator merged OCR lines HUM-03-p0031 17,18,19,20,21

### ENRC-HUM-03-p0031-x003

- Concept: bid-rent curve theory / ทฤษฎีเส้นโค้งการประมูลค่าเช่า (TGP-94d977ed7e, reserved G000103, type model)
- Subject (nearest Core concept): G000042; claim sha256 `c2a16a9a2ad69370`
- Textbook gloss: Rent is plotted against distance from the centre. Retail and offices sit central, then transport and industry, then residential, and agriculture sits farthest out.
- Source: HUM-V03 PDF p.31, printed p.209; locator merged OCR lines HUM-03-p0031 27,28,29,30,31,32,33

### ENRC-HUM-03-p0032-x003

- Concept: tent-shaped land value surface / พื้นผิวมูลค่าที่ดินรูปกระโจม (TGP-4744b9f73f, reserved G000090, type model)
- Subject (nearest Core concept): G000042; claim sha256 `0ed34e6212c42a7c`
- Textbook gloss: Central-city decline and post-WWII suburbanization led to suburban retail on road intersections. Land value then formed a tent with a CBD peak and secondary peaks.
- Source: HUM-V03 PDF p.32, printed p.210; locator merged OCR lines HUM-03-p0032 13,14,15,16,17,18,19,20,21

### ENRC-HUM-03-p0033-x002

- Concept: Residential pattern / แบบรูปที่อยู่อาศัย (TGP-09b0032532, reserved G000078, type phenomenon)
- Subject (nearest Core concept): G000042; claim sha256 `0a03d7eaee0b0e2e`
- Textbook gloss: MEDC residential zones show a clear pattern of population density against distance. The source describes three periods, from the 19th century to post-1945.
- Source: HUM-V03 PDF p.33, printed p.211; locator merged OCR lines HUM-03-p0033 21,22,23,24,25,26

### ENRC-HUM-03-p0033-x004

- Concept: residential area / ย่านที่อยู่อาศัย (TGP-8446a8577f, reserved G000100, type region)
- Subject (nearest Core concept): G000042; claim sha256 `b893d294e31c4510`
- Textbook gloss: Population drives urban growth, stasis or abandonment. Geographers ask where residents live, what housing they have, and why they choose or move between areas.
- Source: HUM-V03 PDF p.33, printed p.211; locator merged OCR lines HUM-03-p0033 12,13,14,15,16,17,18,19,20

### ENRC-HUM-03-p0034-x004

- Concept: residential segregation / การแยกเขตอยู่อาศัย (TGP-caf251119d, reserved G000115, type phenomenon)
- Subject (nearest Core concept): G000042; claim sha256 `ddfcb38e5ab05918`
- Textbook gloss: Social groups live apart. This was visible in the early Industrial Revolution. Wealthy people left polluted industrial cities, which began social polarisation.
- Source: HUM-V03 PDF p.34, printed p.212; locator merged OCR lines HUM-03-p0034 23,24,25,26,27,28,29,30,32,34,35,37,38

### ENRC-HUM-03-p0035-x003

- Concept: housing and family life cycle / ที่อยู่อาศัยกับวัฏจักรชีวิต (TGP-f17e69c90c, reserved G000127, type model)
- Subject (nearest Core concept): G000042; claim sha256 `0a46463f705797f7`
- Textbook gloss: Housing choice and moves relate to family life cycle and income. City flats are convenient. Suburban houses are larger but farther away.
- Source: HUM-V03 PDF p.35, printed p.213; locator merged OCR lines HUM-03-p0035 29,30,31,32,33,34,35,36

### ENRC-HUM-03-p0037-x001

- Concept: Central business district / ย่านศูนย์กลางธุรกิจ (TGP-ba0a0d9ddd, reserved G000109, type region)
- Subject (nearest Core concept): G000042; claim sha256 `2ea4263237541b52`
- Textbook gloss: City-centre commercial and economic core with highest accessibility and highest land value
- Source: HUM-V03 PDF p.37, printed p.215; locator merged OCR lines HUM-03-p0037 5,6,7

### ENRC-HUM-03-p0037-x003

- Concept: core and frame model / แบบจำลองแกนกลางและขอบ (TGP-f942595ae0, reserved G000130, type model)
- Subject (nearest Core concept): G000042; claim sha256 `7286a5fa59e417e0`
- Textbook gloss: MEDC business district has an inner core and an outer frame zone
- Source: HUM-V03 PDF p.37, printed p.215; locator merged OCR lines HUM-03-p0037 12,13,22,23,24

### ENRC-HUM-03-p0037-x004

- Concept: peak land value intersection / สี่แยกที่เข้าถึงได้สะดวกที่สุด (TGP-2a23105a99, reserved G000085, type concept)
- Subject (nearest Core concept): G000042; claim sha256 `c87d0e41492d7df5`
- Textbook gloss: Busiest core spot, measured by highest land value in the city; source Thai wording equates it with accessibility
- Source: HUM-V03 PDF p.37, printed p.215; locator merged OCR lines HUM-03-p0037 14,15,16
- Flags: needs_correction_verdict
- Editorial status: source record only; Fact Audit admitted a correction, so the verdict must be `corrected` with a finding.

### ENRC-HUM-03-p0038-x004

- Concept: Global city / เมืองในระดับโลก (TGP-2cf5ba9e0f, reserved G000086, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `5c6e6e18f7d64785`
- Textbook gloss: Very large cities have polycentric CBDs with specialised centres; London, New York, Tokyo given
- Source: HUM-V03 PDF p.38, printed p.216; locator merged OCR lines HUM-03-p0038 25,26,27,28,29,30,31,32

### ENRC-HUM-03-p0039-x001

- Concept: central-city decline / การเสื่อมของย่านใจกลางเมือง (TGP-2d7dd57995, reserved G000087, type process)
- Subject (nearest Core concept): G000042; claim sha256 `8e46fe05eb662321`
- Textbook gloss: Factories close for old equipment, expansion, traffic, trucks replacing rail, move out; jobs, purchasing power, tax revenue fall; abandoned buildings, crime, degraded environment
- Source: HUM-V03 PDF p.39, printed p.217; locator merged OCR lines HUM-03-p0038 45; HUM-03-p0039 1,2,3,4,5,6,7,8,9,10,11

### ENRC-HUM-03-p0040-x004

- Concept: Urban problems / ปัญหาเมือง (TGP-826a611c95, reserved G000099, type phenomenon)
- Subject (nearest Core concept): G000042; claim sha256 `2894b781a267c574`
- Textbook gloss: Traffic, crime, poverty, uncontrolled sprawl, climate and pollution
- Source: HUM-V03 PDF p.40, printed p.218; locator merged OCR lines HUM-03-p0040 28,29,30,31,32

### ENRC-HUM-03-p0041-x003

- Concept: slum / สลัม (TGP-41a23849da, reserved G000089, type entity)
- Subject (nearest Core concept): G000042; claim sha256 `5eba29cd101b1b7d`
- Textbook gloss: Dense, disordered, run-down squatter housing without services, risk of eviction, often hazardous sites; poor education perpetuates poverty
- Source: HUM-V03 PDF p.41, printed p.219; locator merged OCR lines HUM-03-p0041 42,44,45,46,47,48,49,50,51,52,53

### ENRC-HUM-03-p0063-x001

- Concept: Recreational business district / ย่านธุรกิจเพื่อการพักผ่อนหย่อนใจ (TGP-12406d5286, reserved G000081, type region)
- Subject (nearest Core concept): G000042; claim sha256 `8a9bed1df7ff5921`
- Textbook gloss: Pattaya became an RBD from the late 1960s to early 1970s, especially Central Pattaya and the beach road.
- Source: HUM-V03 PDF p.63, printed p.241; locator merged OCR lines HUM-03-p0062 34; HUM-03-p0063 1,2,3 (continuation page, scan checked)

## 2. Flagged ontology decisions (8)

The self-review left these open. For each: confirm, change or reject.

### ENR-3c708377e2

- Primate city **contributes_to** slum, relevance explanatory -> strength 0.35
- Self-review concern: A causal chain from primate city to slum is assembled from two pages rather than stated in one passage; the independent review should check the causal wording. Evidence items: HUM-03-p0019-x004, HUM-03-p0041-x003.
- Evidence items: 

### ENR-55e08fa092

- Urbanization curve **associated_with** Development, relevance explanatory -> strength 0.35
- Self-review concern: An association between the urbanization curve and development is weak and low in information; the independent review should decide whether it adds anything beyond the placement. Evidence items: HUM-03-p0014-x008, HUM-03-p0014-x009.
- Evidence items: 

### ENR-7d0a15e25b

- Urbanization in LEDC **contrasts_with** Four-stage urban development in MEDC, relevance explanatory -> strength 0.35
- Self-review concern: Judgment call: the contrast joins a process (Urbanization in LEDC) and a model (four-stage MEDC development), and keeping LEDC urbanization separate is its premise. Self-review accepted it, so it needs independent confirmation.
- Evidence items: 

### ENR-9788e7c161

- irregular cluster village **is_type_of** clustered settlement, relevance definitional -> strength 0.35
- Self-review concern: The scan's Fig 2.14(b) is labelled 'cluster village' while HUM-02 calls the plan an irregular cluster village; the two were matched by plan and position, so the independent review should confirm they are the same concept. Evidence items: HUM-02-p0001-x001, HUM-01-p0090-x003, HUM-01-p0090-x001.
- Evidence items: 

### ENR-a90302123c

- sphere of influence **associated_with** settlement hierarchy, relevance cross-passage -> strength 0.35
- Self-review concern: An association between sphere of influence and the settlement hierarchy rests on two adjacent definitions without a stated link; the independent review should check it or let it be replaced by a link to central place theory. Evidence items: HUM-03-p0022-x004, HUM-03-p0019-x006.
- Evidence items: 

### ENR-d3e774933d

- linear village **is_type_of** clustered settlement, relevance definitional -> strength 0.35
- Self-review concern: The linear village is defined on the scan, but its Thai label is coined from the definition (the textbook gives only the English term), so the independent review should confirm the label. Evidence items: HUM-01-p0090-x004, HUM-01-p0090-x003, HUM-01-p0090-x001.
- Evidence items: 

### ENR-d7b3e4e9c8

- Residential pattern **associated_with** slum, relevance cross-passage -> strength 0.35
- Self-review concern: An association between residential patterns in MEDCs and slums joins two separately defined ideas (items p0036 and p0041); the independent review should check that the textbook connects them. Evidence items: HUM-03-p0036-x002, HUM-03-p0041-x001, HUM-03-p0041-x003.
- Evidence items: 

### ENR-fb3f435728

- Village morphology / รูปแบบหมู่บ้าน (class, classification)
- Self-review concern: Village morphology is an organising class; all five Fig 2.14 forms are now staged and linked after the p.90 extraction, but the class label is derived from a figure caption and its Thai wording should be confirmed by the independent review.
- Evidence items: HUM-01-p0090-x003, HUM-02-p0001-x001, HUM-02-p0001-x004, HUM-02-p0002-x003

## 3. New nodes (type, bilingual label, placement)

| Id | Reserved | Kind | Type | English | Thai | Navigation parent |
|---|---|---|---|---|---|---|
| ENR-95895c5261 | G000075 | class | classification | Development theories | ทฤษฎีการพัฒนา | G000044 |
| ENR-bcf0279404 | G000076 | class | classification | Settlement patterns | รูปแบบการตั้งถิ่นฐาน | cat-settlement |
| ENR-fb3f435728 | G000077 | class | classification | Village morphology | รูปแบบหมู่บ้าน | ENR-bcf0279404 |
| TGP-09b0032532 | G000078 | staged | phenomenon | Residential pattern | แบบรูปที่อยู่อาศัย | TGP-8446a8577f |
| TGP-0a9eb91b2a | G000079 | staged | entity | resort town | เมืองพักตากอากาศ | TGP-4d2f508c0a |
| TGP-11e76aa4b6 | G000080 | staged | process | Urban growth | การเติบโตของเมือง | G000042 |
| TGP-12406d5286 | G000081 | staged | region | Recreational business district | ย่านธุรกิจเพื่อการพักผ่อนหย่อนใจ | G000042 |
| TGP-12da9fee93 | G000082 | staged | process | Urbanization in LEDC | การทำให้เป็นเมืองใน LEDC | TGP-7cd7b54e30 |
| TGP-2161b50558 | G000083 | staged | process | Suburbanization | การเติบโตของเขตชานเมือง | TGP-ac5d9baada |
| TGP-24dc953f58 | G000084 | staged | classification | settlement hierarchy | ลำดับชั้นการตั้งถิ่นฐาน | G000042 |
| TGP-2a23105a99 | G000085 | staged | concept | peak land value intersection | สี่แยกที่เข้าถึงได้สะดวกที่สุด | TGP-ba0a0d9ddd |
| TGP-2cf5ba9e0f | G000086 | staged | entity | Global city | เมืองในระดับโลก | G000042 |
| TGP-2d7dd57995 | G000087 | staged | process | central-city decline | การเสื่อมของย่านใจกลางเมือง | G000042 |
| TGP-2e35f5dd1a | G000088 | staged | technique | Measuring development | การวัดระดับการพัฒนา | G000044 |
| TGP-41a23849da | G000089 | staged | entity | slum | สลัม | G000042 |
| TGP-4744b9f73f | G000090 | staged | model | tent-shaped land value surface | พื้นผิวมูลค่าที่ดินรูปกระโจม | TGP-94d977ed7e |
| TGP-475c73c8fd | G000091 | staged | classification | Development country groups | กลุ่มประเทศตามระดับการพัฒนา | G000044 |
| TGP-4d2f508c0a | G000092 | staged | classification | urban function | หน้าที่ของเมือง | G000042 |
| TGP-591e092525 | G000093 | staged | entity | linear village | หมู่บ้านแนวยาว | ENR-fb3f435728 |
| TGP-641966a7c8 | G000094 | staged | theory | Dependency theory | ทฤษฎีพึ่งพิง | ENR-95895c5261 |
| TGP-727d475c77 | G000095 | staged | phenomenon | Spatial inequality | ความเหลื่อมล้ำเชิงพื้นที่ | G000044 |
| TGP-7594964b0f | G000096 | staged | variable | range of goods | พิสัยของสินค้า | TGP-bdff6599e5 |
| TGP-7cd7b54e30 | G000097 | staged | process | Urbanization | การกลายเป็นเมือง | TGP-ac5d9baada |
| TGP-8191b11a49 | G000098 | staged | entity | round village | หมู่บ้านรูปวงกลม | ENR-fb3f435728 |
| TGP-826a611c95 | G000099 | staged | phenomenon | Urban problems | ปัญหาเมือง | G000042 |
| TGP-8446a8577f | G000100 | staged | region | residential area | ย่านที่อยู่อาศัย | G000042 |
| TGP-874d8819c3 | G000101 | staged | entity | Megacity | เมกะซิตี | G000042 |
| TGP-89cb60ac84 | G000102 | staged | process | Re-urbanization | การกลับเข้าสู่เมือง | TGP-ac5d9baada |
| TGP-94d977ed7e | G000103 | staged | model | bid-rent curve theory | ทฤษฎีเส้นโค้งการประมูลค่าเช่า | G000042 |
| TGP-95753ffb02 | G000104 | staged | theory | Theory of satisfaction of basic needs | ทฤษฎีความพึงพอใจในความต้องการพื้นฐาน | ENR-95895c5261 |
| TGP-9694924b8e | G000105 | staged | entity | clustered settlement | การตั้งถิ่นฐานแบบรวมกลุ่ม | ENR-bcf0279404 |
| TGP-a9b3931f65 | G000106 | staged | phenomenon | dispersed settlement | การตั้งถิ่นฐานแบบกระจาย | ENR-bcf0279404 |
| TGP-ac5d9baada | G000107 | staged | model | Four-stage urban development in MEDC | ลำดับพัฒนาการเมืองใน MEDC | G000042 |
| TGP-b31415d495 | G000108 | staged | model | Core-periphery model | ตัวแบบการพัฒนาพื้นที่แกนและชายขอบ | TGP-641966a7c8 |
| TGP-ba0a0d9ddd | G000109 | staged | region | Central business district | ย่านศูนย์กลางธุรกิจ | G000042 |
| TGP-bdff6599e5 | G000110 | staged | theory | Central place theory | ทฤษฎีแหล่งกลาง | G000042 |
| TGP-c0f28a2ba5 | G000111 | staged | entity | grid village | หมู่บ้านผังตารางกริด | ENR-fb3f435728 |
| TGP-c1f4381e84 | G000112 | staged | theory | Classical theory | กลุ่มทฤษฎีคลาสสิก | ENR-95895c5261 |
| TGP-c25073f7ee | G000113 | staged | entity | irregular cluster village | หมู่บ้านรวมกลุ่มไม่เป็นระเบียบ | ENR-fb3f435728 |
| TGP-c9977861d8 | G000114 | staged | classification | order of goods and services | ระดับของสินค้าและบริการ | TGP-bdff6599e5 |
| TGP-caf251119d | G000115 | staged | phenomenon | residential segregation | การแยกเขตอยู่อาศัย | TGP-8446a8577f |
| TGP-ccd835ee42 | G000116 | staged | model | rank-size rule | กฎลำดับ-ขนาดของเมือง | G000042 |
| TGP-cd2d1c3d59 | G000117 | staged | variable | threshold population | ระดับทรงตัว | TGP-bdff6599e5 |
| TGP-cebfb80f23 | G000118 | staged | theory | Modernization theory | ทฤษฎีการทำให้ทันสมัย | ENR-95895c5261 |
| TGP-d064abb1f2 | G000119 | staged | entity | Primate city | เอกนคร | G000042 |
| TGP-d592d1ea93 | G000120 | staged | model | North-South model | ตัวแบบการพัฒนาเหนือ-ใต้ | TGP-641966a7c8 |
| TGP-dd9d35bf66 | G000121 | staged | entity | Newly industrialized countries | ประเทศอุตสาหกรรมใหม่ | TGP-475c73c8fd |
| TGP-e1a16ae57e | G000122 | staged | theory | Theory of imperialism | ทฤษฎีจักรวรรดินิยม | ENR-95895c5261 |
| TGP-e440f6c30a | G000123 | staged | process | Counterurbanization | การถ่วงความเป็นเมือง | TGP-ac5d9baada |
| TGP-e589622d61 | G000124 | staged | variable | location rent | ค่าเช่าที่ดิน | G000042 |
| TGP-e6e13d7ba2 | G000125 | staged | entity | walled village | หมู่บ้านที่มีกำแพงล้อมรอบ | ENR-fb3f435728 |
| TGP-ed4b9240da | G000126 | staged | model | Urbanization curve | เส้นโค้งการทำให้เป็นเมือง | G000042 |
| TGP-f17e69c90c | G000127 | staged | model | housing and family life cycle | ที่อยู่อาศัยกับวัฏจักรชีวิต | TGP-8446a8577f |
| TGP-f5d1d76f94 | G000128 | staged | concept | Sustainable development | การพัฒนาอย่างยั่งยืน | G000044 |
| TGP-f628998512 | G000129 | staged | region | sphere of influence | เขตอิทธิพล | G000042 |
| TGP-f942595ae0 | G000130 | staged | model | core and frame model | แบบจำลองแกนกลางและขอบ | TGP-ba0a0d9ddd |
| TGP-fabb6ec2d2 | G000131 | staged | entity | port town | เมืองท่า | TGP-4d2f508c0a |
| anchor:cat-settlement | G000074 | category_anchor | discipline | Settlement geography | ภูมิศาสตร์การตั้งถิ่นฐาน | G000038 |

## 4. Relationship strength judgments (45)

Rubric 1 (`00_Master/STRENGTH_RUBRIC.md`): relevance sets the layout strength (definitional 0.80, explanatory 0.65, stated in context 0.50, cross-passage 0.35); low evidence confidence caps at 0.35; exam importance is unassessed for all. Confirm each relevance judgment or override it.

| Edge | From | Type | To | Relevance (reason) | Confidence | Strength | Flag |
|---|---|---|---|---|---|---|---|
| ENR-119ca8a066 | Four-stage urban development in MEDC | includes | Counterurbanization | definitional: Counterurbanization is stage c of the four-stage model, so the model is defined by its stages. | medium | 0.8 |  |
| ENR-149fa6265f | walled village | is_type_of | clustered settlement | definitional: Walled village is one of the five named forms of cluster settlement. | medium | 0.8 |  |
| ENR-15a1a3ad04 | Modernization of agriculture | contributes_to | Urbanization in LEDC | explanatory: Agricultural modernization is a stated cause in the account of LEDC urbanization. | medium | 0.65 |  |
| ENR-192f89ca1e | dispersed settlement | contrasts_with | clustered settlement | definitional: Dispersed and clustered are the two main rural forms, each defined against the other. | medium | 0.8 |  |
| ENR-2ea023ea91 | Industrial competition | contributes_to | Urbanization in LEDC | explanatory: Competition from imports is a stated cause in the account of LEDC urbanization. | medium | 0.65 |  |
| ENR-3c708377e2 | Primate city | contributes_to | slum | explanatory: Primate-city concentration is used to explain slum growth, but the chain is assembled from two pages. | low | 0.35 | FLAGGED |
| ENR-436cff6e86 | peak land value intersection | part_of | Central business district | definitional: The peak land value intersection is a defined point inside the central business district core. | medium | 0.8 |  |
| ENR-474d2b1a1f | order of goods and services | part_of | Central place theory | definitional: Order of goods and services is one of the building ideas of central place theory. | medium | 0.8 |  |
| ENR-55e08fa092 | Urbanization curve | associated_with | Development | explanatory: The urbanization curve is explained in phases of development, but Development is the broad context. | low | 0.35 | FLAGGED |
| ENR-597ba4c161 | grid village | is_type_of | clustered settlement | definitional: Grid village is one of the five named forms of cluster settlement. | medium | 0.8 |  |
| ENR-5a3e9f0146 | Central place theory | explains | settlement hierarchy | explanatory: Central place theory is the textbook's account of the settlement hierarchy. | medium | 0.65 |  |
| ENR-6866fdfe20 | threshold population | part_of | Central place theory | definitional: Threshold population is one of the two building concepts of central place theory. | medium | 0.8 |  |
| ENR-6ba457e375 | Theory of imperialism | explains | Imperialism | explanatory: The theory of imperialism accounts for imperialism; the phenomenon is not part of its definition. | medium | 0.65 |  |
| ENR-7d0a15e25b | Urbanization in LEDC | contrasts_with | Four-stage urban development in MEDC | explanatory: The textbook explains LEDC urbanization by its sudden pattern against the gradual MEDC sequence, so each account uses the other. | low | 0.35 | FLAGGED |
| ENR-9788e7c161 | irregular cluster village | is_type_of | clustered settlement | definitional: Irregular cluster village is one of the five named forms of cluster settlement. | low | 0.35 | FLAGGED |
| ENR-99b69633e2 | range of goods | part_of | Central place theory | definitional: Range of goods is the second building concept of central place theory. | medium | 0.8 |  |
| ENR-9c63e9411a | Four-stage urban development in MEDC | includes | Suburbanization | definitional: Suburbanization is stage b of the four-stage model, so the model is defined by its stages. | medium | 0.8 |  |
| ENR-a90302123c | sphere of influence | associated_with | settlement hierarchy | cross-passage: No passage states this link; sphere of influence and hierarchy are only treated on adjacent pages. | low | 0.35 | FLAGGED |
| ENR-c6f0a2659c | round village | is_type_of | clustered settlement | definitional: Round village is one of the five named forms of cluster settlement. | medium | 0.8 |  |
| ENR-c8102fb0d3 | Four-stage urban development in MEDC | includes | Urbanization | definitional: Urbanization is stage a of the four-stage model, so the model is defined by its stages. | medium | 0.8 |  |
| ENR-cd2b93ab1f | Dependency theory | contrasts_with | Modernization theory | explanatory: Dependency theory is explained as the critique of modernization theory's internal-cause account. | medium | 0.65 |  |
| ENR-cdd1983651 | population growth | contributes_to | Urbanization in LEDC | explanatory: Population growth is a stated cause in the account of LEDC urbanization. | medium | 0.65 |  |
| ENR-d3e774933d | linear village | is_type_of | clustered settlement | definitional: Linear village is one of the five named forms of cluster settlement. | low | 0.35 | FLAGGED |
| ENR-d7b3e4e9c8 | Residential pattern | associated_with | slum | cross-passage: The passages describe patterns and slums separately; the textbook does not connect them. | low | 0.35 | FLAGGED |
| ENR-e9401a233c | Four-stage urban development in MEDC | includes | Re-urbanization | definitional: Re-urbanization is stage d of the four-stage model, so the model is defined by its stages. | medium | 0.8 |  |
| ENR-f22b43e7f6 | Counterurbanization | contrasts_with | Urbanization | definitional: Counterurbanization is defined as the reverse of urbanization (external reference, not the approved passages). | medium | 0.8 |  |
| ENR-fa43663985 | bid-rent curve theory | builds_on | Von Thünen's agricultural land-use model | explanatory: The bid-rent model is stated to derive from von Thunen's logic, which its explanation uses. | medium | 0.65 |  |
| ENR-feb63d7f73 | Development country groups | includes | Newly industrialized countries | definitional: NICs are defined as one group within the development classification used for urbanization levels. | medium | 0.8 |  |
| HUM-02-p0084-xr01 | Development country groups | associated_with | Development | stated in context: Country groups classify levels of development; the concept is not defined by this single link. | low | 0.35 |  |
| HUM-02-p0089-xr01 | North-South model | part_of | Dependency theory | definitional: The North-South model is presented as a component of dependency theory. | high | 0.8 |  |
| HUM-02-p0090-xr01 | Core-periphery model | part_of | Dependency theory | definitional: The core-periphery model is presented as a component of dependency theory. | high | 0.8 |  |
| HUM-02-p0091-xr01 | Core-periphery model | associated_with | Spatial inequality | explanatory: The core-periphery model is the textbook's account of spatial inequality. | high | 0.65 |  |
| HUM-02-p0092-xr01 | Theory of satisfaction of basic needs | contributes_to | Sustainable development | stated in context: Basic-needs theory is one strand listed under sustainable development; it is not used to explain it. | high | 0.5 |  |
| HUM-03-p0013-xr01 | Industrial Revolution | contributes_to | Urbanization | explanatory: The Industrial Revolution is the stated driver in the account of urbanization. | high | 0.65 |  |
| HUM-03-p0014-xr02 | Migration | contributes_to | Urbanization | explanatory: Migration is the mechanism by which urban population grows in the urbanization account. | high | 0.65 |  |
| HUM-03-p0018-xr01 | port town | exemplifies | urban function | stated in context: Port town illustrates urban function; it is one example among several and not part of the definition. | high | 0.5 |  |
| HUM-03-p0018-xr02 | resort town | exemplifies | urban function | stated in context: Resort town illustrates urban function; it is one example among several and not part of the definition. | high | 0.5 |  |
| HUM-03-p0019-xr01 | Primate city | contrasts_with | rank-size rule | explanatory: Primacy is explained as a departure from the rank-size rule, which is the benchmark. | high | 0.65 |  |
| HUM-03-p0031-xr01 | bid-rent curve theory | depends_on | location rent | definitional: Bid-rent theory is defined in terms of location rent. | high | 0.8 |  |
| HUM-03-p0032-xr01 | Suburbanization | contributes_to | tent-shaped land value surface | explanatory: Suburbanization is the process that produces the tent-shaped land value surface. | high | 0.65 |  |
| HUM-03-p0034-xr01 | Industrial Revolution | contributes_to | residential segregation | explanatory: The Industrial Revolution is the stated driver of residential segregation. | high | 0.65 |  |
| HUM-03-p0037-xr01 | core and frame model | associated_with | Central business district | definitional: The core and frame model is a model of the central business district's own structure. | high | 0.8 |  |
| HUM-03-p0038-xr01 | central-city decline | associated_with | Suburbanization | explanatory: Central-city decline is explained together with suburbanization in the same passage. | high | 0.65 |  |
| HUM-03-p0039-xr01 | push factor | contributes_to | central-city decline | explanatory: Push factors are the stated mechanism of central-city decline. | high | 0.65 |  |
| HUM-03-p0040-xr01 | pull factor | contributes_to | Suburbanization | explanatory: Pull factors are the stated mechanism of suburbanization. | high | 0.65 |  |

