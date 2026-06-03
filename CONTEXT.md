# Context proiect — Transcriere interviuri licență

## Cine sunt / ce fac
Student la marketing (FSEGA, UBB Cluj). Lucrez la lucrarea de licență despre
satisfacția pasagerilor la Aeroportul Internațional „Avram Iancu" Cluj-Napoca.
Pentru partea calitativă am înregistrat **interviuri** salvate ca fișiere `.mp4`.

## Ce vreau
Să transcriu automat toate interviurile (.mp4 și alte formate audio/video) în
limba **română**, fiecare într-un fișier `.txt` separat, cu timestamps.

## Mediu
- Windows
- Transcriere cu **faster-whisper** (Whisper de la OpenAI, varianta rapidă)
- Procesare pe **CPU** (fără placă video dedicată puternică)

## Ce trebuie să faci tu (Claude Code)
1. Verifică / instalează ce e nevoie: `pip install faster-whisper`
   (și spune-mi dacă lipsește Python sau FFmpeg și cum le instalez).
2. Folosește scriptul `transcriere.py` din acest folder (există deja). Dacă nu
   există, creează-l după specificațiile de mai jos.
3. Rulează-l pe toate fișierele audio/video din folder.
4. Spune-mi clar unde sunt fișierele `.txt` rezultate.

## Specificații script
- Limba: `ro`
- Model: `large-v3` (cel mai precis pe română). Dacă e prea lent pe CPU,
  oferă-mi opțiunea de a trece pe `medium`.
- `compute_type="int8"` pentru viteză pe CPU.
- `vad_filter=True` ca să taie pauzele/liniștea.
- Format ieșire: fiecare linie `[mm:ss] text`.
- Procesează automat TOATE fișierele cu extensii:
  .mp4 .mp3 .wav .m4a .mov .aac .flac .ogg .webm
- Pentru fiecare fișier `nume.mp4` → rezultă `nume.txt` în același folder.

## Atenție (important pentru mine)
- Whisper NU separă vorbitorii. Transcrierea va fi un bloc continuu de text.
  Nu încerca să ghicești cine vorbește — eu voi marca ulterior
  Intervievator (I:) / Respondent (R:) sau o vom face împreună după.
- Nu modifica conținutul transcrierii (nu „înfrumuseța" ce s-a spus). Vreau
  textul brut, fidel înregistrării. Curățarea/structurarea o fac separat.

## După transcriere
Transcrierile le voi folosi pentru analiză tematică legată de obiectivele
(O1–O6) și ipotezele (H1–H10) din capitolul de metodologie al lucrării.
