# Platform Specifications & Pacing Guide

Default encoding targets for `ffmpeg` draft exports (`exports/*.mp4`):
- **Container:** MP4 (`-movflags +faststart`)
- **Video Codec:** H.264 (`libx264`), pixel format `yuv420p`, `preset medium` (or `veryfast` for rapid drafts), `crf 20–23`
- **Frame Rate:** `30 fps` (match `60 fps` only if all source clips are 60 fps and requested)
- **Audio:** AAC, `48 kHz`, `128–192 kbps` stereo (or silent `anullsrc` track when clips lack audio so concat stays clean)

## Spec Matrix

| Platform | Aspect Ratio | Resolution | Ideal Length | Hook Window | Key Safe Zone / Notes |
| --- | --- | --- | --- | --- | --- |
| **Instagram Reels** | `9:16` | `1080x1920` | `15–30s` (recap: `22–28s`) | First `1.5s` | Keep text away from bottom ~25% and right ~15% UI chrome |
| **Instagram Carousel** | `4:5` | `1080x1350` | `5–10` slides | Slide 1 headline | Consistent margins; alternate photo + callout card |
| **LinkedIn Video** | `4:5` or `16:9` | `1080x1350` (`4:5`) / `1920x1080` (`16:9`) | `35–60s` (draft: `40–50s`) | First `3s` | Burned-in captions recommended (autoplay muted) |
| **LinkedIn Image / Doc** | `4:5` | `1080x1350` | `1` hero or `4–8` page PDF | Top third | Crisp high-contrast typography, readable on mobile |
| **YouTube Shorts** | `9:16` | `1080x1920` | `20–45s` | First `1.5s` | Keep titles concise (< 60 chars); loop ending if possible |
| **X (Twitter) Video** | `16:9` or `1:1` | `1920x1080` / `1080x1080` | `15–45s` | First `2s` | Front-load the payoff; tight caption copy (< 260 chars) |

## Pacing & Edit Structure

### High-Energy Event Recap Reel (`IG Reels`, ~22–28s)
1. **0–3s (Hook / Establishing):** High-impact aerial or hero reveal with bold 1-line title overlay.
2. **3–14s (Rapid Montage):** `1.2–2.2s` cuts across standout exhibits, action moments, and crowd scale.
3. **14–17s (Transition Bridge):** City/skyline/travel beat connecting venue A to venue B.
4. **17–25s (Drop / Climax):** High-energy evening/stage lights, fast rhythmic cuts (`0.8–1.8s`).
5. **25–28s (Clean Button):** Strong final frame with concise location/date tag.

### Builder / Professional Cut (`LinkedIn 4:5`, ~40–50s)
1. **0–5s (Context):** Calm aerial / establishing shot setting place and edition.
2. **5–35s (Substance):** `3–5s` steady shots focused on hardware, AI/robotics demos, engineering detail, or keynote energy—let viewers read overlays.
3. **35–45s (Takeaway & Close):** Crisp still or pullback shot with a concise closing line.

## `edit_plan.json` Schema

Every draft build emits `exports/edit_plan.json` so the user can recreate or polish the edit in CapCut or DaVinci Resolve:

```json
{
  "kit_slug": "example-event",
  "created_at": "2026-12-20T00:00:00Z",
  "deliverables": [
    {
      "name": "instagram_reel_draft",
      "output": "exports/instagram_reel_draft.mp4",
      "resolution": "1080x1920",
      "fps": 30,
      "target_duration_s": 25,
      "clips": [
        {
          "order": 1,
          "file": "raw/example_opener.mp4",
          "source_tier": "third_party_yt",
          "year_tag": "2026_current",
          "in_s": 2.0,
          "out_s": 5.0,
          "transition": "cut",
          "overlay_text": "Location · Dec 2026",
          "beat_cue": "intro_swell"
        }
      ]
    }
  ]
}
```
