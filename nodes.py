"""ComfyUI adapters for the file-based talkinghead API."""
import io
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import av
import numpy as np
import torch
from ampixa_talkinghead.avatar import EMOTIONS, FPS, Avatar
from comfy.utils import ProgressBar
from PIL import Image
from scipy.io import wavfile

try:
    import comfy_api.latest as comfy_api
except ModuleNotFoundError as exc:
    if exc.name not in {"comfy_api", "comfy_api.latest"}:
        raise
    comfy_api = None

VideoFromFile = getattr(getattr(comfy_api, "InputImpl", None), "VideoFromFile", None)
log = logging.getLogger(__name__)


class LoadAvatar:
    CATEGORY = "talkinghead"
    FUNCTION = "load"
    RETURN_TYPES = ("AVATAR",)
    RETURN_NAMES = ("avatar",)
    DESCRIPTION = "Register the first portrait in the image batch. ComfyUI caches this output across speech renders."

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "renderer": (["auto", "realtime", "full"],)}}

    def load(self, image, renderer):
        if image.ndim != 4 or any(d == 0 for d in image.shape) or image.shape[-1] not in (3, 4):
            raise ValueError("talkinghead Load Avatar needs a nonempty RGB or RGBA IMAGE batch.")
        bar = ProgressBar(2)
        pixels = image[0, ..., :3].detach().to(device="cpu", dtype=torch.float32).numpy()
        if not np.isfinite(pixels).all():
            raise ValueError("talkinghead Load Avatar received non-finite pixel values.")
        with TemporaryDirectory(prefix="talkinghead-avatar-") as tmp:
            photo = Path(tmp) / "portrait.png"
            Image.fromarray(np.rint(pixels.clip(0, 1) * 255).astype(np.uint8)).save(photo)
            bar.update(1)
            try:
                avatar = Avatar(photo, renderer=renderer)
            except (ValueError, OSError, RuntimeError) as exc:
                raise RuntimeError(f"talkinghead Load Avatar could not register the portrait: {exc}") from exc
        bar.update(1)
        return (avatar,)


def _write_audio(audio, path):
    if not isinstance(audio, dict):
        raise ValueError("talkinghead Speak needs an AUDIO input with waveform and sample_rate.")
    waveform = audio.get("waveform")
    rate = audio.get("sample_rate")
    if not isinstance(rate, int) or rate <= 0:
        raise ValueError("talkinghead Speak needs a positive integer AUDIO sample_rate.")
    if not isinstance(waveform, torch.Tensor) or waveform.ndim != 3 or 0 in waveform.shape:
        raise ValueError("talkinghead Speak needs a nonempty AUDIO waveform shaped [batch, channels, samples].")
    # Float WAV preserves ComfyUI sample values and channels until upstream decodes the file.
    samples = waveform[0].detach().to(device="cpu", dtype=torch.float32).numpy().T
    if not np.isfinite(samples).all():
        raise ValueError("talkinghead Speak received non-finite audio samples.")
    wavfile.write(path, rate, samples)


def _decode_frames(movie, count, bar):
    with av.open(str(movie)) as container:
        stream = container.streams.video[0]
        if count < 1 or stream.average_rate != FPS:
            raise ValueError(f"talkinghead returned an unexpected video format ({count} frames, {stream.average_rate} fps).")
        # Allocate once. Stacking a list of frames doubles the peak memory cost for long clips.
        frames = torch.empty((count, stream.height, stream.width, 3), device="cpu", dtype=torch.float32)
        pixels = frames.numpy()
        decoded = 0
        for decoded, frame in enumerate(container.decode(stream), 1):
            if decoded > count:
                raise ValueError(f"talkinghead returned more than the expected {count} frames.")
            np.divide(frame.to_ndarray(format="rgb24"), 255, out=pixels[decoded - 1], dtype=np.float32)
            bar.update_absolute(80 + 20 * decoded // count)
        if decoded != count:
            raise ValueError(f"talkinghead returned {decoded} frames, expected {count}.")
        return frames


class Speak:
    CATEGORY = "talkinghead"
    FUNCTION = "speak"
    RETURN_TYPES = ("IMAGE", "AUDIO", "FLOAT") + (("VIDEO",) if VideoFromFile else ())
    RETURN_NAMES = ("frames", "audio", "fps") + (("video",) if VideoFromFile else ())
    DESCRIPTION = "Render the first audio clip at 25 fps. Connect video to Save Video, or frames, audio and fps to Video Combine."

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "avatar": ("AVATAR",),
            "audio": ("AUDIO",),
            "emotion": (["default", *EMOTIONS],),
            "head_motion": ("FLOAT", {"default": 1.0, "min": 0.0, "step": 0.05}),
            "gestures": (["none", "auto"],),
            "seed": ("INT", {"default": 1, "min": 0, "max": 2**32 - 1, "control_after_generate": True}),
        }}

    def speak(self, avatar, audio, emotion, head_motion, gestures, seed):
        with TemporaryDirectory(prefix="talkinghead-speak-") as tmp:
            wav, movie = Path(tmp) / "speech.wav", Path(tmp) / "avatar.mp4"
            _write_audio(audio, wav)
            # Upstream renders in one blocking call. Report completed stages, then actual decoded frames.
            bar = ProgressBar(100)
            bar.update_absolute(1)
            start = perf_counter()
            try:
                avatar.speak(wav, movie, emotion=None if emotion == "default" else emotion,
                             head_motion=head_motion, gestures=None if gestures == "none" else gestures, seed=seed)
                log.info("talkinghead Avatar.speak took %.3f s: %s", perf_counter() - start, avatar.last_stats)
                bar.update_absolute(80)
                frames = _decode_frames(movie, avatar.last_stats["frames"], bar)
                result = (frames, audio, float(FPS))
                if VideoFromFile:
                    # Keep the original encoded video alive for cached consumers after temp cleanup.
                    result += (VideoFromFile(io.BytesIO(movie.read_bytes())),)
                return result
            except (OSError, ValueError, RuntimeError) as exc:
                raise RuntimeError(f"talkinghead Speak failed: {exc}") from exc
