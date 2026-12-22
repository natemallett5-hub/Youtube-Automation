# Model handover · YouTube Automation

[Build rules](AGENTS.md) · [Plan and milestone tests](BUILD_PLAN.md)

**Start here.** Refresh the current snapshot in place when work changes. Append a short entry to the session log. Keep only verified facts, actionable decisions and open questions. Another model should be able to resume with a clean checkout and this file.

## Current snapshot

**Build progress** `██░░░░░░░` **22% · 2 of 9 milestones**. Each completed milestone counts once. The bar measures acceptance criteria, not hours. Update this section and the log with each milestone.

| Field | Last verified state |
|---|---|
| Updated | 2026-12-22 · Australia/Sydney · Codex |
| Repository | [natemallett5-hub/Youtube-Automation](https://github.com/natemallett5-hub/Youtube-Automation) · main |
| Base | `a5ca51f` · initial rules and handover |
| Objective | Original 18–90 minute narrated videos, starting with one anime pilot |
| Completed | M0 offline render and M1 validation, revision isolation and safe outputs |
| Upcoming | M2 narration, timing edits, provider cache and budget tests, then M3 event-based asset review |
| Spend and publishing | Zero spend. No remote generation or YouTube publishing. |
| Blocker | None for local development. No production media or paid service credentials required for tests. |

## Reproduce M0 and M1

Read [the quick start](README.md) and use fresh fixture and output locations. Python 3.12.16 and FFmpeg 7.1.6 were used for verification.

```sh
python3 -m studio fixture fixtures/demo
python3 -m studio render fixtures/demo/job.json
python3 -m unittest discover -s tests -v
```

The four generated colour cards and WAV tones produce 370 frames, 14.80 seconds on both streams and four SRT cues. Check `runs/example/timing/v1/` for the verified MP4, WAV, SRT and JSON. Eight tests covered the baseline, bad jobs, missing media, symlink escapes, timing, video trims, two jobs and a simulated final verification failure. The previous cut survived. Keep each revision immutable.

## Next session · M2

- Use `studio/render.py` and `studio/job.py` for a three-minute timing example with multiple shots per take. Replace one take and check every downstream cue, including the final end time.
- Add an offline voice adapter and a mock billable adapter with input-aware caching and a hard spend cap. Avoid live paid calls. Record tests and limitations here.
- Report progress as completed milestones out of nine with completed and upcoming tasks in updates. Preserve the distinction between offline fixtures and a real production.

## Evidence from the separate prototype

The following files were created during initial design work. Treat them as optional external inputs until they appear in the checkout.

| File | Purpose and limits |
|---|---|
| `Recap-Starter.zip` | Contains `Recap-Starter/render.py`, `scenes.json`, four PNGs, four offline Flite WAV takes, README, sample MP4 and SRT. Local render tested. Paid ElevenLabs mode untested. |
| `Anime-Recap-Blueprint.html` | Interactive runtime and word-budget planner. Its chapter JSON needs translation into spoken beats and assets before rendering. |
| `Anime-Historian-Playbook.md` | Research on eight reference videos across six channels, a 24-minute Ippo concept and 12 follow-up pitches. Pacing estimates used timed captions. Continuous playback was unavailable. |

**Verified 2026-12-22.** A clean copy of the starter archive was extracted in a temporary directory. The bundled MP4 and SRT were removed from that copy before rendering. Python 3.12.16 and FFmpeg 7.1.6 produced a new four-scene export and successfully decoded it. No paid provider was called.

The SHA-256 of the tested archive was `4e74edced5cda5d9489815a42370ec70c20bcdae2f03c128fcaa4a866c9fd9d1`.

Run the following only from the extracted `Recap-Starter/` directory in a disposable copy. The prototype replaces its own output files.

```sh
python3 render.py
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,sample_rate,channels -of json recap.mp4
ffmpeg -v error -xerror -i recap.mp4 -f null -
```

| Check | Observed result |
|---|---|
| Video | H.264, 1920 × 1080, 25 fps, 21.48 seconds |
| Audio | AAC, 48 kHz mono, 21.48 seconds |
| Captions | Four scene-level SRT cues starting at 0.00, 3.92, 9.96 and 16.20 seconds |
| Timing | 537 frames. Last caption ends at 21.28 seconds, followed by five frames of silence. |
| Limitations | One visual per take, fixed output names, no word alignment, no rights catalogue, no budget guard and no long-form reliability test. |

**Independent timing check.** Running the same external renderer with four generated colour cards and test tones produced 370 frames, four cues and 14.80 seconds on both streams. The export decoded successfully. The repository now includes its own fixture generator and renderer.

## Decisions and unresolved items

| Decision | Status | Reason or next action |
|---|---|---|
| One shared engine with per-channel profiles | Proposed architecture | Test isolation with synthetic profiles before real expansion. |
| First editorial pilot | Proposed | Ippo technique essay, 24 minutes, 3,960 words at 165 words per finished minute. Check episode evidence before narration. |
| First engineering stack | Implemented for local cuts | Python and FFmpeg keep local tests reproducible. No cloud account needed for M0. |
| Voice provider, source permissions and budget | Open before live production | Confirm licensed voice, approved materials and spending scope before using paid services or real media. |
| Publishing and analytics | Deferred | Keep the first deliverable local. No destination channel or upload schedule has been selected. |

## Session log

| Date | Contributor | Work and evidence | Next action |
|---|---|---|---|
| 2026-12-22 | Codex | Drafted the three repository documents and verified the separate offline demo. No production build claimed. | Implement and test M0 in the repository. |
| 2026-12-22 | Codex | M0 and M1 implemented in studio/ with README and eight tests. | Build the timing and speech tests for M2. |

## Update template

Replace stale entries in the snapshot, retain useful evidence and append one short log row. Copy the block below for a detailed checkpoint when needed. Reference a known base commit or a prior implementation commit. Never guess the hash of a commit still being written.

```markdown
### YYYY-MM-DD · contributor or model · milestone

- Branch and verified base revision —
- Requested outcome and acceptance test —
- Completed work and changed paths —
- Exact commands, environment and observed results —
- Failed checks, untested paths and reproducible errors —
- Decision, reason and alternatives still open —
- Output locations and safe resume or rollback steps —
- External actions, spend and remaining authorised scope —
- Blocker, owner and what can proceed independently —
- Next single task, starting file and expected result —
```

**Prompt for the next model**

> Read AGENTS.md, HANDOVER.md and BUILD_PLAN.md. Check the actual checkout against the current snapshot. Continue the first unblocked milestone within the user's request. Preserve existing work, test the result offline where possible and update HANDOVER.md with evidence and a concrete next step.
