# YouTube Automation

Build an offline, narration-led review cut from local audio, stills and video. This early command-line version creates an MP4, a separate SRT, a WAV master, the input job and an edit timeline. It makes no network calls or uploads.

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
