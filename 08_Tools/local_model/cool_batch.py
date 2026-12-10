"""Thermal-aware wrapper around quote_check.check: pauses while the GPU is hot.

Before each quote: if GPU temp >= HOT (77 C), wait until it is <= COOL (72 C). Short rest after each fresh page OCR.
Writes results incrementally so a stop loses nothing (OCR is cached per page anyway).
"""
import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, r"C:\Users\vijir\Documents\TGeo Atlas\08_Tools\local_model")
import quote_check as qc

HOT, COOL, REST = 77, 72, 3
START = 65  # every uncached model call starts at or below this; one call heats the GPU ~10-15 C (run 15 peaked at 80 C without it)
_ocr = qc.ocr_page


def _cool_ocr(vol, page, model=qc.MODEL, part=""):
    while temp() > START:
        time.sleep(5)
    return _ocr(vol, page, model, part)


qc.ocr_page = _cool_ocr  # the cache check sits inside ocr_page, so cached pages also wait; cheap when the GPU is idle


def temp():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        return int(out.strip().splitlines()[0])
    except Exception:
        return 0


def wait_cool(log):
    t = temp()
    if t >= HOT:
        log(f"hot {t}C, pausing")
        while t > COOL:
            time.sleep(10)
            t = temp()
        log(f"cooled to {t}C")


def main(inp, out, logf):
    items = json.load(open(inp, encoding="utf-8"))
    done = {r["id"]: r for r in json.load(open(out, encoding="utf-8"))} if Path(out).exists() else {}
    lf = open(logf, "a", encoding="utf-8")
    log = lambda m: (lf.write(time.strftime("%H:%M:%S ") + m + "\n"), lf.flush())
    cache = Path(qc.__file__).parent / "cache"
    for n, r in enumerate(items, 1):
        if r["id"] in done:
            continue
        wait_cool(log)
        before = len(list(cache.glob("*")))
        res = qc.check(r.get("page") or r["item_id"], r["quote"])
        res["id"] = r["id"]
        done[r["id"]] = res
        json.dump(list(done.values()), open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        log(f"{n}/{len(items)} {r['id']} {res['verdict']} {res.get('similarity')} t={temp()}C")
        if len(list(cache.glob("*"))) > before:
            time.sleep(REST)
    log("finished")


if __name__ == "__main__":
    for inp, out in zip(sys.argv[2::2], sys.argv[3::2]):
        main(inp, out, sys.argv[1])
