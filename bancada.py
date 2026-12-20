"""Executa um roteiro de regressão de voz e registra evidências por cena."""
import argparse
from datetime import date, datetime, timedelta
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import monotonic
import unicodedata
import wave

import yaml


def normalizar(texto):
    sem_acentos = "".join(
        letra for letra in unicodedata.normalize("NFKD", texto.lower())
        if not unicodedata.combining(letra)
    )
    return " ".join(re.findall(r"\w+", sem_acentos))


def carregar(caminho):
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    date.fromisoformat(dados["hoje"])
    cenas = dados["cenas"]
    if not isinstance(cenas, list) or not cenas:
        raise ValueError("Inclua pelo menos uma cena.")
    ids = set()
    for cena in cenas:
        nome = cena["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", nome) or nome in ids:
            raise ValueError(f"ID inválido ou repetido: {nome}")
        ids.add(nome)
        if not isinstance(cena["fala"], str) or not cena["fala"].strip():
            raise ValueError(f"Fala vazia ou inválida: {nome}")
        espera = cena["espera"]
        if set(espera) != {"chamadas", "memoria", "resposta"}:
            raise ValueError(f"Declare chamadas, memória e resposta em {nome}.")
        if not isinstance(espera["chamadas"], list) or not isinstance(espera["memoria"], dict):
            raise ValueError(f"Use lista de chamadas e objeto de memória em {nome}.")
        if not isinstance(espera["resposta"], list) or not all(
            isinstance(f, str) and normalizar(f) for f in espera["resposta"]
        ):
            raise ValueError(f"Use uma lista de trechos de resposta em {nome}.")
    return dados


class MidiaSimulada:
    def falar(self, texto, arquivo):
        with wave.open(str(arquivo), "wb") as saida:
            saida.setparams((1, 2, 16000, 0, "NONE", ""))
            saida.writeframes(b"\0\0" * 1600)
        arquivo.with_suffix(".txt").write_text(texto, encoding="utf-8")

    def ouvir(self, arquivo):
        return arquivo.with_suffix(".txt").read_text(encoding="utf-8")


class Inemavox:
    def __init__(self, args):
        self.raiz = args.arckhevox.resolve(strict=True)
        self.python = args.python_vox.resolve(strict=True)
        self.modelo = args.whisper.resolve(strict=True)
        self.fila = args.fila_gpu.resolve(strict=True) if args.fila_gpu else None

    def executar(self, comando):
        ambiente = {**os.environ, "HF_HUB_OFFLINE": "1", "FILA_ROTINA": "0",
                    "CHATTERBOX_PYTHON": str(self.python), "GPU_ESPERA_MIN": "15"}
        trabalho = [str(self.python), *map(str, comando)]
        if self.fila:
            trabalho = [str(self.fila), "gpu", "teste-voz-sozinho", "--",
                        "timeout", "180", *trabalho]
        subprocess.run(trabalho, check=True, timeout=1110 if self.fila else 180,
                       env=ambiente, stdout=sys.stderr)

    def falar(self, texto, arquivo):
        pasta = arquivo.with_suffix("")
        self.executar([self.raiz / "tts_direct.py", "--engine", "chatterbox",
                       "--lang", "pt", "--text", texto, "--outdir", pasta])
        shutil.move(pasta / "generated.wav", arquivo)

    def ouvir(self, arquivo):
        resultado = arquivo.with_suffix(".whisper.json")
        self.executar([self.raiz / "whisper_gpu_worker.py", "--lang", "pt", "--model",
                       self.modelo, "--audio", arquivo, "--output-json", resultado])
        dados = json.loads(resultado.read_text(encoding="utf-8"))
        return " ".join(seg["text"] for seg in dados["segments"]).strip()


