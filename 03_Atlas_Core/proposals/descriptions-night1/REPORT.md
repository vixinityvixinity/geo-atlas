# Concept descriptions, night 1

Pilot gate: 85% of 40 accepted or fixed (need 80%), 0 pipeline errors. PASSED. Full run complete.

Proposals only. Core is unchanged. Haiku/Sonnet checks are Claude checks, not independent scientific review.

- Existing summaries (audit of 571 concepts): {'placeholder': 47, 'missing': 518, 'ok': 6}
- Processed: 436; accepted 380, fixed 24, rejected 32
- No usable source (skipped): 135
- Local model: gemma4:12b; mean 9 s per concept; GPU max seen before a call 76 C
- API cost: $0.355 of $3.00 cap
- Errors: 0; wall time 3.1 h
- Rule failures seen: {'number not in cited source': 9, 'name not in cited source': 4, 'placeholder phrase, wrong script': 1, 'placeholder phrase': 1, 'wrong script': 1, 'Thai name การท่องเที่ยวกระแสหลัก not used': 1}
- Common check objections: ['no verdict', 'Economic sense of consumer not the biogeography sense', 'Source is about economic deflation not aeolian deflation', 'Sources only show plant illustrations no definition or class', 'Defines a rate as an ability omits the proportion of adults ']

## Sample

**Geographic coordinate system / ระบบพิกัดภูมิศาสตร์** (G000521, accepted)

A geographic coordinate system (GCS) is a curvilinear coordinate system used for measuring and communicating positions directly on Earth as latitude and longitude. If the Earth is modeled as a sphere, spherical coordinates are used, while geodetic coordinates are used if the Earth is modeled as an ellipsoid. A full coordinate reference system specification requires a choice of geodetic datum because different datums yield different latitude and longitude values for the same location.

ระบบพิกัดภูมิศาสตร์คือระบบพิกัดที่ใช้บอกตำแหน่งของสถานที่ต่าง ๆ บนผิวโลกโดยยึดตามระบบพิกัดทรงกลม พิกัดภูมิศาสตร์ประกอบด้วยละติจูดซึ่งเป็นมุมที่วัดระหว่างจุดใด ๆ กับเส้นศูนย์สูตร และลองจิจูดซึ่งเป็นมุมที่วัดระหว่างจุดใด ๆ กับเส้นเมอริเดียนที่ศูนย์ การระบุระบบพิกัดอ้างอิงที่สมบูรณ์จำเป็นต้องเลือกค่าพื้นฐานทางภูมิศาสตร์เนื่องจากค่าพื้นฐานที่ต่างกันจะให้ค่าละติจูดและลองจิจูดที่ต่างกันสำหรับตำแหน่งเดียวกัน

**Renewable resource / ทรัพยากรธรรมชาติทดแทนได้** (G000544, accepted)

A renewable resource, also known as a flow resource, is a natural resource that replenishes to replace the portion depleted by usage and consumption within a human time scale. These resources are part of Earth's natural environment and comprise the largest components of its ecosphere. Examples of renewable resources include fresh water, agricultural products, and renewable energy sources such as solar, geothermal, and wind power.

ทรัพยากรธรรมชาติทดแทนได้ หรือที่เรียกว่าทรัพยากรแบบไหลเวียน คือทรัพยากรธรรมชาติที่จะเกิดการทดแทนในส่วนที่ถูกใช้ไปภายในระยะเวลาของมนุษย์ ทรัพยากรเหล่านี้เป็นส่วนหนึ่งของสิ่งแวดล้อมทางธรรมชาติของโลกและเป็นองค์ประกอบที่ใหญ่ที่สุดของระบบนิเวศ ตัวอย่างของทรัพยากรธรรมชาติทดแทนได้ ได้แก่ น้ำจืด ผลผลิตทางการเกษตร และแหล่งพลังงานหมุนเวียน เช่น พลังงานแสงอาทิตย์ พลังงานความร้อนใต้พิภพ และพลังงานลม

**Geostationary orbit / วงโคจรค้างฟ้า** (G000776, accepted)

A geostationary orbit is a circular geosynchronous orbit located above Earth's equator that follows the direction of Earth's rotation. Objects in this orbit have an orbital period equal to Earth's rotational period, making them appear motionless in a fixed position in the sky to ground observers. This orbit is used for communications, weather, and navigation satellites because it allows Earth-based antennas to point permanently at a fixed location.

วงโคจรค้างฟ้าเป็นวงโคจรที่มีลักษณะเป็นวงกลมและอยู่เหนือเส้นศูนย์สูตรของโลกโดยมีทิศทางการโคจรตามทิศทางการหมุนของโลก วัตถุที่อยู่ในวงโคจรนี้จะมีคาบการโคจรเท่ากับคาบการหมุนของโลก ทำให้เมื่อสังเกตจากพื้นโลก วัตถุจะปรากฏนิ่งในตำแหน่งเดิมตลอดเวลา วงโคจรนี้ถูกใช้สำหรับดาวเทียมสื่อสาร ดาวเทียมอุตุนิยมวิทยา และดาวเทียมนำทาง เนื่องจากช่วยให้สายอากาศบนพื้นโลกสามารถหันไปยังตำแหน่งที่คงที่ในท้องฟ้าได้ตลอดเวลา

**Open dump / การเทกองกลางแจ้ง** (G000636, accepted)

Open dump refers to the illegal deposit of waste onto land instead of using authorized methods such as kerbside collection or authorized rubbish dumps. This practice, also known as fly dumping or fly tipping, involves placing waste on sites that do not have a license to accept it.

การเทกองกลางแจ้ง คือการทิ้งขยะลงบนพื้นดินอย่างผิดกฎหมายแทนการใช้วิธีที่ได้รับอนุญาต เช่น การเก็บขยะจากหน้าบ้านหรือการใช้สถานที่ทิ้งขยะที่ได้รับอนุญาต การกระทำนี้ หรือที่เรียกว่า fly dumping หรือ fly tipping คือการนำขยะไปวางไว้ในพื้นที่ที่ไม่มีใบอนุญาตให้รับขยะ

**Adiabatic process / กระบวนการแอเดียแบติก** (G000665, accepted)

An adiabatic process is a type of thermodynamic process that occurs without transferring heat between the thermodynamic system and its environment. This process occurs when changes happen too rapidly for energy to enter or leave the system as heat. In meteorology, adiabatic expansion and cooling of moist air can cause water-vapor pressure to exceed saturation vapor pressure.

กระบวนการแอเดียแบติก คือกระบวนการทางอุณหพลศาสตร์ที่ไม่มีการถ่ายเทความร้อนเข้าและออกจากระบบ กระบวนการนี้จะเกิดขึ้นเมื่อการเปลี่ยนแปลงเกิดขึ้นอย่างรวดเร็วเกินกว่าที่ความร้อนจะสามารถถ่ายเทระหว่างระบบกับสิ่งแวดล้อมได้ทัน ในทางอุตุนิยมวิทยา การขยายตัวและการเย็นตัวแบบแอเดียแบติกของอากาศที่มีความชื้นสามารถทำให้ความดันไอน้ำสูงเกินกว่าความดันไอน้ำอิ่มตัวได้
