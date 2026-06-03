# Transcriere interviuri (RO) — faster-whisper

Unealtă pentru **transcrierea automată a interviurilor** audio/video în **limba română**,
cu timestamps. Pentru fiecare `nume.mp4` rezultă `nume.txt` cu linii `[mm:ss] text`.
Folosită pentru partea calitativă a unei lucrări de licență.

Două variante:
- **`transcriere_gui.py`** — aplicație cu interfață grafică (alegi folder, bifezi
  fișiere, vezi transcrierea în timp real, start/stop, progres).
- **`transcriere.py`** — varianta din linia de comandă.

## Instalare

```bash
pip install -r requirements.txt
```
Necesită Python 3. Pe CPU funcționează fără GPU.

## Rulare

```bash
python transcriere_gui.py          # interfață grafică
python transcriere.py              # toate fișierele din folder
python transcriere.py fisier.mp4   # un singur fișier
```

La prima rulare se descarcă automat modelul Whisper `large-v3` (~3 GB).

## Detalii tehnice

- Motor: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), model `large-v3`, `int8`, CPU.
- Limba `ro`, `vad_filter`, reglaje anti-repetiție, `initial_prompt` pentru diacritice/nume.
- Whisper nu separă vorbitorii — marcarea Intervievator/Respondent se face manual.

> Notă: înregistrările audio și transcrierile `.txt` nu sunt incluse în repo
> (date personale). Vezi `.gitignore`.
