# Playbook · Monta un banco de pruebas de voz local

Vas a construir una prueba repetible que lee un guion en voz alta, recibe el audio de un bot y genera una página con evidencia de cada turno. Ejecuta el banco de pruebas cuando cambies el bot o antes de grabar una demostración.

```mermaid
flowchart LR
  R[Guion y resultados esperados] --> T[Síntesis local]
  T --> A[El agente recibe el WAV]
  A --> S[Transcripción de la respuesta]
  A --> M[Registro de llamadas y memoria]
  S --> J[Comparación]
  M --> J
  R --> J
  J --> H[Informe HTML y JSON]
```

## Antes de empezar

El ensayo requiere Python 3.10 o superior, PyYAML 6 y un navegador para abrir el informe. El kit es gratuito. El modo real requiere inemavox, los pesos ya disponibles, espacio para los archivos WAV y, si la máquina es compartida, una cola para la GPU. Las herramientas externas y el hardware son responsabilidad de quien ejecuta la prueba.

## Estructura final

```text
bancada.py          — CLI, motores de audio, agente de ejemplo, evaluador e informe
cenas/lembrete.yaml — conversación de dos turnos con resultados esperados
tests/              — pruebas de regresión sin GPU
requirements.txt    — PyYAML
rodadas/            — resultados locales de cada ejecución, fuera de Git
```

## El proceso, de principio a fin

1. 🧠 Crea la estructura en cualquier directorio vacío con `mkdir -p bancada-local/{cenas,tests} && cd bancada-local`. Crea `requirements.txt` con la línea `PyYAML>=6,<7` y deja vacío `tests/__init__.py`. Crea y activa el entorno con `python3 -m venv .venv && . .venv/bin/activate && python -m pip install -r requirements.txt`. Verifica con `python -c "import yaml; print(yaml.__version__)"`. La versión empieza con 6.
2. 🧠 Crea `cenas/lembrete.yaml` con el contenido completo del [guion de ejemplo](cenas/lembrete.yaml). En el primer turno, el agente debe guardar solo el recordatorio corregido. En el segundo, debe consultarlo. Verifica con `python -c "import yaml; print(len(yaml.safe_load(open('cenas/lembrete.yaml'))['cenas']))"`. El número debe ser 2.
3. 🤖 Implementa el bucle de ejecución con esta instrucción, que puedes copiar en Claude Code o Codex. «En esta carpeta, implementa `bancada.py` en Python para leer cenas/lembrete.yaml con la carga segura de PyYAML y ejecutar cada escena en orden. Crea un modo simulado que genere un WAV silencioso y un archivo de texto tanto para la entrada como para la respuesta. El agente de ejemplo reconoce el cambio de mañana al próximo viernes al mediodía, registra salvar_lembrete con la fecha en formato ISO y la hora, y consulta el mismo objeto en la segunda escena. Compara las llamadas en orden, la memoria completa y los fragmentos normalizados de la respuesta. Guarda un HTML con un reproductor para cada lado y un JSON con los resultados y los tiempos. La CLI debe aceptar teste o ensaio, la ruta del guion y --saida con una carpeta nueva. Usa 0 si la prueba pasa, 1 si falla alguna escena y 2 si hay un error de configuración. Crea pruebas para el ensayo, la fecha incorrecta, la llamada repetida y los IDs duplicados. Si necesitas una referencia de implementación, lee la función rodar en https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho/blob/main/bancada.py.» Verifica con `python -m unittest -v` y `python bancada.py ensaio cenas/lembrete.yaml --saida rodadas/ensaio`. La salida del ensayo empieza con `2/2` y la página tiene dos escenas.
4. 🤖 Para agregar audio real y adaptar tu bot, usa esta instrucción. «Separa la síntesis y el reconocimiento de la rutina de pruebas. En modo real, vuelve a evaluar con los scripts locales tts_direct.py y whisper_gpu_worker.py de inemavox. Exige un archivo local con los pesos de Whisper y usa la caché sin conexión de Chatterbox. Usa la cola de GPU solo cuando te lo indique. Lee el contrato Conecta tu agente en el README del proyecto teste-voz-sozinho. Crea un adaptador que envíe el WAV a mi entorno de pruebas y capture las llamadas y la memoria del propio bot. Confirma las rutas conmigo y usa datos ficticios. Agrega pruebas para el contrato.» La referencia de integración está en las clases `Inemavox` y `AgenteComando` del [kit](bancada.py).
5. ⚙️ Cuando esté disponible la instalación para el modo real, usa el comando del README para ese modo o su equivalente en tu implementación. Al terminar una ejecución completa, la carpeta de salida contiene `correcao/entrada.wav`, `correcao/resposta.wav`, `memoria/entrada.wav`, `memoria/resposta.wav` y `resultado.json`. Lee los errores y compara la transcripción con el audio.

## Programación y fallas

Ejecuta el modo simulado en las pruebas continuas con `python -m unittest -v`. Para repetir una ejecución local, usa un nombre nuevo para la carpeta de salida. Tu programador de tareas puede capturar los códigos de salida descritos en el README. Para cancelar un ensayo manual, usa Ctrl+C. Si la carpeta de salida ya existe, elige otra. Si falla el procesamiento de audio en modo real, verifica la ruta de los pesos y la cola de GPU, y lee el error en el informe antes de volver a ejecutar la prueba. Cuando cambies el ejemplo, revisa también los resultados esperados y agrega una escena para detectar la regresión que te interesa.