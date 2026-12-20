# A voice test that runs on its own

[![A voice test that runs on its own](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/en/)

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

## What it is

A test harness for voice bot developers who need to replay a conversation after each change. The kit reads the script aloud, sends the audio to the agent, transcribes the reply and checks what the agent said, which tools it called and what it stored in memory against the expected results. The report contains both sides of the conversation and the reason for each failure. Simulation mode uses Python and local files. Real audio mode uses an existing inemavox installation to generate speech and transcribe audio.

**Three views** · [Roadmap in the guide](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/en/) · [Build playbook](PLAYBOOK.en.md) · Kit in this repository.

## The process from start to finish

1. 🧠 Clone the repository and install PyYAML in a virtual environment.

   ```bash
   git clone https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho.git
   cd teste-voz-sozinho
   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. ⚙️ Run the tests and the rehearsal without a GPU.

   ```bash
   python -m unittest -v
   python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio
   ```

   The sample rehearsal passes 2 out of 2 checks. Open `rodadas/ensaio/relatorio.html`. The simulated WAV files contain silence, and the transcripts come from sample text.

3. 🧠 Edit a copy of [cenas/lembrete.yaml](cenas/lembrete.yaml). Keep IDs unique and use quoted strings for dates. The scenario’s reference date stays fixed so the results are repeatable. To check a different agent, use the records that agent actually produces to define the expected results.

4. ⚙️ To use real audio, set up [inemavox](https://github.com/linnoff88-dev/inemavox), the Chatterbox Python environment and the model files you have already downloaded. Check which interpreter in your environment has Chatterbox and Whisper installed. Real audio mode runs both processes locally. On the ARCKHÉ AI machine, add `--fila-gpu ~/projetos/wifi/scripts/fila-vaga` so each task waits its turn to use the GPU.

   ```bash
   python bancada.py teste cenas/lembrete.yaml --saida rodadas/real --real \
     --inemavox ~/projetos/inemavox \
     --python-vox ~/miniconda3/envs/chatterbox/bin/python3 \
     --whisper ~/.cache/whisper/large-v3.pt
   ```

   Open the local report and listen to the input and the reply. The JSON records the transcripts, tool calls, memory, expected results and timings. The exit code is 0 when everything passes, 1 when a scenario fails and 2 when the configuration is invalid. Use a new output directory for each run.

## Connect your agent

Add `--agent-cmd /caminho/do/adaptador argumento` to the end of the real audio command. The harness runs the program directly. On each turn, the program reads a JSON object from standard input with `entrada` and `resposta` (absolute paths to WAV files), `sessao` (a directory unique to the run) and `hoje` (the ISO reference date). The adapter reads the input audio, saves the reply to the specified path and writes a single JSON object to standard output.

```json
{"chamadas":[{"ferramenta":"salvar_lembrete","argumentos":{"data":"2026-12-25","hora":"12:00"}}],"memoria":{"data":"2026-12-25","hora":"12:00"}}
```

Collect the tool calls the agent actually makes and the data it stores in memory. Use the session directory to keep state between turns. Send logs to standard error. Use test tools and data where possible when connecting a system. The adapter is a program you choose, and it runs with the permissions of the process that starts it.

## Scope

The example understands the reminder script in Portuguese and keeps its memory within the process. The checks compare tool calls in the order they occurred, the contents of memory and excerpts from the transcript. Extra calls, mismatched data or missing excerpts cause the scenario to fail. Audio is supplied as a file, so the harness does not test echo, microphones, telephony, network latency or real-time interruptions. Automatic transcripts can differ from the audio, so the report includes both. Rehearsal mode repeats the same workflow and lets you review a demo before recording it.