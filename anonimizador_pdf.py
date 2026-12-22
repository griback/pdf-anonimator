from i18n import tr, set_language, get_language
from version import __version__
import os, re, sys, json, traceback
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
try:
    import pymupdf as fitz
except Exception:
    fitz = None
APP_NAME = tr('Anonimizador Local de PDF')
PATTERNS = {'CPF': re.compile('(?<!\\d)\\d{3}[.\\s]?\\d{3}[.\\s]?\\d{3}[-\\s]?\\d{2}(?!\\d)'), 'E-mail': re.compile('\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b', re.I), 'Telefone': re.compile('(?<!\\d)(?:\\+?55[\\s.-]?)?(?:\\(?\\d{2}\\)?[\\s.-]?)?(?:9\\d{4}|\\d{4})[-\\s.]?\\d{4}(?!\\d)')}

def require():
    if fitz is None:
        raise RuntimeError(tr('PyMuPDF não está instalado.'))

def variants(t):
    out = {t.strip()}
    d = re.sub('\\D', '', t)
    if len(d) == 11:
        out |= {d, f'{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}'}
    return [x for x in out if x]

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp'}

def is_image(path):
    return Path(path).suffix.lower() in IMAGE_EXTENSIONS

def open_document(path):
    doc = fitz.open(path)
    if is_image(path):
        try:
            data = doc.convert_to_pdf()
        finally:
            doc.close()
        return fitz.open('pdf', data)
    return doc

def inspect_pdf(path, terms, enabled):
    require()
    doc = open_document(path)
    pages = []
    totals = {t: 0 for t in terms}
    pats = {k: 0 for k, v in enabled.items() if v}
    for i, p in enumerate(doc):
        text = p.get_text('text') or ''
        hits = 0
        for t in terms:
            seen = set()
            for v in variants(t):
                for r in p.search_for(v):
                    seen.add(tuple((round(x, 2) for x in r)))
            totals[t] += len(seen)
            hits += len(seen)
        for name, rx in PATTERNS.items():
            if enabled.get(name):
                n = len(rx.findall(text))
                pats[name] += n
                hits += n
        pages.append({'page': i + 1, 'chars': len(text.strip()), 'images': len(p.get_images(full=True)), 'hits': hits})
    meta = dict(doc.metadata or {})
    doc.close()
    return (pages, totals, pats, meta)

def redact(src, dst, terms, enabled, manual):
    require()
    if Path(src).resolve() == Path(dst).resolve() or (Path(dst).exists() and os.path.samefile(src, dst)):
        raise ValueError(tr('Não sobrescreva o arquivo original.'))
    image = is_image(src)
    if image and (Path(dst).suffix.lower() != '.png' or not any(manual.values())):
        raise ValueError(tr('Para imagens, marque ao menos uma área e salve em PNG.'))
    pixmap = fitz.Pixmap(src) if image else None
    dimensions = (pixmap.width, pixmap.height) if image else None
    doc = open_document(src)
    rep = {'source': src, 'output': dst, 'terms': {t: 0 for t in terms}, 'patterns': {k: 0 for k, v in enabled.items() if v}, 'manual_redactions': 0, 'warnings': [], 'pages': []}
    for i, p in enumerate(doc):
        text = p.get_text('text') or ''
        auto = 0
        for t in terms:
            seen = set()
            for v in variants(t):
                for r in p.search_for(v):
                    key = tuple((round(x, 2) for x in r))
                    if key not in seen:
                        seen.add(key)
                        p.add_redact_annot(r, fill=(0, 0, 0))
                        rep['terms'][t] += 1
                        auto += 1
        for name, rx in PATTERNS.items():
            if enabled.get(name):
                for m in rx.finditer(text):
                    for r in p.search_for(m.group(0)):
                        p.add_redact_annot(r, fill=(0, 0, 0))
                        rep['patterns'][name] += 1
                        auto += 1
        man = 0
        for c in manual.get(i, []):
            r = fitz.Rect(*c) & p.rect
            if not r.is_empty and r.width > 1 and (r.height > 1):
                p.add_redact_annot(r, fill=(0, 0, 0))
                man += 1
                rep['manual_redactions'] += 1
        if auto or man:
            p.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
        if len(text.strip()) < 20 and (not man):
            rep['warnings'].append(tr('Página {v0}: pouco/nenhum texto pesquisável; revise visualmente.', v0=i + 1))
        rep['pages'].append({'page': i + 1, 'automatic_hits': auto, 'manual_areas': man})
    if image and not rep['manual_redactions']:
        doc.close()
        raise ValueError(tr('Para imagens, marque ao menos uma área e salve em PNG.'))
    try:
        doc.set_metadata({})
    except:
        pass
    try:
        doc.del_xml_metadata()
    except:
        pass
    if image:
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(dimensions[0] / page.rect.width, dimensions[1] / page.rect.height), alpha=False)
        pix.save(dst)
    else:
        doc.save(dst, garbage=4, clean=True, deflate=True)
    doc.close()
    vd = open_document(dst)
    alltext = '\n'.join((p.get_text('text') or '' for p in vd))
    vd.close()
    residual = []
    low = alltext.casefold()
    for t in terms:
        if any((v.casefold() in low for v in variants(t))):
            residual.append(tr('Termo ainda extraível: {v0}', v0=t))
    for n, rx in PATTERNS.items():
        if enabled.get(n) and rx.search(alltext):
            residual.append(tr('Padrão {v0} ainda possui ocorrência extraível.', v0=n))
    rep['verification'] = {'status': 'OK' if not residual else 'ATENÇÃO', 'residual_warnings': residual}
    if image:
        rep['verification']['status'] = 'NÃO APLICÁVEL'
        rep['warnings'].append(tr('Imagem sem OCR: termos e padrões não são detectados. Revise visualmente o resultado.'))
    rp = str(Path(dst).with_suffix('')) + '_relatorio.json'
    Path(rp).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
    return (rep, rp)

