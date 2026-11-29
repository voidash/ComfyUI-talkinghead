"""Compare two 25 fps movies, including every displayed RGB frame in both files."""
import argparse
import hashlib
import json
import math
from itertools import zip_longest

import av
import numpy as np


def psnr(values, squared_error):
    return 10 * math.log10(255**2 * values / squared_error) if squared_error else "infinite"


def compare(reference, workflow):
    hashes = [hashlib.sha256(), hashlib.sha256()]
    total_error = total_values = count = worst_error = 0
    below_threshold = []
    with av.open(reference) as left, av.open(workflow) as right:
        for movie in (left, right):
            if movie.streams.video[0].average_rate != 25:
                raise ValueError(f"Expected 25 fps in {movie.name}")
        for index, pair in enumerate(zip_longest(left.decode(video=0), right.decode(video=0))):
            a, b = pair
            if a is None or b is None:
                raise ValueError(f"Different frame counts at frame {index}")
            if a.pts * a.time_base != b.pts * b.time_base:
                raise ValueError(f"Different presentation timestamps at frame {index}")
            a, b = (np.ascontiguousarray(frame.to_ndarray(format="rgb24")) for frame in pair)
            if a.shape != b.shape:
                raise ValueError(f"Different image dimensions at frame {index}")
            for h, pixels in zip(hashes, (a, b)):
                h.update(pixels)
            error = int(np.square(a.astype(np.int32) - b).sum(dtype=np.int64))
            if error and psnr(a.size, error) < 40:
                below_threshold.append(index)
            count += 1
            total_values += a.size
            total_error += error
            worst_error = max(worst_error, error)
    if not count:
        raise ValueError("The videos contain no frames")
    return {
        "frames": count, "frame_shape": list(a.shape), "fps": 25,
        "squared_error": total_error, "values": total_values,
        "psnr_db": psnr(total_values, total_error), "worst_frame_psnr_db": psnr(a.size, worst_error),
        "zero_based_frames_below_40_db": below_threshold, "rgb_sha256": [h.hexdigest() for h in hashes],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("workflow")
    args = parser.parse_args()
    print(json.dumps(compare(args.reference, args.workflow), indent=2))
