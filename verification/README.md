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

### Retained file inventory

Sizes and SHA-256 digests below identify the release evidence. Ordinary source and this manifest are identified by Git.

| Path from repository root | Bytes | SHA-256 |
| --- | ---: | --- |
| `example_workflows/talkinghead-pixel-exact.json` | 4709 | `a4d820fb1c931042d0db97e7e9428408b7bddf873a1fa56e84d4442894e5a92a` |
| `example_workflows/talkinghead.json` | 4667 | `f95094f863df921a6157c56a645883d11ae1a2238b8f1bd6af3b7a43b76c7a80` |
| `example_workflows/talkinghead.png` | 434102 | `8e49bfafa611bbc69271b463629b89876f499fd0385d94ab9e3ab2d123b1d7bd` |
| `verification/clean-install.log` | 15269 | `7b072953ed1721a0f2b3513d0767543f380a0d8010f2d7889e7cc9dcfa219c9a` |
| `verification/example.api.json` | 1131 | `700b13933109fd6c709c63eb00b1b7f8c4f732b6ca90a048cd0ae614c9010652` |
| `verification/index.html` | 5574 | `8e05d667dbdcce5609af7b516365b87f99bb4d7f14f0a9d5c10744f8ca93edf2` |
| `verification/results.json` | 17390 | `79227ea78e440009b7724212a0d30157c4f2919d0a1630b06ed9a8424a5d213b` |

### Scratch cleanup

Deletion target: `/Users/cdjk/.claude/jobs/8cfc2354/tmp/codex/comfy_talkinghead_scratch` (5,912,344 KiB allocated across the tree before removal). This was the job-owned host, package cache, test media, browser profile, logs and independent verification scratch. The final queue was empty, both task services were stopped, and the open-file scan found no users. The original inputs remain in the talkinghead checkout. The repository holds the checked workflow exports, screenshot, model revision, video hashes, measured results and clean-install logs. The disposable source clones and environments can be rebuilt from the recorded revisions.

Removed the directory and verified its absence. The volume reported 12,730,876 KiB available immediately before removal and 16,239,492 KiB afterwards, a net gain of 3.35 GiB. The deleted MP4 containers and full diagnostics are no longer independently restorable.
