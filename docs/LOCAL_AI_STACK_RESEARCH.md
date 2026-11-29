# Local AI stack decision notes

## Product constraints

The target is Windows 10/11 with RTX 4060 Ti 8 GB VRAM and 32 GB RAM. Local processing is the default: do not use DeepSeek API, cloud model tags, or hosted inference. Downloading Ollama/model weights requires Internet once; after download, local inference can run without sending prompts/media to hosted endpoints. Keep Ollama bound to loopback and disable Ollama Cloud for strict local mode. If a remote endpoint is ever explicitly configured, warn that sampled frames or text may leave the PC.

Do not bundle model weights or Ollama inside the installer. Let users opt in to installing Ollama and downloading role-specific model weights on first use. Show download size/progress, free-space checks, and cancellation. Keep the model host and app separate. Run GPU workloads sequentially: unload/finish ASR before LLM or VLM; start with one request at a time and short context.

## Candidate default stack

- **Local host:** official Ollama for Windows; API at `http://127.0.0.1:11434`. Use `GET /api/tags` to list models, `POST /api/pull` to download with progress, and `POST /api/chat` for prompts. Do not open the port to the LAN. Optional local model provider should gracefully handle missing Ollama/model.
- **Text planning:** `deepseek-r1:8b` / quantized `deepseek-r1:8b-0528-qwen3-q4_K_M` is a local-only candidate and should be an optional default after on-target memory tests. Start with context 4K and structured JSON output; validate plans with Pydantic/domain rules before any render action. For tighter GPU limits, test `deepseek-r1:7b` or another smaller model.
- **Vision:** `qwen3-vl:4b` is the proposed Ollama model for selected frames, not whole-video upload. Pass ordered images plus explicit timestamps/context via `/api/chat`; start with 4–8 frames per request and validate resource usage. No cloud model suffix.
- **Arabic ASR:** `faster-whisper` with multilingual `large-v3-turbo`, `language='ar'`, batch size 1, and a sequential GPU stage. Published VRAM estimates are approximate; fall back to `medium`, `int8_float16`, or CPU int8 if needed. Download weights separately and review Arabic transcripts; accuracy is not guaranteed.
- **Editing/quality tools:** retain FFmpeg/ffprobe; use PySceneDetect for scene boundaries; define a DirectorPlan schema with Pydantic, validate timestamps/IDs/ranges independently, then render ASS subtitles with tested Arabic fonts/RTL. Add ffprobe/decode/audio/duration checks after rendering; do visual checks for RTL and safe margins.

## Limitations and risks

8 GB VRAM is not fully available to a model. Model file size is not peak runtime VRAM; context/KV cache, sampled images, Windows display and background applications all add pressure. 32 GB system RAM can allow partial CPU/GPU execution but may be slower. Do not load every model concurrently; use `ollama ps` and measure on the target PC. Model-generated JSON can still be semantically wrong: enforce safe range validation and require user review before applying edits. Ollama's local host does not itself guarantee the whole app has no network activity; verify offline operation, and review each model/build license. FFmpeg license depends on build options. This is an implementation note, not legal advice.

## Sources

Ollama Windows install and GPU docs: https://docs.ollama.com/windows ; https://docs.ollama.com/gpu ; https://ollama.com/download/windows

Ollama API/model management: https://docs.ollama.com/api ; https://docs.ollama.com/api/chat ; https://docs.ollama.com/api/pull ; https://docs.ollama.com/api/tags ; https://docs.ollama.com/capabilities/structured-outputs

Local/cloud behavior and privacy: https://docs.ollama.com/faq ; https://ollama.com/privacy

Ollama model candidates: https://ollama.com/library/deepseek-r1:8b ; https://ollama.com/library/deepseek-r1/tags ; https://ollama.com/library/qwen3-vl:4b

Arabic speech recognition: https://github.com/SYSTRAN/faster-whisper ; https://huggingface.co/openai/whisper-large-v3-turbo ; https://github.com/ggml-org/whisper.cpp ; https://opennmt.net/CTranslate2/installation.html

Scene/editing/render tools: https://www.scenedetect.com/docs/latest/ ; https://ffmpeg.org/ffmpeg-filters.html ; https://ffmpeg.org/ffprobe.html ; https://pydantic.dev/docs/validation/2.1/usage/json_schema/ ; https://github.com/notofonts/arabic

License references: https://ffmpeg.org/legal.html ; https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE ; https://huggingface.co/deepseek-ai/DeepSeek-R1
