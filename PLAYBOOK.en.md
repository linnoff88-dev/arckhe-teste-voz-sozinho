# Playbook · Build a local voice test bench

You will build a repeatable test that reads a script aloud, receives audio from a bot, and produces a page with evidence from each turn. Run the test bench whenever you change the bot or before recording a demo.

```mermaid
flowchart LR
  R[Test script and expected results] --> T[Local speech synthesis]
  T --> A[Agent receives WAV]
  A --> S[Response transcription]
  A --> M[Call and memory log]
  S --> J[Comparison]
  M --> J
  R --> J
  J --> H[HTML and JSON report]
```

## Before you begin

The dry run requires Python 3.10 or later, PyYAML 6, and a browser to open the report. The kit is free. Real audio mode requires inemavox, model weights already available locally, space for the WAV files, and a GPU queue if the machine is shared. Whoever runs the test is responsible for the external tools and hardware.

## Final directory structure

```text
bancada.py          — CLI, audio engines, example agent, evaluator, and report
cenas/lembrete.yaml — Two-turn conversation with expected results
tests/              — Regression tests that run without a GPU
requirements.txt    — PyYAML
rodadas/            — Local results for each run, kept outside Git
```

## The process, from start to finish

1. 🧠 In any empty directory, create the structure with `mkdir -p bancada-local/{cenas,tests} && cd bancada-local`. Create `requirements.txt` with the line `PyYAML>=6,<7` and create an empty `tests/__init__.py`. Create and activate the environment with `python3 -m venv .venv && . .venv/bin/activate && python -m pip install -r requirements.txt`. Check with `python -c "import yaml; print(yaml.__version__)"`. The version should start with 6.
2. 🧠 Create `cenas/lembrete.yaml` with the full contents of the [example script](cenas/lembrete.yaml). In the first turn, the agent should save only the corrected reminder. In the second, it should look it up. Check with `python -c "import yaml; print(len(yaml.safe_load(open('cenas/lembrete.yaml'))['cenas']))"`. The result should be 2.
3. 🤖 Build the test loop by copying this prompt into Claude Code or Codex. “In this directory, implement `bancada.py` in Python. Use PyYAML’s safe loader to read `cenas/lembrete.yaml` and run each scene in order. Create a simulated mode that writes a silent WAV file and a text file for each direction. The example agent recognises a correction from tomorrow to next Friday at noon, logs a `salvar_lembrete` call with an ISO date and a time, and looks up the same object in the second scene. Compare the calls in order, the full memory state, and normalised excerpts from the responses. Write an HTML report with one audio player per side and a JSON file with results and timings. The CLI should accept `teste` or `ensaio`, the path to the script, and `--saida` pointing to a new directory. Return 0 if all scenes pass, 1 if any scene fails, and 2 for a configuration error. Create tests for the dry run, an incorrect date, a repeated call, and duplicate IDs. If you need an implementation reference, read the `rodar` function at https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho/blob/main/bancada.py.” Check with `python -m unittest -v` and `python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio`. The dry-run output should start with `2/2`, and the report should show two scenes.
4. 🤖 To add real audio and adapt the test bench to your bot, use this prompt. “Separate speech synthesis and recognition from the test routine. In real audio mode, run the evaluation again using the local inemavox scripts `tts_direct.py` and `whisper_gpu_worker.py`. Require a local Whisper weights file and use the Chatterbox offline cache. Use a GPU queue only when I specify one. Read the ‘Connect your agent’ contract in the `teste-voz-sozinho` project’s README. Create an adapter that sends the WAV to my test environment and captures calls and memory from the bot itself. Confirm the paths with me and use fictional data. Add tests for the contract.” The `Inemavox` and `AgenteComando` classes in the [kit](bancada.py) show how to integrate them.
5. ⚙️ When the real audio setup is available, use the command for real audio mode in the README or the equivalent in your implementation. After a complete run, the output directory contains `correcao/entrada.wav`, `correcao/resposta.wav`, `memoria/entrada.wav`, `memoria/resposta.wav`, and `resultado.json`. Read any errors and compare the transcription with the audio.

## Scheduling and troubleshooting

Run the simulated mode in continuous integration with `python -m unittest -v`. To repeat a local run, choose a new output directory name. Your scheduler can capture the exit codes described in the README. To cancel a manual run, press Ctrl+C. If the output directory already exists, choose a different one. If audio processing fails in real audio mode, check the weights path and GPU queue, then read the error in the report before retrying. When you change the example, update the expected results and add a scene for the regression you want to catch.