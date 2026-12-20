# Ranked Sources, Filters & Tagging Rules

## Source Priority Hierarchy

Always prefer higher-ranked sources when curating cuts and hero shots:

| Rank | Tier Label | Examples | Typical License / Credit |
| --- | --- | --- | --- |
| 1 | `personal_drive` | User's own phone/camera uploads in `raw/drive_upload/` | First-party owned; no external credit required |
| 2 | `open_license` | Wikimedia Commons (CC0 / CC-BY / CC-BY-SA), Unsplash free pages | Log author, license, and URL in `credits.md` |
| 3 | `royalty_free_stock` | Pexels (video/photo), Pixabay | Free to use; credit creator in `credits.md` as best practice |
| 4 | `official_press` | Event press releases, official galleries, official teasers/aftermovies | Editorial/attribution context; log source URL + owner |
| 5 | `third_party_yt` | Public YouTube clips via `yt-dlp` | Always log original URL, channel name, and timestamp used in `credits.md` |

## Optional API Keys & Fallbacks

Never hardcode or commit API keys. Check environment variables at runtime:

- `PEXELS_API_KEY`: Enables Pexels API search/download for 4K stock video & photos.
  - **Fallback without key:** Visit/fetch known Pexels page URLs directly or use Wikimedia Commons / Unsplash open pages.
- `UNSPLASH_ACCESS_KEY`: Enables Unsplash API search.
  - **Fallback without key:** Use direct Unsplash photo download endpoints or Wikimedia Commons high-res stills.
- `BRAVE_API_KEY`: Optional programmatic web search.
  - **Fallback without key:** Use the agent's built-in web search tool.

## Watermark & Quality Filters

1. **Blocked watermarked domains (NEVER download preview images):**
   - `gettyimages.*`, `shutterstock.*`, `alamy.*`, `istockphoto.*`, `stock.adobe.*`, `dreamstime.*`, `123rf.*`, `depositphotos.*`, `vecteezy.*` (pro/watermarked)
   - Instead, record the page URL under a `Reference-Only (Watermarked)` section in `credits.md` or `STATUS.md`.
2. **Minimum resolution thresholds (enforced by `media_kit.py curate`):**
   - **Photos / stills:** Minimum width `1000 px` (prefer `>= 2000 px` for zoom/pan crops; `>= 3000 px` for hero banners).
   - **Video:** Minimum height `720p` (prefer `1080p` or `4K`, H.264/MP4, progressive).
   - Quarantine smaller files into `raw/_low_res/` — **never delete** files in `raw/` without asking.
3. **Skip thumbnails & junk:**
   - Reject URLs containing small-thumbnail signatures (`_thumb`, `_small`, `150x`, `300x`, `w=400`, `maxresdefault` when a video stream is available).
   - Reject corrupted or truncated downloads (0 bytes or unreadable headers).

## `year_tag` Separation Rules

Every asset in `manifest.csv` and `credits.md` must carry a `year_tag`:

- `2026_current` (or `<YYYY>_current`): Verified from the current edition of the event.
- `2025_archive` (or `<YYYY>_archive`): From a previous edition of the same event or venue. **Must receive a visible on-screen label** (e.g., `2025 Archive`) whenever included in a draft edit.
- `evergreen_stock`: Generic city skyline, crowd, stage lighting, or B-roll with no edition-specific claim.
- `campus_evergreen`: Verified landmark/campus imagery that is timeless (e.g., main building, bridge, sea link).

## Large Video & Cloud Drive Guidance

- For YouTube videos longer than ~15 minutes, inspect metadata first (`yt-dlp --dump-json`) and pull short targeted segments (`--download-sections "*00:00:30-00:01:00"`) when possible instead of downloading multi-GB files.
- For multi-GB Google Drive 4K video dumps, recommend `rclone copy` into `raw/drive_upload/` rather than pulling individual files slowly through MCP.
- Always request `H.264 / MP4` compatible streams where practical (`bestvideo[vcodec^=avc1][height<=2160]+bestaudio[ext=m4a]/best[ext=mp4]`).
