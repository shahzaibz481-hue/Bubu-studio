# Free software used by AI Reverse Engineering

Unchanged copies unless the table says otherwise (source map lines are removed), served from this folder so that the studio needs no other server.

| Files | From | Licence |
| --- | --- | --- |
| mediabunny.min.js | npm `mediabunny` 1.66.8, https://github.com/Vanilagy/mediabunny | MPL-2.0 |
| mp/vision_*, mp/audio_* | npm `@mediapipe/tasks-vision` and `@mediapipe/tasks-audio` 1.5.0, Google | Apache-2.0 |
| models/face_landmarker.task, pose_landmarker_lite.task, efficientdet_lite0.tflite, yamnet.tflite | https://storage.googleapis.com/mediapipe-models/ | Apache-2.0 |
| tf/transformers.min.js | npm `@huggingface/transformers` 4.3.2, built by scripts/build_reverse_reader.mjs with only the models used here | Apache-2.0 |
| tf/ort-wasm-* | npm `onnxruntime-web` 1.31.0-dev.20260914, Microsoft | MIT |
| models/tinyclip/ | `onnx-community/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M-ONNX`, picture half only; labels.json holds our own label texts as numbers | MIT |

Not stored here: `onnx-community/Florence-2-base-ft` (MIT). The browser downloads it from huggingface.co only when the owner presses "Describe".
