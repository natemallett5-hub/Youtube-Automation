# YouTube Automation

Build an offline, narration-led review cut from local audio, stills and video. This early command-line version creates an MP4, a separate SRT, a WAV master, the input job and an edit timeline. It makes no network calls or uploads.

**Status.** The local renderer and narrator work. The first full edit, an 86-second essay with captions, score and effects, is in [edits/ippo-feint](edits/ippo-feint/README.md) and sets the quality bar. Clip matching, long episodes and publishing are not built yet.

[Milestones](BUILD_PLAN.md) · [Project rules](AGENTS.md) · [Progress and next tasks](HANDOVER.md)

## Try the four-scene test

Use Python 3.10+ and FFmpeg with FFprobe, libx264 and AAC on your PATH. No additional Python packages or keys are required. Run from the repository root.

```sh
python3 -m studio fixture fixtures/demo
python3 -m studio render fixtures/demo/job.json
python3 -m unittest discover -s tests -v
```

Open `runs/example/timing/v1/review.mp4` with `review.srt` alongside it. Expect four colour cards, four tones and 14.80 seconds at 1080p25. The tones test timing. For a spoken cut, use recordings as described below.

Create the fixture once. To rerun the same job, choose a fresh revision in the JSON or pass a different output root using `--runs runs/retry`. The renderer refuses to overwrite an existing revision. It verifies both streams and decodes the finished cut before moving it into place.

## Make a review cut

Create a job in an ignored local assets directory, with all source media beside the JSON or in subfolders. For example, use a six-second voice file with two stills and one video excerpt.

```json
{
  "schema_version": 1,
  "channel_id": "anime-01",
  "job_id": "reach",
  "revision": "v1",
  "scenes": [
    {
      "id": "opening",
      "audio": "take.wav",
      "text": "Watch the space between the fighters.",
      "shots": [
        {"visual": "wide.png", "at_frame": 0},
        {"visual": "footwork.mp4", "source_frame": 25, "at_frame": 50},
        {"visual": "inside.jpg", "at_frame": 100}
      ]
    }
  ]
}
```

Run `python3 -m studio render assets/job.json`. Each scene uses one local audio file and one single-line caption. Replace the recording when you change the words. The renderer ignores source video audio. Supply assets you have permission to use.

- IDs use 1–64 lowercase letters, digits, underscores or hyphens and start with a letter or digit. Scene IDs must be unique.
- Use WAV, FLAC, MP3 or M4A audio and PPM, PNG, JPEG, MOV or MP4 visuals. Keep paths relative to the job file. Use local, trusted media.
- All shot positions are integer frames on a 25 fps clock, relative to the scene. The first shot starts at zero. Optional video source offsets use the same time base. Clips must cover the selected duration, including the final five-frame pause when applicable.
- Audio is converted to mono 48 kHz. Each cue ends at the first whole frame covering the take. Five frames of silence follow. All later timestamps derive from the measured audio.
- The versioned job is a render manifest. The planning brief and legacy starter ZIP use different formats. Automatic clip search, word alignment, publishing and long-form reliability are future milestones.

## Try an offline synthetic voice

The fixture generator also writes `script.json`. If your FFmpeg build includes the Flite filter, generate two short spoken takes and render a second cut. This is a timing voice for drafts. A normal render with supplied recordings works without Flite.

```sh
python3 -m studio narrate fixtures/demo/script.json --voice rms
python3 -m studio render fixtures/demo/speech-v1.json
```

For your own narration script, follow the render job format above, omit each scene's `audio` and optionally set `spoken_text` for pronunciation. The narrator reads `spoken_text` when present and preserves `text` for the subtitle. It writes `<job_id>-<revision>.json` next to the script. Pass that file to `render`. Keep scripts and their generated manifests in a private folder such as `assets/`.

Edit a sentence and increment the revision to try a new take. The voice cache lives under `.cache/<channel_id>/<job_id>/` next to the script. It keys on spoken text and voice configuration. Verify shot offsets still fall inside the revised take. Renders currently re-encode all visuals. There is no paid provider in this build. Budget and failure behaviour use a mock with an in-memory allowance.

## Use the free narrator

Kokoro is a much more natural local voice. It costs nothing and sends nothing anywhere. Install the optional package and put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) in `assets/kokoro/`.

```sh
pip install kokoro-onnx
python3 -m studio narrate assets/script.json --engine kokoro
```

The default is a deep blend, `am_michael:55+am_onyx:45`. Pass `--voice` with a name or your own weights, `--speed` between 0.5 and 2, or `--models` for another folder. The cache also keys on the model files, so replacing a model makes new takes.

## Make a full edit

[edits/ippo-feint](edits/ippo-feint/README.md) adds word-timed captions, callouts, an original score, sound effects and 60 fps. Copy that folder to start another short essay, then change `script.json` and `cut.json`. These features are not part of the general renderer yet, which stays at 25 fps.

Keep footage, sound packs, voice models and finished videos in `assets/` or outside the repository. They are ignored by Git, and most may not be shared.

## Long timing regression

```sh
python3 -m unittest discover -s tests -p 'long_*.py' -v
```

This separate integration test renders two 1080p cuts in a temporary folder, covering two visual changes during a single take, the 180-second baseline and the 179-second revision. It verifies the captions after shortening the second take by one second. Allow time and local disk space for both exports.
