"""
Transcriere interviuri (.mp4 / .mp3 / .wav / .m4a) cu faster-whisper.
Limba: romana. Genereaza un fisier .txt cu timestamps pentru fiecare audio.

CUM SE FOLOSESTE:
1. Pune acest fisier in acelasi folder cu interviurile tale.
2. Ruleaza:  python transcriere.py
3. Pentru fiecare fisier audio/video va rezulta un .txt cu acelasi nume.

Daca vrei sa transcrii UN SINGUR fisier, ruleaza:
   python transcriere.py numele_fisierului.mp4
"""

import os
import sys

# Pe Windows fara drepturi de admin, Hugging Face nu poate crea symlink-uri
# la descarcarea modelului. Dezactivam symlink-urile (copiaza fisierele normal).
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

from faster_whisper import WhisperModel

# ----------------- SETARI -----------------
# "large-v3" = cel mai precis pe romana (mai lent pe CPU)
# "medium"   = mai rapid, acuratete buna
MODEL = "large-v3"
LIMBA = "ro"

# Context optional care ajuta acuratetea (nume proprii, termeni din tema).
# Pune aici numele intervievatilor si 4-5 cuvinte cheie. Lasa gol daca nu e cazul.
# Exemplu: "Interviu despre satisfactia pasagerilor la Aeroportul Cluj. Nume: ..."
CONTEXT = ""
PROMPT_BAZA = "Aceasta este transcrierea unui interviu în limba română."
# ------------------------------------------

EXTENSII_AUDIO = (".mp4", ".mp3", ".wav", ".m4a", ".mov", ".aac", ".flac", ".ogg", ".webm")


def format_timp(secunde):
    s = int(secunde)
    return f"{s // 60:02d}:{s % 60:02d}"


def transcrie(model, cale_audio):
    nume = os.path.basename(cale_audio)
    print(f"\n>>> Transcriu: {nume} ...")

    initial_prompt = (PROMPT_BAZA + " " + CONTEXT).strip()

    segments, info = model.transcribe(
        cale_audio,
        language=LIMBA,
        beam_size=5,
        vad_filter=True,  # taie linistea/pauzele lungi
        condition_on_previous_text=False,  # evita buclele de repetitie
        no_repeat_ngram_size=3,            # interzice repetarea acelorasi grupuri de cuvinte
        repetition_penalty=1.1,            # penalizeaza repetitia
        initial_prompt=initial_prompt or None,  # context pt. diacritice si nume
    )

    cale_iesire = os.path.splitext(cale_audio)[0] + ".txt"
    text_anterior = None
    with open(cale_iesire, "w", encoding="utf-8") as f:
        for segment in segments:
            text = segment.text.strip()
            norm = text.lower()
            if norm and norm == text_anterior:  # sare peste liniile duplicate consecutive
                continue
            text_anterior = norm
            ts = format_timp(segment.start)
            f.write(f"[{ts}] {text}\n")

    print(f"    Gata -> {os.path.basename(cale_iesire)}")
    return cale_iesire


def main():
    print("Incarc modelul Whisper (prima data dureaza, se descarca)...")
    model = WhisperModel(MODEL, device="cpu", compute_type="int8")

    # Daca s-a dat un fisier anume in linia de comanda
    if len(sys.argv) > 1:
        fisiere = [arg for arg in sys.argv[1:] if os.path.isfile(arg)]
    else:
        # Altfel, ia toate fisierele audio/video din folderul curent
        fisiere = [
            f for f in os.listdir(".")
            if f.lower().endswith(EXTENSII_AUDIO) and os.path.isfile(f)
        ]

    if not fisiere:
        print("\nNu am gasit niciun fisier audio/video in folder.")
        print("Pune interviurile (.mp4 etc.) langa acest script si ruleaza din nou.")
        return

    print(f"\nFisiere de transcris: {len(fisiere)}")
    for f in fisiere:
        print(f"  - {f}")

    for f in fisiere:
        try:
            transcrie(model, f)
        except Exception as e:
            print(f"    EROARE la {f}: {e}")

    print("\n=== Toate transcrierile sunt gata! ===")
    print("Trimite-mi fisierele .txt si le structuram + analizam.")


if __name__ == "__main__":
    main()
