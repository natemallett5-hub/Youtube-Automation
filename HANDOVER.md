# Model handover · YouTube Automation

[Build rules](AGENTS.md) · [Plan and milestone tests](BUILD_PLAN.md)

**Start here.** Refresh the current snapshot in place when work changes. Append a short entry to the session log. Keep only verified facts, actionable decisions and open questions. Another model should be able to resume with a clean checkout and this file.

## Current snapshot

| Field | Last verified state |
|---|---|
| Updated | 2026-12-22 · Australia/Sydney |
| Author | Codex · initial documentation |
| Repository | [natemallett5-hub/Youtube-Automation](https://github.com/natemallett5-hub/Youtube-Automation) · intended default branch `main` |
| Revision context | Initial documentation set. No implementation commit established. Check the current Git history at session start. |
| Objective | Build a reusable system for original 18–90 minute narrated videos. Start with an anime pilot and design for multiple channel profiles. |
| Active milestone | **M0 — reproducible offline baseline** |
| Completed here | The build plan, project rules and this handover. No renderer or assets are bundled with these three files. |
| Verified separately | A standalone four-scene demo rendered successfully from a fresh extraction. See the evidence below. |
| Current blocker | None for M0. Use generated fixtures if the separate archive is unavailable. |
| Spend and publishing | No paid run or YouTube posting is needed for the next task. Keep both disabled. |
| Next deliverable | A clean-checkout offline render command and a repeatable integration test. |

## Next session · M0

1. Read [AGENTS.md](AGENTS.md) and the M0 row in [BUILD_PLAN.md](BUILD_PLAN.md). In a checkout, inspect the current state before creating files.

   ```sh
   git status --short --branch
   git log -1 --oneline
   git ls-files
   python3 --version
   ffmpeg -version
   ffprobe -version
   ```

2. If a renderer already exists, run its documented tests first. If only the Markdown files exist, add a minimal Python runner, a four-scene offline fixture, an integration test, setup instructions and ignore rules for outputs, caches, local credentials and private media.
3. Use the separate starter only if available from a trusted project source. Its input is a JSON array of scenes. The example below is illustrative. The named assets are not included with the docs.

   ```json
   [
     {"text": "Watch the distance.", "visual": "assets/01.png", "audio": "assets/01.wav"},
     {"text": "Now watch the feet.", "visual": "assets/ring.mp4", "start": 2.5, "audio": "assets/02.wav"}
   ]
   ```

4. **Without the starter**, generate four original colour cards and local WAV tones of 2, 3, 4 and 5 seconds. Use captions such as “Test tone 1”. At 25 fps, add five silent frames after each take. Expect 370 frames, 14.80 seconds and four ordered cues. This tests timing only. Do not report it as a narration test.
5. Verify the result in a fresh output directory. Confirm that missing audio fails before the first render and that a failed test cannot damage a previous good file. Document the actual commands and results here.
6. Mark M0 complete only after someone can reproduce it from repository contents. Then start M1 with input validation and job isolation. A standalone ZIP test alone does not complete M0.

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

**Independent timing check.** Running the same external renderer with four generated colour cards and test tones produced 370 frames, four cues and 14.80 seconds on both streams. The export decoded successfully. The fixture generator and renderer still need to be made reproducible in the repository.

## Decisions and unresolved items

| Decision | Status | Reason or next action |
|---|---|---|
| One shared engine with per-channel profiles | Proposed architecture | Test isolation with synthetic profiles before real expansion. |
| First editorial pilot | Proposed | Ippo technique essay, 24 minutes, 3,960 words at 165 words per finished minute. Check episode evidence before narration. |
| First engineering stack | Proposed | Python and FFmpeg keep local tests reproducible. No cloud account needed for M0. |
| Voice provider, source permissions and budget | Open before live production | Confirm licensed voice, approved materials and spending scope before using paid services or real media. |
| Publishing and analytics | Deferred | Keep the first deliverable local. No destination channel or upload schedule has been selected. |

## Session log

| Date | Contributor | Work and evidence | Next action |
|---|---|---|---|
| 2026-12-22 | Codex | Drafted the three repository documents and verified the separate offline demo. No production build claimed. | Implement and test M0 in the repository. |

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
