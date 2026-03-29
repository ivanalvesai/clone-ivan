# Clone-Ivan — AI Video Cloning Pipeline

Sistema automatizado de clonagem de vídeo que gera talking-head videos realistas a partir de texto,
usando sua voz e rosto como referência.

## Stack

| Etapa | Ferramenta | Tipo | VRAM |
|-------|-----------|------|------|
| Voz (TTS) | XTTS v2 (Coqui) | Open-source / Local | ~3GB |
| Voz (premium) | ElevenLabs API | Pago (free tier: 10k chars/mês) | — |
| Lip-sync | SadTalker | Open-source / Local | ~4GB |
| Face Swap | FaceFusion | Open-source / Local | ~4-6GB |
| Upscale | Real-ESRGAN + GFPGAN | Open-source / Local | ~2-3GB |

**GPU testada:** NVIDIA RTX 2000 Ada Generation (8GB VRAM)

## Requisitos

- **OS:** Windows 10/11
- **Python:** 3.10+
- **GPU:** NVIDIA com 8GB+ VRAM e CUDA
- **ffmpeg:** Obrigatório para processamento de vídeo
- **Git:** Para clonar dependências

## Instalação (Windows)

### Opção 1: Setup automático

```batch
git clone https://github.com/ivanalvesai/clone-ivan.git
cd clone-ivan
setup_windows.bat
```

### Opção 2: Manual

```batch
# Criar venv
python -m venv venv
venv\Scripts\activate

# PyTorch com CUDA
pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cu121

# Dependências
pip install -r requirements.txt

# Hugging Face CLI (para baixar modelos)
pip install huggingface_hub[cli]
huggingface-cli login

# SadTalker
git clone --depth 1 https://github.com/OpenTalker/SadTalker.git external/SadTalker
pip install -r external/SadTalker/requirements.txt
```

## Contas e Logins Necessários

### Hugging Face (obrigatório, gratuito)
Os modelos de IA (XTTS v2, SadTalker) estão hospedados no Hugging Face e exigem aceitar os termos de uso.

1. Criar conta gratuita: https://huggingface.co/join
2. Criar token de acesso: https://huggingface.co/settings/tokens (acesso "Read")
3. Aceitar licença do XTTS v2: https://huggingface.co/coqui/XTTS-v2
4. Rodar `huggingface-cli login` e colar o token

### ElevenLabs (opcional, para voz premium)
Só necessário se quiser qualidade de voz superior à do XTTS local.

1. Criar conta: https://elevenlabs.io
2. Clonar sua voz no painel
3. Copiar API key e voice_id para `config.yaml`

### ffmpeg (obrigatório)
Necessário para processamento de vídeo/áudio.

```batch
winget install Gyan.FFmpeg
```

## Preparação

Antes de rodar o pipeline, você precisa de 2 arquivos:

### 1. Foto do rosto (`input/reference_face.jpg`)
- Foto frontal, boa iluminação, fundo neutro
- Resolução mínima: 512x512
- Formato: JPG ou PNG

### 2. Amostra de voz (`input/voice_reference.wav`)
- Gravação de 10 a 30 segundos da sua voz
- Fale naturalmente, sem ruído de fundo
- Formato: WAV, 16-bit, mono
- Dica: use o gravador do Windows ou Audacity

## Uso

### Pipeline completo (texto → vídeo)

```bash
python pipeline.py --script "Olá! Neste vídeo vou mostrar como funciona o sistema."
```

### A partir de um arquivo de roteiro

```bash
python pipeline.py --script-file input/scripts/roteiro.txt
```

### Executar etapas específicas

```bash
# Só gerar áudio
python pipeline.py --script "Teste" --steps tts

# Só lip-sync (a partir de áudio existente)
python pipeline.py --audio temp/audio.wav --steps lipsync

# TTS + lip-sync, sem upscale
python pipeline.py --script "Teste" --steps tts,lipsync
```

### Opções avançadas

```bash
# Usar foto diferente
python pipeline.py --script "Teste" --face photos/outra_foto.jpg

# Definir nome do output
python pipeline.py --script "Teste" --output meu_video.mp4

# Usar config customizado
python pipeline.py --script "Teste" --config meu_config.yaml

# Apenas instalar dependências
python pipeline.py --setup-only
```

