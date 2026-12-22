# Anime video production system · Build plan

[Project rules](AGENTS.md) · [Current state and next task](HANDOVER.md)

**Goal** — Turn a topic, runtime, channel profile and approved source material into a reviewable 18–90 minute YouTube video. Start with one English-language anime channel. Design for 25+ independent profiles sharing the same production tools.

**First useful release** — An editor can run a local job, inspect its script, replace a take or visual, resume the build and receive an MP4, captions, chapter times, evidence log and draft upload copy. The editor controls release.

This is a proposed roadmap. Use the handover for what actually runs. The reference creator’s reported scale is a design target. Revenue, ownership and the creator’s internal tools have not been independently verified.

## 1. Pilot and editorial direction

Start with **Why Ippo’s Best Punch Became a Countdown**. In the first 30 seconds, invite viewers to tap along with three evenly spaced punches, then leave the next beat empty. Use the gap to ask how a predictable rhythm helps a counterpuncher. Return to the timing test after explaining the adjustment. Check the fight against the anime before committing the script.

| Format | Runtime | Planning pace per finished minute | Story structure |
|---|---:|---:|---|
| Technique or character essay | 18–35 min | 160–175 words | Puzzle, evidence, counterexample, verdict |
| Chronological recap | 35–90 min | 145–165 words | Turning points, choices, consequences, recap |
| Background lore | 45–90 min | 130–145 words | A detail, its history, its wider meaning, quiet close |
| Alternate history | 30–75 min | 145–160 words | Label the hypothesis, change one event, trace the consequences |

These are starting estimates. At 165 words per finished minute, a 24-minute essay needs about **3,960 words**. This rate includes pauses. If a planner supplies a speech-only rate, use `minutes × spoken_wpm × (1 − pause_fraction)` instead. Never apply both adjustments. Measure the recorded narration before locking the edit.

**Second production test** — A 75-minute history of the anime through *Rising*, including *Champion Road* and *Mashiba vs. Kimura*. Track season and special IDs separately. Exclude manga-only material. Use the first pilot's research where relevant and write a new story around the timeline.

## 2. Proposed design

Start with a Python command-line runner, FFmpeg and FFprobe, versioned JSON files and a local job directory. SQLite can track job state and search the asset catalogue once multiple jobs exist. Use replaceable adapters for text generation, voice, alignment and retrieval. Keep the first run offline. Add a dashboard or hosted workers when measurements justify them.

| Stage | Input → output | What the operator checks |
|---|---|---|
| Brief | Profile + topic → `brief.json` | Runtime, format, audience, language, spoiler cutoff and spending limit |
| Research | Allowed notes and episode references → `events.jsonl` | Source locations, chronology, contradictions and gaps |
| Writing | Events + brief → `outline.json`, `script.json` | Opening, argument, evidence, chapter budgets and pronunciation |
| Voice | Approved script + voice settings → takes and timing data | Names, missing lines, changed words, tone and duration |
| Visuals | Timed lines + permitted assets → `timeline.json` | Correct event, useful image, permissions and reveal order |
| Assembly | Timeline + takes → chapter renders and final cut | Captions, aspect ratio, audio levels, timing and continuity |
| Delivery | Verified cut → review package | Full playback, evidence, credits, title and final human review |

**Keep research separate from media.** An event can be adequately sourced without any usable footage. The timeline should then request an original diagram, timeline, map or other approved illustration. If no suitable asset exists, return a specific review item.

### Data that crosses stages

- A channel profile owns the language, editorial format, voice, pronunciation list, visual settings, budget defaults and allowed asset pools. Snapshot the profile for each run.
- A job owns a stable ID, channel ID, target duration, source cutoff, input versions, run history, approvals and cost ledger. Keep job outputs under `runs/<channel_id>/<job_id>/<revision>/`.
- Each event has a source locator and an ID. Each spoken beat links to its chapter, evidence or stated interpretation, display text, spoken text and chosen take. Each visual links to an asset ID, usage record and source range.
- The planned timeline uses integer frames on a common clock. Record the actual audio sample count. Derive captions, chapter times and joins from that same clock.
- A stage result records its inputs, tool or model version, output paths, status, duration and cost. Reuse unchanged work. Changing an image should leave the paid narration intact.

### Example future job brief

This illustrates the intended interface. The existing standalone renderer accepts a scene list, so an adapter must translate between them.

```json
{
  "schema_version": 1,
  "job_id": "ippo-001",
  "channel_id": "anime-01",
  "topic": "Why Ippo’s Best Punch Became a Countdown",
  "format": "technique_essay",
  "language": "en",
  "target_seconds": 1440,
  "finished_wpm": 165,
  "scope": "Anime through the Sawamura fight in Rising",
  "include_manga_only": false,
  "voice_mode": "local",
  "max_spend_usd": 0,
  "auto_publish": false
}
```

