# TGeo textbook OCR

Run these commands from the workspace root in PowerShell.

```powershell
& work/venv/Scripts/python.exe outputs/ocr/extract.py
& work/venv/Scripts/python.exe outputs/ocr/report.py
& work/venv/Scripts/python.exe outputs/ocr/extract.py --page PHYS-01-p0026
```

The default pilot uses one midpoint page per PDF. The report command reads the complete pilot and checks selected strings transcribed from the scans. The two engines receive the same 300 dpi RGB render. Add `--engine tesseract` or `--engine paddle` to run one engine. Use `--dpi` for an alternate render. After reviewing the pilot, add `--all` to produce a separate batch directory.

Each page directory contains the image, source PDF name and SHA-256, 1-based PDF page number, OCR text, and native positions and confidence scores in Tesseract TSV and Paddle JSON. Page IDs use the volume ID from `sources.json` plus the 1-based PDF index, independent of printed pagination. The extractor checks the PDF hash and page count. Use the image to verify captions, table cells, formulas, and map labels. Retain any verified printed page number alongside the PDF page ID in downstream records.

The pilot records elapsed inference time and normalized text disagreement using NFC Unicode and ignoring whitespace. Disagreement includes differences in reading order. It is a review signal. To measure character error rate, place a full manually verified transcript in `reference.txt` inside the page directory and rerun the same settings.

## Rebuild

The local environment uses [Python 3.12.10 x64](https://www.python.org/downloads/release/python-31210/) in `work/python` and a virtual environment in `work/venv`. Re-create the environment with `python -m venv work/venv` and install `outputs/ocr/requirements.lock.txt` with the new environment's `python -m pip install -r`.

Install [Tesseract 5.5.3 from UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) in `work/tesseract`, and place `eng.traineddata` and `tha.traineddata` from [tessdata_best 4.1.0](https://github.com/tesseract-ocr/tessdata_best/tree/4.1.0) in `work/tessdata`. Extract the official [PP-OCRv5 mobile detector](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html) and [PP-OCRv5 Thai/English recognizer](https://www.paddleocr.ai/v3.3.1/en/version3.x/module_usage/text_recognition.html) inference archives under `work/models` with their original extracted directory names. Extraction uses local executables and models.


## Full batch

Run the following from the workspace root. The first command checkpoints each completed page. If the process is interrupted, rerun it to resume from those checkpoints. Run only one full extraction at a time. The second command verifies all 826 page IDs and their artifacts and writes a review queue sorted by disagreement.

```powershell
& work/venv/Scripts/python.exe outputs/ocr/extract.py --all
& work/venv/Scripts/python.exe outputs/ocr/verify_batch.py
```

While extraction runs, use `verify_batch.py --progress` to check the pages already saved. The live results are in `batch/300dpi/results-both.json`. The final review queue is `batch/300dpi/review-queue.csv`.

## Region review

Open [the review queue](review/index.html) in a local browser with the batch folder in place. It displays a crop of the original scan and both OCR readings at the selected region. The default first pass picks up to two regions on each nonblank page with at least 50% whole-page disagreement. It favors longer conflicts, captions, and changes in numeric tokens. This is a triage priority. Some candidates reflect scan noise or errors in automatic position matching, and relevant material can be missing from both engines.

The queue includes scan-checked readings, three spot checks below the original 15% threshold, and eight visually confirmed blank pages. Keep the raw OCR and source scans with the queue. Record corrections against the region or stable source-page ID for use in the concept inventory.

Rebuild from the workspace root with the following command.

```powershell
& work/venv/Scripts/python.exe outputs/ocr/align_review.py
```

The mineral-reserves rotation pilot is in `review/rotation-pilot`. Its OCR coordinates refer to the clockwise 300 dpi derivative. The review queue continues to use coordinates from the original scan.

The first review pass is complete. [Priority decisions](review/priority-decisions.json) records a note for all 202 selected regions under their stable region IDs. The same notes appear on the review cards. A scan check verifies the relevant reading or describes the visible material. It can summarize the passage instead of transcribing the whole crop. A source detail is typically a credit, citation, or incidental visual text. Textbook claims in the notes still require factual audit.