## Configuração (`config.yaml`)

### Trocar engine de voz

```yaml
tts:
  engine: "elevenlabs"  # "xtts" (local/grátis) ou "elevenlabs" (API/premium)
  elevenlabs:
    api_key: "sua_chave_aqui"  # ou set ELEVENLABS_API_KEY
    voice_id: "id_da_voz_clonada"
```

### Ativar face swap

```yaml
faceswap:
  enabled: true
  facefusion:
    source_face: "input/swap_face.jpg"  # rosto a ser inserido
```

### Desativar upscale (mais rápido)

```yaml
upscale:
  enabled: false
```

## Estrutura do Projeto

```
clone-ivan/
├── pipeline.py              # CLI principal
├── config.yaml              # Configurações
├── requirements.txt         # Dependências Python
├── setup_windows.bat        # Setup automático Windows
├── src/
│   ├── tts/
│   │   ├── xtts_engine.py       # Voz local (XTTS v2)
│   │   └── elevenlabs_engine.py # Voz API (ElevenLabs)
│   ├── lipsync/
│   │   └── sadtalker_engine.py  # Lip-sync (SadTalker)
│   ├── faceswap/
│   │   └── facefusion_engine.py # Face swap (FaceFusion)
│   ├── upscale/
│   │   └── realesrgan_engine.py # Upscale (Real-ESRGAN)
│   └── utils/
│       ├── config.py            # Carregamento de config
│       └── video.py             # Utilitários ffmpeg
├── input/
│   ├── reference_face.jpg       # Sua foto (você adiciona)
│   ├── voice_reference.wav      # Sua voz (você adiciona)
│   └── scripts/                 # Roteiros em texto
├── output/                      # Vídeos gerados
└── external/                    # SadTalker, FaceFusion (clonados no setup)
```

## Tempo de Processamento (RTX 2000 Ada, 8GB)

| Etapa | Vídeo de 1 min | Vídeo de 10 min |
|-------|---------------|-----------------|
| TTS (XTTS v2) | ~1 min | ~5-10 min |
| Lip-sync (SadTalker) | ~3-5 min | ~20-40 min |
| Face Swap (FaceFusion) | ~2-3 min | ~15-30 min |
| Upscale (Real-ESRGAN 2x) | ~3-5 min | ~20-30 min |
| **Total (sem face swap)** | **~7-11 min** | **~45-80 min** |
| **Total (com face swap)** | **~9-14 min** | **~60-110 min** |

## Custo

| Cenário | Custo mensal |
|---------|-------------|
| 100% local (XTTS + SadTalker + ESRGAN) | **$0** |
| Com ElevenLabs free tier (1 vídeo/mês) | **$0** |
| Com ElevenLabs Starter (voz premium) | **$5/mês** |

## Troubleshooting

### CUDA out of memory
- Reduza `size` de 512 para 256 no `config.yaml`
- Desative `face_enhance` no upscale
- Feche outros programas que usam GPU

### ffmpeg não encontrado
```batch
winget install FFmpeg
```

### SadTalker não gera vídeo
- Verifique se os modelos foram baixados em `external/SadTalker/checkpoints/`
- Rode: `python pipeline.py --setup-only`

### Voz não parece natural
- Grave uma amostra de voz mais longa (30s)
- Use um ambiente silencioso
- Ajuste `temperature` e `speed` no config

## Para Desenvolvedores

Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para:
- Arquitetura e fluxo de dados do pipeline
- Como adicionar novas engines (TTS, lip-sync, face swap, upscale)
- Interfaces que cada engine deve implementar
- Lista de engines candidatas para upgrades
- Convenções de código e testes

## Licença

Uso pessoal e educacional. Cada ferramenta integrada possui sua própria licença:
- XTTS v2: [Coqui Public Model License](https://coqui.ai/cpml)
- SadTalker: MIT License
- FaceFusion: Open-source (uso pessoal)
- Real-ESRGAN: BSD-3-Clause
