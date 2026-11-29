# talkinghead for ComfyUI

Turn a portrait and a speech recording into a 25 fps talking-avatar video. Connect **Load Image → talkinghead Load Avatar → talkinghead Speak → Save Video**, then connect **Load Audio** to **Speak**. Click **Run** to preview the result in Save Video. The example writes an MP4 under `ComfyUI/output/video/`.

[![The five-node workflow in ComfyUI, with the source portrait, audio player and a rendered video preview](example_workflows/talkinghead.png)](example_workflows/talkinghead.png)


> Tested end to end at talkinghead `a61c5e3`. The pin is `41fa7b6`, which adds only a fallback for older onnxruntime versions (common in existing ComfyUI environments) and README changes.

## Install

Use Git and the Python environment that runs ComfyUI. The clean install below used uv, Python 3.12 and FFmpeg on an Apple silicon Mac. For a new host, run these commands in an empty working directory.

```sh
git clone --depth 1 --branch v0.46.0 https://github.com/Comfy-Org/ComfyUI.git
uv venv --python 3.12 --seed .venv
uv pip install --python .venv/bin/python -r ComfyUI/requirements.txt
```

Clone the pack into `ComfyUI/custom_nodes`. The reviewed local checkout can be installed immediately. After publication, use `https://github.com/Ampixa/ComfyUI-talkinghead.git` as the clone source.

```sh
git clone ~/github/ComfyUI-talkinghead ComfyUI/custom_nodes/ComfyUI-talkinghead
uv pip install --python .venv/bin/python -r ComfyUI/custom_nodes/ComfyUI-talkinghead/requirements.txt
```

For an existing host, use its actual paths in the clone and install commands. Restart ComfyUI after installation. The pack installs a tested Git revision of talkinghead. ComfyUI manages torch. The first render downloads model files from Hugging Face (about 173 MB on Apple silicon) and prepares the renderer. [Upstream runtime and weights](https://github.com/Ampixa/talkinghead/tree/a61c5e346dc5ac40f1149bebaefcf87ac477e2b2)

## Run the example

From the directory containing `ComfyUI/` and `.venv/`, fetch the two example inputs. These files are also available under `examples/` in the talkinghead source.

```sh
examples=https://raw.githubusercontent.com/Ampixa/talkinghead/a61c5e346dc5ac40f1149bebaefcf87ac477e2b2/examples
curl -fL "$examples/faces/face04.jpg" -o ComfyUI/input/face04.jpg
curl -fL "$examples/audio/english_female_2.wav" -o ComfyUI/input/english_female_2.wav
(cd ComfyUI && ../.venv/bin/python main.py)
```

Open the address printed by ComfyUI and drag the workflow JSON onto the canvas. The example fixes seed 1 and uses the package's default emotion sequence. You can also select your own files in Load Image and Load Audio. [Example workflow](example_workflows/talkinghead.json)

### Pixel-exact comparison with the Python API

ComfyUI and talkinghead use different JPEG decoders. To reproduce the command-line render pixel for pixel on the tested Mac, give Load Image a lossless copy of the pixels talkinghead reads from the original JPEG. Run this in the same working directory.

```sh
.venv/bin/python - <<'PYTHON'
import cv2
photo = cv2.imread("ComfyUI/input/face04.jpg", cv2.IMREAD_COLOR)
if photo is None or not cv2.imwrite("ComfyUI/input/face04-lossless.png", photo):
    raise OSError("Could not convert face04.jpg to a lossless PNG")
PYTHON
```

Refresh ComfyUI and open the pixel-exact workflow. It uses the same resolution, recording, render settings and seed. [Pixel-exact workflow](example_workflows/talkinghead-pixel-exact.json)

## Controls and outputs

| Control | Behavior |
| --- | --- |
| Renderer | `auto` selects the upstream backend. `realtime` requests the smaller renderer. `full` requests the full PyTorch renderer. ComfyUI caches registration so a new audio clip or seed can reuse the same avatar. |
| Emotion | `default` uses the package's expression sequence. The eight named choices come from the installed package. |
| Head motion | `0` holds the head pose still, `1` is the photo default, and larger values increase movement. |
| Gestures | `none` uses ordinary speech motion. `auto` adds gestures from speech prosody. |
| Seed | Controls motion sampling. Choose `fixed` under “control after generate” to reuse the seed. |

Load Avatar takes the first image in a batch. Speak animates the first recording in an audio batch and passes the original AUDIO object through. It preserves the input sample rate and channels in the WAV it gives to talkinghead.

- **Save Video** accepts **video** on hosts with native VIDEO support. Its automatic codec setting preserves the package's encoded streams.
- **VideoHelperSuite Video Combine** accepts **frames → images**, **audio → audio**, and **fps → frame_rate**. Convert the frame-rate widget to an input if needed and choose a video format with audio support, such as `video/h264-mp4`.
- **Frames** are CPU float32 RGB images shaped `[N,H,W,3]`. Budget roughly `N × H × W × 12` bytes of RAM for this output. A 10-second, 962 × 1280 clip uses about 3.7 GB for frames alone.

## Performance and limits

Use a frontal, unobstructed, closed-mouth portrait. If registration reports “no usable frontal face,” try a clearer crop with both eyes and the entire mouth visible. The workflow generates a complete clip before playback. It does not support live streaming.

The real-time renderer targets 25 fps on M3/M4 Pro Macs and recent NVIDIA GPUs with TensorRT. Actual speed depends on the GPU, backend and portrait size. First-use compilation, decoding the IMAGE output and saving the movie add time to a run. On NVIDIA, TensorRT must be available in the host environment to use that backend. This pack was measured on M4 Pro. [Upstream hardware measurements](https://github.com/Ampixa/talkinghead/tree/a61c5e346dc5ac40f1149bebaefcf87ac477e2b2#measured) · [Local verification report](verification/index.html)

These are AI-generated animations. Label shared outputs accordingly. The example portrait and recording have separate attribution terms. [NOTICE](NOTICE) · [Apache-2.0 code license](LICENSE)
