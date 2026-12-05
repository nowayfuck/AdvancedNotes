"""AdvancedNotes - bloco de notas estilo caderno.
Python + Tkinter puro (sem dependências, sem Electron). Leve: sem timers fixos,
sem threads; só trabalha quando você digita, rola ou muda algo.
"""
import json, os, ctypes
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, colorchooser, filedialog, messagebox, simpledialog

APP = "AdvancedNotes"
DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP)
CFG_FILE = os.path.join(DIR, "config.json")
SES_FILE = os.path.join(DIR, "sessao.json")

# tema: (papel, texto, linha)
THEMES = {
    "Branco": ("#ffffff", "#111111", "#b5c7e8"),
    "Amarelado": ("#f6edc8", "#2b2418", "#c9b98a"),
    "Escuro": ("#1e1f22", "#e6e6e6", "#3a3d44"),
}
DEFAULT = dict(theme="Amarelado", paper="Pautado", font="Segoe Print", size=12,
               spacing=6, limit=0, margin=True, topmost=False, alpha=100,
               light=False, bg=None, line=None, thick=1, geometry="780x640",
               auto=True, whole=True, rules=[{"word": "cabra", "fg": "#d81b60", "bg": ""}])
FAVS = ("Segoe Print", "Ink Free", "Segoe Script", "Comic Sans MS", "Bradley Hand ITC",
        "Lucida Handwriting", "Kristen ITC", "Segoe UI", "Consolas", "Georgia")
SAMPLE = "Partidas da Madru\n1- sem class - win - 12x6\n2- frenetico - lose - 0x5\n\nAaBbCcDdEeFfGg 0123456789"


