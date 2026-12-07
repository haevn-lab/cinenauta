"""Poster catalog and title details embedded in the Windows app."""
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
import tkinter as tk
from tkinter import ttk

from catalog_metadata import ImageTk, artwork
from watch_history import timecode


class CatalogView(ttk.Frame):
    PAGE_SIZE = 8

    def __init__(self, parent, app):
        super().__init__(parent, style="Catalog.TFrame", padding=15)
        self.app = app
        self.tab = "Catálogo"
        self.page = 0
        self.title_view = False
        self.pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="artwork")
        self.pending = []
        self.ready = Queue()
        self.batch = None
        self.placeholder = tk.PhotoImage(master=self, width=90, height=132)
        self.placeholder.put("#243959", to=(0, 0, 90, 132))
        style = ttk.Style(self)
        style.configure("Catalog.TFrame", background="#101a32")
        style.configure("Catalog.TLabel", background="#101a32", foreground="#f3f6ff")
        style.configure("CatalogTitle.TLabel", background="#101a32", foreground="#f3f6ff",
                        font=("Segoe UI", 22, "bold"))
        style.configure("Catalog.TButton", padding=(8, 6), background="#213554", foreground="#f3f6ff")
        style.map("Catalog.TButton", background=[("active", "#355477"), ("pressed", "#1c4664")])
        style.configure("CatalogActive.TButton", padding=(8, 6), background="#69e7ff", foreground="#071524")
        style.map("CatalogActive.TButton", background=[("active", "#9af0ff")])

    def button(self, parent, text, command, *, active=False, **options):
        style = "CatalogActive.TButton" if active else "Catalog.TButton"
        return ttk.Button(parent, text=text, command=command, style=style, **options)

    def label(self, parent, text, *, heading=False, **options):
        return ttk.Label(parent, text=text, style="CatalogTitle.TLabel" if heading else "Catalog.TLabel",
                         **options)

    def clear(self):
        for future in self.pending:
            future.cancel()
        self.pending.clear()
        self.batch = object()
        for child in self.winfo_children():
            child.destroy()

    def request_image(self, widget, url, size):
        if not url or ImageTk is None:
            return
        self.pending.append(self.pool.submit(self.download, self.batch, widget, url, size))

    def download(self, batch, widget, url, size):
        picture = artwork(url, size)
        if picture is not None:
            self.ready.put((batch, widget, picture))

    def poll_images(self):
        while True:
            try:
                batch, widget, picture = self.ready.get_nowait()
            except Empty:
                return
            if batch is self.batch and widget.winfo_exists():
                widget.cover_image = ImageTk.PhotoImage(picture, master=self)
                widget.configure(image=widget.cover_image)

    def shutdown(self):
        self.pool.shutdown(wait=False, cancel_futures=True)

    def grid_view(self, section, titles, favorites, progress, loading):
        self.title_view = False
        self.clear()
        self.label(self, section, heading=True).pack(anchor="w")
        tabs = ttk.Frame(self, style="Catalog.TFrame")
        tabs.pack(fill="x", pady=(10, 10))
        for name in ("Catálogo", "Favoritos", "Assistidos recentemente"):
            self.button(tabs, name, lambda name=name: self.change_tab(name), active=self.tab == name).pack(
                side="left", padx=(0, 4))
        if self.tab == "Favoritos":
            titles = [title for title in titles if title.stream_id in favorites]
        elif self.tab == "Assistidos recentemente":
            titles = [title for title in titles if title.stream_id in progress]
            titles.sort(key=lambda title: next(iter(progress[title.stream_id].values())).watched_at, reverse=True)
        if loading or not titles:
            message = "Carregando catálogo…" if loading else "Nenhum título encontrado nesta seleção."
            self.label(self, message).pack(anchor="w", pady=10)
            return
        pages = (len(titles) - 1) // self.PAGE_SIZE + 1
        self.page = min(self.page, pages - 1)
        pager = ttk.Frame(self, style="Catalog.TFrame")
        pager.pack(side="bottom", fill="x", pady=(8, 0))
        previous = self.button(pager, "Anterior", lambda: self.turn_page(-1))
        previous.pack(side="left")
        previous.state(["disabled"] if self.page == 0 else ["!disabled"])
        following = self.button(pager, "Próxima", lambda: self.turn_page(1))
        following.pack(side="right")
        following.state(["disabled"] if self.page + 1 == pages else ["!disabled"])
        self.label(pager, f"{self.page + 1} / {pages}").pack(expand=True)
        grid = ttk.Frame(self, style="Catalog.TFrame")
        grid.pack(fill="both", expand=True)
        for column in range(4):
            grid.columnconfigure(column, weight=1, uniform="poster")
        lower = self.page * self.PAGE_SIZE
        for index, title in enumerate(titles[lower:lower + self.PAGE_SIZE]):
            tile = ttk.Frame(grid, style="Catalog.TFrame")
            tile.grid(row=index // 4, column=index % 4, padx=4, pady=4, sticky="nsew")
            text = title.name if len(title.name) <= 21 else title.name[:20].rstrip() + "…"
            button = self.button(tile, text, lambda title=title: self.app.open_title(title),
                                 image=self.placeholder, compound="top")
            button.pack(fill="x")
            self.request_image(button, title.cover, (90, 132))
            entries = progress.get(title.stream_id)
            if entries:
                latest = next(iter(entries.values()))
                ttk.Progressbar(tile, maximum=1, value=latest.fraction).pack(fill="x", pady=(3, 0))

    def change_tab(self, name):
        self.tab, self.page = name, 0
        self.app.refresh_catalog_grid()

    def turn_page(self, direction):
        self.page += direction
        self.app.refresh_catalog_grid()

    def detail_view(self, title, section, details, episodes, favorite, progress, watch):
        self.title_view = True
        self.clear()
        self.button(self, "Voltar ao catálogo", self.app.return_to_catalog).pack(anchor="w", pady=(0, 9))
        scrollbar = ttk.Scrollbar(self)
        scrollbar.pack(side="right", fill="y")
        canvas = tk.Canvas(self, background="#101a32", borderwidth=0, highlightthickness=0,
                           yscrollcommand=scrollbar.set)
        canvas.pack(fill="both", expand=True)
        scrollbar.config(command=canvas.yview)
        content = ttk.Frame(canvas, style="Catalog.TFrame")
        window = canvas.create_window(0, 0, window=content, anchor="nw")
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        content.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        hero = ttk.Frame(content, style="Catalog.TFrame")
        hero.pack(fill="x")
        poster = self.label(hero, "")
        poster.pack(side="left", anchor="n", padx=(0, 12))
        description = ttk.Frame(hero, style="Catalog.TFrame")
        description.pack(side="left", fill="x", expand=True)
        self.label(description, title.name, heading=True, wraplength=530).pack(anchor="w")
        self.label(description, title.category).pack(anchor="w", pady=(2, 6))
        summary, people, cover, credits = details
        synopsis = self.label(description, summary or "Sinopse indisponível.", wraplength=530, justify="left")
        synopsis.pack(fill="x", anchor="w")
        description.bind("<Configure>", lambda event: synopsis.configure(wraplength=max(140,event.width - 10)))
        self.request_image(poster, cover or title.cover, (126, 184))
        actions = ttk.Frame(description, style="Catalog.TFrame")
        actions.pack(anchor="w", pady=(10, 7))
        is_series = section == "Séries"
        resume_episode = next((item for key in progress for item in episodes if item.stream_id == key), None)
        if resume_episode and not progress[resume_episode.stream_id].resume:
            next_index = episodes.index(resume_episode) + 1
            if next_index < len(episodes):
                resume_episode = episodes[next_index]
        item = (resume_episode or episodes[0]) if episodes else title
        position = progress.get(item.stream_id)
        resume = position.resume if position else 0
        call_to_action = f"Retomar em {timecode(resume)}" if resume else "Assistir"
        play = self.button(actions, call_to_action, lambda: watch(item), active=True)
        play.pack(side="left")
        if is_series and not episodes:
            play.state(["disabled"])
        self.button(actions, "Favoritado" if favorite else "Favoritar",
                    lambda: self.app.toggle_title_favorite(title)).pack(side="left", padx=7)
        if is_series and episodes:
            durations = [progress[item.stream_id].length if item.stream_id in progress else item.duration
                         for item in episodes]
            denominator = sum(durations)
            watched = sum(progress[item.stream_id].time for item in episodes if item.stream_id in progress)
            if all(durations):
                self.label(description, f"{min(100, round(100 * watched / denominator))}% da série assistida").pack(anchor="w")
                ttk.Progressbar(description, maximum=denominator, value=min(watched,denominator)).pack(fill="x")
            else:
                completed = sum(bool(position.length and not position.resume) for position in progress.values())
                self.label(description, f"{completed} de {len(episodes)} episódios concluídos").pack(anchor="w")
                ttk.Progressbar(description, maximum=len(episodes), value=completed).pack(fill="x")
            self.episode_list(content, episodes, progress, watch, item)
        if people:
            self.label(content, "Elenco").pack(anchor="w", pady=(10, 5))
            cast = ttk.Frame(content, style="Catalog.TFrame")
            cast.pack(fill="x")
            for index, (name, image) in enumerate(people):
                label = self.label(cast, name, compound="top", wraplength=100, justify="center")
                label.grid(row=index // 4, column=index % 4, padx=(0, 8), pady=2, sticky="n")
                self.request_image(label, image, (50, 65))
        if credits:
            self.label(content, credits, wraplength=530).pack(anchor="w", pady=(8, 0))

    def episode_list(self, parent, episodes, progress, watch, selected):
        self.label(parent, "Temporadas e episódios").pack(anchor="w", pady=(10, 4))
        panel = ttk.Frame(parent, style="Catalog.TFrame")
        panel.pack(fill="x")
        scroll = ttk.Scrollbar(panel)
        scroll.pack(side="right", fill="y")
        tree = ttk.Treeview(panel, columns=("progress",), height=5, selectmode="browse", yscrollcommand=scroll.set)
        tree.column("#0", width=260, minwidth=150)
        tree.heading("#0", text="Episódio")
        tree.column("progress", width=100, minwidth=80, stretch=False)
        tree.heading("progress", text="Progresso")
        tree.pack(fill="x")
        scroll.config(command=tree.yview)
        groups = {}
        playable = {}
        for item in episodes:
            if item.category not in groups:
                groups[item.category] = tree.insert("", "end", text=item.category, open=item.category == selected.category)
            position = progress.get(item.stream_id)
            label = "Visto" if position and not position.resume else timecode(position.resume) if position else ""
            row = tree.insert(groups[item.category], "end", text=item.name, values=(label,))
            playable[row] = item
            if item == selected:
                tree.selection_set(row)
                tree.focus(row)
        def open_episode(event=None):
            row = tree.identify_row(event.y) if event is not None and event.type == tk.EventType.ButtonPress else tree.focus()
            if row in playable:
                watch(playable[row])
        self.button(parent, "Assistir episódio selecionado", open_episode).pack(anchor="w", pady=(4, 0))
        tree.bind("<Double-Button-1>", open_episode)
        tree.bind("<Return>", open_episode)