## 3. Build sequence and acceptance tests

**Priority change · 2026-12-22.** M3–M8 were paused after M2 to produce a 90-second Hajime no Ippo benchmark. The owner approved it the same day and wants a whole video at that quality, so work resumes at M3. Use the [handover](HANDOVER.md) for creative review status and next steps. The benchmark is in [edits/ippo-feint](edits/ippo-feint/README.md). Each milestone should leave a working, testable path. Short technical fixtures are exempt from the production runtime range.

| ID | Deliverable | Acceptance test |
|---|---|---|
| M0 | Reproducible offline baseline | A clean checkout can render a four-scene fixture using local audio and images. A test verifies stream metadata, full decode and captions. No API key is needed. |
| M1 | Validated jobs and isolated output directories | Reject malformed or missing inputs before rendering. Run two jobs with overlapping filenames without overwrites. Preserve the previous good cut on failure. |
| M2 | Narration and edit timing | Render a three-minute sample with at least two visual changes under one take. Replace one take, rebuild the affected timing and verify all downstream captions. Test a mocked speech provider, cache hits and budget refusal. |
| M3 | Visual matching and review | Start with explicit event tags and source times. Test a valid clip, wrong opponent, premature spoiler, out-of-range trim, duplicate shot, unavailable asset and restricted asset. Produce an approved fallback or review item for each miss. |
| M4 | Research and writing | Generate the 24-minute pilot outline and a sourced chapter draft. Flag an intentionally incorrect fight result and unsupported dialogue. Demonstrate a human script review before paid narration. |
| M5 | First full production | Complete one 18–30 minute review package. Interrupt and resume one chapter. Measure cost and editing time. Review the complete export, record corrections and rebuild without repeating unchanged paid calls. |
| M6 | Long-form reliability | Run 60- and 90-minute timing fixtures and one real long-form edit. Verify chapter joins, captions near the end, disk usage, interrupted recovery and aggregate cost. |
| M7 | Multi-channel operations | Simulate 25 profiles with separate settings, asset permissions, budgets and outputs. Show retry, cancellation, queue limits and channel isolation before adding real channels. |
| M8 | Optional distribution and analytics | Preview the exact upload destination, visibility and metadata. Test duplicate prevention and failure recovery with mocks. Add actual publishing only within explicit owner authorisation. |

### Lessons from the benchmark

The 86-second cut tested the workflow by hand. These findings shape the later milestones and do not count as completed ones.

| Finding | Effect on the plan |
|---|---|
| Mapping footage by eye took most of the editing effort. | M3 should log source shots, their cuts and what they show before matching. |
| Two shots ran past a cut in the source. | M3 trims must check source cuts as well as clip length. |
| Captions, callouts, score, effects and 60 fps were needed for a watchable result. | Promote them into the renderer before M5. |
| The score followed a changed script. Shots and effects did not. | Tie shots and effects to spoken words instead of fixed frames before M5. |
| 86 seconds at 60 fps took roughly six to nine minutes to render. | M5 needs per-chapter renders that can resume. At this speed an 18-minute video takes about one and a quarter to two hours. M6 should measure a full 60 fps episode. |
| The owner caught lag, heavy bass and laser-like hits that measurements missed. | Keep a human listening step in every milestone that changes sound. |

**Costs so far.** No paid calls. The narrator, speech recognition and score all run locally.

## 4. Release checks and feedback

Proposed pilot tolerances are within 5 seconds for a three-minute test and within 2% for a full episode. Treat an advertised exact runtime as a separate editorial check. Target 1080p, 60 fps for finished cuts and 25 fps for drafts, H.264 video and 48 kHz AAC audio initially. Verify full decoding, stream duration difference within one frame, non-overlapping captions, −14 LUFS within 1, true peak below −1 dBTP, no more than six large brightness swings a second and no unapproved media in the release package.

Record words, speech minutes, generation charges, render time, peak disk use, manual fixes and review minutes per finished minute. Keep projected costs separate from invoiced charges. A provider failure with an unknown charge requires reconciliation before retrying.

When real performance data is available, compare similar traffic sources and video lengths. Review click-through rate, retention at 30 seconds and the first payoff, average minutes watched and end-screen clicks. Change one major creative variable per test. Treat results as hypotheses for the next original video.

**Defer until needed** — A public dashboard, cloud infrastructure, bulk channel launches, automated posting and revenue projections are outside the first release. Start by proving a single well-edited video can be produced and revised reliably.