def jload(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def jsave(path, data):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass


def ink(bg):
    # preto ou branco, o que ficar mais legível sobre a cor bg
    r, g, b = (int(bg[i:i + 2], 16) for i in (1, 3, 5))
    return "#111111" if r * .3 + g * .59 + b * .11 > 128 else "#eeeeee"


class Page(tk.Frame):
    """Uma aba: Text + linhas de caderno (Frames de 1px reaproveitados)."""

    def __init__(self, app, nb):
        super().__init__(nb)
        self.app, self.path, self.name = app, None, "Nota"
        self.dirty, self.pend, self.last, self.rules, self.org = False, False, None, [], None
        self.t = t = tk.Text(self, wrap="word", undo=True, borderwidth=0,
                             highlightthickness=0, insertwidth=2)
        self.sb = ttk.Scrollbar(self, command=t.yview)
        t.configure(yscrollcommand=self.on_scroll)
        self.sb.pack(side="right", fill="y")
        t.pack(fill="both", expand=True)
        self.mg = self.mkframe("#e06666")
        self.probe = tk.Frame(t)
        t.bind("<Configure>", lambda e: self.schedule())
        t.bind("<KeyRelease>", self.on_key)
        t.bind("<ButtonRelease-1>", lambda e: app.status())
        t.bind("<<Modified>>", self.on_mod)
        t.bind("<<Paste>>", lambda e: self.after_idle(self.paste_fix))
        for seq, fn in app.keys.items():  # atalhos (bind na instância sobrepõe os do Tk)
            t.bind(seq, lambda e, f=fn: (f(), "break")[1])
        self.apply()

    def mkframe(self, color):
        f = tk.Frame(self.t, bd=0, bg=color)
        f.bind("<Button-1>", self.click)
        f.bind("<MouseWheel>", lambda e: self.t.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        return f

    def click(self, e):
        w = e.widget
        self.t.focus_set()
        self.t.tag_remove("sel", "1.0", "end")
        self.t.mark_set("insert", f"@{w.winfo_x() + e.x},{max(w.winfo_y() - 3, 0)}")

    # ---------- aparência ----------
    def apply(self):
        a, c = self.app, self.app.cfg
        bg, fg, _ = a.colors()
        px = 72 if c["margin"] else 16
        self.t.configure(bg=bg, fg=fg, insertbackground=fg, font=a.fbase, padx=px, pady=4,
                         spacing1=c["spacing"], spacing2=c["spacing"],
                         selectbackground="#3b6fd1", selectforeground="#ffffff")
        self.last = self.org = None
        self.schedule()

    def on_scroll(self, a, b):
        self.sb.set(a, b)
        self.schedule()

    def schedule(self):
        if not self.pend:
            self.pend = True
            self.after(15, self.redraw)

    def origin(self):
        # o Tk soma o padding do Text nas coordenadas do place(); medimos a diferença real
        if self.org is None and self.t.winfo_ismapped():
            self.probe.place(x=0, y=0, width=1, height=1)
            self.t.update_idletasks()
            self.org = (self.probe.winfo_rootx() - self.t.winfo_rootx(),
                        self.probe.winfo_rooty() - self.t.winfo_rooty())
            self.probe.place_forget()
        return self.org or (0, 0)

    def redraw(self):
        # posiciona as linhas do papel e a margem vermelha
        self.pend = False
        t, c = self.t, self.app.cfg
        _, _, color = self.app.colors()
        ox, oy = self.origin()
        H, W = t.winfo_height(), t.winfo_width()
        info = t.dlineinfo("@0,0")
        h = info[3] if info else self.app.fbase.metrics("linespace") + c["spacing"]
        need = []
        if c["paper"] != "Liso" and not c["light"]:
            y = (info[1] if info else 0) + h - c["thick"]
            while y < H:
                need.append(("h", y))
                y += h
            if c["paper"] == "Quadriculado":
                need += [("v", x) for x in range(h, W, h)]
        bb = t.bbox("@0,0")
        mgx = (bb[0] if bb else 72) - 16 if c["margin"] else None  # margem fica 16px antes do texto
        key = (tuple(need), color, c["thick"], mgx, ox, oy, H, W)
        if key == self.last:
            return
        self.last = key
        z = dict(relx=0, rely=0, relwidth=0, relheight=0)
        while len(self.rules) < len(need):
            self.rules.append(self.mkframe(color))
        for f, (kind, v) in zip(self.rules, need):
            f.configure(bg=color)
            if kind == "h":
                f.place(x=-ox, y=v - oy, width=W, height=c["thick"], **z)
            else:
                f.place(x=v - ox, y=-oy, width=1, height=H, **z)
        for f in self.rules[len(need):]:
            f.place_forget()
        if mgx is None:
            self.mg.place_forget()
        else:
            self.mg.place(x=mgx - ox, y=-oy, width=2, height=H, **z)

    # ---------- eventos ----------
    def on_mod(self, _=None):
        if self.t.edit_modified():
            self.dirty = True
            self.t.edit_modified(False)
            self.app.schedule_save()
            self.app.status()

    def on_key(self, e):
        if e.char and e.char.isprintable():
            self.enforce(int(self.t.index("insert").split(".")[0]))
        ln = int(self.t.index("insert").split(".")[0])
        self.autocolor(max(1, ln - 1), ln)
        self.app.status()

    def paste_fix(self):
        self.enforce_all()
        self.autocolor()

    # ---------- automação: cor por palavra ----------
    def autocolor(self, l1=None, l2=None):
        # colore as palavras da aba Automação (só nas linhas l1..l2, ou no texto todo)
        t, c = self.t, self.app.cfg
        a = f"{l1}.0" if l1 else "1.0"
        b = f"{l2}.end" if l2 else "end"
        for n in t.tag_names():
            if n.startswith("au|"):
                t.tag_remove(n, a, b)
        if not c["auto"]:
            return
        for r in c["rules"]:
            w = r["word"]
            if not w:
                continue
            n = f"au|{r['fg']}|{r.get('bg') or ''}"
            t.tag_configure(n, foreground=r["fg"], background=r.get("bg") or "")
            i = a
            while True:
                i = t.search(w, i, stopindex=b, nocase=1)
                if not i:
                    break
                j = f"{i}+{len(w)}c"
                if not c["whole"] or not (t.get(f"{i}-1c", i).isalnum() or t.get(j, f"{j}+1c").isalnum()):
                    t.tag_add(n, i, j)
                i = j
        t.tag_raise("sel")

    # ---------- limite de caracteres por linha ----------
    def enforce(self, ln):
        lim, t = self.app.cfg["limit"], self.t
        if lim > 0:
            while True:
                s = t.get(f"{ln}.0", f"{ln}.end")
                if len(s) <= lim:
                    break
                cut = s.rfind(" ", 1, lim + 1)
                if cut > 0:  # quebra no último espaço
                    t.delete(f"{ln}.{cut}")
                    t.insert(f"{ln}.{cut}", "\n")
                else:
                    t.insert(f"{ln}.{lim}", "\n")
                ln += 1
        return ln

    def enforce_all(self):
        if self.app.cfg["limit"] <= 0:
            return
        ln = 1
        while ln <= int(self.t.index("end-1c").split(".")[0]):
            ln = self.enforce(ln) + 1

    # ---------- formatação ----------
    def ensure(self, n):
        t, a = self.t, self.app
        if n.startswith("fg_"):
            t.tag_configure(n, foreground=n[3:])
        elif n.startswith("hl_"):
            t.tag_configure(n, background=n[3:])
        elif n == "bold":
            t.tag_configure(n, font=a.fbold)
        elif n == "italic":
            t.tag_configure(n, font=a.fital)
        elif n == "underline":
            t.tag_configure(n, underline=True)
        elif n == "overstrike":
            t.tag_configure(n, overstrike=True)
        t.tag_raise("sel")

    def toggle(self, name):
        t = self.t
        if not t.tag_ranges("sel"):
            return
        self.ensure(name)
        has = name in t.tag_names("sel.first")
        (t.tag_remove if has else t.tag_add)(name, "sel.first", "sel.last")

    def color(self, kind, c):
        if not self.t.tag_ranges("sel"):
            return
        for n in self.t.tag_names():  # uma cor por vez
            if n.startswith(kind + "_"):
                self.t.tag_remove(n, "sel.first", "sel.last")
        n = f"{kind}_{c}"
        self.ensure(n)
        self.t.tag_add(n, "sel.first", "sel.last")

    def clear_colors(self):
        if self.t.tag_ranges("sel"):
            for n in self.t.tag_names():
                if n[:3] in ("fg_", "hl_"):
                    self.t.tag_remove(n, "sel.first", "sel.last")

    # ---------- salvar / carregar ----------
    def dump(self):
        t, tags = self.t, {}
        for n in t.tag_names():
            if n in ("bold", "italic", "underline", "overstrike") or n[:3] in ("fg_", "hl_"):
                r = [str(x) for x in t.tag_ranges(n)]
                if r:
                    tags[n] = r
        return {"text": t.get("1.0", "end-1c"), "tags": tags}

    def load(self, d):
        t = self.t
        t.delete("1.0", "end")
        t.insert("1.0", d.get("text", ""))
        for n, r in d.get("tags", {}).items():
            self.ensure(n)
            for i in range(0, len(r) - 1, 2):
                t.tag_add(n, r[i], r[i + 1])
        t.edit_reset()
        t.edit_modified(False)
        self.dirty = False
        self.autocolor()


class App:
    def __init__(self):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        self.cfg = {**DEFAULT, **jload(CFG_FILE, {})}
        r = self.root = tk.Tk()
        r.title(APP)
        r.geometry(self.cfg["geometry"])
        fams = set(tkfont.families())
        if self.cfg["font"] not in fams:
            self.cfg["font"] = next((f for f in ("Segoe Print", "Comic Sans MS", "Segoe UI") if f in fams), "Arial")
        self.fbase, self.fbold, self.fital = tkfont.Font(), tkfont.Font(), tkfont.Font()
        self.job, self.count = None, 0
        self.stat = tk.StringVar()
        self.keys = {"<Control-n>": self.new_page, "<Control-o>": self.open,
                     "<Control-s>": self.save, "<Control-S>": lambda: self.save(True),
                     "<Control-w>": self.close, "<Control-f>": self.find_dialog,
                     "<Control-h>": self.find_dialog}
        self.families = sorted(f for f in fams if not f.startswith("@"))
        self.build_ui()
        self.set_fonts()
        ses = jload(SES_FILE, {})
        for it in ses.get("pages", []):
            self.new_page(it.get("name"), it.get("path"), it.get("data"))
        if not self.pages():
            self.new_page()
        else:
            try:
                self.nb.select(ses.get("active", 0))
            except tk.TclError:
                pass
        self.apply_window()
        r.protocol("WM_DELETE_WINDOW", self.quit)

    # ---------- interface ----------
    def build_ui(self):
        r, c = self.root, self.cfg
        m = tk.Menu(r)
        r.config(menu=m)

        def sub(label):
            s = tk.Menu(m, tearoff=0)
            m.add_cascade(label=label, menu=s)
            return s

        f = sub("Arquivo")
        f.add_command(label="Nova aba\tCtrl+N", command=self.new_page)
        f.add_command(label="Abrir...\tCtrl+O", command=self.open)
        f.add_command(label="Salvar\tCtrl+S", command=self.save)
        f.add_command(label="Salvar como...\tCtrl+Shift+S", command=lambda: self.save(True))
        f.add_command(label="Fechar aba\tCtrl+W", command=self.close)
        f.add_separator()
        f.add_command(label="Sair", command=self.quit)

        e = sub("Editar")
        e.add_command(label="Desfazer\tCtrl+Z", command=lambda: self.page().t.event_generate("<<Undo>>"))
        e.add_command(label="Refazer\tCtrl+Y", command=lambda: self.page().t.event_generate("<<Redo>>"))
        e.add_separator()
        e.add_command(label="Buscar / Substituir...\tCtrl+F", command=self.find_dialog)
        e.add_command(label="Remover cor da seleção", command=lambda: self.page().clear_colors())

        p = sub("Papel")
        self.vp = tk.StringVar(value=c["paper"])
        for n in ("Pautado", "Quadriculado", "Liso"):
            p.add_radiobutton(label=n, variable=self.vp, value=n,
                              command=lambda: self.setv("paper", self.vp.get()))
        p.add_separator()
        self.vm = tk.BooleanVar(value=c["margin"])
        p.add_checkbutton(label="Margem vermelha", variable=self.vm,
                          command=lambda: self.setv("margin", self.vm.get()))
        t = tk.Menu(p, tearoff=0)
        p.add_cascade(label="Tema do papel", menu=t)
        self.vt = tk.StringVar(value=c["theme"])
        for n in THEMES:
            t.add_radiobutton(label=n, variable=self.vt, value=n, command=self.set_theme)
        p.add_command(label="Cor do papel personalizada...", command=lambda: self.pick_cfg("bg"))
        p.add_command(label="Cor das linhas...", command=lambda: self.pick_cfg("line"))
        p.add_command(label="Espessura das linhas...", command=lambda: self.ask_int("thick", "Espessura (1-4 px):", 1, 4))
        p.add_command(label="Espaçamento entre linhas...", command=lambda: self.ask_int("spacing", "Espaçamento (0-30 px):", 0, 30))
        p.add_command(label="Limite de caracteres por linha...", command=lambda: self.ask_int("limit", "Caracteres por linha (0 = sem limite):", 0, 300))

        w = sub("Janela")
        self.vtop = tk.BooleanVar(value=c["topmost"])
        w.add_checkbutton(label="Sempre no topo", variable=self.vtop,
                          command=lambda: self.setv("topmost", self.vtop.get()))
        w.add_command(label="Transparência...", command=lambda: self.ask_int("alpha", "Opacidade (30-100%):", 30, 100))
        self.vl = tk.BooleanVar(value=c["light"])
        w.add_checkbutton(label="Modo leve (sem linhas do papel)", variable=self.vl,
                          command=lambda: self.setv("light", self.vl.get()))

        a = sub("Automação")
        self.va = tk.BooleanVar(value=c["auto"])
        a.add_checkbutton(label="Cor automática por palavra", variable=self.va,
                          command=lambda: self.setv("auto", self.va.get()))
        a.add_command(label="Configurar palavras e cores...", command=self.rules_dialog)

        tb = ttk.Frame(r)
        tb.pack(fill="x")

        def btn(txt, cmd, w=4):
            ttk.Button(tb, text=txt, width=w, command=cmd).pack(side="left", padx=1, pady=3)

        btn("Nova", self.new_page, 5)
        btn("Abrir", self.open, 5)
        btn("Salvar", self.save, 6)
        ttk.Separator(tb, orient="vertical").pack(side="left", fill="y", padx=4)
        btn("N", lambda: self.page().toggle("bold"), 3)
        btn("I", lambda: self.page().toggle("italic"), 3)
        btn("S", lambda: self.page().toggle("underline"), 3)
        btn("T", lambda: self.page().toggle("overstrike"), 3)
        btn("Cor", lambda: self.pick("fg"), 4)
        btn("Marca", lambda: self.pick("hl"), 6)
        ttk.Separator(tb, orient="vertical").pack(side="left", fill="y", padx=4)
        btn("Fontes", self.fonts_dialog, 7)
        self.sp = ttk.Spinbox(tb, from_=6, to=72, width=4, command=self.set_font)
        self.sp.set(c["size"])
        self.sp.pack(side="left", padx=2)
        self.sp.bind("<Return>", lambda e: self.set_font())
        btn("Automação", self.rules_dialog, 10)

        ttk.Label(r, textvariable=self.stat, anchor="w").pack(side="bottom", fill="x", padx=6)
        self.nb = ttk.Notebook(r)
        self.nb.pack(fill="both", expand=True)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.status())
        self.nb.bind("<Button-2>", self.mid_close)

    def mid_close(self, e):
        try:
            self.nb.select(self.nb.index(f"@{e.x},{e.y}"))
            self.close()
        except tk.TclError:
            pass

    # ---------- helpers ----------
    def pages(self):
        return [self.nb.nametowidget(t) for t in self.nb.tabs()]

    def page(self):
        try:
            return self.nb.nametowidget(self.nb.select())
        except tk.TclError:
            return None

    def colors(self):
        bg, fg, ln = THEMES.get(self.cfg["theme"], THEMES["Branco"])
        if self.cfg["bg"]:
            bg = self.cfg["bg"]
            fg = ink(bg)
        return bg, fg, self.cfg["line"] or ln

    def status(self):
        p = self.page()
        if not p:
            return
        s = p.t.get("1.0", "end-1c")
        ln, col = p.t.index("insert").split(".")
        self.stat.set(f"Palavras: {len(s.split())}   Caracteres: {len(s)}   Linha {ln}, Col {int(col) + 1}")

    def apply_all(self):
        for p in self.pages():
            p.apply()

    def apply_window(self):
        self.root.attributes("-topmost", bool(self.cfg["topmost"]))
        self.root.attributes("-alpha", self.cfg["alpha"] / 100)

    def setv(self, k, v):
        self.cfg[k] = v
        if k == "limit":
            for p in self.pages():
                p.enforce_all()
        if k in ("auto", "whole"):
            self.rescan()
        self.apply_window()
        self.apply_all()

    def ask_int(self, key, title, lo, hi):
        v = simpledialog.askinteger(APP, title, initialvalue=self.cfg[key], minvalue=lo, maxvalue=hi, parent=self.root)
        if v is not None:
            self.setv(key, v)

    def pick_cfg(self, key):
        c = colorchooser.askcolor(parent=self.root)[1]
        if c:
            self.setv(key, c)

    def pick(self, kind):
        c = colorchooser.askcolor(parent=self.root)[1]
        if c and self.page():
            self.page().color(kind, c)

    def set_theme(self):
        self.cfg.update(theme=self.vt.get(), bg=None, line=None)
        self.apply_all()

    def set_font(self):
        try:
            self.cfg["size"] = int(self.sp.get())
        except ValueError:
            return
        self.set_fonts()

    def set_fonts(self):
        f, s = self.cfg["font"], self.cfg["size"]
        for ft, kw in ((self.fbase, {}), (self.fbold, {"weight": "bold"}), (self.fital, {"slant": "italic"})):
            ft.configure(family=f, size=s, **kw)
        self.apply_all()

    # ---------- fontes e automação ----------
    def rescan(self):
        for p in self.pages():
            p.autocolor()
        jsave(CFG_FILE, self.cfg)

    def use_font(self, name):
        self.cfg["font"] = name
        self.set_fonts()

    def fonts_dialog(self):
        d = tk.Toplevel(self.root)
        d.title("Fontes")
        d.geometry("700x440")
        d.transient(self.root)
        d.attributes("-topmost", True)
        fav = [f for f in FAVS if f in self.families]
        names = fav + [f for f in self.families if f not in fav]
        q = tk.StringVar()
        left = ttk.Frame(d)
        left.pack(side="left", fill="y", padx=8, pady=8)
        ttk.Entry(left, textvariable=q, width=30).pack(fill="x")
        ttk.Label(left, text="Buscar (as favoritas ficam no topo)").pack(anchor="w")
        box = ttk.Frame(left)
        box.pack(fill="both", expand=True, pady=4)
        lb = tk.Listbox(box, exportselection=False, width=30)
        sb = ttk.Scrollbar(box, command=lb.yview)
        lb.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        lb.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(d)
        right.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=8)
        bg, fg, _ = self.colors()
        title = ttk.Label(right, text=self.cfg["font"], font=("Segoe UI", 10, "bold"))
        title.pack(anchor="w")
        pf = tkfont.Font(family=self.cfg["font"], size=self.cfg["size"] + 4)
        tk.Label(right, font=pf, bg=bg, fg=fg, justify="left", anchor="nw", wraplength=360,
                 text=SAMPLE).pack(fill="both", expand=True, pady=6)

        def fill(*_):
            s = q.get().lower()
            lb.delete(0, "end")
            for n in names:
                if s in n.lower():
                    lb.insert("end", n)

        def show(*_):  # preview ao vivo da fonte selecionada
            sel = lb.curselection()
            if sel:
                pf.configure(family=lb.get(sel[0]))
                title.configure(text=lb.get(sel[0]))

        def use(*_):
            sel = lb.curselection()
            if sel:
                self.use_font(lb.get(sel[0]))
                d.destroy()

        q.trace_add("write", fill)
        lb.bind("<<ListboxSelect>>", show)
        lb.bind("<Double-Button-1>", use)
        ttk.Button(right, text="Usar esta fonte", command=use).pack(anchor="e")
        fill()
        try:
            i = list(lb.get(0, "end")).index(self.cfg["font"])
            lb.selection_set(i)
            lb.see(i)
        except ValueError:
            pass

    def rules_dialog(self):
        c = self.cfg
        rules = c["rules"]
        d = tk.Toplevel(self.root)
        d.title("Automação - cor por palavra")
        d.transient(self.root)
        d.attributes("-topmost", True)
        word, sw = tk.StringVar(), {"fg": "#d81b60", "bg": ""}

        def paint():
            bfg.configure(bg=sw["fg"], fg=ink(sw["fg"]))
            if sw["bg"]:
                bbg.configure(bg=sw["bg"], fg=ink(sw["bg"]))
            else:
                bbg.configure(bg=d.cget("bg"), fg="#000000")

        def choose(k):
            col = colorchooser.askcolor(parent=d)[1]
            if col:
                sw[k] = col
                paint()

        def refresh():
            tv.delete(*tv.get_children())
            for i, r in enumerate(rules):
                tag = f"r{i}"
                tv.insert("", "end", iid=str(i), values=(r["word"], r["fg"], r.get("bg") or "-"), tags=(tag,))
                kw = {"foreground": r["fg"]}
                if r.get("bg"):
                    kw["background"] = r["bg"]
                tv.tag_configure(tag, **kw)

        def pick(_=None):
            s = tv.selection()
            if s:
                r = rules[int(s[0])]
                word.set(r["word"])
                sw.update(fg=r["fg"], bg=r.get("bg") or "")
                paint()

        def add():
            w = word.get().strip()
            if not w:
                return
            for r in rules:
                if r["word"].lower() == w.lower():
                    r.update(word=w, fg=sw["fg"], bg=sw["bg"])
                    break
            else:
                rules.append({"word": w, "fg": sw["fg"], "bg": sw["bg"]})
            refresh()
            self.rescan()

        def rem():
            for i in sorted((int(x) for x in tv.selection()), reverse=True):
                del rules[i]
            refresh()
            self.rescan()

        tv = ttk.Treeview(d, columns=("w", "fg", "bg"), show="headings", height=8, selectmode="browse")
        for k, t, w in (("w", "Palavra", 200), ("fg", "Cor do texto", 110), ("bg", "Fundo", 110)):
            tv.heading(k, text=t)
            tv.column(k, width=w)
        tv.pack(fill="both", expand=True, padx=8, pady=8)
        tv.bind("<<TreeviewSelect>>", pick)
        bar = ttk.Frame(d)
        bar.pack(fill="x", padx=8)
        ttk.Label(bar, text="Palavra:").pack(side="left")
        ttk.Entry(bar, textvariable=word, width=16).pack(side="left", padx=4)
        bfg = tk.Button(bar, text="Cor do texto", command=lambda: choose("fg"))
        bfg.pack(side="left", padx=2)
        bbg = tk.Button(bar, text="Fundo", command=lambda: choose("bg"))
        bbg.pack(side="left", padx=2)
        ttk.Button(bar, text="Sem fundo", command=lambda: (sw.update(bg=""), paint())).pack(side="left", padx=2)
        bar2 = ttk.Frame(d)
        bar2.pack(fill="x", padx=8, pady=6)
        ttk.Button(bar2, text="Adicionar / Atualizar", command=add).pack(side="left")
        ttk.Button(bar2, text="Remover", command=rem).pack(side="left", padx=4)
        vw = tk.BooleanVar(value=c["whole"])
        ttk.Checkbutton(bar2, text="Só palavra inteira", variable=vw,
                        command=lambda: self.setv("whole", vw.get())).pack(side="left", padx=8)
        va = tk.BooleanVar(value=c["auto"])
        ttk.Checkbutton(bar2, text="Automação ativa", variable=va,
                        command=lambda: (self.setv("auto", va.get()), self.va.set(va.get()))).pack(side="left")
        refresh()
        paint()

    # ---------- abas e arquivos ----------
    def new_page(self, name=None, path=None, data=None):
        self.count += 1
        p = Page(self, self.nb)
        p.path, p.name = path, name or f"Nota {self.count}"
        if data:
            p.load(data)
        self.nb.add(p, text=p.name)
        self.nb.select(p)
        p.t.focus_set()
        return p

    def close(self):
        p = self.page()
        if not p:
            return
        if p.dirty and p.t.get("1.0", "end-1c").strip():
            a = messagebox.askyesnocancel(APP, "Salvar alterações desta nota?")
            if a is None or (a and not self.save()):
                return
        self.nb.forget(p)
        p.destroy()
        if not self.nb.tabs():
            self.new_page()
        self.schedule_save()

    def open(self):
        path = filedialog.askopenfilename(filetypes=[("Notas", "*.anote *.txt"), ("Todos", "*.*")])
        if not path:
            return
        try:
            if path.lower().endswith(".anote"):
                d = jload(path, None)
            else:
                with open(path, encoding="utf-8", errors="replace") as f:
                    d = {"text": f.read(), "tags": {}}
        except OSError as e:
            messagebox.showerror(APP, str(e))
            return
        if d is None:
            messagebox.showerror(APP, "Arquivo inválido.")
            return
        self.new_page(os.path.basename(path), path, d)

    def save(self, ask=False):
        p = self.page()
        path = p.path
        if ask or not path:
            path = filedialog.asksaveasfilename(defaultextension=".anote",
                                                filetypes=[("AdvancedNotes", "*.anote"), ("Texto", "*.txt")])
            if not path:
                return False
        try:
            with open(path, "w", encoding="utf-8") as f:
                if path.lower().endswith(".txt"):
                    f.write(p.t.get("1.0", "end-1c"))
                else:
                    json.dump(p.dump(), f, ensure_ascii=False)
        except OSError as e:
            messagebox.showerror(APP, str(e))
            return False
        p.path, p.dirty, p.name = path, False, os.path.basename(path)
        self.nb.tab(p, text=p.name)
        return True

    # ---------- autosave (só agenda quando você edita) ----------
    def schedule_save(self):
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(5000, self.save_session)

    def save_session(self):
        self.job = None
        jsave(SES_FILE, {"active": self.nb.index(self.nb.select()) if self.nb.tabs() else 0,
                         "pages": [{"name": p.name, "path": p.path, "data": p.dump()} for p in self.pages()]})

    def quit(self):
        self.save_session()
        self.cfg["geometry"] = self.root.geometry()
        jsave(CFG_FILE, self.cfg)
        self.root.destroy()

    # ---------- buscar e substituir ----------
    def find_dialog(self):
        d = tk.Toplevel(self.root)
        d.title("Buscar e substituir")
        d.transient(self.root)
        d.attributes("-topmost", True)
        q, rp = tk.StringVar(), tk.StringVar()
        for i, (lbl, var) in enumerate((("Buscar:", q), ("Substituir por:", rp))):
            ttk.Label(d, text=lbl).grid(row=i, column=0, padx=6, pady=4, sticky="e")
            ttk.Entry(d, textvariable=var, width=30).grid(row=i, column=1, columnspan=3, padx=6)

        def nxt():
            t, s = self.page().t, q.get()
            if not s:
                return
            t.tag_remove("sel", "1.0", "end")
            i = t.search(s, "insert", nocase=1, stopindex="end") or t.search(s, "1.0", nocase=1)
            if i:
                j = f"{i}+{len(s)}c"
                t.tag_add("sel", i, j)
                t.mark_set("insert", j)
                t.see(i)

        def one():
            t, s = self.page().t, q.get()
            if s and t.tag_ranges("sel") and t.get("sel.first", "sel.last").lower() == s.lower():
                a = t.index("sel.first")
                t.delete("sel.first", "sel.last")
                t.insert(a, rp.get())
            nxt()

        def every():
            t, s = self.page().t, q.get()
            i = "1.0"
            while s:
                i = t.search(s, i, nocase=1, stopindex="end")
                if not i:
                    break
                t.delete(i, f"{i}+{len(s)}c")
                t.insert(i, rp.get())
                i = f"{i}+{len(rp.get())}c"

        for k, (txt, fn) in enumerate((("Próximo", nxt), ("Substituir", one), ("Substituir tudo", every))):
            ttk.Button(d, text=txt, command=fn).grid(row=2, column=k + 1 if k else 1, padx=3, pady=6)


if __name__ == "__main__":
    App().root.mainloop()