class AgenteExemplo:
    """Agente determinístico de lembretes. A única memória vive nesta rodada."""

    def __init__(self, midia, hoje):
        self.midia = midia
        self.hoje = date.fromisoformat(hoje)
        self.memoria = {}
        self.dia = ""

    def responder(self, entrada, resposta):
        ouvido = self.midia.ouvir(entrada)
        texto = normalizar(ouvido)
        chamadas = []
        if re.search(r"\blembr[ae]\s+amanha\b", texto):
            data = self.hoje + timedelta(days=1)
            hora, self.dia = "09:00", "amanhã às nove"
            if re.search(r"\bnao sexta (?:feira )?ao meio dia\b", texto):
                data = self.hoje + timedelta(days=(4 - self.hoje.weekday()) % 7 or 7)
                hora, self.dia = "12:00", "sexta ao meio-dia"
            self.memoria = {"data": data.isoformat(), "hora": hora}
            chamadas.append({"ferramenta": "salvar_lembrete", "argumentos": self.memoria.copy()})
            fala = f"Lembrete salvo para {self.dia}."
        elif "que dia" in texto and re.search(r"\blembr?ete\b", texto):
            chamadas.append({"ferramenta": "consultar_lembrete", "argumentos": {}})
            fala = f"O lembrete ficou para {self.dia}." if self.dia else "Não há lembrete salvo."
        else:
            fala = "Pode repetir o pedido?"
        self.midia.falar(fala, resposta)
        return {"ouvido": ouvido, "chamadas": chamadas, "memoria": self.memoria.copy()}


class AgenteComando:
    def __init__(self, comando, pasta, hoje):
        self.comando = comando
        self.pasta = pasta
        self.hoje = hoje

    def responder(self, entrada, resposta):
        pedido = dict(entrada=str(entrada), resposta=str(resposta),
                      sessao=str(self.pasta), hoje=self.hoje)
        processo = subprocess.run(self.comando, input=json.dumps(pedido),
                                  capture_output=True, text=True, check=True, timeout=120)
        evidencia = json.loads(processo.stdout)
        if not (
            isinstance(evidencia, dict) and isinstance(evidencia.get("chamadas"), list)
            and isinstance(evidencia.get("memoria"), dict)
        ):
            raise ValueError("Agente deve fornecer chamadas (lista) e memória (objeto).")
        with wave.open(str(resposta), "rb") as audio:
            if not audio.getnframes():
                raise ValueError("Resposta WAV vazia.")
        return evidencia


def julgar(espera, evidencia, transcricao):
    erros = []
    for campo in ("chamadas", "memoria"):
        if evidencia[campo] != espera[campo]:
            erros.append(f"{campo} difere do gabarito.")
    resposta = f" {normalizar(transcricao)} "
    for trecho in espera["resposta"]:
        if f" {normalizar(trecho)} " not in resposta:
            erros.append(f"Resposta sem o trecho «{trecho}».")
    return erros


def relatorio(pasta, dados):
    def texto(valor):
        return escape(str(valor))

    def audio(cena, nome, rotulo):
        caminho = f"{cena['id']}/{nome}.wav"
        if not (pasta / caminho).is_file():
            return ""
        return f'<p>{rotulo}</p><audio controls preload="none" src="{texto(caminho)}"></audio>'

    linhas = []
    for cena in dados["cenas"]:
        estado = "Falhou" if cena["erros"] else "Passou"
        erros = "".join(f"<li>{texto(item)}</li>" for item in cena["erros"])
        prova = texto(json.dumps(cena.get("evidencia", {}), ensure_ascii=False, indent=2))
        esperado = texto(json.dumps(cena["espera"], ensure_ascii=False, indent=2))
        linhas.append(f"""<article><h2>{texto(cena['id'])} · {estado}</h2>
<p>{texto(cena['fala'])}</p>{audio(cena, 'entrada', 'Entrada')}{audio(cena, 'resposta', 'Resposta')}
<p>Transcrição da resposta <strong>{texto(cena.get('transcricao', ''))}</strong></p>
<p>{cena['segundos']} s</p><ul>{erros}</ul>
<details><summary>Gabarito e evidência</summary><h3>Gabarito</h3><pre>{esperado}</pre>
<h3>Evidência</h3><pre>{prova}</pre></details></article>""")

    pagina = f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relatório · Teste de voz</title>
