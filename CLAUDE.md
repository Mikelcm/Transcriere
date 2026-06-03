# CLAUDE.md — ghid pentru proiectul Transcriere

Acest fișier e pentru un agent Claude Code care lucrează la proiect de pe orice PC.
Citește-l înainte să faci modificări.

## Ce este proiectul

Unealtă de **transcriere automată a interviurilor** (audio/video) în **limba română**,
folosită pentru partea calitativă a unei lucrări de licență (marketing, FSEGA UBB Cluj)
despre satisfacția pasagerilor la Aeroportul Internațional „Avram Iancu" Cluj-Napoca.

Pentru fiecare fișier `nume.mp4` (sau alt format audio/video) rezultă `nume.txt` cu
linii în formatul `[mm:ss] text`.

## Fișiere

- `transcriere_gui.py` — aplicația principală, cu **interfață grafică** (tkinter):
  alegi folderul, bifezi fișierele, vezi transcrierea în timp real, start/stop,
  bară de progres, câmp „Context" opțional. Asta e ce folosește utilizatorul.
- `transcriere.py` — varianta **din linia de comandă** (fără interfață). Transcrie
  toate fișierele din folder sau unul dat ca argument.
- `CONTEXT.md` — contextul original al proiectului scris de utilizator.
- `requirements.txt` — dependențele Python.

## Tehnologie

- **faster-whisper** (Whisper de la OpenAI, varianta rapidă), rulat pe **CPU**
  (utilizatorul nu are GPU dedicat puternic).
- Model: **`large-v3`** (cel mai precis pe română). Modelul NU e în repo — se
  descarcă automat la prima rulare (~3 GB) în cache-ul Hugging Face.
- Setări transcriere: `language="ro"`, `compute_type="int8"`, `beam_size=5`,
  `vad_filter=True`, plus `condition_on_previous_text=False`,
  `no_repeat_ngram_size=3`, `repetition_penalty=1.1` (reduc buclele de repetiție)
  și `initial_prompt` (context pentru diacritice/nume proprii).

## Cum rulezi (pe un PC nou)

1. Instalează Python 3 (a fost folosit 3.13).
2. `pip install -r requirements.txt`
3. Interfață grafică: `python transcriere_gui.py`
   Linie de comandă: `python transcriere.py` (sau `python transcriere.py fisier.mp4`)

## Cum faci .exe (Windows)

```
python -m PyInstaller --noconfirm --windowed --name "Transcriere" \
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all onnxruntime \
  --collect-all av --collect-all tokenizers --collect-all huggingface_hub \
  transcriere_gui.py
```
Rezultatul: `dist/Transcriere/Transcriere.exe` (folder ~250 MB; .exe-ul are nevoie
de folderul lui). Modelul se descarcă tot la prima rulare, nu e împachetat.

## Reguli / decizii importante (NU le încălca)

- **Limba e română.** Modelul rămâne `large-v3` — utilizatorul preferă acuratețea
  maximă pe română, chiar dacă e lent pe CPU. Nu propune trecerea la `medium`/`small`
  doar pentru viteză.
- **Nu separa vorbitorii automat.** S-a decis (varianta A) marcarea manuală
  Intervievator (I:) / Respondent (R:) de către utilizator. Diarizarea automată
  (pyannote/whisperx) a fost respinsă: prea grea (PyTorch), necesită token HF cu
  model gated, lentă pe CPU și greșește la replici scurte.
- **Nu modifica conținutul transcrierii.** Text brut, fidel înregistrării — fără
  „înfrumusețare". Curățarea/structurarea le face utilizatorul separat.
- **Windows fără admin:** Hugging Face nu poate crea symlink-uri la descărcarea
  modelului (`OSError WinError 1314`). De aceea scripturile setează
  `HF_HUB_DISABLE_SYMLINKS=1` ÎNAINTE de importul faster_whisper. Nu elimina asta.
- **Nu urca în git** audio (.mp4 etc.) sau transcrieri (.txt) — conțin date
  personale ale persoanelor intervievate. Vezi `.gitignore`.

## De făcut / idei viitoare

- Reducerea suplimentară a erorilor de ASR (diacritice, nume) prin completarea
  câmpului „Context" cu numele intervievaților și termeni din temă.
