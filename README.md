# AiSList -> Materialious Content Filter

Converts the community-maintained [Override92/AiSList](https://github.com/Override92/AiSList) YouTube AI-slop channel lists into [Materialious](https://github.com/Materialious/Materialious) `v2` content-filter JSON files, published automatically via GitHub Pages.

## Credits & License

- **Upstream Data**: [Override92/AiSList](https://github.com/Override92/AiSList) ([aisloplist.com](https://aisloplist.com)) — licensed under **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**.
  - The generated `materialious-blocklist.json` and `materialious-combined.json` files are derived from `AiSList/aislist_blocklist.txt` and `AiSList/aislist_warnlist.txt` and remain subject to **CC BY-NC 4.0** (attribution required, non-commercial use only). See [LICENSE](LICENSE).

## Import into Materialious

1. Open Materialious -> **Settings** -> **Filters**.
2. Paste one of these **GitHub Pages** URLs into **Import Filters from URL** and click the checkmark:
   - Blocklist only:
     `https://saturnfluff.github.io/materialious-aislist/materialious-blocklist.json`
   - Blocklist + Warnlist combined:
     `https://saturnfluff.github.io/materialious-aislist/materialious-combined.json`
   - Personal blocklist only (tiny <1 KiB fallback for mobile/TV):
     `https://saturnfluff.github.io/materialious-aislist/materialious-personal.json`
3. *(Optional)* Enable **Automatically update filter from URL** (rebuilt daily at `06:00 UTC`).

## Optimizations Implemented

- **`in` operator (`Array.prototype.includes`)**: Uses Materialious's `in` operator with a nested array (`"values": [[...]]`) instead of `equals` so Materialious doesn't invoke `.toString()` on ~89k entries per feed item.
- **GitHub Pages hosting (zero git-history bloat)**: Generated JSON files are deployed to GitHub Pages (gzip/brotli compressed + CORS enabled) rather than committed daily to `main`.
- **Incremental `@handle` -> `UC...` resolution**: [resolve_handles.py](resolve_handles.py) incrementally resolves `@handles` to `UC...` channel IDs (cached in `handle_map.json` across CI runs). Resolved `UC...` IDs filter **both** `video` (`authorId`) and `channel` (`authorId`) items, while unresolved `@handles` fall back to `channel.channelHandle`.

## Local Usage

```bash
# Optional: resolve @handles to UC... channel IDs incrementally
python3 resolve_handles.py aislist_blocklist.txt -m handle_map.json --max-resolve 500

# Convert to Materialious v2 JSON
python3 convert_aislist.py aislist_blocklist.txt --handle-map handle_map.json -o materialious-blocklist.json
```
