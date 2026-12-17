# AiSList -> Materialious Content Filter

Converts the community-maintained [Override92/AiSList](https://github.com/Override92/AiSList) YouTube AI-slop channel lists into [Materialious](https://github.com/Materialious/Materialious) `v2` content-filter JSON files (`materialious-blocklist.json` and `materialious-combined.json`).

## Credits & License

- **Upstream Data**: [Override92/AiSList](https://github.com/Override92/AiSList) ([aisloplist.com](https://aisloplist.com)) — licensed under **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**.
  - The generated `materialious-blocklist.json` and `materialious-combined.json` files are derived from `AiSList/aislist_blocklist.txt` and `AiSList/aislist_warnlist.txt` and remain subject to **CC BY-NC 4.0** (attribution required, non-commercial use only). See [LICENSE](LICENSE).

## Import into Materialious

1. Open Materialious -> **Settings** -> **Filters**.
2. Paste one of these URLs into **Import Filters from URL** and click the checkmark:
   - Blocklist only:
     `https://raw.githubusercontent.com/SaturnFluff/materialious-aislist/main/materialious-blocklist.json`
   - Blocklist + Warnlist combined:
     `https://raw.githubusercontent.com/SaturnFluff/materialious-aislist/main/materialious-combined.json`
3. *(Optional)* Enable **Automatically update filter from URL** (the GitHub Action syncs daily at `06:00 UTC`).

## Local Conversion

```bash
python3 convert_aislist.py aislist_blocklist.txt -o materialious-blocklist.json
python3 convert_aislist.py aislist_blocklist.txt aislist_warnlist.txt -o materialious-combined.json
```

Pass `--pretty` for 2-space indented JSON (larger file size).

## Format Notes & Limitations

- **@handles vs `UC...` channel IDs**: Upstream `AiSList` currently contains `@handle` entries (no `UC...` channel IDs). In Materialious (`src/lib/filtering/schemas.ts`), `ChannelSchema` supports `channelHandle`, while `VideoSchema` only has `authorId` (`UC...`) and `authorUrl` (`/channel/UC...`)—not `channelHandle`.
  - `@handle` entries are mapped to `type: "channel"` (`field: "channelHandle"`, `operator: "equals"`).
  - `UC...` channel IDs (if present) are mapped to both `type: "video"` and `type: "channel"` (`field: "authorId"`, `operator: "equals"`).
- **Filter size**: `aislist_blocklist.txt` has ~89k entries (~1.6 MiB compact JSON). Materialious evaluates `condition.values.some(...)` per feed item in the browser.
