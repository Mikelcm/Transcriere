"""
Transcriere interviuri - aplicatie cu interfata grafica (faster-whisper).

- Alegi folderul si bifezi ce fisiere vrei sa transcrii.
- Vezi transcrierea in timp real, ca sa verifici daca iese bine.
- Pentru fiecare "nume.mp4" rezulta "nume.txt" in acelasi folder.

Limba: romana. Model implicit: large-v3 (cel mai precis pe romana).
"""

import os
import sys
import queue
import threading
import traceback

# Pe Windows fara drepturi de admin, Hugging Face nu poate crea symlink-uri
# la descarcarea modelului. Dezactivam symlink-urile (copiaza fisierele normal).
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# ----------------- SETARI -----------------
LIMBA = "ro"
MODELE = ["large-v3", "medium", "small"]  # large-v3 = cel mai precis pe romana
MODEL_IMPLICIT = "large-v3"
EXTENSII_AUDIO = (".mp4", ".mp3", ".wav", ".m4a", ".mov", ".aac", ".flac", ".ogg", ".webm")
PROMPT_BAZA = "Aceasta este transcrierea unui interviu în limba română."
# ------------------------------------------


def format_timp(secunde):
    s = int(secunde)
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{sec:02d}"
    return f"{m:02d}:{sec:02d}"