class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title(tr('Anonimizador Local de PDF') + ' ' + __version__)
        self.geometry('1220x820')
        self.minsize(500, 350)
        self.pdf = tk.StringVar()
        self.cpf = tk.BooleanVar()
        self.email = tk.BooleanVar()
        self.phone = tk.BooleanVar()
        self.doc = None
        self.pi = 0
        self.zoom = 1.25
        self.img = None
        self.manual = {}
        self.start = None
        self.tmp = None
        self.last = None
        self.build()

    def switch_language(self, event=None):
        global APP_NAME
        terms = self.terms.get('1.0', 'end-1c')
        log = self.log.get('1.0', 'end-1c')
        can_generate = str(self.gen['state'])
        can_verify = str(self.ver['state'])
        set_language('en' if self.language.get() == 'English' else 'pt_BR')
        APP_NAME = tr('Anonimizador Local de PDF')
        self.start = None
        self.tmp = None
        for child in self.winfo_children():
            child.destroy()
        self.title(tr('Anonimizador Local de PDF') + ' ' + __version__)
        self.build()
        self.terms.insert('1.0', terms)
        self.logit(log)
        self.gen.configure(state=can_generate)
        self.ver.configure(state=can_verify)
        self.render()

    def build(self):
        container = ttk.Frame(self)
        container.pack(fill='both', expand=True)
        viewport = tk.Canvas(container, highlightthickness=0)
        vertical = ttk.Scrollbar(container, orient='vertical', command=viewport.yview)
        viewport.configure(yscrollcommand=vertical.set)
        viewport.grid(row=0, column=0, sticky='nsew')
        vertical.grid(row=0, column=1, sticky='ns')
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        content = ttk.Frame(viewport)
        window = viewport.create_window(0, 0, anchor='nw', window=content)

        languages = ttk.Frame(content, padding=(10, 5))
        languages.pack(fill='x')
        ttk.Label(languages, text='Idioma / Language').pack(side='left')
        self.language = tk.StringVar(value='English' if get_language() == 'en' else 'Português')
        selector = ttk.Combobox(languages, textvariable=self.language, values=('Português', 'English'), state='readonly', width=12)
        selector.pack(side='left', padx=8)
        selector.bind('<<ComboboxSelected>>', self.switch_language)
        top = ttk.Frame(content, padding=10)
        top.pack(fill='x')
        ttk.Label(top, text=tr('Anonimizador Local de PDF') + ' ' + __version__, font=('Segoe UI', 17, 'bold')).pack(anchor='w')
        subtitle = ttk.Label(top, text=tr('Redação permanente de texto e áreas visuais — processamento local.'))
        subtitle.pack(anchor='w', fill='x')
        row = ttk.Frame(top)
        row.pack(fill='x', pady=7)
        ttk.Entry(row, textvariable=self.pdf).pack(fill='x', expand=True)
        file_actions = ttk.Frame(row)
        file_actions.pack(fill='x', pady=(4, 0))
        ttk.Button(file_actions, text=tr('1. Selecionar arquivo'), command=self.choose).pack(side='left', padx=(0, 4))
        self.an_btn = ttk.Button(file_actions, text=tr('2. Analisar arquivo'), command=self.analyze)
        self.an_btn.pack(side='left')
        body = ttk.Frame(content)
        body.pack(fill='both', expand=True, padx=10)
        L = ttk.Frame(body, padding=5)
        R = ttk.Frame(body, padding=5)
        ttk.Label(L, text=tr('Termos específicos (um por linha)'), font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        self.terms = tk.Text(L, height=5, width=25)
        self.terms.pack(fill='x', pady=4)
        box = ttk.LabelFrame(L, text=tr('Detecção automática'), padding=7)
        box.pack(fill='x')
        ttk.Checkbutton(box, text='CPF', variable=self.cpf).pack(anchor='w')
        ttk.Checkbutton(box, text='E-mail', variable=self.email).pack(anchor='w')
        ttk.Checkbutton(box, text=tr('Telefone'), variable=self.phone).pack(anchor='w')
        ttk.Label(L, text=tr('Status / análise'), font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(8, 2))
        self.log = tk.Text(L, height=6, width=25, state='disabled', wrap='word')
        self.log.pack(fill='both', expand=True)
        self.gen = ttk.Button(L, text=tr('4. GERAR ARQUIVO ANONIMIZADO'), command=self.process, state='disabled')
        self.gen.pack(fill='x', pady=(8, 3), ipady=6)
        self.ver = ttk.Button(L, text=tr('5. Verificar último resultado'), command=self.verify_last, state='disabled')
        self.ver.pack(fill='x')
        nav = ttk.Frame(R)
        nav.pack(fill='x')
        ttk.Button(nav, text='◀', command=lambda: self.page(-1)).pack(side='left')
        self.pl = ttk.Label(nav, text=tr('Página - / -'))
        self.pl.pack(side='left', padx=8)
        ttk.Button(nav, text='▶', command=lambda: self.page(1)).pack(side='left')
        ttk.Button(nav, text='− Zoom', command=lambda: self.z(-1)).pack(side='left', padx=(20, 3))
        ttk.Button(nav, text='+ Zoom', command=lambda: self.z(1)).pack(side='left')
        self.zoom_label = ttk.Label(nav, text=f'{self.zoom:.0%}')
        self.zoom_label.pack(side='left', padx=5)
        actions = ttk.Frame(R)
        actions.pack(fill='x', pady=(4, 0))
        ttk.Button(actions, text=tr('Desfazer área'), command=self.undo).pack(side='left')
        ttk.Button(actions, text=tr('Limpar página'), command=self.clear).pack(side='left', padx=4)
        review_label = ttk.Label(R, text=tr('3. Revisão visual: arraste o mouse sobre qualquer área que também deva ser eliminada.'), font=('Segoe UI', 10, 'bold'))
        review_label.pack(anchor='w', fill='x', pady=5)
        cf = ttk.Frame(R)
        cf.pack(fill='both', expand=True)
        self.cv = tk.Canvas(cf, bg='#555', cursor='crosshair', width=300, height=220)
        vs = ttk.Scrollbar(cf, orient='vertical', command=self.cv.yview)
        hs = ttk.Scrollbar(cf, orient='horizontal', command=self.cv.xview)
        self.cv.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.cv.grid(row=0, column=0, sticky='nsew')
        vs.grid(row=0, column=1, sticky='ns')
        hs.grid(row=1, column=0, sticky='ew')
        cf.rowconfigure(0, weight=1)
        cf.columnconfigure(0, weight=1)
        self.cv.bind('<ButtonPress-1>', self.down)
        self.cv.bind('<B1-Motion>', self.move)
        self.cv.bind('<ButtonRelease-1>', self.up)
        self.cv.bind('<Control-MouseWheel>', self.zoom_wheel)
        self.cv.bind('<Control-Button-4>', self.zoom_wheel)
        self.cv.bind('<Control-Button-5>', self.zoom_wheel)

        layout = {'stacked': None}
        def resize_content(event=None):
            width = max(1, viewport.winfo_width())
            stacked = width < 900
            if layout['stacked'] != stacked:
                layout['stacked'] = stacked
                L.grid_forget()
                R.grid_forget()
                body.columnconfigure(0, weight=1 if stacked else 2, minsize=0)
                body.columnconfigure(1, weight=0 if stacked else 5, minsize=0)
                body.rowconfigure(0, weight=1, minsize=360 if stacked else 440)
                body.rowconfigure(1, weight=1 if stacked else 0, minsize=360 if stacked else 0)
                L.grid(row=0, column=0, sticky='nsew')
                R.grid(row=1 if stacked else 0, column=0 if stacked else 1, sticky='nsew')
            subtitle.configure(wraplength=max(100, width - 40))
            review_label.configure(wraplength=max(100, (width if stacked else int(width * 0.67)) - 50))
            viewport.itemconfigure(window, width=width)
            height = max(viewport.winfo_height(), content.winfo_reqheight())
            viewport.itemconfigure(window, height=height)
            viewport.configure(scrollregion=(0, 0, width, height))

        viewport.bind('<Configure>', resize_content)
        content.bind('<Configure>', resize_content)

    def logit(self, s, clear=False):
        self.log.config(state='normal')
        if clear:
            self.log.delete('1.0', 'end')
        self.log.insert('end', s + '\n')
        self.log.see('end')
        self.log.config(state='disabled')
        self.update_idletasks()

    def choose(self):
        p = filedialog.askopenfilename(filetypes=[(tr('PDF e imagens'), '*.pdf *.png *.jpg *.jpeg *.bmp'), ('PDF', '*.pdf'), (tr('Imagens'), '*.png *.jpg *.jpeg *.bmp')])
        if not p:
            return
        try:
            new_doc = open_document(p)
            if self.doc:
                self.doc.close()
            self.doc = new_doc
            self.pdf.set(p)
            self.pi = 0
            self.manual = {}
            self.render()
            self.gen.config(state='disabled')
            self.logit(tr('Arquivo carregado. Clique em “2. Analisar arquivo”.'), True)
        except Exception as e:
            self.err(e)

    def opts(self):
        return ([x.strip() for x in self.terms.get('1.0', 'end').splitlines() if x.strip()], {'CPF': self.cpf.get(), 'E-mail': self.email.get(), 'Telefone': self.phone.get()})

    def analyze(self):
        p = self.pdf.get().strip()
        if not p or not os.path.isfile(p):
            messagebox.showwarning(APP_NAME, tr('Primeiro selecione um arquivo válido.'))
            return
        try:
            self.logit(tr('Analisando arquivo...'), True)
            terms, en = self.opts()
            if is_image(p):
                self.logit(tr('Imagem sem OCR: termos e padrões não são detectados. Revise visualmente o resultado.'))
            pages, tot, pats, meta = inspect_pdf(p, terms, en)
            self.logit(tr('Páginas: {v0}', v0=len(pages)))
            self.logit(tr('Páginas com pouco/nenhum texto: {v0}', v0=[x['page'] for x in pages if x['chars'] < 20] or tr('nenhuma')))
            if terms:
                for k, v in tot.items():
                    self.logit(tr('Termo “{v0}”: {v1} ocorrência(s) encontrada(s)', v0=k, v1=v))
            else:
                self.logit(tr('Nenhum termo específico informado.'))
            for k, v in pats.items():
                self.logit(tr('{v0}: {v1} possível(is) ocorrência(s)', v0=k, v1=v))
            self.logit(tr('Metadados presentes: {v0}', v0=tr('sim') if any(meta.values()) else tr('não/aparentemente vazios')))
            self.logit(tr('Análise concluída. Revise visualmente e gere o arquivo anonimizado.'))
            self.gen.config(state='normal')
        except Exception as e:
            self.err(e)

    def render(self):
        if not self.doc:
            return
        p = self.doc[self.pi]
        pix = p.get_pixmap(matrix=fitz.Matrix(self.zoom, self.zoom), alpha=False)
        self.img = tk.PhotoImage(data=pix.tobytes('ppm'))
        self.cv.delete('all')
        self.cv.create_image(0, 0, anchor='nw', image=self.img)
        self.cv.config(scrollregion=(0, 0, pix.width, pix.height))
        self.pl.config(text=tr('Página {v0} / {v1}', v0=self.pi + 1, v1=len(self.doc)))
        for c in self.manual.get(self.pi, []):
            r = fitz.Rect(*c)
            self.cv.create_rectangle(r.x0 * self.zoom, r.y0 * self.zoom, r.x1 * self.zoom, r.y1 * self.zoom, outline='red', width=3, fill='red', stipple='gray50')

    def page(self, d):
        if self.doc:
            self.pi = max(0, min(len(self.doc) - 1, self.pi + d))
            self.render()

    def z(self, d):
        self.zoom = max(0.1, min(8.0, self.zoom * (1.25 if d > 0 else 1 / 1.25)))
        self.zoom_label.config(text=f'{self.zoom:.0%}')
        self.render()

    def zoom_wheel(self, event):
        if self.doc:
            direction = 1 if event.num == 4 or event.delta > 0 else -1
            if event.num in (4, 5) or event.delta:
                self.z(direction)
        return 'break'

    def down(self, e):
        if not self.doc:
            return
        self.start = (self.cv.canvasx(e.x), self.cv.canvasy(e.y))
        self.tmp = self.cv.create_rectangle(*self.start, *self.start, outline='red', width=2)

    def move(self, e):
        if self.start and self.tmp:
            self.cv.coords(self.tmp, *self.start, self.cv.canvasx(e.x), self.cv.canvasy(e.y))

    def up(self, e):
        if not self.start:
            return
        x0, y0 = self.start
        x1, y1 = (self.cv.canvasx(e.x), self.cv.canvasy(e.y))
        self.start = None
        if self.tmp:
            self.cv.delete(self.tmp)
            self.tmp = None
        c = (min(x0, x1) / self.zoom, min(y0, y1) / self.zoom, max(x0, x1) / self.zoom, max(y0, y1) / self.zoom)
        if c[2] - c[0] > 3 and c[3] - c[1] > 3:
            self.manual.setdefault(self.pi, []).append(c)
            self.logit(tr('Área manual adicionada na página {v0}.', v0=self.pi + 1))
        self.render()

    def undo(self):
        a = self.manual.get(self.pi, [])
        if a:
            a.pop()
            self.render()

    def clear(self):
        self.manual[self.pi] = []
        self.render()

    def process(self):
        src = self.pdf.get().strip()
        terms, en = self.opts()
        if not terms and (not any(en.values())) and (not any(self.manual.values())):
            messagebox.showwarning(APP_NAME, tr('Não há nada selecionado para anonimizar.'))
            return
        image = is_image(src)
        if image and not any(self.manual.values()):
            messagebox.showwarning(APP_NAME, tr('Para imagens, marque ao menos uma área e salve em PNG.'))
            return
        ext = '.png' if image else '.pdf'
        dst = filedialog.asksaveasfilename(defaultextension=ext, initialfile=Path(src).stem + '_ANONIMIZADO' + ext, initialdir=str(Path(src).parent), filetypes=[('PNG', '*.png')] if image else [('PDF', '*.pdf')])
        if not dst:
            return
        if os.path.abspath(dst) == os.path.abspath(src):
            messagebox.showerror(APP_NAME, tr('Não sobrescreva o arquivo original.'))
            return
        try:
            self.logit(tr('Processando redações...'))
            rep, rp = redact(src, dst, terms, en, self.manual)
            self.last = (dst, terms, en)
            self.logit(tr('=== ARQUIVO GERADO ==='))
            for k, v in rep['terms'].items():
                self.logit(tr('Termo “{v0}”: {v1} removida(s)', v0=k, v1=v))
            for k, v in rep['patterns'].items():
                self.logit(tr('{v0}: {v1} removida(s)', v0=k, v1=v))
            self.logit(tr('Áreas manuais: {v0}', v0=rep['manual_redactions']))
            self.logit(tr('Verificação textual automática: {v0}', v0=tr(rep['verification']['status'])))
            for w in rep['warnings'] + rep['verification']['residual_warnings']:
                self.logit(tr('AVISO: ') + w)
            self.logit(tr('Saída: ') + dst)
            self.logit(tr('Relatório: ') + rp)
            self.ver.config(state='normal')
            messagebox.showinfo(APP_NAME, tr('Arquivo anonimizado criado.\n\nFaça também uma revisão visual final.'))
        except Exception as e:
            self.err(e)

    def verify_last(self):
        if not self.last:
            return
        dst, terms, en = self.last
        try:
            if is_image(dst):
                self.logit(tr('Imagem sem OCR: termos e padrões não são detectados. Revise visualmente o resultado.'))
                return
            pages, tot, pats, _ = inspect_pdf(dst, terms, en)
            self.logit(tr('=== NOVA VERIFICAÇÃO ==='))
            bad = False
            for k, v in tot.items():
                self.logit(tr('Termo “{v0}”: {v1} restante(s)', v0=k, v1=v))
                bad |= v > 0
            for k, v in pats.items():
                self.logit(tr('{v0}: {v1} restante(s)', v0=k, v1=v))
                bad |= v > 0
            self.logit(tr('Resultado: ') + (tr('ATENÇÃO — ainda há conteúdo pesquisável correspondente.') if bad else tr('OK — nenhum termo/padrão selecionado foi localizado na camada textual.')))
        except Exception as e:
            self.err(e)

    def err(self, e):
        self.logit(tr('ERRO: ') + str(e))
        traceback.print_exc()
        messagebox.showerror(APP_NAME, str(e))
if __name__ == '__main__':
    if fitz is None:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror(APP_NAME, tr('PyMuPDF não encontrado. Execute instalar.bat ou instale requirements.txt.'))
        sys.exit(1)
    App().mainloop()
