"""Short narration for the generated colour cards."""


def script():
    return {
        "schema_version": 1, "channel_id": "example", "job_id": "speech", "revision": "v1",
        "scenes": [
            {"id": "intro", "text": "Watch the colours change twice while this sentence plays.",
             "shots": [{"visual": "1.ppm", "at_frame": 0},
                       {"visual": "2.ppm", "at_frame": 15},
                       {"visual": "3.ppm", "at_frame": 30}]},
            {"id": "outro", "text": "The next cut starts when the recording ends.",
             "shots": [{"visual": "4.ppm", "at_frame": 0}]}
        ]
    }
