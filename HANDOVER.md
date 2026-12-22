# Model handover · YouTube Automation

[Build rules](AGENTS.md) · [Plan and milestone tests](BUILD_PLAN.md)

**Start here.** Refresh the current snapshot in place when work changes. Append a short entry to the session log. Keep only verified facts, actionable decisions and open questions. Another model should be able to resume with a clean checkout and this file.

## Current snapshot

**Build progress** `███░░░░░░` **33% · 3 of 9 milestones**. Each completed milestone counts once. The bar tracks milestone acceptance. Remaining effort varies by milestone. Update this section and the log with each milestone.

| Field | Last verified state |
|---|---|
| Updated | 2026-12-22 · Australia/Sydney · Claude |
| Repository | [natemallett5-hub/Youtube-Automation](https://github.com/natemallett5-hub/Youtube-Automation) · main |
| Base | `17b95e8` on main, plus the panel tools and reference measurements |
| Objective | Original 18–90 minute narrated videos, starting with one anime pilot |
| Completed | M0 offline render, M1 isolated validated jobs and M2 speech, timing and mock cost checks |
| Upcoming | A whole YouTube video at the quality of `ippo-feint-v4-60fps`, which the owner has approved as the benchmark. Start with M3. |
| Spend and publishing | No paid calls or YouTube publishing authorised. Keep review media private. |
| Blocker | A full video needs far more footage than the four clips supplied. Footage rights are uncleared, so no public release. |

## Reproduce M0 and M1

Read [the quick start](README.md) and use fresh fixture and output locations. Python 3.12.16 and FFmpeg 7.1.6 were used for verification.

```sh
python3 -m studio fixture fixtures/demo
python3 -m studio render fixtures/demo/job.json
python3 -m unittest discover -s tests -v
```

The four generated colour cards and WAV tones produce 370 frames, 14.80 seconds on both streams and four SRT cues. Check `runs/example/timing/v1/` for the verified MP4, WAV, SRT and JSON. Eight tests covered the baseline, bad jobs, missing media, symlink escapes, timing, video trims, two jobs and a simulated final verification failure. The previous cut survived. Keep each revision immutable.

## Reproduce M2

After the quick start, run the following from the repository root. The first two commands require the optional FFmpeg Flite filter. The long regression uses tones and runs independently.

```sh
python3 -m studio narrate fixtures/demo/script.json --voice rms
python3 -m studio render fixtures/demo/speech-v1.json
python3 -m unittest discover -s tests -p 'long_*.py' -v
```

- **Passed** — 13 quick tests at M2, now 15 with Kokoro, including the eight above, plus one long integration test. All ran locally. Flite was available. A short spoken example used three shots in one take. The separate three-minute test produced 4,500 frames, then 4,475 after one take was shortened. All eight caption ranges across the two revisions matched.
- **Voice cache** — A mock edit regenerated one take and reused three. Changing channels or voice settings generated new takes. Zero budget blocked the simulated paid call. An uncertain result blocked a repeat within the same session.
- **Manual check** — The offline pipeline produced a separate 20.76-second boxing diagram preview, 519 frames, matching audio and video durations. The preview and graphics are external to the repository.
- **Limits** — Scene-level captions only. A revised cut re-encodes all visuals. Budget and unknown outcomes are in-memory simulations. A durable ledger and explicit spending authority are needed before connecting a paid service. No long-form episode, production TTS, live channel integration or upload has been tested.

## Current priority · quality before scale

**Owner direction, 22 December 2026** — The short essay passed. The goal is now a whole YouTube video at the same quality. Feature work may resume, as long as each step serves that video. The process below produced the benchmark and still applies to new cuts.

1. Revisit the reference openings, especially the Rick Grimes and Captain America fighting-style essays. Record timings and distinguish observations from editorial choices. If playback fails, limit claims to available evidence.
2. Create an original hook, argument and payoff. Direct the narrator, use story-specific permitted imagery, cut to the words and mix music and effects around the narration. Avoid the prior static technical demo approach.
3. Review the rendered video for narrative, speech, picture, transitions, captions and mix. Record each reviewed revision, its defects, the changes made and the result. Keep revising until it is comparable or an external dependency requires owner action. A render alone does not pass this check.
4. Record the quality decision separately from technical tests. Automate only what survives review.

### Footage cut · `ippo-feint-v4-60fps`

[Script, cut list, build steps, evidence and provenance](edits/ippo-feint/README.md) · [What the owner approved and rejected](REFERENCE_NOTES.md). Unlike the illustrated pilot, this edit rebuilds from the repository plus the owner's footage and sound pack. The video itself is outside version control and was delivered to the owner in chat.

| Review item | Status |
|---|---|
| Sound effects and mix | **Approved by the owner**, 22 December 2026, on v4 |
| Smoothness | Owner reported lag in v1. No complaint since the 60 fps version. |
| Whole video | **Approved by the owner as the quality benchmark**, 22 December 2026. Minor tweaks may follow. |
| Release | Not authorised |

- **Contents.** 86.48 s, 227 words, 157 per finished minute, 47 shots, 77 caption phrases, 34 effect placements. Local Kokoro narration, original score, owner-supplied punch pack. No paid calls.
- **Verified.** `finish.py` passed. H.264 1920 × 1080 at 60 fps, 5,189 frames, full decode, streams within one frame, −14.3 LUFS, −2.8 dBTP, 5 brightness swings a second against a limit of 6, captions in order. Speech recognition matched 221 of 227 words in the finished mix. SHA-256 `6e2bbf03efd2d920936597c0e9e82bae70c3cfcd8b28ecfdc77b09f0b4c0c7ea`.
- **Not verified.** The model that made it cannot hear. Levels were set by measurement and frames were sampled by eye, so tone, taste and pacing rested on the owner.

| Revision | What changed | Outcome |
|---|---|---|
| v1 · 25 fps | First cut from the footage. SHA-256 `adaf1b70…` | Owner found it laggy. An anti-strobe filter was blending old frames into the finale, and slow motion repeated frames. |
| v2 · 60 fps | In-between pictures from optical flow, smear removed. SHA-256 `46672e2d…` | Lag resolved. Owner found the generated impacts and deep bass too much. |
| v3 · 60 fps | Punches lifted from the Sendo clip | Rejected. They sounded like lasers, because each carries a whistle falling from about 1 kHz to 300 Hz. |
| v4 · 60 fps | Owner's AVA punch pack, high-passed at 95–200 Hz | Sound approved |

**Known limits**

- Shot and effect positions in `cut.json` are manual and do not follow a changed script. The score does.
- Generated pictures can wobble at the edge of a fast glove for one frame. Big pose jumps still snap, by design.
- Captions, callouts, 60 fps and the music and effects mix live in the edit folder. The general renderer in `studio/` is still 25 fps, narration only.
- A 60 fps render took roughly six to nine minutes on two CPU cores. Expect a long episode to need resumable chapters.

### Before any release

Owner asked what uncleared footage means and has been told the risks. No decision yet.

- YouTube can block, track or monetise a video for the rights holder through Content ID. A claim is not a strike, but a valid removal request is. See [Content ID claims](https://support.google.com/youtube/answer/6013276) and [disputes](https://support.google.com/youtube/answer/2797454).
- Australian fair dealing covers criticism or review, needs a credit and does not cover clips used only as illustration. See [section 103A](https://www5.austlii.edu.au/au/legis/cth/consol_act/ca1968133/s103a.html) and [a university summary](https://www.une.edu.au/copyright/basics/fair-dealing). This is a project note, not legal advice.
- Offered next steps are an on-screen source credit, shorter clips with more diagrams, and a private upload to see what Content ID flags. The cut has no on-screen credit yet. Each upload needs the owner's explicit go-ahead.

### Episode footage · source notes

The four uploads contain 651.08 seconds of video before trimming, including titles, credits and overlapping sequences. The available fights support a new opening question about the feint before the Gazelle Punch. Preserve the earlier illustrated pilot as a separate revision. Use the training file for the bag and practice cutaways. The square short is optional. Keep original files private. Source audio stays out of the mix. An upload enables this private edit. Clear distribution separately.

- First Dempsey Roll file, around 1:45–2:50 and 3:15–3:35. The weave and weight transfer lead into the finish against Ponchai. See the [episode 62 exchange with the coach](https://www.springfieldspringfield.co.uk/view_episode_scripts.php?episode=s01e62&tv-show=hajime-no-ippo-2000).
- Sendo file, around 1:22–1:40 and 2:20–3:15. Check the closing distance, body shot, guard reaction, rising punch and finish in sequence. The guard is particularly clear at 2:28–2:32. See the [episode 75 account of the combination](https://www.springfieldspringfield.co.uk/view_episode_scripts.php?episode=s01e75&tv-show=hajime-no-ippo-2000). The upload is a recap edit, so use its own clock.
- Used in the cut as a visual callback. Show the feint once in the opening, then let the viewer follow the gloves through the same movement in context. The claim about its importance is the narrator's reading.

### Illustrated pilot · reviewed 22 December 2026

[Reference timing and creative brief](REFERENCE_NOTES.md) · See the private deliverables `Ippo-90s.mp4`, `Ippo-90s.srt` and `Ippo-Edit-Kit.zip` in the original work session. They are outside version control. If resuming in another environment, request the edit kit with the source footage. It contains local rebuild scripts and separate narration, music, effects and mix tracks. The repository renderer has not integrated this one-off edit.

- **Rough pass.** The owner specifies ee-po. Use `Ippo` or `Ippo's` for display. For the AI Voice Generator deep preset, `Ee-poh` worked alone, but the title sounded like ay-poh. Replaced that line using `Hajime no Eepoh`, realigned it and confirmed the new read by ear. Keep overrides in `spoken_text` in the production pipeline. Also spaced the three later calls 0.92 s apart and left the fourth impact out at 58.36 s.
- **Reviewed pass.** Listened to the entire exported soundtrack, inspected the midpoint of all 59 shots and sampled picture and audio together at five-second picture intervals. The 247 words give 164.7 words per finished minute. The opening test, guard viewpoint, missing impact and leg examination make the argument readable. The 34 unique illustrations use original demonstration athletes. Repeated poses and camera moves cannot show the full continuous counter. No claim of visual parity or release approval. The source comparison cannot establish audio parity either.
- **Verified.** FFprobe reported H.264, 1920 × 1080, 25 fps, 2,250 frames and AAC stereo at 48 kHz. Both streams measured 90.000 s. FFmpeg full decode with `-xerror` passed. EBU R128 measured −14.3 LUFS integrated and −1.9 dBTP. All 88 phrases matched the 247 display words and landed on frame boundaries without overlap. The 34-file ZIP passed integrity testing. A fresh extraction reproduced the voice WAV and both caption files byte for byte. The 59 shot and 18 source selection ranges each cover 0–90 s without gaps.
- **Rebuild.** In a fresh private extraction, read README.md. Use Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Open Sans Extrabold and FFmpeg 7.1.6. Run `python3 edit.py`, `python3 timing.py`, `python3 score.py`, `bash encode.sh Ippo-90s` and `python3 check.py` in order. Preserve the reviewed MP4 separately. Its SHA-256 is `0239a51d91c31b0501a747fac9057c67821243fd93238481d6f7e66ea85a4384`.
- **Earlier handoff, superseded by the four uploads.** Accept a longer upload without asking for pre-trimmed clips. Begin with Source-selects.csv inside the private kit. Inspect the actual footage, record source timecodes and usage scope, distinguish the first miss from the later adjustment, and check the leg examination. Use the reviewed audio timeline as a starting point. Keep unresolved shots flagged. Verify the replacement cut end to end. No YouTube upload or new spending authorised.

## Next steps · one full video at benchmark quality

The owner wants manga panels and freeze-frames alongside clips. [Measured reference videos](REFERENCE_NOTES.md) support that, since the closest one is about half stills. Plan an 18-minute video at 2.2 seconds a shot.

| Part | Shots | Screen time |
|---|---:|---:|
| Moving clips | about 245 | 9 min |
| Stills, all with slow movement | about 245 | 9 min |
| Total | about 490 | 18 min, about 2,800 words |

A starting split for the stills is 100 manga-style panels, 90 anime freeze-frames or cut-outs and 55 framed pictures or diagrams. That split is a proposal, not a measurement. Stills should change every two to three seconds like clips. The four supplied clips hold 651 seconds in total, including titles and overlaps, and the benchmark already used the best of them. Panels are redrawn from the supplied anime by [panels.py](edits/shared/panels.py), so no manga scans are needed. They carry the same rights risk as the footage. Real pages must come from copies the owner has bought, never from scan sites. By chapter title, the end of the Sendo rematch is in volume 30 of the Japanese edition.

1. Agree the topic, length and footage with the owner. Ippo vs Sendo at 18 minutes is proposed, not confirmed. The 15-second manga-style test passed. The planned topic is in [BUILD_PLAN.md](BUILD_PLAN.md).
2. Build M3 below, starting with a shot log that records source cuts and what each shot shows.
3. Tie shots and effects to spoken words in place of fixed frames, so a script change does not mean re-cutting by hand.
4. Move word-timed captions, the music and effects mix, and 60 fps into `studio/` in small tested steps, with chapters that can resume.
5. Produce one chapter, have the owner review it, then continue.

## M3 · now unblocked

1. Read the M3 acceptance row in [BUILD_PLAN.md](BUILD_PLAN.md). Start a separate asset catalogue and matching module alongside `studio/job.py`. Keep the current explicit render manifest usable.
2. Map each requested beat to an event, opponent, reveal time and required length. Filter by allowed channel, usage record, event, reveal order and clip bounds before ranking. Track repeated ranges. Produce a permitted fallback or a review item with a reason for each miss.
3. Test valid match, wrong opponent, premature reveal, trim overflow, duplicate shot, missing file and restricted rights with generated assets. Re-run the existing suites. Update this snapshot and session log with the new evidence.
4. Keep progress updates in the form of a nine-step bar plus completed and upcoming work. Count a milestone only once its acceptance checks pass.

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
| Voice provider | Local Kokoro blend, approved with the benchmark | Kokoro runs offline under Apache 2.0. Two quick tests cover it with a mock engine. |
| Source permissions and budget | Open before release | Confirm approved materials and spending scope before publishing or using paid services. |
| Sound effects library | Decided | Owner's AVA punch pack, stored privately. See the licence terms in the [edit notes](edits/ippo-feint/README.md). |
| Output frame rate | 60 fps for finished cuts | Owner request. 25 fps stays as the edit clock and draft rate. |
| Publishing and analytics | Deferred | Keep the first deliverable local. No destination channel or upload schedule has been selected. |

## Session log

| Date | Contributor | Work and evidence | Next action |
|---|---|---|---|
| 2026-12-22 | Codex | Drafted the three repository documents and verified the separate offline demo. No production build claimed. | Implement and test M0 in the repository. |
| 2026-12-22 | Codex | M0 and M1 implemented in studio/ with README and eight tests. | Build the timing and speech tests for M2. |
| 2026-12-22 | Codex | M2 local narration, scoped take cache, mock budget checks and three-minute retiming passed. | Implement M3 matching and review. |
| 2026-12-22 | Codex | Owner prioritised a reviewed 90-second cut over further automation. Engineering stays at 3/9. | Examine the references and develop the first editorial cut. |
| 2026-12-22 | Codex | Added REFERENCE_NOTES.md with eight timed openings, playback limitations and the original rhythm test. Four selected takes aligned at word level. | Finish the illustrated edit, check sync and compare. |
| 2026-12-22 | Codex | Owner corrected pronunciation to ee-po. Regenerated all four affected takes in AI Voice Generator and realigned 247 words with PocketSphinx 5.0.4. | Confirm pronunciation and cut to the new audio. |
| 2026-12-22 | Codex | Reviewed the rough voice, corrected the title pronunciation and adjusted the count. | Check the final exported mix and picture. |
| 2026-12-22 | Codex | Reviewed the complete 90-second soundtrack and sampled every illustrated shot. Technical checks passed. Created and tested the private edit kit. | Await longer footage to replace the illustrations and reassess motion. |
| 2026-12-22 | Codex | Inspected four uploaded videos and matched two exchanges to the episode accounts. Reframed the test around the Sendo feint. | Narrate the revised script and edit the actual footage. |
| 2026-12-22 | Claude | Added the Kokoro narrator and `edits/ippo-feint`. Rendered and checked `ippo-feint-v1`. 15 quick tests and the long timing test passed on Python 3.13 and FFmpeg 6.1.1. | Owner watches the cut and marks what to change. |
| 2026-12-22 | Claude | Owner reported lag. Rendered `ippo-feint-v2-60fps` with generated in-between pictures and removed the smear. Release checks passed. | Owner compares v2 with v1. |
| 2026-12-22 | Claude | Owner asked for lighter effects from the clips. Rendered `ippo-feint-v3-60fps`. Release checks passed. | Owner reviews the sound. |
| 2026-12-22 | Claude | Owner rejected the clip sounds and supplied the AVA punch pack. Rendered `ippo-feint-v4-60fps`. Release checks passed. | Owner reviews the sound. |
| 2026-12-22 | Owner | Approved the v4 sound, then the whole cut for now with minor tweaks possible later. Asked for all documents to be updated and for a whole video at this quality. | Agree topic, length and footage, then build M3. |
| 2026-12-22 | Claude | Measured cuts and motion in the two fighting-style references by playing them. The closest match is about half stills, at 2.3 seconds a shot. | Get manga pages for the 15-second test. |
| 2026-12-22 | Claude | Made a 15-second manga-style test from the Sendo clip. Owner called it really good and wants more tone in the voice later. Saved the panel tools with tests. | Confirm the topic, then write the full script. |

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