def folder_implicit():
    """Folderul unde se afla programul (.exe sau scriptul)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


class AplicatieTranscriere(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Transcriere interviuri (faster-whisper) - RO")
        self.geometry("980x720")
        self.minsize(820, 600)

        self.folder = folder_implicit()
        self.coada = queue.Queue()
        self.model = None
        self.model_incarcat = None  # ce model e in memorie
        self.opreste = threading.Event()
        self.ruleaza = False

        self._construieste_ui()
        self._reincarca_fisiere()
        self.after(100, self._proceseaza_coada)

    # ---------------- UI ----------------
    def _construieste_ui(self):
        pad = {"padx": 8, "pady": 4}

        # Rand folder
        rand_folder = ttk.Frame(self)
        rand_folder.pack(fill="x", **pad)
        ttk.Label(rand_folder, text="Folder:").pack(side="left")
        self.var_folder = tk.StringVar(value=self.folder)
        ttk.Entry(rand_folder, textvariable=self.var_folder, state="readonly").pack(
            side="left", fill="x", expand=True, padx=6
        )
        ttk.Button(rand_folder, text="Schimba folder", command=self._alege_folder).pack(side="left")

        # Rand setari model
        rand_model = ttk.Frame(self)
        rand_model.pack(fill="x", **pad)
        ttk.Label(rand_model, text="Model:").pack(side="left")
        self.var_model = tk.StringVar(value=MODEL_IMPLICIT)
        ttk.Combobox(
            rand_model, textvariable=self.var_model, values=MODELE,
            state="readonly", width=12,
        ).pack(side="left", padx=6)
        ttk.Label(
            rand_model,
            text="(large-v3 = cel mai precis pe romana, dar mai lent pe CPU)",
            foreground="gray",
        ).pack(side="left")

        # Rand context optional (nume, termeni) -> ajuta diacriticele si numele proprii
        rand_ctx = ttk.Frame(self)
        rand_ctx.pack(fill="x", **pad)
        ttk.Label(rand_ctx, text="Context (optional):").pack(side="left")
        self.var_context = tk.StringVar(value="")
        ttk.Entry(rand_ctx, textvariable=self.var_context).pack(
            side="left", fill="x", expand=True, padx=6
        )
        ttk.Label(
            rand_ctx, text="ex: nume intervievati + 4-5 cuvinte din tema",
            foreground="gray",
        ).pack(side="left")

        # Zona principala: lista fisiere (stanga) + transcriere (dreapta)
        mijloc = ttk.Frame(self)
        mijloc.pack(fill="both", expand=True, padx=8, pady=4)

        stanga = ttk.LabelFrame(mijloc, text="Fisiere (selecteaza ce vrei sa transcrii)")
        stanga.pack(side="left", fill="both", expand=False, padx=(0, 6))

        self.lista = tk.Listbox(stanga, selectmode="extended", width=40, activestyle="none")
        self.lista.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb = ttk.Scrollbar(stanga, orient="vertical", command=self.lista.yview)
        sb.pack(side="left", fill="y", pady=6)
        self.lista.config(yscrollcommand=sb.set)

        butoane_lista = ttk.Frame(stanga)
        butoane_lista.pack(side="left", fill="y", padx=6, pady=6)
        ttk.Button(butoane_lista, text="Selecteaza tot", command=self._selecteaza_tot).pack(fill="x", pady=2)
        ttk.Button(butoane_lista, text="Deselecteaza", command=self._deselecteaza).pack(fill="x", pady=2)
        ttk.Button(butoane_lista, text="Reimprospateaza", command=self._reincarca_fisiere).pack(fill="x", pady=2)

        dreapta = ttk.LabelFrame(mijloc, text="Transcriere in timp real")
        dreapta.pack(side="left", fill="both", expand=True)
        self.text = scrolledtext.ScrolledText(dreapta, wrap="word", state="disabled", font=("Consolas", 10))
        self.text.pack(fill="both", expand=True, padx=6, pady=6)

        # Rand butoane actiune
        rand_actiune = ttk.Frame(self)
        rand_actiune.pack(fill="x", **pad)
        self.btn_start = ttk.Button(rand_actiune, text="Incepe transcrierea", command=self._porneste)
        self.btn_start.pack(side="left")
        self.btn_stop = ttk.Button(rand_actiune, text="Opreste", command=self._cere_oprire, state="disabled")
        self.btn_stop.pack(side="left", padx=6)
        ttk.Button(rand_actiune, text="Goleste fereastra", command=self._goleste_text).pack(side="left")

        # Progres + status
        rand_progres = ttk.Frame(self)
        rand_progres.pack(fill="x", **pad)
        self.progres = ttk.Progressbar(rand_progres, mode="determinate", maximum=100)
        self.progres.pack(side="left", fill="x", expand=True)
        self.var_status = tk.StringVar(value="Gata. Alege fisiere si apasa 'Incepe transcrierea'.")
        ttk.Label(self, textvariable=self.var_status, anchor="w").pack(fill="x", padx=8, pady=(0, 8))

    # ------------- actiuni UI -------------
    def _alege_folder(self):
        ales = filedialog.askdirectory(initialdir=self.folder, title="Alege folderul cu interviuri")
        if ales:
            self.folder = ales
            self.var_folder.set(ales)
            self._reincarca_fisiere()

    def _reincarca_fisiere(self):
        self.lista.delete(0, "end")
        try:
            fisiere = sorted(
                f for f in os.listdir(self.folder)
                if f.lower().endswith(EXTENSII_AUDIO)
                and os.path.isfile(os.path.join(self.folder, f))
            )
        except OSError as e:
            messagebox.showerror("Eroare", f"Nu pot citi folderul:\n{e}")
            return
        for f in fisiere:
            are_txt = os.path.exists(os.path.join(self.folder, os.path.splitext(f)[0] + ".txt"))
            eticheta = f + ("   [are deja .txt]" if are_txt else "")
            self.lista.insert("end", eticheta)
        self._fisiere_curente = fisiere
        self.var_status.set(f"{len(fisiere)} fisiere audio/video gasite in folder.")

    def _selecteaza_tot(self):
        self.lista.select_set(0, "end")

    def _deselecteaza(self):
        self.lista.select_clear(0, "end")

    def _goleste_text(self):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.config(state="disabled")

    def _scrie(self, linie, tag=None):
        self.text.config(state="normal")
        self.text.insert("end", linie, tag or ())
        self.text.see("end")
        self.text.config(state="disabled")

    def _porneste(self):
        if self.ruleaza:
            return
        indici = self.lista.curselection()
        if not indici:
            messagebox.showinfo("Niciun fisier", "Selecteaza cel putin un fisier din lista.")
            return
        fisiere = [os.path.join(self.folder, self._fisiere_curente[i]) for i in indici]

        self.opreste.clear()
        self.ruleaza = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.progres.config(value=0)

        context = self.var_context.get().strip()
        t = threading.Thread(
            target=self._worker, args=(fisiere, self.var_model.get(), context), daemon=True
        )
        t.start()

    def _cere_oprire(self):
        self.opreste.set()
        self.var_status.set("Se opreste dupa segmentul curent...")

    # ------------- worker (thread separat) -------------
    def _worker(self, fisiere, nume_model, context):
        try:
            from faster_whisper import WhisperModel

            if self.model is None or self.model_incarcat != nume_model:
                self.coada.put(("status", f"Incarc modelul '{nume_model}' (prima data se descarca, dureaza)..."))
                self.model = WhisperModel(nume_model, device="cpu", compute_type="int8")
                self.model_incarcat = nume_model

            initial_prompt = (PROMPT_BAZA + " " + context).strip()

            total = len(fisiere)
            for idx, cale in enumerate(fisiere, start=1):
                if self.opreste.is_set():
                    self.coada.put(("status", "Oprit de utilizator."))
                    break

                nume = os.path.basename(cale)
                self.coada.put(("fisier_start", nume, idx, total))

                segmente, info = self.model.transcribe(
                    cale, language=LIMBA, beam_size=5, vad_filter=True,
                    condition_on_previous_text=False,  # evita buclele de repetitie
                    no_repeat_ngram_size=3,            # interzice repetarea grupurilor de cuvinte
                    repetition_penalty=1.1,            # penalizeaza repetitia
                    initial_prompt=initial_prompt or None,  # context pt. diacritice si nume
                )
                durata = getattr(info, "duration", 0) or 0

                cale_txt = os.path.splitext(cale)[0] + ".txt"
                text_anterior = None
                with open(cale_txt, "w", encoding="utf-8") as f:
                    for seg in segmente:
                        if self.opreste.is_set():
                            self.coada.put(("status", "Oprit de utilizator."))
                            break
                        text = seg.text.strip()
                        norm = text.lower()
                        if norm and norm == text_anterior:  # sare peste liniile duplicate consecutive
                            if durata > 0:
                                self.coada.put(("progres", min(100.0, seg.end / durata * 100)))
                            continue
                        text_anterior = norm
                        ts = format_timp(seg.start)
                        f.write(f"[{ts}] {text}\n")
                        f.flush()
                        self.coada.put(("segment", ts, text))
                        if durata > 0:
                            self.coada.put(("progres", min(100.0, seg.end / durata * 100)))

                if self.opreste.is_set():
                    self.coada.put(("fisier_oprit", nume, cale_txt))
                    break
                self.coada.put(("fisier_gata", nume, cale_txt))

            self.coada.put(("terminat",))
        except Exception:
            self.coada.put(("eroare", traceback.format_exc()))
            self.coada.put(("terminat",))

    # ------------- procesare mesaje din coada (thread principal) -------------
    def _proceseaza_coada(self):
        try:
            while True:
                mesaj = self.coada.get_nowait()
                tip = mesaj[0]

                if tip == "status":
                    self.var_status.set(mesaj[1])
                elif tip == "fisier_start":
                    nume, idx, total = mesaj[1], mesaj[2], mesaj[3]
                    self.progres.config(value=0)
                    self.var_status.set(f"Transcriu {idx}/{total}: {nume}")
                    self._scrie(f"\n===== {nume} ({idx}/{total}) =====\n", "titlu")
                elif tip == "segment":
                    ts, text = mesaj[1], mesaj[2]
                    self._scrie(f"[{ts}] {text}\n")
                elif tip == "progres":
                    self.progres.config(value=mesaj[1])
                elif tip == "fisier_gata":
                    nume, cale_txt = mesaj[1], mesaj[2]
                    self.progres.config(value=100)
                    self._scrie(f"--- Gata: salvat in {os.path.basename(cale_txt)} ---\n", "ok")
                elif tip == "fisier_oprit":
                    nume, cale_txt = mesaj[1], mesaj[2]
                    self._scrie(f"--- Oprit. Salvat partial in {os.path.basename(cale_txt)} ---\n", "ok")
                elif tip == "eroare":
                    self._scrie(f"\n[EROARE]\n{mesaj[1]}\n", "eroare")
                    messagebox.showerror("Eroare la transcriere", mesaj[1])
                elif tip == "terminat":
                    self.ruleaza = False
                    self.btn_start.config(state="normal")
                    self.btn_stop.config(state="disabled")
                    if not self.opreste.is_set():
                        self.var_status.set("Toate transcrierile sunt gata.")
                    self._reincarca_fisiere()
        except queue.Empty:
            pass

        # configurare taguri (o data e suficient, dar e ieftin)
        self.text.tag_config("titlu", foreground="#0a52cc", font=("Consolas", 10, "bold"))
        self.text.tag_config("ok", foreground="#0a8a0a")
        self.text.tag_config("eroare", foreground="#b00000")
        self.after(100, self._proceseaza_coada)


if __name__ == "__main__":
    app = AplicatieTranscriere()
    app.mainloop()
