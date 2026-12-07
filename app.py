"""Windows player prototype with embedded video and Xtream live channels."""
import queue
import sqlite3
import time
import os
from pathlib import Path
from http.client import HTTPException
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from catalog_metadata import metadata
from catalog_view import CatalogView
from player import MediaOpenError, Player, State
from testar_xtream import probe_channel
from watch_history import WatchHistory, WatchSession, account_key, timecode
from xtream import Xtream
from xtream_profile import XtreamProfile


class App:
    def __init__(self, root):
        self.root = root
        root.title("Cinenauta")
        root.geometry("1120x680")
        root.minsize(720, 450)
        self.player = None
        self.playback = ThreadPoolExecutor(max_workers=1, thread_name_prefix="playback")
        self.opening = None
        self.state_check = None
        self.deadline = None
        self.live_attempts = None
        self.live_format = None
        self.recovery_source = None
        self.recovery_result = None
        self.live_channel_id = None
        self.working_formats = {}
        self.preferred_format = "m3u8"
        self.playing_since = None
        self.closing = False
        self.volume_level = 80
        self.started = None
        self.last_state = None
        self.fullscreen = False
        self.client = None
        self.profile = XtreamProfile()
        self.channels = []
        self.catalogs = {}
        self.catalog_pending = set()
        self.episode_request = None
        self.vod_result = None
        self.vod_watch = None
        self.active_watch = None
        self.selected_details = None
        self.history_account = ""
        self.favorite_titles = set()
        self.progress = {}
        self.history_flush = None
        self.history_error = False
        try:
            self.history = WatchHistory()
        except (OSError, sqlite3.Error):
            self.history = None
            self.history_error = True
        self.visible = []
        self.results = queue.Queue()
        self.catalog_results = queue.Queue()
        self.diagnostics = queue.Queue()
        self.output = tk.StringVar(value="Automático")
        self.search = tk.StringVar()
        self.section = tk.StringVar(value="TV ao vivo")
        self.category = tk.StringVar(value="Todas")
        self.status = tk.StringVar(value="Abra um vídeo ou conecte uma fonte Xtream Codes.")
        self.connection = tk.StringVar(value="Xtream Codes")

        style = ttk.Style()
        style.theme_use("clam")
        root.configure(background="#090f24")
        style.configure("TFrame", background="#090f24")
        style.configure("TLabel", background="#090f24", foreground="#f3f6ff")
        style.configure("TButton", padding=(9, 5), background="#1c3151", foreground="#f3f6ff")
        style.map("TButton", background=[("active", "#355477")])
        style.configure("TEntry", fieldbackground="#182643", foreground="#f3f6ff", insertcolor="#69e7ff")
        style.configure("TCombobox", fieldbackground="#182643", foreground="#f3f6ff",
                        background="#1c3151", arrowcolor="#69e7ff")
        style.map("TCombobox", fieldbackground=[("readonly", "#182643")])
        style.configure("Treeview", background="#101a32", fieldbackground="#101a32", foreground="#f3f6ff")
        style.configure("Treeview.Heading", background="#243554", foreground="#f3f6ff")
        self.header = ttk.Frame(root, padding=(12, 10))
        self.header.pack(fill="x")
        ttk.Label(self.header, text="Cinenauta", font=("Segoe UI", 14, "bold")).pack(side="left", padx=(0, 12))
        for name in ("TV ao vivo", "Filmes", "Séries"):
            ttk.Button(self.header, text=name, command=lambda name=name: self.select_section(name)).pack(
                side="left", padx=(0, 4))
        self.connect_button = ttk.Button(self.header, textvariable=self.connection, command=self.connect)
        self.connect_button.pack(side="right")
        if os.environ.get("CINENAUTA_TMDB_TOKEN"):
            ttk.Button(self.header, text="Créditos", command=self.show_credits).pack(side="right", padx=4)
        ttk.Button(self.header, text="Abrir link", command=self.open_link).pack(side="right", padx=4)
        ttk.Button(self.header, text="Abrir arquivo", command=self.open_file).pack(side="right")

        self.body = ttk.Frame(root)
        self.body.pack(fill="both", expand=True)
        self.sidebar = ttk.Frame(self.body, padding=(12, 0, 8, 0), width=230)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        ttk.Label(self.sidebar, text="Buscar").pack(anchor="w")
        ttk.Entry(self.sidebar, textvariable=self.search).pack(fill="x", pady=(0, 6))
        self.category_label = ttk.Label(self.sidebar, text="Categorias")
        self.category_label.pack(anchor="w")
        self.categories = ttk.Combobox(self.sidebar, textvariable=self.category, state="readonly", values=("Todas",))
        self.categories.pack(fill="x", pady=(0, 6))
        self.search.trace_add("write", self.filter_channels)
        self.category.trace_add("write", self.filter_channels)
        listing = self.channel_listing = ttk.Frame(self.sidebar)
        listing.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(listing)
        scrollbar.pack(side="right", fill="y")
        list_colors = {"background": "#101a32", "foreground": "#f3f6ff", "selectbackground": "#275478",
                       "highlightthickness": 0, "borderwidth": 0}
        self.listbox = tk.Listbox(listing, exportselection=False, yscrollcommand=scrollbar.set, **list_colors)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)
        self.listbox.bind("<Double-Button-1>", self.play_channel)
        self.listbox.bind("<Return>", self.play_channel)
        actions = self.channel_actions = ttk.Frame(self.sidebar)
        actions.pack(fill="x", pady=6)
        self.open_button = ttk.Button(actions, text="Assistir", command=self.play_channel)
        self.open_button.pack(side="left")
        self.live_tools = ttk.Frame(actions)
        self.live_tools.pack(side="right")
        ttk.Combobox(self.live_tools, textvariable=self.output, state="readonly",
                     values=("Automático", "m3u8", "ts"), width=10).pack(side="right")
        ttk.Label(self.live_tools, text="Formato").pack(side="right", padx=4)
        self.diagnose_button = ttk.Button(self.sidebar, text="Diagnosticar canal", command=self.diagnose_channel)
        self.diagnose_button.pack(fill="x", pady=(0, 6))
        self.category_panel = ttk.Frame(self.sidebar)
        category_scroll = ttk.Scrollbar(self.category_panel)
        category_scroll.pack(side="right", fill="y")
        self.category_list = tk.Listbox(self.category_panel, exportselection=False,
                                       yscrollcommand=category_scroll.set, **list_colors)
        self.category_list.pack(side="left", fill="both", expand=True)
        category_scroll.config(command=self.category_list.yview)
        self.category_list.bind("<<ListboxSelect>>", self.select_category)

        self.viewer = ttk.Frame(self.body)
        self.viewer.pack(side="left", fill="both", expand=True)
        self.loading = ttk.Frame(self.viewer, padding=(12, 8))
        self.loading_text = tk.StringVar()
        ttk.Label(self.loading, textvariable=self.loading_text).pack(side="left")
        self.loading_bar = ttk.Progressbar(self.loading, mode="indeterminate", length=125)
        self.loading_bar.pack(side="right", padx=(12, 0))
        self.video = tk.Frame(self.viewer, background="#11151b")
        self.video.pack(fill="both", expand=True)
        self.catalog_view = CatalogView(self.viewer, self)

        self.controls = ttk.Frame(root, padding=(12, 8))
        self.controls.pack(fill="x")
        for label, command in (("Pausar / continuar", self.pause), ("Parar", self.stop),
                               ("Áudio", self.audio), ("Legendas", self.subtitles)):
            ttk.Button(self.controls, text=label, command=command).pack(side="left", padx=(0, 5))
        ttk.Button(self.controls, text="Tela cheia (F11)", command=self.toggle_fullscreen).pack(side="right")
        ttk.Scale(self.controls, from_=0, to=100, value=80, command=self.volume).pack(side="right", padx=5)
        ttk.Label(self.controls, text="Volume").pack(side="right")
        self.footer = ttk.Label(root, textvariable=self.status, padding=(12, 0, 12, 8))
        self.footer.pack(fill="x")
        self.timeline = ttk.Frame(self.viewer, padding=(10, 4))
        self.seek_time = tk.DoubleVar()
        self.time_label = ttk.Label(self.timeline, text="00:00")
        self.time_label.pack(side="right")
        self.seek = ttk.Scale(self.timeline, from_=0, to=1, variable=self.seek_time)
        self.seek.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.dragging_seek = False
        self.seek.bind("<ButtonPress-1>", self.begin_seek)
        self.seek.bind("<ButtonRelease-1>", self.end_seek)
        self.seek.bind("<KeyRelease-Left>", self.end_seek)
        self.seek.bind("<KeyRelease-Right>", self.end_seek)
        self.return_button = ttk.Button(self.controls, text="Voltar ao catálogo", command=self.return_to_catalog)
        root.bind("<F11>", self.toggle_fullscreen)
        root.bind("<Escape>", self.exit_fullscreen)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll_timer = root.after(100, self.poll)
        self.restore_timer = root.after_idle(self.restore_profile)

    def open_file(self):
        path = filedialog.askopenfilename(title="Abrir vídeo", filetypes=[("Vídeo", "*.mp4 *.mkv *.mov *.webm *.avi *.ts"), ("Todos", "*")])
        if path:
            self.play(path, local=True)

    def show_credits(self):
        dialog = tk.Toplevel(self.root, background="#090f24")
        dialog.title("Créditos da Cinenauta")
        dialog.transient(self.root)
        box = ttk.Frame(dialog, padding=16)
        box.pack(fill="both", expand=True)
        logo = Path(__file__).parent / "assets" / "tmdb-logo.png"
        dialog.tmdb_logo = tk.PhotoImage(file=logo).subsample(4)
        ttk.Label(box, image=dialog.tmdb_logo).pack(anchor="w")
        ttk.Label(box, text="This product uses the TMDB API but is not endorsed or certified by TMDB.",
                  wraplength=320, justify="left").pack(anchor="w", pady=8)
        ttk.Button(box, text="Fechar", command=dialog.destroy).pack(anchor="e")

    def open_link(self):
        link = simpledialog.askstring("Abrir link", "Endereço HTTP ou HTTPS do vídeo:", parent=self.root)
        if link:
            try:
                parts = urlsplit(link.strip())
                if parts.scheme not in ("http", "https") or not parts.hostname:
                    raise ValueError
            except ValueError:
                self.status.set("Informe um link HTTP ou HTTPS válido.")
                return
            self.play(link.strip())

    def play(self, source, local=False, watch=None):
        if self.closing:
            return
        self.vod_result = None
        self.vod_watch = None
        self.release_watch()
        self.active_watch = watch
        self.live_attempts = None
        self.live_format = None
        self.recovery_source = None
        self.recovery_result = None
        self.live_channel_id = None
        self.open_media(source, local)

    def play_on_demand(self, client, kind, title, parent=None):
        if self.closing:
            return
        source = client.media_url(kind, title.stream_id, title.extension)
        self.stop()
        section = "Filmes" if kind == "movie" else "Séries"
        parent = parent or title
        position = self.progress.get(parent.stream_id, {}).get(title.stream_id)
        resume = position.resume if position else 0
        self.vod_watch = WatchSession(account_key(client), section, parent.stream_id, title.stream_id, resume)
        self.vod_result = queue.Queue(maxsize=1)
        self.show_video(True)
        status = f"Retomando em {timecode(resume)}…" if resume else "Abrindo vídeo do catálogo…"
        self.status.set(status)
        self.show_loading(status)
        Thread(target=self.resolve_on_demand, args=(client, source, self.vod_result), daemon=True).start()

    @staticmethod
    def resolve_on_demand(client, source, result):
        try:
            source = client.resolve_on_demand_url(source)
        except (OSError, ValueError, HTTPException):
            # Let the player try the original address if the provider rejects the probe.
            pass
        result.put(source)

    def poll_on_demand(self):
        if self.vod_result is None:
            return
        try:
            source = self.vod_result.get_nowait()
        except queue.Empty:
            return
        self.play(source, watch=self.vod_watch)

    def show_video(self, catalog_playback=False):
        self.catalog_view.pack_forget()
        if not self.video.winfo_manager():
            self.video.pack(fill="both", expand=True)
        if catalog_playback:
            self.timeline.pack(fill="x", after=self.video)
            self.seek.configure(to=1)
            self.seek.state(["disabled"])
            self.seek_time.set(0)
            self.time_label.configure(text="00:00")
            if not self.return_button.winfo_manager():
                self.return_button.pack(side="left", padx=(0, 4))
        else:
            self.timeline.pack_forget()
            self.return_button.pack_forget()

    def release_watch(self, completed=False):
        watch, self.active_watch = self.active_watch, None
        if watch is not None:
            self.history_flush = self.playback.submit(self.save_watch, watch, True, completed)

    def save_watch(self, watch, final=False, completed=False):
        if self.history is None or self.player is None:
            return
        if final:
            watch.sample(self.player, self.player.media_player_get_state(self.player.handle))
        if completed and watch.duration and 0 < watch.duration - watch.position <= 3000:
            watch.position = watch.duration
        if watch.resume or watch.position <= 0 or watch.position == watch.saved_position:
            return
        try:
            self.history.save(watch.account, watch.section, watch.title, watch.media,
                              watch.position, watch.duration)
        except (OSError, sqlite3.Error):
            self.history_error = True
        else:
            watch.saved_position = watch.position

    def read_playback(self, watch):
        state = self.player_command("media_player_get_state")
        if watch is None or self.player is None:
            return state, 0, 0, False
        watch.sample(self.player, state)
        if abs(watch.position - watch.saved_position) >= 5000:
            self.save_watch(watch)
        seekable = bool(self.player.media_player_is_seekable(self.player.handle))
        return state, watch.position, watch.duration, seekable

    def begin_seek(self, event):
        self.dragging_seek = True

    def end_seek(self, event):
        self.dragging_seek = False
        if self.active_watch and not self.seek.instate(["disabled"]):
            self.playback.submit(self.player_command, "media_player_set_time", int(self.seek_time.get()))

    def show_loading(self, message):
        self.loading_text.set(message)
        if not self.loading.winfo_manager():
            self.loading.pack(before=self.video, fill="x")
            self.loading_bar.start(55)

    def hide_loading(self):
        if self.loading.winfo_manager():
            self.loading_bar.stop()
            self.loading.pack_forget()

    def open_media(self, source, local=False):
        self.show_video(self.active_watch is not None)
        self.reset_playback_checks()
        self.started = time.monotonic()
        status = f"Abrindo canal ({self.live_format})…" if self.live_format else "Abrindo vídeo…"
        self.status.set(status)
        self.show_loading(status)
        hwnd = self.video.winfo_id()
        self.opening = self.playback.submit(self.start_player, hwnd, source, local, self.volume_level)

    def start_player(self, hwnd, source, local, volume):
        if self.player is None:
            self.player = Player(hwnd)
        self.player.open(source, local)
        self.player.audio_set_volume(self.player.handle, volume)

    def reset_playback_checks(self):
        for operation in (self.opening, self.state_check):
            if operation is not None:
                operation.cancel()
        self.opening = None
        self.state_check = None
        self.deadline = None
        self.started = None
        self.playing_since = None
        self.last_state = None

    def player_command(self, name, *args):
        if self.player is not None:
            return getattr(self.player, name)(self.player.handle, *args)

    def restore_profile(self):
        self.restore_timer = None
        try:
            client = self.profile.load()
        except (OSError, ValueError):
            self.status.set("Não foi possível abrir o perfil salvo. Abra Xtream Codes para configurá-lo novamente.")
            return
        if client is not None:
            self.start_connection(client)

    def start_connection(self, client, remember=None):
        self.connect_button.state(["disabled"])
        self.connection.set("Conectando…")
        Thread(target=self.load_channels, args=(client, remember), daemon=True).start()

    def connect(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Conectar ao Xtream Codes")
        dialog.transient(self.root)
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=16)
        panel.pack(fill="both", expand=True)
        fields = []
        for label, masked in (("Servidor (http:// ou https://, com porta se houver)", False),
                              ("Usuário", False), ("Senha", True)):
            ttk.Label(panel, text=label).pack(anchor="w")
            entry = ttk.Entry(panel, width=48, show="•" if masked else "")
            entry.pack(fill="x", pady=(3, 9))
            fields.append(entry)
        remember = tk.BooleanVar(value=True)
        ttk.Checkbutton(panel, text="Lembrar conexão neste computador", variable=remember).pack(anchor="w", pady=(0, 8))

        def submit(event=None):
            try:
                client = Xtream(fields[0].get(), fields[1].get().strip(), fields[2].get())
            except ValueError:
                messagebox.showerror("Xtream Codes", "Confira o endereço, o usuário e a senha.", parent=dialog)
                return
            should_remember = remember.get()
            dialog.destroy()
            self.start_connection(client, should_remember)

        buttons = ttk.Frame(panel)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Conectar", command=submit).pack(side="right")
        if self.profile.path.is_file():
            ttk.Button(buttons, text="Esquecer perfil salvo",
                       command=lambda: self.forget_profile(dialog)).pack(side="left")
        dialog.bind("<Return>", submit)
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        fields[0].focus_set()

    def forget_profile(self, dialog):
        try:
            self.profile.forget()
        except OSError:
            messagebox.showerror("Xtream Codes", "Não foi possível apagar o perfil salvo.", parent=dialog)
            return
        dialog.destroy()
        self.status.set("Perfil removido deste computador. A conexão atual dura até fechar o app.")

    def load_channels(self, client, remember=None):
        try:
            channels, output = client.live_catalog()
        except HTTPError as error:
            self.results.put(f"O servidor respondeu com HTTP {error.code}.")
        except (URLError, OSError):
            self.results.put("Falha de conexão. Confira o endereço e a rede.")
        except ValueError as error:
            self.results.put(str(error) if type(error) is ValueError else "O servidor retornou dados inválidos.")
        else:
            notice = ""
            try:
                if remember is True:
                    self.profile.save(client)
                    notice = " Conexão salva neste computador."
                elif remember is False:
                    self.profile.forget()
            except OSError:
                notice = (" Não foi possível salvar a conexão." if remember
                          else " Não foi possível apagar o perfil salvo.")
            self.results.put((client, channels, output, notice))

    def filter_channels(self, *args):
        query = self.search.get().strip().casefold()
        category = self.category.get()
        self.visible = [item for item in self.current_catalog()
                        if (category == "Todas" or item.category == category)
                        and query in item.name.casefold()]
        if self.section.get() != "TV ao vivo":
            self.catalog_view.page = 0
            self.selected_details = None
            self.episode_request = None
            self.refresh_catalog_grid()
            return
        self.listbox.delete(0, "end")
        if self.visible:
            self.listbox.insert("end", *(item.name for item in self.visible))

    def current_catalog(self):
        section = self.section.get()
        return self.channels if section == "TV ao vivo" else self.catalogs.get(section, [])

    def refresh_categories(self):
        names = {item.category for item in self.current_catalog()} - {"Todas"}
        values = ("Todas", *sorted(names))
        self.categories.config(values=values)
        self.category_list.delete(0, "end")
        self.category_list.insert("end", *values)
        self.category_list.selection_set(0)
        self.category.set("Todas")

    def select_category(self, event=None):
        index = self.category_list.curselection()
        if index:
            value = self.category_list.get(index[0])
            if value != self.category.get():
                self.return_to_catalog()
                self.category.set(value)

    def select_section(self, section):
        if section != self.section.get():
            self.stop()
            self.section.set(section)
            self.change_section()
        elif section != "TV ao vivo" and not self.catalog_view.winfo_manager():
            self.return_to_catalog()

    def change_section(self, event=None):
        section = self.section.get()
        self.episode_request = None
        self.selected_details = None
        self.catalog_view.tab = "Catálogo"
        self.catalog_view.page = 0
        self.read_history()
        self.search.set("")
        self.refresh_categories()
        if section == "TV ao vivo":
            self.category_panel.pack_forget()
            self.categories.pack(after=self.category_label, fill="x", pady=(0, 6))
            self.channel_listing.pack(fill="both", expand=True)
            self.channel_actions.pack(fill="x", pady=6)
            self.live_tools.pack(side="right")
            self.diagnose_button.pack(fill="x", pady=(0, 6))
            self.show_video()
            self.status.set(f"{len(self.channels)} canais no catálogo.")
        else:
            self.categories.pack_forget()
            self.channel_listing.pack_forget()
            self.channel_actions.pack_forget()
            self.diagnose_button.pack_forget()
            self.category_panel.pack(fill="both", expand=True)
            self.show_catalog()
            if self.client is None:
                self.status.set("Conecte uma fonte Xtream Codes para acessar o catálogo.")
            elif section in self.catalogs:
                self.status.set(f"{len(self.catalogs[section])} títulos no catálogo.")
            else:
                self.status.set(f"Carregando {section.lower()}…")
                if section not in self.catalog_pending:
                    self.catalog_pending.add(section)
                    Thread(target=self.fetch_catalog, args=(self.client, section), daemon=True).start()
            self.refresh_catalog_grid()

    def fetch_catalog(self, client, section, series=None, token=None):
        try:
            if series is None:
                data = client.on_demand_catalog(section)
            else:
                info, episodes = client.title_details(section, series)
                data = metadata(series, section, info)[:4], episodes
            error = None
        except HTTPError as failure:
            data, error = [], f"O servidor respondeu com HTTP {failure.code}."
        except (OSError, ValueError, HTTPException):
            data, error = [], "Não foi possível carregar os dados do provedor."
        self.catalog_results.put((client, section, series, token, data, error))

    def poll_catalog(self):
        if self.catalog_results.empty():
            return
        client, section, series, token, entries, error = self.catalog_results.get_nowait()
        if client is not self.client:
            return
        if series is not None:
            if token is not self.episode_request or self.section.get() != section:
                return
            self.episode_request = None
            self.selected_details = (series, *entries) if not error else (series, ("", [], series.cover, ""), [])
            self.show_title()
            self.status.set(error or series.name)
            return
        self.catalog_pending.discard(section)
        if error is None:
            self.catalogs[section] = entries
        if self.section.get() == section:
            self.refresh_categories()
            self.status.set(error or f"{len(entries)} títulos no catálogo.")

    def read_history(self):
        self.favorite_titles, self.progress = set(), {}
        if self.history is None or not self.history_account or self.section.get() == "TV ao vivo":
            return
        try:
            self.favorite_titles, self.progress = self.history.snapshot(self.history_account, self.section.get())
        except (OSError, sqlite3.Error):
            self.history_error = True

    def show_catalog(self):
        self.hide_loading()
        self.timeline.pack_forget()
        self.video.pack_forget()
        self.return_button.pack_forget()
        if not self.catalog_view.winfo_manager():
            self.catalog_view.pack(fill="both", expand=True)

    def refresh_catalog_grid(self):
        section = self.section.get()
        if section == "TV ao vivo" or not self.catalog_view.winfo_manager():
            return
        self.catalog_view.grid_view(section, self.visible, self.favorite_titles, self.progress,
                                    section in self.catalog_pending)

    def return_to_catalog(self):
        if self.section.get() == "TV ao vivo":
            return
        self.stop()
        self.selected_details = None
        self.episode_request = None
        self.show_catalog()
        self.read_history()
        self.refresh_catalog_grid()

    def open_title(self, title):
        if self.client is None:
            return
        self.episode_request = object()
        self.status.set(f"Carregando detalhes de {title.name}…")
        Thread(target=self.fetch_catalog,
               args=(self.client, self.section.get(), title, self.episode_request), daemon=True).start()

    def show_title(self):
        title, details, episodes = self.selected_details
        section = self.section.get()
        kind = "movie" if section == "Filmes" else "series"
        self.catalog_view.detail_view(title, section, details, episodes, title.stream_id in self.favorite_titles,
                                      self.progress.get(title.stream_id, {}),
                                      lambda item: self.play_on_demand(self.client, kind, item, title))

    def toggle_title_favorite(self, title):
        if self.history is None:
            self.history_error = True
            return
        try:
            self.history.favorite(self.history_account, self.section.get(), title.stream_id,
                                  title.stream_id not in self.favorite_titles)
        except (OSError, sqlite3.Error):
            self.history_error = True
            return
        self.read_history()
        self.show_title()

    def play_channel(self, event=None):
        picked = self.listbox.curselection()
        if picked and self.client and not self.closing:
            channel = self.visible[picked[0]]
            if self.section.get() != "TV ao vivo":
                return
            self.vod_result = None
            preferred = self.output.get()
            if preferred == "Automático":
                preferred = self.working_formats.get(channel.stream_id, self.preferred_format)
            fallback = "ts" if preferred == "m3u8" else "m3u8"
            self.live_channel_id = channel.stream_id
            self.recovery_result = None
            self.recovery_source = self.client, channel, (preferred, fallback)
            self.live_attempts = iter([
                (output, self.client.live_url(channel, output))
                for output in (preferred, fallback)
            ])
            self.try_live_channel()

    def try_live_channel(self):
        attempt = next(self.live_attempts, None)
        if attempt is None:
            return False
        self.live_format, source = attempt
        self.open_media(source)
        return True

    def diagnose_channel(self):
        picked = self.listbox.curselection()
        if not picked or self.client is None:
            self.status.set("Selecione um canal para diagnosticar.")
            return
        self.diagnose_button.state(["disabled"])
        self.status.set("Verificando a resposta do servidor em HLS e TS…")
        Thread(target=self.probe_live_channel, args=(self.client, self.visible[picked[0]]), daemon=True).start()

    def probe_live_channel(self, client, channel):
        results = [probe_channel(client, channel, output) for output in ("m3u8", "ts")]
        self.diagnostics.put("\n".join(message for _, message in results))

    def playback_failed(self, reason):
        if self.live_attempts is not None and self.try_live_channel():
            return
        if self.recovery_source is not None:
            self.start_live_recovery()
            return
        self.finish_playback_failure(reason)

    def start_live_recovery(self):
        client, channel, formats = self.recovery_source
        output, *remaining = formats
        self.recovery_source = (client, channel, remaining) if remaining else None
        self.reset_playback_checks()
        self.playback.submit(self.player_command, "media_player_stop")
        self.recovery_result = queue.Queue(maxsize=1)
        status = f"Verificando a conexão para reconectar ({output})…"
        self.status.set(status)
        self.show_loading(status)
        Thread(target=self.check_recovery_format, args=(client, channel, output, self.recovery_result),
               daemon=True).start()

    @staticmethod
    def check_recovery_format(client, channel, output, result):
        valid, report = probe_channel(client, channel, output)
        source = client.live_url(channel, output) if valid else None
        result.put((output, source, report))

    def poll_live_recovery(self):
        if self.recovery_result is None:
            return
        try:
            output, source, report = self.recovery_result.get_nowait()
        except queue.Empty:
            return
        self.recovery_result = None
        if source is None:
            self.playback_failed(report)
            return
        self.live_format = output
        self.open_media(source)

    def finish_playback_failure(self, reason):
        is_live = self.live_format is not None
        self.release_watch()
        self.reset_playback_checks()
        self.live_attempts = None
        self.live_format = None
        self.recovery_source = None
        self.recovery_result = None
        self.hide_loading()
        self.playback.submit(self.player_command, "media_player_stop")
        if is_live:
            self.status.set(f"Canal indisponível após testar HLS e TS. {reason}")
        else:
            self.status.set(reason)

    def pause(self):
        if not self.closing:
            self.playback.submit(self.player_command, "media_player_pause")

    def stop(self):
        if self.closing:
            return
        self.vod_result = None
        self.vod_watch = None
        self.release_watch()
        self.reset_playback_checks()
        self.live_attempts = None
        self.live_format = None
        self.recovery_source = None
        self.recovery_result = None
        self.hide_loading()
        self.playback.submit(self.player_command, "media_player_stop")
        self.status.set("Reprodução parada")

    def volume(self, value):
        self.volume_level = int(float(value))
        if not self.closing:
            self.playback.submit(self.player_command, "audio_set_volume", self.volume_level)

    def audio(self):
        self.track_menu(False)

    def subtitles(self):
        self.track_menu(True)

    def track_menu(self, subtitles):
        if self.closing:
            return
        future = self.playback.submit(self.read_tracks, subtitles)
        self.show_track_menu(future, subtitles, self.root.winfo_pointerx(), self.root.winfo_pointery())

    def read_tracks(self, subtitles):
        return self.player.tracks(subtitles) if self.player is not None else []

    def show_track_menu(self, future, subtitles, x, y):
        if self.closing:
            return
        if not future.done():
            self.root.after(50, self.show_track_menu, future, subtitles, x, y)
            return
        menu = tk.Menu(self.root, tearoff=False)
        setter = "video_set_spu" if subtitles else "audio_set_track"
        for track_id, name in future.result():
            menu.add_command(label=name, command=lambda track_id=track_id:
                             self.playback.submit(self.player_command, setter, track_id))
        if menu.index("end") is None:
            menu.add_command(label="Nenhuma faixa disponível", state="disabled")
        menu.tk_popup(x, y)

    def toggle_fullscreen(self, event=None):
        if not self.video.winfo_manager():
            return
        if self.fullscreen:
            self.exit_fullscreen()
            return
        self.fullscreen = True
        for widget in (self.header, self.sidebar, self.controls, self.footer):
            widget.pack_forget()
        self.root.attributes("-fullscreen", True)

    def exit_fullscreen(self, event=None):
        if not self.fullscreen:
            return
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)
        self.header.pack(before=self.body, fill="x")
        self.sidebar.pack(before=self.viewer, side="left", fill="y")
        self.controls.pack(fill="x")
        self.footer.pack(fill="x")

    def poll(self):
        if self.closing:
            return
        if not self.diagnostics.empty():
            report = self.diagnostics.get_nowait()
            self.diagnose_button.state(["!disabled"])
            self.status.set("Diagnóstico do servidor concluído.")
            messagebox.showinfo("Diagnóstico do canal", report, parent=self.root)
        if not self.results.empty():
            result = self.results.get_nowait()
            self.connect_button.state(["!disabled"])
            self.connection.set("Xtream Codes")
            if isinstance(result, str):
                messagebox.showerror("Xtream Codes", result, parent=self.root)
            else:
                self.client, self.channels, output, notice = result
                self.history_account = account_key(self.client)
                self.catalogs.clear()
                self.catalog_pending.clear()
                self.preferred_format = output
                self.working_formats.clear()
                self.output.set("Automático")
                self.change_section()
                if self.section.get() == "TV ao vivo":
                    self.status.set(f"{len(self.channels)} canais carregados.{notice}")
        self.poll_catalog()
        self.catalog_view.poll_images()
        if self.history_flush is not None and self.history_flush.done():
            self.history_flush = None
            self.read_history()
            if self.catalog_view.winfo_manager() and not self.catalog_view.title_view:
                self.refresh_catalog_grid()
        self.poll_on_demand()
        self.poll_playback()
        self.poll_live_recovery()
        if self.history_error:
            self.history_error = False
            self.status.set("Não foi possível acessar o histórico local da Cinenauta.")
        self.poll_timer = self.root.after(100, self.poll)

    def poll_playback(self):
        if self.opening is not None:
            if not self.opening.done():
                return
            opening, self.opening = self.opening, None
            try:
                opening.result()
            except MediaOpenError:
                self.playback_failed("O player não conseguiu abrir o vídeo.")
                return
            except (RuntimeError, AttributeError, OSError):
                self.reset_playback_checks()
                self.hide_loading()
                self.status.set("Não foi possível iniciar o LibVLC. Confira o VLC 3 de 64 bits.")
                return
            if self.live_format is not None or self.active_watch is not None:
                self.deadline = time.monotonic() + (15 if self.live_format else 25)
            self.state_check = self.playback.submit(self.read_playback, self.active_watch)
        if self.state_check is None or not self.state_check.done():
            return
        state, position, duration, seekable = self.state_check.result()
        self.state_check = None
        now = time.monotonic()
        if self.active_watch is not None:
            self.seek.state(["!disabled"] if seekable and duration else ["disabled"])
            if duration and not self.dragging_seek:
                self.seek.configure(to=duration)
                self.seek_time.set(position)
            self.time_label.configure(text=f"{timecode(position)} / {timecode(duration)}")
        if state == State.PLAYING:
            self.deadline = None
            self.hide_loading()
            if self.playing_since is None:
                self.playing_since = now
            elif now - self.playing_since >= 2:
                self.live_attempts = None
                self.recovery_source = None
                if self.live_format is not None and self.live_channel_id is not None:
                    self.working_formats[self.live_channel_id] = self.live_format
            if self.last_state != State.PLAYING:
                elapsed = now - self.started if self.started is not None else None
                suffix = f" ({self.live_format})" if self.live_format else ""
                timing = f" · início em {elapsed:.1f} s" if elapsed is not None else ""
                self.status.set(f"Reproduzindo{suffix}{timing}")
                self.started = None
        elif state in (State.ENDED, State.ERROR):
            early = self.playing_since is None or now - self.playing_since < 2
            if self.live_format and early:
                reason = ("A transmissão terminou logo na abertura." if state == State.ENDED
                          else "O player retornou um erro ao abrir a transmissão.")
                self.playback_failed(reason)
            elif state == State.ERROR:
                self.finish_playback_failure("O player retornou um erro durante a reprodução.")
            elif self.live_format:
                self.hide_loading()
                self.status.set(f"A transmissão ao vivo foi interrompida ({self.live_format}).")
            else:
                self.release_watch(completed=True)
                self.hide_loading()
                self.status.set("Reprodução encerrada")
            return
        elif self.deadline is not None and now >= self.deadline:
            self.playback_failed("Tempo de abertura excedido.")
            return
        elif state == State.PAUSED:
            self.hide_loading()
            self.status.set("Pausado")
        elif state == State.BUFFERING and self.playing_since is not None:
            self.show_loading("Aguardando dados da transmissão…")
        self.last_state = state
        self.state_check = self.playback.submit(self.read_playback, self.active_watch)

    def close(self):
        if self.closing:
            return
        self.closing = True
        self.hide_loading()
        self.root.after_cancel(self.poll_timer)
        if self.restore_timer is not None:
            self.root.after_cancel(self.restore_timer)
        self.reset_playback_checks()
        self.release_watch()
        self.catalog_view.shutdown()
        self.status.set("Encerrando o player…")
        cleanup = self.playback.submit(self.close_player)
        self.playback.shutdown(wait=False)
        self.finish_close(cleanup)

    def close_player(self):
        if self.player is not None:
            self.player.close()

    def finish_close(self, cleanup):
        if cleanup.done():
            self.root.destroy()
        else:
            self.root.after(50, self.finish_close, cleanup)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
