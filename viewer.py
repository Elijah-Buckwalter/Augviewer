"""Interface shared by all data types. Subclasses supply augmentations, loading and drawing."""
import random
import tkinter as tk
from tkinter import filedialog, ttk
from PIL import ImageTk
import dataset

GALLERY_COUNT = 24

class Viewer:
    AUGS, CHANNEL_KEYS, EXTENSIONS = [], set(), set()
    TITLE, MIN_CELL = "", 180

    def __init__(self, root, on_menu, path=None):
        self.frame = tk.Frame(root)
        self.root, self.classes, self.current, self.seed = root, {}, {}, 1
        self.photos, self.pending = [], None
        self.mode, self.view = tk.StringVar(value="quick"), tk.StringVar(value="different")
        self.cls, self.path = tk.StringVar(), tk.StringVar(value=path or "")

        top = tk.Frame(self.frame)
        top.pack(fill="x", padx=4, pady=2)
        tk.Button(top, text="Menu", command=on_menu).pack(side="left", padx=(0, 8))
        self.radio(top, self.mode, (("Quick check", "quick"), ("Gallery", "gallery")), self.rebuild)
        tk.Button(top, text="Reset settings", command=self.reset).pack(side="left", padx=8)
        tk.Label(top, text="Dataset:").pack(side="left")
        entry = tk.Entry(top, textvariable=self.path)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.open_dataset())
        tk.Button(top, text="Load", command=self.open_dataset).pack(side="left")
        tk.Button(top, text="Browse", command=self.browse).pack(side="left")

        box = tk.Frame(self.frame)
        box.pack(side="left", fill="y", padx=4)
        self.side_canvas = tk.Canvas(box, highlightthickness=0, width=300)
        side_bar = tk.Scrollbar(box, command=self.side_canvas.yview)
        side_bar.pack(side="right", fill="y")
        self.side_canvas.pack(side="left", fill="y")
        self.side_canvas.configure(yscrollcommand=side_bar.set)
        self.side = tk.Frame(self.side_canvas)
        self.side_canvas.create_window(0, 0, window=self.side, anchor="nw")
        self.side.bind("<Configure>", lambda e: self.fit_side())
        self.side_canvas.bind("<Configure>", lambda e: self.fit_side())
        main = tk.Frame(self.frame)
        main.pack(side="left", fill="both", expand=True)

        self.gbar = tk.Frame(main)
        self.radio(self.gbar, self.view, (("Different files", "different"),
                                          ("Variants of one file", "variants")), self.render)
        self.menu = ttk.Combobox(self.gbar, textvariable=self.cls, state="readonly")
        self.menu.pack(side="left", padx=8)
        self.menu.bind("<<ComboboxSelected>>", lambda e: self.render())
        tk.Button(self.gbar, text="Resample", command=self.resample).pack(side="left")

        self.status = tk.Label(main, anchor="w")
        self.status.pack(fill="x")
        self.canvas = tk.Canvas(main, highlightthickness=0)
        bar = tk.Scrollbar(main, command=self.canvas.yview)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=bar.set)
        self.grid = tk.Frame(self.canvas)
        self.canvas.create_window(0, 0, window=self.grid, anchor="nw")
        self.grid.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.schedule())
        self.reset()
        if path:
            self.open_dataset()

    def show(self):
        self.frame.pack(fill="both", expand=True)
        self.root.title(f"Augmentation Viewer: {self.TITLE}")
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.bind_all(event, self.scroll)

    def hide(self):
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.unbind_all(event)
        self.frame.pack_forget()

    def radio(self, parent, var, options, command):
        for text, value in options:
            tk.Radiobutton(parent, text=text, value=value, variable=var, indicatoron=False,
                           padx=6, command=command).pack(side="left")

    def fit_side(self):
        """Match the settings column to its contents so it can scroll."""
        width, height = self.side.winfo_reqwidth(), self.side.winfo_reqheight()
        self.side_canvas.configure(width=width, scrollregion=(0, 0, width, height))
        if height <= self.side_canvas.winfo_height():
            self.side_canvas.yview_moveto(0)

    def scroll(self, e):
        """Scroll whichever panel is under the pointer."""
        under = str(self.root.tk.call("winfo", "containing", e.x_root, e.y_root))
        if under.startswith(str(self.side_canvas)):
            canvas, content = self.side_canvas, self.side
        elif under.startswith(str(self.canvas)):
            canvas, content = self.canvas, self.grid
        else:
            return
        if content.winfo_height() > canvas.winfo_height():
            canvas.yview_scroll(-1 if e.num == 4 or e.delta > 0 else 1, "units")

    def browse(self):
        chosen = filedialog.askdirectory()
        if chosen:
            self.path.set(chosen)
            self.open_dataset()

    def open_dataset(self):
        try:
            classes = dataset.scan(self.path.get(), self.EXTENSIONS)
        except (ValueError, OSError) as err:
            self.status.config(text=str(err))
            return
        self.load.cache_clear()
        self.classes = classes
        self.current = {name: files[0] for name, files in classes.items()}
        self.menu.config(values=list(classes))
        self.cls.set(next(iter(classes)))
        self.render()

    def reset(self):
        self.cfg = {k: {"on": tk.BooleanVar(), **{n: tk.IntVar(value=d or 0) for n in ("value", "min", "max")},
                        "prob": tk.IntVar(value=50),
                        # dropout starts on red only, since dropping all three gives a black image
                        "rgb": [tk.BooleanVar(value=k != "drop" or ch == "R") for ch in "RGB"]}
                    for k, _, _, _, d, _ in self.AUGS}
        self.rebuild()

    def rebuild(self):
        """Redraw the controls for the current mode, then the images."""
        for w in self.side.winfo_children():
            w.destroy()
        gallery = self.mode.get() == "gallery"
        if gallery:
            self.gbar.pack(fill="x", before=self.status)
        else:
            self.gbar.pack_forget()
        for key, label, lo, hi, _, unit in self.AUGS:
            c = self.cfg[key]
            tk.Checkbutton(self.side, text=label, variable=c["on"], command=self.rebuild).pack(anchor="w")
            if not c["on"].get():
                continue
            rows = [] if lo is None else [("min", lo, hi, unit), ("max", lo, hi, unit)] if gallery \
                else [("value", lo, hi, unit)]
            if gallery:
                rows.append(("prob", 0, 100, "%"))
            for name, a, b, u in rows:
                row = tk.Frame(self.side)
                row.pack(fill="x", padx=(20, 0))
                tk.Label(row, text=f"{name} {u}", width=8, anchor="w").pack(side="left")
                tk.Scale(row, from_=a, to=b, variable=c[name], orient="horizontal", length=180,
                         command=lambda v, c=c, n=name: self.changed(c, n)).pack(side="left")
            if key in self.CHANNEL_KEYS:
                row = tk.Frame(self.side)
                row.pack(fill="x", padx=(20, 0))
                tk.Label(row, text="channels", width=8, anchor="w").pack(side="left")
                for ch, var in zip("RGB", c["rgb"]):
                    tk.Checkbutton(row, text=ch, variable=var, command=self.schedule).pack(side="left")
        self.render()

    def changed(self, c, name):
        if name == "min" and c["max"].get() < c["min"].get():
            c["max"].set(c["min"].get())
        if name == "max" and c["min"].get() > c["max"].get():
            c["min"].set(c["max"].get())
        self.schedule()

    def schedule(self):
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(60, self.render)

    def resample(self):
        self.seed += 1
        self.render()

    def new_image(self, name):
        files = self.classes[name]
        self.current[name] = files[(files.index(self.current[name]) + 1) % len(files)]
        self.render()

    def sample(self, n):
        rng = random.Random(self.seed * 1000 + n)
        ops = {}
        for key, _, lo, _, _, _ in self.AUGS:
            c = self.cfg[key]
            hit, strength = rng.random() * 100 < c["prob"].get(), rng.uniform(c["min"].get(), c["max"].get())
            if c["on"].get() and hit:
                ops[key] = 1 if lo is None else strength
        return ops, rng.randrange(10**9), (rng.random(), rng.random())

    def channels(self):
        return {k: tuple(v.get() for v in c["rgb"]) for k, c in self.cfg.items() if k in self.CHANNEL_KEYS}

    def card(self, i, path, args, size, columns, caption):
        cell = tk.Frame(self.grid)
        cell.grid(row=i // columns, column=i % columns, padx=1, pady=1, sticky="n")
        try:
            data = self.load(path)
            result = self.augment(data, args)
            photo = ImageTk.PhotoImage(self.picture(data, result, size))
        except (OSError, ValueError, RuntimeError, ImportError) as err:
            tk.Label(cell, text=f"Cannot show {path.name}\n{err}", wraplength=size).pack()
            return cell
        self.photos.append(photo)
        tk.Label(cell, image=photo, bd=0).pack()
        tk.Label(cell, text=caption, wraplength=size, justify="left").pack(anchor="w")
        self.buttons(cell, data, result)
        return cell

    def buttons(self, cell, data, result):
        pass

    def render(self):
        self.pending = None
        if not hasattr(self, "grid"):
            return
        for w in self.grid.winfo_children():
            w.destroy()
        self.photos = []
        self.canvas.yview_moveto(0)
        if not self.classes:
            self.status.config(text="Enter or browse to a dataset folder: <dataset>/<class>/<files>")
            return
        quick = self.mode.get() == "quick"
        width = max(self.canvas.winfo_width(), 600)
        columns = min(3, len(self.classes)) if quick else max(1, width // self.MIN_CELL)
        size = min(360, width // max(columns, 2) - 4) if quick else width // columns - 4
        if quick:
            self.status.config(text="Every enabled augmentation is applied at exactly the value shown.")
            ops = {k: c["value"].get() for k, c in self.cfg.items() if c["on"].get()}
            for i, (name, path) in enumerate(self.current.items()):
                cell = self.card(i, path, (ops,), size, columns, f"{name}: {path.name}")
                tk.Button(cell, text="New sample", command=lambda n=name: self.new_image(n)).pack(anchor="w")
            return
        if self.view.get() == "variants":
            name = self.cls.get()
            picks = [(name, self.current[name])] * GALLERY_COUNT
            self.status.config(text=f"{self.current[name].name}, sampled {GALLERY_COUNT} times.")
        else:
            # take turns across classes, without repeating an image
            rng = random.Random(self.seed)
            pools = {n: rng.sample(f, min(len(f), GALLERY_COUNT)) for n, f in self.classes.items()}
            picks = []
            while len(picks) < GALLERY_COUNT and any(pools.values()):
                picks += [(n, p.pop()) for n, p in pools.items() if p]
            picks = picks[:GALLERY_COUNT]
            self.status.config(text=f"{len(picks)} different files, each sampled once.")
        labels = {a[0]: (a[1], a[2], a[5]) for a in self.AUGS}
        def suffix(key):
            picked = "".join(ch for ch, on in zip("RGB", self.channels().get(key, ())) if on)
            return "" if key not in self.CHANNEL_KEYS or picked == "RGB" else f" [{picked or 'none'}]"

        for i, (name, path) in enumerate(picks):
            args = self.sample(i)
            applied = ", ".join(labels[k][0] + ("" if labels[k][1] is None else f" {round(v)}{labels[k][2]}") + suffix(k)
                                for k, v in args[0].items())
            self.card(i, path, args, size, columns, f"{name}: {applied or 'unchanged'}")
