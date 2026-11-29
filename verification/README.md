# Reproduce the acceptance run

Follow the root README to start ComfyUI and put the two named inputs in its input directory. The JPEG workflow and HTTP prompt were exported from the same graph with the real frontend. From this repository, submit the prompt and read the history from a separate shell.

```sh
server=http://127.0.0.1:8188
jq -n --slurpfile graph verification/example.api.json --slurpfile workflow example_workflows/talkinghead.json \
  '{prompt: $graph[0], extra_data: {extra_pnginfo: {workflow: $workflow[0]}}}' |
  curl --fail-with-body -sS -H 'Content-Type: application/json' -d @- "$server/prompt"
# Use the prompt_id printed above once execution finishes.
prompt_id='<returned prompt ID>'
curl -fsS "$server/history/$prompt_id" | jq
```

Use the output filename and subfolder from the successful Save Video history entry. For the pixel-exact variant, follow the PNG conversion step in the root README and load the supplied pixel-exact graph. The reference in both cases uses the original JPEG. Set `workflow_mp4` to the absolute saved MP4 path. Activate the same Python environment as ComfyUI and run the following in a writable test directory.

```sh
python - <<'PY'
from pathlib import Path
from ampixa_talkinghead import Avatar
examples = Path.home() / "github/talkinghead/examples"
avatar = Avatar(examples / "faces/face04.jpg", renderer="auto")
avatar.speak(examples / "audio/english_female_2.wav", "reference.mp4", seed=1)
print(avatar.last_stats)
PY
python ~/github/ComfyUI-talkinghead/verification/compare.py reference.mp4 "$workflow_mp4"
for video in reference.mp4 "$workflow_mp4"; do
  OMP_NUM_THREADS=4 ~/github/ditto/.venv/bin/python ~/github/ditto/tools/syncnet_score.py \
    --video "$video" --audio ~/github/talkinghead/examples/audio/english_female_2.wav
done
```

The supplied scorer requires the existing Ditto environment, SyncNet weights and face detector. The numerical gates are whole-video RGB PSNR ≥ 40 dB or identical frames and absolute LSE-C difference ≤ 0.1. The checker also reports the lowest per-frame PSNR and all indices below 40 dB. Each sample contributes equally. The pixel-exact graph additionally passed full frame-by-frame equality.

For timing, loop the source audio to exactly 10 seconds, then select it in Load Audio. Use two distinct filenames with identical contents for two executions. The history must show the avatar cached and the Speak node executed. Read the `Avatar.speak took` line in the ComfyUI log and subtract `execution_start` from `execution_success` in each history entry.

```sh
ffmpeg -stream_loop -1 -i english_female_2.wav -t 10 -c:a pcm_s16le timing1.wav
cp timing1.wav timing2.wav
```

## Evidence inventory and retention

Codex sessions `/root` and `/root/verify`, job `8cfc2354`, created the evidence on 2026-11-29 UTC on `cdjks-MacBook-Pro-2`. The original test directory was `/Users/cdjk/.claude/jobs/8cfc2354/tmp/codex/comfy_talkinghead_scratch`. The source checkout is `/Users/cdjk/github/ComfyUI-talkinghead`. Git history records individual source authors and revisions. The host, input checksums, reference revision, weights revision and result hashes are in `results.json`.

| File | Role |
| --- | --- |
| `../example_workflows/talkinghead.json` | Frontend export used for the original-JPEG acceptance run. |
| `../example_workflows/talkinghead-pixel-exact.json` | Separate frontend export selecting the OpenCV-decoded lossless PNG, also tested via HTTP. |
| `../example_workflows/talkinghead.png` | Actual Chromium screenshot of the original workflow, cropped to show all nodes and the Save Video preview. |
| `example.api.json` | Prompt obtained by loading the JPEG workflow and calling the frontend's graph-to-prompt conversion. |
| `compare.py` | Full RGB and presentation-timestamp comparison tool. |
| `results.json` | Preserved HTTP event times, stream probes, RGB comparison, scorer output, input and output checksums, second Codex measurements and audit verdict. |
| `clean-install.log` | Installer output from the fresh environment, dependency checks and HTTP execution receipts. |
| `index.html` | Offline review page for the owner and workflow builders. |
| `README.md` | Reproduction and provenance for these artifacts. |

Owner: Ampixa. Status: reference for the 0.1.0 release review. Last reviewed 2026-11-29 UTC. Review again 2026-12-06 and on the next release. Retain with the source while these examples or benchmark claims are distributed. Replace the evidence when the host, runtime or examples change. Restore committed files with Git, and regenerate test outputs using the commands above. The evidence and workflows are not on Hugging Face; the models are from `ampixa/talkinghead` at the revision in the results. The independent check read the same movies. Historical MP4 containers and temporary logs are disposable; exact bytes, including embedded prompt metadata, are not promised by a rerun.

Code and documentation are Apache-2.0. The screenshot and its derivative portrait are CC BY-SA 4.0. Google FLEURS audio is CC BY 4.0. Source credits and license links are in the root NOTICE. No model files or recordings are redistributed in this repository.
