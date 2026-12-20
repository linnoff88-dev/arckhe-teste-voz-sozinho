# Prueba de voz que funciona sin ti

[![Prueba de voz que funciona sin ti](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/es/)

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

## Qué es

Un banco de pruebas para quienes crean bots de voz y necesitan repetir una conversación después de cada cambio. El kit lee el guion en voz alta, le pasa el audio al agente, transcribe la respuesta y compara lo que dijo el agente, las llamadas a herramientas y la memoria con los resultados esperados. Puedes abrir un informe con el audio de entrada y de respuesta, además del motivo de cada falla. El modo simulado usa Python y archivos locales. El modo real usa una instalación existente de inemavox, que genera voz y convierte el audio en texto.

**Tres perspectivas** · [Hoja de ruta en la guía](https://linnoff88-dev.github.io/arckhe-teste-voz-sozinho/guia/es/) · [Manual de implementación](PLAYBOOK.es.md) · Kit en este repositorio.

## El proceso, de principio a fin

1. 🧠 Clona el repositorio e instala PyYAML en un entorno virtual.

   ```bash
   git clone https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho.git
   cd teste-voz-sozinho
   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. ⚙️ Ejecuta las pruebas y el ensayo sin GPU.

   ```bash
   python -m unittest -v
   python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio
   ```

   En el ensayo de ejemplo pasan 2 de 2 pruebas. Abre `rodadas/ensaio/relatorio.html`. Los archivos WAV simulados contienen silencio y la transcripción proviene de textos de prueba.

3. 🧠 Edita una copia de [cenas/lembrete.yaml](cenas/lembrete.yaml). Mantén los IDs únicos y escribe las fechas como texto entre comillas. La fecha de referencia de la escena se mantiene fija para que el resultado sea reproducible. Para probar otro agente, completa los resultados esperados con el registro que ese agente genera en la práctica.

4. ⚙️ Para usar audio real, prepara [inemavox](https://github.com/linnoff88-dev/inemavox), el entorno de Python de Chatterbox y los archivos de los modelos que ya descargaste. Verifica qué intérprete de tu entorno incluye Chatterbox y Whisper. El modo real ejecuta ambos procesos de forma local. En la máquina de ARCKHÉ AI, agrega la opción `--fila-gpu ~/projetos/wifi/scripts/fila-vaga` para que cada tarea espere su turno para usar la tarjeta gráfica.

   ```bash
   python bancada.py teste cenas/lembrete.yaml --saida rodadas/real --real \
     --inemavox ~/projetos/inemavox \
     --python-vox ~/miniconda3/envs/chatterbox/bin/python3 \
     --whisper ~/.cache/whisper/large-v3.pt
   ```

   Abre el informe local y escucha el audio de entrada y el de respuesta. El JSON guarda las transcripciones, las llamadas, la memoria, los resultados esperados y los tiempos. El código de salida es 0 si pasan todas las escenas, 1 si falla alguna escena y 2 si la configuración no es válida. Usa una carpeta de salida nueva en cada ejecución.

## Conecta tu agente

Agrega `--agent-cmd /caminho/do/adaptador argumento` al final del comando del modo real. El banco de pruebas ejecuta el programa directamente. En cada turno, el programa lee un JSON de la entrada estándar con `entrada` y `resposta` (rutas absolutas de los archivos WAV), `sessao` (carpeta exclusiva de la ejecución) y `hoje` (fecha de referencia en formato ISO). El adaptador recibe el audio de entrada, graba la respuesta en la ruta indicada y escribe un solo objeto JSON en la salida estándar:

```json
{"chamadas":[{"ferramenta":"salvar_lembrete","argumentos":{"data":"2026-12-25","hora":"12:00"}}],"memoria":{"data":"2026-12-25","hora":"12:00"}}
```

Los datos recopilados deben provenir de las llamadas ejecutadas y de la memoria real del agente. Usa la carpeta de sesión para conservar el estado entre turnos. Envía los registros a la salida de error estándar. Al conectar un sistema, usa preferentemente herramientas y datos de prueba. Tú eliges el programa adaptador, que se ejecuta con los permisos del proceso que lo inicia.

## Alcance

El ejemplo interpreta el guion del recordatorio en portugués y mantiene la memoria dentro del proceso. Las verificaciones comparan las llamadas en el orden en que ocurrieron, el contenido de la memoria y fragmentos de la transcripción. Una escena falla si hay llamadas adicionales, si los datos difieren o si faltan fragmentos. El banco de pruebas recibe el audio mediante archivos, por lo que quedan fuera de su alcance el eco, el micrófono, la telefonía, la latencia de red y las interrupciones en tiempo real. La transcripción automática puede diferir del audio, por eso el informe incluye ambos. El modo de ensayo repite el mismo flujo y sirve para revisar una demostración antes de grabarla.