<style>
body{{font:1rem/1.55 system-ui;margin:32px auto;padding:0 16px;max-width:780px;background:#111218;color:#f6f7fa}}
article{{background:#1a1c25;border:1px solid #414351;border-radius:14px;padding:16px;margin:16px 0}}
h1{{color:#facc15}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}audio{{max-width:100%}}
</style><main><h1>Relatório de teste de voz</h1>
<p>{texto(dados['atividade'])} · modo {texto(dados['modo'])} · {texto(dados['data'])}</p>
<p>{dados['passaram']} de {len(dados['cenas'])} cenas passaram.</p>{''.join(linhas)}</main></html>"""
    (pasta / "relatorio.html").write_text(pagina, encoding="utf-8")
    (pasta / "resultado.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rodar(roteiro, midia, agente, pasta, modo, atividade):
    dados = {"modo": modo, "atividade": atividade,
             "data": datetime.now().astimezone().isoformat(timespec="seconds"), "cenas": []}
    inicio = monotonic()
    for cena in roteiro["cenas"]:
        turno = monotonic()
        destino = pasta / cena["id"]
        destino.mkdir()
        entrada, resposta = destino / "entrada.wav", destino / "resposta.wav"
        resultado = dict(cena)
        try:
            midia.falar(cena["fala"], entrada)
            resultado["evidencia"] = agente.responder(entrada, resposta)
            resultado["transcricao"] = midia.ouvir(resposta)
            resultado["erros"] = julgar(cena["espera"], resultado["evidencia"], resultado["transcricao"])
        except (OSError, ValueError, subprocess.SubprocessError, wave.Error) as erro:
            resultado["erros"] = [f"Execução interrompida nesta cena: {erro}"]
        resultado["segundos"] = round(monotonic() - turno, 2)
        dados["cenas"].append(resultado)
    dados["segundos"] = round(monotonic() - inicio, 2)
    dados["passaram"] = sum(not cena["erros"] for cena in dados["cenas"])
    relatorio(pasta, dados)
    return dados


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atividade", choices=("teste", "ensaio"))
    parser.add_argument("roteiro", type=Path)
    parser.add_argument("--saida", required=True, type=Path)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--agent-cmd", nargs=argparse.REMAINDER)
    parser.add_argument("--inemavox", type=Path)
    parser.add_argument("--python-vox", type=Path)
    parser.add_argument("--whisper", type=Path)
    parser.add_argument("--fila-gpu", type=Path)
    args = parser.parse_args()
    try:
        roteiro = carregar(args.roteiro)
        if args.real and not all((args.arckhevox, args.python_vox, args.whisper)):
            raise ValueError("Modo real exige --inemavox, --python-vox e --whisper.")
        if args.agent_cmd is not None and (not args.agent_cmd or not args.real):
            raise ValueError("--agent-cmd exige um comando e o modo real.")
        midia = Inemavox(args) if args.real else MidiaSimulada()
        pasta = args.saida.resolve()
        pasta.mkdir(parents=True)
        agente = (AgenteComando(args.agent_cmd, pasta, roteiro["hoje"]) if args.agent_cmd
                  else AgenteExemplo(midia, roteiro["hoje"]))
        dados = rodar(roteiro, midia, agente, pasta, "real" if args.real else "simulado", args.atividade)
    except (OSError, KeyError, TypeError, AttributeError, ValueError, yaml.YAMLError) as erro:
        parser.exit(2, f"Erro de configuração: {erro}\n")
    print(f"{dados['passaram']}/{len(dados['cenas'])} · {dados['segundos']} s · {pasta / 'relatorio.html'}")
    return int(dados["passaram"] != len(dados["cenas"]))


if __name__ == "__main__":
    sys.exit(main())
