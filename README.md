# Teste de voz que roda sem você

[![Teste de voz que roda sem você](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/)

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

## O que é

Uma bancada para quem cria bots de voz e precisa repetir uma conversa depois de cada mudança. O kit fala o roteiro, passa o áudio ao agente, transcreve a resposta e compara a fala, as chamadas de ferramentas e a memória com resultados esperados. Você abre um relatório com as duas pontas do áudio e o motivo de cada falha. O modo simulado usa Python e arquivos locais. O modo real usa uma instalação existente do inemavox, que gera fala e transforma áudio em texto.

**Três visões** · [Roadmap no guia](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/) · [Playbook de construção](PLAYBOOK.md) · Kit neste repositório.

## O processo, do início ao fim

1. 🧠 Clone o repositório e instale PyYAML em um ambiente virtual.

   ```bash
   git clone https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho.git
   cd teste-voz-sozinho
   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. ⚙️ Rode os testes e o ensaio sem GPU.

   ```bash
   python -m unittest -v
   python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio
   ```

   O ensaio de exemplo produz 2/2. Abra `rodadas/ensaio/relatorio.html`. Os WAVs simulados são silêncio e a transcrição vem de textos de teste.

3. 🧠 Edite uma cópia de [cenas/lembrete.yaml](cenas/lembrete.yaml). Mantenha os IDs exclusivos e use datas como texto entre aspas. A data base da cena fica fixa para o resultado ser repetível. Para conferir outro agente, preencha o gabarito com o registro que esse agente produz de fato.

4. ⚙️ Para usar áudio real, prepare o [inemavox](https://github.com/linnoff88-dev/inemavox), o ambiente Python do Chatterbox e os arquivos dos modelos já baixados. Confira no seu ambiente qual interpretador inclui Chatterbox e Whisper. O modo real chama os dois processos localmente. Na máquina ARCKHÉ AI, acrescente a opção `--fila-gpu ~/projetos/wifi/scripts/fila-vaga` para respeitar a vez de cada tarefa da placa gráfica.

   ```bash
   python bancada.py teste cenas/lembrete.yaml --saida rodadas/real --real \
     --inemavox ~/projetos/inemavox \
     --python-vox ~/miniconda3/envs/chatterbox/bin/python3 \
     --whisper ~/.cache/whisper/large-v3.pt
   ```

   Abra o relatório local e ouça entrada e resposta. O JSON guarda as transcrições, as chamadas, a memória, o gabarito e os tempos. A saída é 0 quando tudo passa, 1 quando há falha de cena e 2 quando a configuração é inválida. Use uma pasta de saída nova em cada rodada.

## Conectar seu agente

Acrescente `--agent-cmd /caminho/do/adaptador argumento` no fim do comando real. A bancada executa o programa diretamente. A cada turno o programa lê um JSON na entrada padrão com `entrada` e `resposta` (caminhos absolutos de WAV), `sessao` (pasta exclusiva da rodada) e `hoje` (data ISO de referência). O adaptador consome a entrada em áudio, grava a resposta no caminho informado e escreve um único objeto JSON na saída padrão:

```json
{"chamadas":[{"ferramenta":"salvar_lembrete","argumentos":{"data":"2026-12-25","hora":"12:00"}}],"memoria":{"data":"2026-12-25","hora":"12:00"}}
```

A coleta precisa vir das chamadas executadas e da memória real do agente. Use a pasta de sessão para manter estado entre turnos. Logs vão para a saída de erro. Prefira ferramentas e dados de teste ao conectar um sistema. O adaptador é um programa escolhido por você, com as permissões do processo que o inicia.

## Alcance

O exemplo entende o roteiro de lembrete em português e usa memória em processo. As verificações comparam as chamadas na ordem em que ocorreram, o conteúdo da memória e trechos da transcrição. Chamadas extras, dados divergentes ou trechos ausentes reprovam a cena. O áudio entra por arquivo, o que deixa fora desta bancada eco, microfone, telefonia, latência de rede e interrupções em tempo real. A transcrição automática pode divergir do áudio, por isso ambos ficam no relatório. O modo ensaio repete o mesmo fluxo e serve para revisar uma demonstração antes da gravação.
