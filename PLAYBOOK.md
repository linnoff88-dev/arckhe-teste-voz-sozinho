# Playbook · Monte uma bancada de voz local

Você vai construir um teste repetível que fala um roteiro, recebe áudio de um bot e produz uma página com evidências de cada turno. Rode a bancada ao mudar o bot ou antes de gravar uma demonstração.

```mermaid
flowchart LR
  R[Roteiro e gabarito] --> T[Síntese local]
  T --> A[Agente recebe WAV]
  A --> S[Transcrição da resposta]
  A --> M[Registro de chamadas e memória]
  S --> J[Comparação]
  M --> J
  R --> J
  J --> H[Relatório HTML e JSON]
```

## Antes de começar

O ensaio requer Python 3.10 ou superior, PyYAML 6 e um navegador para abrir o relatório. O kit é gratuito. O modo real requer inemavox, pesos já disponíveis, espaço para os WAVs e, se a máquina for compartilhada, uma fila para a GPU. As ferramentas externas e o hardware são de responsabilidade de quem roda.

## Árvore final

```text
bancada.py          — CLI, motores de áudio, agente de exemplo, juiz e relatório
cenas/lembrete.yaml — conversa de dois turnos com gabarito
tests/              — regressões sem GPU
requirements.txt    — PyYAML
rodadas/            — resultado local de cada execução, fora do Git
```

## O processo, do início ao fim

1. 🧠 Crie a estrutura em qualquer diretório vazio com `mkdir -p bancada-local/{cenas,tests} && cd bancada-local`. Crie `requirements.txt` com a linha `PyYAML>=6,<7`, e `tests/__init__.py` vazio. Crie e ative o ambiente com `python3 -m venv .venv && . .venv/bin/activate && python -m pip install -r requirements.txt`. Confira com `python -c "import yaml; print(yaml.__version__)"`. A versão começa com 6.
2. 🧠 Crie `cenas/lembrete.yaml` com o conteúdo integral do [roteiro de exemplo](cenas/lembrete.yaml). No primeiro turno o agente deve salvar só o lembrete corrigido. No segundo deve consultá-lo. Confira com `python -c "import yaml; print(len(yaml.safe_load(open('cenas/lembrete.yaml'))['cenas']))"`. O número deve ser 2.
3. 🤖 Monte o laço de execução com este pedido copiável no Claude Code ou Codex. «Nesta pasta, implemente `bancada.py` em Python para ler cenas/lembrete.yaml com PyYAML segura e executar cada cena em ordem. Crie um modo simulado que grava WAV silencioso e um arquivo de texto para ida e volta. O agente de exemplo reconhece correção de amanhã para a próxima sexta ao meio-dia, registra salvar_lembrete com data ISO e hora, e consulta o mesmo objeto na segunda cena. Compare chamadas na ordem, memória inteira e trechos normalizados de resposta. Grave um HTML com um player por lado e um JSON com resultados e tempos. A CLI deve aceitar teste ou ensaio, o caminho do roteiro e --saida em pasta nova. Use 0 se passar, 1 se falhar cena e 2 para erro de configuração. Crie testes para o ensaio, a data errada, a chamada repetida e os IDs duplicados. Se precisar de referência de implementação, leia a função rodar em https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho/blob/main/bancada.py.» Confira com `python -m unittest -v` e `python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio`. A saída do ensaio começa com `2/2` e a página tem duas cenas.
4. 🤖 Para acrescentar áudio real e adaptar seu bot, use este pedido. «Separe a síntese e o reconhecimento da rotina de teste. Em modo real, reavalie com os scripts locais tts_direct.py e whisper_gpu_worker.py do inemavox. Exija um arquivo local de pesos do Whisper e use o cache offline do Chatterbox. Use fila de GPU somente quando eu indicar. Leia o contrato Conectar seu agente do README do projeto teste-voz-sozinho. Crie um adaptador que envie o WAV ao meu ambiente de teste e capture chamadas e memória do próprio bot. Confirme os caminhos comigo e use dados fictícios. Acrescente testes para o contrato.» A referência de integração está na classe `Inemavox` e na classe `AgenteComando` do [kit](bancada.py).
5. ⚙️ Quando a instalação real estiver disponível, use o comando real do README ou o equivalente na sua implementação. A pasta de saída contém `correcao/entrada.wav`, `correcao/resposta.wav`, `memoria/entrada.wav`, `memoria/resposta.wav` e `resultado.json` ao fim de uma rodada completa. Leia os erros e compare a transcrição com o áudio.

## Agendamento e falhas

Rode o modo simulado no teste contínuo com `python -m unittest -v`. Para repetir uma rodada local, use um nome novo na saída. Seu agendador pode capturar os códigos de saída descritos no README. Para cancelar um ensaio manual, use Ctrl+C. Se a saída já existe, escolha outra pasta. Se a mídia falhar no modo real, confira o caminho dos pesos e a fila de GPU e leia o erro no relatório antes de repetir. Ao mudar o exemplo, revise também o gabarito e acrescente uma cena para a regressão que você quer detectar.
