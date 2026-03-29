# Guia de Contribuição — Clone-Ivan

## Arquitetura do Sistema

O projeto segue um padrão **pipeline modular** onde cada etapa é uma engine independente que pode ser trocada ou melhorada sem afetar as demais.

```
pipeline.py (orquestrador)
    │
    ├── src/tts/           → Gera áudio a partir de texto
    │   ├── xtts_engine.py     (local, XTTS v2)
    │   └── elevenlabs_engine.py (API)
    │
    ├── src/lipsync/       → Gera vídeo com lip-sync a partir de áudio + foto
    │   └── sadtalker_engine.py
    │
    ├── src/faceswap/      → Troca o rosto no vídeo (opcional)
    │   └── facefusion_engine.py
    │
    ├── src/upscale/       → Melhora resolução do vídeo
    │   └── realesrgan_engine.py
    │
    └── src/utils/         → Utilitários compartilhados
        ├── config.py          (carrega config.yaml)
        └── video.py           (operações ffmpeg)
```

## Fluxo de Dados

```
Texto (string)
    → [TTS Engine] → arquivo .wav (áudio com voz clonada)
    → [LipSync Engine] → arquivo .mp4 (vídeo com lip-sync)
    → [FaceSwap Engine] → arquivo .mp4 (vídeo com rosto trocado)  [opcional]
    → [Upscale Engine] → arquivo .mp4 (vídeo em alta resolução)   [opcional]
    → Output final
```

Cada engine recebe um arquivo de entrada e produz um arquivo de saída. O `pipeline.py` passa o output de uma etapa como input da próxima.

## Como Adicionar uma Nova Engine

### 1. Criar o arquivo da engine

Exemplo: adicionar um novo TTS engine chamado `fish_speech`:

```python
# src/tts/fish_speech_engine.py

class FishSpeechEngine:
    """TTS using Fish Speech (open-source)."""

    def __init__(self, config: dict):
        self.config = config["tts"]["fish_speech"]

    def load(self):
        """Load model."""
        pass

    def synthesize(self, text: str, output_path: str) -> str:
        """Generate audio from text."""
        # Implementação aqui
        return output_path

    def synthesize_long(self, text: str, output_path: str) -> str:
        """Handle long texts by chunking."""
        # Implementação aqui
        return output_path
```

### 2. Registrar no pipeline

Em `pipeline.py`, adicione o novo engine na factory function:

```python
def create_tts_engine(config: dict):
    engine_name = config["tts"]["engine"]
    if engine_name == "xtts":
        from src.tts.xtts_engine import XTTSEngine
        return XTTSEngine(config)
    elif engine_name == "elevenlabs":
        from src.tts.elevenlabs_engine import ElevenLabsEngine
        return ElevenLabsEngine(config)
    elif engine_name == "fish_speech":                          # ← NOVO
        from src.tts.fish_speech_engine import FishSpeechEngine
        return FishSpeechEngine(config)
```

### 3. Adicionar config

Em `config.yaml`:

```yaml
tts:
  engine: "fish_speech"
  fish_speech:
    model_path: "models/fish_speech"
    reference_audio: "input/voice_reference.wav"
```

### 4. Adicionar dependências

Em `requirements.txt`, adicione as libs necessárias.

## Interfaces das Engines

Cada tipo de engine deve seguir a interface abaixo:

### TTS Engine
```python
class TTSEngine:
    def __init__(self, config: dict): ...
    def load(self): ...
    def synthesize(self, text: str, output_path: str) -> str: ...
    def synthesize_long(self, text: str, output_path: str) -> str: ...
```

### LipSync Engine
```python
class LipSyncEngine:
    def __init__(self, config: dict): ...
    def setup(self): ...
    def generate(self, audio_path: str, output_path: str) -> str: ...
```

### FaceSwap Engine
```python
class FaceSwapEngine:
    def __init__(self, config: dict): ...
    def setup(self): ...
    def swap(self, video_path: str, output_path: str) -> str: ...
```

### Upscale Engine
```python
class UpscaleEngine:
    def __init__(self, config: dict): ...
    def setup(self): ...
    def upscale_video(self, video_path: str, output_path: str) -> str: ...
```

## Engines Candidatas para Upgrade

Estas engines podem ser adicionadas para melhorar qualidade ou performance:

### TTS
| Engine | Vantagem | VRAM | Dificuldade |
|--------|---------|------|-------------|
| **Fish Speech** | Qualidade de voz superior, multilíngue | ~4GB | Média |
| **GPT-SoVITS** | Excelente para português | ~4GB | Média |
| **Bark** | Pode gerar risadas, pausas, emoção | ~6GB | Fácil |

### Lip-Sync
| Engine | Vantagem | VRAM | Dificuldade |
|--------|---------|------|-------------|
| **MuseTalk** | Lip-sync mais preciso, tempo real | ~4GB | Média |
| **Wav2Lip** | Mais leve, lip-sync básico | ~2GB | Fácil |
| **AniPortrait** | Melhor qualidade facial | ~6GB | Alta |

### Face Swap
| Engine | Vantagem | VRAM | Dificuldade |
|--------|---------|------|-------------|
| **Deep-Live-Cam** | Face swap em tempo real | ~4GB | Média |
| **roop-unleashed** | Mais opções de configuração | ~4GB | Fácil |

### Upscale
| Engine | Vantagem | VRAM | Dificuldade |
|--------|---------|------|-------------|
| **CodeFormer** | Melhor para rostos | ~3GB | Fácil |
| **SUPIR** | Qualidade superior (mais lento) | ~8GB | Alta |

## Ferramentas Externas

As engines que dependem de repos externos (SadTalker, FaceFusion) são clonadas para `external/` no setup. O padrão é:

1. Verificar se já está clonado (`external/NomeDoProjeto`)
2. Se não, clonar com `--depth 1`
3. Instalar dependências do repo
4. Baixar modelos/checkpoints
5. Chamar via `subprocess` ou importar diretamente

## Estrutura de Config

O `config.yaml` segue o padrão:

```yaml
modulo:
  engine: "nome_da_engine"    # qual engine usar
  nome_da_engine:             # configurações específicas
    param1: valor
    param2: valor
```

Cada engine lê `config["modulo"]["nome_da_engine"]` para suas configurações.

## Convenções de Código

- **Python 3.10+** com type hints
- Todas as engines usam `print()` com prefixo `[Modulo]` para logging
- Paths são tratados como strings nas interfaces, convertidos para `Path` internamente
- Erros claros com `raise` + mensagem explicativa para o usuário
- Métodos `setup()` e `load()` são chamados automaticamente na primeira execução (lazy loading)
- Modelos são baixados sob demanda, nunca incluídos no repo

## Testando

```batch
# Testar só TTS
python pipeline.py --script "Teste rápido" --steps tts

# Testar só lip-sync com áudio existente
python pipeline.py --audio temp/audio.wav --steps lipsync

# Pipeline completo
python pipeline.py --script "Teste completo do pipeline"

# Verificar GPU
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

## Problemas Conhecidos

- **XTTS v2** pode gerar artefatos em textos muito curtos (< 10 palavras). Recomendado textos com 2+ frases.
- **SadTalker size=512** pode dar OOM em GPUs com 8GB se outros processos estiverem usando VRAM. Use `size=256` como fallback.
- **FaceFusion** muda frequentemente a CLI entre versões. Se der erro, verifique se os argumentos de `facefusion.py headless-run` mudaram.
- **Real-ESRGAN 4x** é muito lento para vídeos longos. Use `scale: 2` para o melhor custo-benefício.
