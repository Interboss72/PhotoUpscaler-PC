import os, sys, subprocess, threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

BASE = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(BASE, "engine")
ENGINE_EXE = os.path.join(ENGINE_DIR, "realesrgan-ncnn-vulkan.exe")
MODELS_DIR = os.path.join(ENGINE_DIR, "models")


def find_models():
    if not os.path.isdir(MODELS_DIR):
        return []
    names = sorted({os.path.splitext(f)[0] for f in os.listdir(MODELS_DIR) if f.endswith(".param")})
    return names


def pick_default(models):
    for key in ("realesr-general-x4v3", "realesr-animevideov3-x4"):
        if key in models:
            return key
    def size(m):
        p = os.path.join(MODELS_DIR, m + ".bin")
        return os.path.getsize(p) if os.path.exists(p) else 10**12
    return min(models, key=size) if models else ""


def model_scale(name):
    # realesr-animevideov3-x2 / -x3 / -x4 have their own scale; others are x4
    for s in (2, 3, 4):
        if name.endswith(f"-x{s}"):
            return s
    return 4


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Photo Upscaler (offline)")
        self.geometry("520x300")
        self.resizable(False, False)
        self.models = find_models()
        self.src = tk.StringVar()
        self.model = tk.StringVar(value=pick_default(self.models))
        self.status = tk.StringVar(value="Выберите картинку")

        pad = {"padx": 12, "pady": 6}
        ttk.Label(self, text="Картинка:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.src, width=44).grid(row=0, column=1, **pad)
        ttk.Button(self, text="Выбрать", command=self.choose).grid(row=0, column=2, **pad)

        ttk.Label(self, text="Модель:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Combobox(self, textvariable=self.model, values=self.models, state="readonly", width=41).grid(row=1, column=1, **pad)

        self.btn = ttk.Button(self, text="Увеличить", command=self.start)
        self.btn.grid(row=2, column=1, **pad)
        self.bar = ttk.Progressbar(self, mode="indeterminate", length=380)
        self.bar.grid(row=3, column=0, columnspan=3, **pad)
        ttk.Label(self, textvariable=self.status, wraplength=480).grid(row=4, column=0, columnspan=3, **pad)

        if not os.path.exists(ENGINE_EXE) or not self.models:
            self.status.set("Не найдена папка engine рядом с программой")
            self.btn.state(["disabled"])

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
        model = self.model.get()
        scale = model_scale(model)
        root, _ = os.path.splitext(src)
        out = f"{root}_x{scale}.png"
        self.btn.state(["disabled"])
        self.bar.start(12)
        self.status.set("Идёт обработка...")
        threading.Thread(target=self.run, args=(src, out, model, scale), daemon=True).start()

    def run(self, src, out, model, scale):
        cmd = [ENGINE_EXE, "-i", src, "-o", out, "-n", model, "-s", str(scale), "-m", MODELS_DIR]
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            r = subprocess.run(cmd, capture_output=True, text=True, creationflags=flags, cwd=ENGINE_DIR)
            ok = r.returncode == 0 and os.path.exists(out)
            mode = ""
            if not ok:
                log = (r.stderr or "") + (r.stdout or "")
                if "vkCreateInstance" in log or "invalid gpu" in log:
                    # Vulkan недоступен: пробуем на процессоре (медленно)
                    self.after(0, self.status.set, "Видеокарта недоступна, считаю на процессоре (долго)...")
                    r = subprocess.run(cmd + ["-g", "-1"], capture_output=True, text=True, creationflags=flags, cwd=ENGINE_DIR)
                    ok = r.returncode == 0 and os.path.exists(out)
                    mode = " (на процессоре)"
            msg = f"Готово{mode}: {out}" if ok else f"Ошибка: {(r.stderr or r.stdout)[-300:]}"
        except Exception as e:
            msg = f"Ошибка: {e}"
        self.after(0, self.done, msg)

    def done(self, msg):
        self.bar.stop()
        self.btn.state(["!disabled"])
        self.status.set(msg)


if __name__ == "__main__":
    App().mainloop()
