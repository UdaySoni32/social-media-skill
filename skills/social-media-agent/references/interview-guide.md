# Adaptive Onboarding Interview Guide (Mode A)

Goal: Collect just enough preference context in **5–7 turns** so Mode B produces accurate, on-voice drafts from the very first run. Keep it fast, conversational, and skip anything already answered.

## Rules

1. **Ask one question at a time.** Never dump a 7-question wall of text.
2. **Offer a smart default.** Let the user approve with "yes" / "looks good" or tweak one phrase.
3. **Skip known facts.** If the user already stated their role, platforms, or style rules in the prompt, pre-fill those fields and move straight to what is missing.
4. **Confirm before locking.** Summarize in **6–10 bullets** and wait for explicit approval before setting `onboarding_complete: true` in `~/.social-media-skill/profile.md`.
5. **Fast-track shortcut.** If the user provides most answers upfront, switch to a single confirmation summary asking only what needs adjustment.

## Question Bank (5–7 Turns)

| # | Field | Prompt Template | Default Guess |
| --- | --- | --- | --- |
| 1 | Role & Audience | What do you build or cover, and who should these posts resonate with? | Tech / student builder sharing projects & event recaps with peers, founders, and recruiters |
| 2 | Priority Platforms | Which 1–2 platforms matter most right now (and preferred aspect ratios)? | Instagram Reels (9:16) + LinkedIn (4:5 or 16:9) |
| 3 | Deliverable Scope | Should I stop at research + captions, or handle the full media-to-draft pipeline? | Full pipeline: unwatermarked fetch, optional Drive merge, curate + contact sheets, draft `ffmpeg` cuts + `edit_plan.json`, captions + `credits.md` |
| 4 | Voice & Tone | How should your copy sound—and are there any instant turn-offs or punctuation rules? | Direct, human, concise, no robotic openers ("In today's fast-paced world…", "Excited to share…") |
| 5 | Platform Formatting | Any per-platform quirks (emoji level, hashtags, apostrophes, em-dashes, hook style)? | IG: punchy 1-line hook + clean breaks + 5–8 focused tags; LinkedIn: short builder perspective |
| 6 | Cloud Drive Source | Do you have a Google Drive folder where you'll drop raw phone/camera clips? (Optional) | Skip for now / specify folder name or ID later |
| 7 | Archive & Attribution | How should we handle older archive footage and third-party creator credits? | Clearly label archive clips (e.g., `2025 Archive`) and credit every creator in `credits.md` |

## Confirmation Gate Template

Before writing `onboarding_complete: true`, present:

```markdown
Here is the profile I will save to `~/.social-media-skill/`:
- Role & audience: ...
- Priority platforms: ...
- Deliverable scope: ...
- Core tone & taboos: ...
- Instagram style: ...
- LinkedIn style: ...
- Drive folder: ...
- Archive & attribution: ...

Approve to lock this in and proceed? (Reply "yes" or tell me what to adjust.)
```

Only after approval:
- Update `profile.md` with `onboarding_complete: true` and ISO `updated_at`.
- Update `voice.md` with approved tone/taboo/platform rules.
- Proceed immediately to Mode B if the user already gave an event/topic task.
