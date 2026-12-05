import os, sys, threading, traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Модели, встроенные в пакет realesrgan-ncnn-py (индекс -> название, масштаб)
MODELS = [
    ("realesr-animevideov3-x2 (самая лёгкая)", 2),
    ("realesr-animevideov3-x3", 3),
    ("realesr-animevideov3-x4", 4),
    ("realesrgan-x4plus (тяжёлая, фото)", 4),
    ("realesrgan-x4plus-anime (тяжёлая, рисунки)", 4),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Photo Upscaler (offline, CPU)")
        self.geometry("540x290")
        self.resizable(False, False)
        self.src = tk.StringVar()
        self.model = tk.StringVar(value=MODELS[0][0])
        self.status = tk.StringVar(value="Выберите картинку")

        pad = {"padx": 12, "pady": 6}
        ttk.Label(self, text="Картинка:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.src, width=44).grid(row=0, column=1, **pad)
        ttk.Button(self, text="Выбрать", command=self.choose).grid(row=0, column=2, **pad)

        ttk.Label(self, text="Модель:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Combobox(self, textvariable=self.model, values=[m[0] for m in MODELS],
                     state="readonly", width=41).grid(row=1, column=1, **pad)

        self.btn = ttk.Button(self, text="Увеличить", command=self.start)
        self.btn.grid(row=2, column=1, **pad)
        self.bar = ttk.Progressbar(self, mode="indeterminate", length=400)
        self.bar.grid(row=3, column=0, columnspan=3, **pad)
        ttk.Label(self, textvariable=self.status, wraplength=500).grid(row=4, column=0, columnspan=3, **pad)

    def choose(self):
        p = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")])
        if p:
            self.src.set(p)
            self.status.set("Готово к запуску")

    def start(self):
        src = self.src.get()
        if not src or not os.path.isfile(src):
            messagebox.showwarning("Ошибка", "Сначала выберите картинку")
            return
        idx = [m[0] for m in MODELS].index(self.model.get())
        scale = MODELS[idx][1]
        root, _ = os.path.splitext(src)
        out = f"{root}_x{scale}.png"
        self.btn.state(["disabled"])
        self.bar.start(12)
        self.status.set("Идёт обработка на процессоре, это может занять несколько минут...")
        threading.Thread(target=self.run, args=(src, out, idx), daemon=True).start()

    def run(self, src, out, idx):
        try:
            from PIL import Image
            from realesrgan_ncnn_py import Realesrgan
            try:
                engine = Realesrgan(gpuid=-1, model=idx, num_threads=os.cpu_count() or 1)
            except TypeError:
                engine = Realesrgan(gpuid=-1, model=idx)
            img = Image.open(src).convert("RGB")
            result = engine.process_pil(img)
            result.save(out)
            msg = f"Готово: {out}"
        except Exception:
            msg = "Ошибка: " + traceback.format_exc()[-400:]
        self.after(0, self.done, msg)

    def done(self, msg):
        self.bar.stop()
        self.btn.state(["!disabled"])
        self.status.set(msg)


if __name__ == "__main__":
    App().mainloop()
