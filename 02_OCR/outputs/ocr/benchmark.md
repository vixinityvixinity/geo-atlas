# TGeo OCR pilot

Nine midpoint pages, one per PDF, rendered at 300 dpi. The sample covers Thai prose with embedded English, headings, lists, maps, captions, a two-column figure layout, and a flowchart.

[Pilot contact sheet](pilot-contact-sheet.png) · [Raw page metrics](pilot/300dpi/results-both.json)

| Page ID | Printed page | Paddle time (s) | Tesseract time (s) | Text disagreement |
|---|---:|---:|---:|---:|
| HUM-01-p0045 | 27 | 37.75 | 8.92 | 27.1% |
| HUM-02-p0053 | 125 | 55.61 | 8.62 | 25.2% |
| HUM-03-p0040 | 218 | 42.88 | 9.13 | 20.6% |
| HUM-04-p0037 | 295 | 24.85 | 3.58 | 15.6% |
| PHYS-01-p0026 | 10 | 24.16 | 4.84 | 20.2% |
| PHYS-02-p0049 | 85 | 27.46 | 6.41 | 22.8% |
| PHYS-03-p0058 | 192 | 28.88 | 9.20 | 61.2% |
| TECH-01-p0052 | 40 | 16.60 | 3.54 | 64.6% |
| TECH-02-p0053 | — | 15.76 | 3.49 | 29.9% |

Median time per page was 27.5 seconds for PaddleOCR and 6.4 seconds for Tesseract. Times cover per-page OCR and exclude rendering and model initialization. Disagreement is normalized edit distance between the engine outputs. Read it as a review cue. Character error rate requires full reference transcriptions.

## Scan spot checks

Selected strings were read on the scans and searched in each full-page OCR output after Unicode normalization, case folding and whitespace removal. A match somewhere on the page counts. These selected strings measure local text recovery. The visual audit still needs to capture reading order, map and flowchart relationships, and labels missed by both engines.

| Page ID | Content | Scan text | PaddleOCR | Tesseract |
|---|---|---|---|---|
| HUM-01-p0045 | heading | โครงการควบคุมประชากร (population control program) | Found | Found |
| HUM-02-p0053 | diagram legend | isotim for finished product | Found | Missed |
| HUM-02-p0053 | diagram legend | critical isodapane | Found | Missed |
| HUM-03-p0040 | heading | Urban problems and solutions | Found | Found |
| HUM-04-p0037 | heading | vegetables and fruits | Found | Found |
| PHYS-01-p0026 | diagram label | lithospheric plate | Found | Missed |
| PHYS-02-p0049 | heading | nonrenewable natural resource | Missed | Found |
| PHYS-03-p0058 | prose | water balance | Missed | Found |
| PHYS-03-p0058 | diagram label | PRECIPITATION | Found | Missed |
| PHYS-03-p0058 | diagram label | EVAPOTRANSPIRATION | Found | Missed |
| TECH-01-p0052 | prose | side lap | Missed | Found |
| TECH-02-p0053 | chapter heading | บทที่ 6 | Found | Missed |
| TECH-02-p0053 | flowchart label | การรวบรวมข้อมูล | Found | Found |
| TECH-02-p0053 | flowchart label | การวิเคราะห์และแปลผลข้อมูล | Found | Found |

PaddleOCR matched **11/14** strings. Tesseract matched **8/14**.
