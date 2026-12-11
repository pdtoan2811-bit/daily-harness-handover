# daily-short — a postable 9:16 in ~1 min, zero credits
`python3 tools/daily.py templates/daily-short/example/example-cupshe.json [out_dir]` → out_dir/out.mp4 (16.1 s)
**Example template (ad-intelligence "receipts" format, placeholder brand). Keep the structure, swap the subject for your niche.**
Scenes: store search → three products + shared range ruler + total → receipts card w/ click → winning ad + satellites → end card on a plate.
Fill the JSON for the day's store: 3 products (img/name/price/est/lo/hi/rot), 5 ad crops, ad counts, plate image. Totals/range are computed. Images are looked up in <json dir>/img.
Rules: real or labelled-estimate numbers only; no minors' products; look judged at full size; calm dissolves only (see research/SYNTHESIS.md).
Not included yet: audio, a footage hook.
