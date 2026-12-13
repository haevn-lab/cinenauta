(() => {
  "use strict";
  const root = document.getElementById("cinenauta-windows");
  const find = (selector) => root.querySelector(selector);
  const all = (selector) => [...root.querySelectorAll(selector)];
  function labelControl(control,label) {
    control.setAttribute("aria-label",translated(label));
    control.title = translated(label);
  }
  function showControlIcon(icon,name) {
    icon.style.setProperty("--icon","url(icons/"+name+".svg)");
  }
  const pages = all("[data-page]");
  const searchField = find(".toolbar .search");
  const search = searchField.querySelector("input");
  const categorySearch = find("[data-category-search]");
  const uiLanguage = find("[data-ui-language]");
  const locales = window.CinenautaLocales;
  const localeAliases = new Map();
  function translated(text, value) {
    const message = localeAliases.get(text)?.[uiLanguage.value] || locales.translate(text,uiLanguage.value);
    return value === undefined ? message : message.replace("{value}",()=>String(value));
  }
  for (const [code,name] of locales.languages) {
    const option = new Option(name,code);
    option.lang=code;
    uiLanguage.add(option);
  }
  const sessionPreferences = new Map();
  const preferences = {
    getItem(key) {
      if (sessionPreferences.has(key)) return sessionPreferences.get(key);
      try { return window.localStorage.getItem(key); }
      catch { return null; }
    },
    setItem(key, value) {
      sessionPreferences.set(key,value);
      try { window.localStorage.setItem(key,value); }
      catch { /* Keep the preference for this session. */ }
    }
  };
  const uiText = {
    ...locales.menu,
    "pt-BR":["Início","TV ao vivo","Filmes","Séries","Configurações","Categorias","Catálogo","Favoritos","Histórico","Assistidos","Buscar por título ou elenco","Buscar canais"],
    "en-US":["Home","TV","Movies","Series","Settings","Categories","Library","Favorites","Recently watched","Watched","Search title or actor","Search channels"],
    "es-ES":["Inicio","TV","Películas","Series","Ajustes","Categorías","Catálogo","Favoritos","Vistos recientemente","Vistos","Buscar título o actor","Buscar canales"]
  };
  uiLanguage.value = preferences.getItem("uiLanguage") || "pt-BR";
  if (!uiLanguage.value) uiLanguage.value="pt-BR";
  const labels = () => uiText[uiLanguage.value] || uiText["pt-BR"];
  const listLabel = () => translated("Minha lista");
  const libraryText = {
    ...locales.library,
    "pt-BR": {all:"Todas",queue:"Salvos",add:"Adicionar à Minha lista",remove:"Remover da Minha lista",up:"Subir",down:"Descer",
      emptyQueue:"Use a estrela no catálogo para salvar filmes e séries aqui.",unavailable:"Indisponível na fonte",
      favorited:"Favoritado",favorite:"Favoritar",watched:"Assistido",mark:"Marcar como assistido",newEpisodes:"Novos episódios",
      titles:"títulos",title:"título",loadingDetails:"Carregando detalhes…",noSummary:"Sinopse indisponível.",castLimited:"Busca limitada ao elenco da lista e do cache local.",
      notFound:"Nenhum título encontrado.",watch:"Assistir",episode:"Assistir episódio",resume:"Retomar em"},
    "en-US": {all:"All",queue:"Saved",add:"Add to my list",remove:"Remove from my list",up:"Move up",down:"Move down",
      emptyQueue:"Use the star in the catalog to save movies and series here.",unavailable:"Unavailable from this source",
      favorited:"Favorited",favorite:"Add to favorites",watched:"Watched",mark:"Mark as watched",newEpisodes:"New episodes",
      titles:"titles",title:"title",loadingDetails:"Loading details…",noSummary:"Synopsis unavailable.",castLimited:"Search uses local cast metadata.",
      notFound:"No titles found.",watch:"Watch",episode:"Watch episode",resume:"Resume at"},
    "es-ES": {all:"Todas",queue:"Guardados",add:"Añadir a mi lista",remove:"Quitar de mi lista",up:"Subir",down:"Bajar",
      emptyQueue:"Usa la estrella del catálogo para guardar películas y series aquí.",unavailable:"No disponible en esta fuente",
      favorited:"Favorito",favorite:"Añadir a favoritos",watched:"Visto",mark:"Marcar como visto",newEpisodes:"Episodios nuevos",
      titles:"títulos",title:"título",loadingDetails:"Cargando detalles…",noSummary:"Sinopsis no disponible.",castLimited:"La búsqueda usa el reparto local.",
      notFound:"No se encontraron títulos.",watch:"Ver",episode:"Ver episodio",resume:"Reanudar en"}
  };
  const library = () => libraryText[uiLanguage.value] || libraryText["pt-BR"];
  const supportingText = {
    ...locales.support,
    "pt-BR": ["Voltar ao catálogo","Episódios","Elenco","Pausar","Continuar","Áudio e legendas","Tela cheia","Sair da tela cheia","Fechar","Volume","Fontes","Início","Reprodução","Desempenho","Idioma","Marcar assistido automaticamente","Ocultar assistidos no catálogo","Adicionar Xtream Codes","Adicionar lista M3U","Atualizar fonte ativa","Abrindo vídeo…","Reprodução pausada","Reprodução encerrada.","Não foi possível abrir este vídeo.","Selecionar faixa"],
    "en-US": ["Back to library","Episodes","Cast","Pause","Resume","Audio and subtitles","Fullscreen","Exit fullscreen","Close","Volume","Sources","Home","Playback","Performance","Language","Automatically mark as watched","Hide watched titles","Add Xtream Codes","Add M3U playlist","Refresh active source","Opening video…","Playback paused","Playback ended.","Couldn't open this video.","Select track"],
    "es-ES": ["Volver al catálogo","Episodios","Reparto","Pausar","Continuar","Audio y subtítulos","Pantalla completa","Salir de pantalla completa","Cerrar","Volumen","Fuentes","Inicio","Reproducción","Rendimiento","Idioma","Marcar como visto automáticamente","Ocultar títulos vistos","Añadir Xtream Codes","Añadir lista M3U","Actualizar fuente activa","Abriendo vídeo…","Reproducción pausada","Reproducción terminada.","No se pudo abrir el vídeo.","Seleccionar pista"]
  };
  const support = () => supportingText[uiLanguage.value] || supportingText["pt-BR"];
  const catalogScroll = find(".catalog-scroll");
  const autoWatched = find("[data-auto-watched]");
  const hideWatched = find("[data-hide-watched]");
  let castWait;
  let castResult;
  let visibleCatalogItems = [];
  let seriesUpdatesRequest;
  let watchQueue = [];
  let queueFolders = [];
  let queueFolder = "all";
  let editingFolder = null;
  let titleMarquee = null;
  const selectedTitles = new Map();
  const queueTitleKey = item => JSON.stringify([item.section,item.id]);
  let queueDrag;
  let markedDrop;
  const folderForm = find("#queue-folder-form");
  let queueRequest;
  let queueChanging = false;
  const category = find(".tuner select");
  const settings = find("[data-settings-dialog]");
  const settingsSourceMenu = find(".settings-source-menu");
  const sourceRename = find("[data-rename-source-dialog]");
  const tour = find("[data-tour-dialog]");
  const tourFlags = find("[data-tour-flags]");
  for (const [code,name,art] of locales.languages) {
    const button = document.createElement("button");
    button.type="button";
    button.dataset.tourLocale=code;
    button.lang=code;
    labelControl(button,name);
    const flag=document.createElement("img");
    flag.alt="";
    flag.src="data:image/svg+xml,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 20">'+art+'</svg>');
    button.append(flag);
    button.onclick=()=>{
      uiLanguage.value=code;
      uiLanguage.onchange();
    };
    tourFlags.append(button);
  }
  let tourStep = 0;
  let firstTour = false;
  let latestUpdate;
  let updateRequest;
  const sourceDialog = find("[data-source-dialog]");
  const playlistDialog = find("[data-playlist-dialog]");
  const linkDialog = find("[data-link-dialog]");
  const detailsDialog = find("dialog");
  const vodDialog = find("[data-vod-dialog]");
  const seek = find(".vod-time input");
  const volume = find(".player-actions input");
  const hero = find(".hero");
  const heroStage = find(".hero-stage");
  const heroSlide = find(".hero-slide");
  const highlightDots = find(".highlight-dots");
  const homeContent = find(".home-content");
  const resumeShelf = find("[data-continue-shelf]");
  const recentShelf = find("[data-recent-shelf]");
  const homeGuide = find(".home-guide");
  const homeGuideList = find(".home-guide-list");
  const catalogNames = ["Filmes", "Séries"];
  const listPage = "Minha lista";
  const pageState = new Map();
  const isCatalogPage = page => catalogNames.includes(page) || page === listPage;
  const catalogSort = find("[data-catalog-sort]");
  const sourcePicker = find("[data-source-picker]");
  const titleOrder = new Intl.Collator("pt-BR");
  const homeRefreshInterval = 15 * 60 * 1000;
  const catalogs = new Map();
  const inflight = new Map();
  const errors = new Map();
  const pageSize = { "TV ao vivo": 32, Filmes: 24, Séries: 24 };
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const space = find(".space-field");
  const lightModeSetting = find("[data-light-mode]");
  const motionSetting = find("[data-motion-setting]");
  const rotationSetting = find("[data-rotation-setting]");
  let connected = false;
  let restoringSource = true;
  let currentPage = "Início";
  let catalogTab = "all";
  let historyFilter = "recent";
  let listView = preferences.getItem("personalListView") === "compact" ? "compact" : "covers";
  const listViewText = {
    ...locales.list,
    "pt-BR":["Histórico","Em andamento","Assistidos","Capas","Lista","Nenhum título em andamento.","Nenhum título assistido."],
    "en-US":["History","In progress","Watched","Covers","List","No titles in progress.","No watched titles."],
    "es-ES":["Historial","En curso","Vistos","Portadas","Lista","No hay títulos en curso.","No hay títulos vistos."]
  };
  const listCopy = () => listViewText[uiLanguage.value] || listViewText["pt-BR"];
  const isWatched = item => !item.newEpisodes && (item.watched || item.section === "Filmes" && item.progress >= 1);
  let channelTab = "all";
  let catalogCategory = "";
  let offset = 0;
  let detail = null;
  let selected = null;
  let guide = [];
  let viewing = null;
  let state = {};
  const defaultVolume = find("[data-default-volume]");
  const liveFormat = find("[data-live-format]");
  let initialVolume = Number(preferences.getItem("initialVolume") ?? 100);
  let currentVolume = initialVolume;
  let rememberedVolume = currentVolume;
  let changingTime = false;
  let highlights = [];
  let highlight = 0;
  let highlightDrag;
  let highlightMotion;
  let queuedHighlight;
  let manualHighlightAt = 0;
  let lastHomeRefresh = 0;
  let homeRefreshRequest;
  let trendRequest;
  let homeTrends = {};
  let displayedHighlight = null;
  let backdropRequest;
  let homeFitFrame;
  let homeGuideRequest = null;
  const highlightMetadata = new Map();
  const highlightAccents = new Map();
  const highlightImages = new Map();
  let lastBounds = "";
  let highlightTimer;
  let homeProfile = "default";
  let homePreferences = {};
  let sourceBusy = false;
  let vodPip = false;
  let pipTransition = false;
  let keepVodOnClose = false;
  let tvExpanded = false;
  let videoActivity = 0;
  let videoPointer;
  let videoRange;
  let overlayFailed = !window.drawVideoControls;
  let overlaySending = false;
  let overlayFrames = [];

  async function api(name, ...args) {
    const result=await window.pywebview.api[name](...args);
    for (const key of ["error","notice","message"]) {
      const original=result?.[key];
      if (typeof original !== "string") continue;
      const http=original.match(/^O servidor respondeu com HTTP (\d+)\.$/);
      result[key]=http ? translated("O servidor respondeu com HTTP {value}.",http[1]) : translated(original);
    }
    return result;
  }
  const normalize = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  const currentItems = () => currentPage === listPage ? catalogNames.flatMap(page => catalogs.get(page) || []) :
    catalogs.get(currentPage) || [];
  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function image(url, alt = "") {
    const node = element("img", "remote-cover");
    node.src = url;
    node.alt = alt;
    node.decoding = "async";
    node.loading = "lazy";
    node.referrerPolicy = "no-referrer";
    node.onerror = () => node.remove();
    return node;
  }

  function setImage(container, url) {
    if ((container.dataset.url || "") === url) return;
    container.dataset.url = url;
    container.replaceChildren(...(url ? [image(url)] : []));
  }

  function timecode(ms = 0) {
    const seconds = Math.max(0, Math.floor(ms / 1000));
    const suffix = String(seconds % 60).padStart(2, "0");
    const minutes = Math.floor(seconds / 60);
    return minutes < 60 ? minutes + ":" + suffix :
      Math.floor(minutes / 60) + ":" + String(minutes % 60).padStart(2, "0") + ":" + suffix;
  }

  function progress(fraction) {
    const value = Math.round(100 * Math.max(0, Math.min(fraction, 1)));
    const bar = element("span", "progress-track");
    bar.setAttribute("role", "progressbar");
    bar.setAttribute("aria-label", translated("Progresso assistido"));
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");
    bar.setAttribute("aria-valuenow", String(value));
    const fill = element("span");
    fill.style.width = value + "%";
    bar.append(fill);
    return bar;
  }

  function message(title, text) {
    find("#cinenauta-details-title").textContent = translated(title);
    const art = find(".dialog-art");
    art.hidden = true;
    setImage(art,"");
    find(".dialog-body p").textContent = translated(text);
    if (!detailsDialog.open) detailsDialog.showModal();
    updateVideo();
  }

  async function loadCatalog(section, refresh = false) {
    if (!connected) return;
    if (inflight.has(section)) return inflight.get(section);
    if (catalogs.has(section) && !refresh) return;
    const loading = api("catalog", section);
    inflight.set(section, loading);
    if (section === currentPage || currentPage === listPage && catalogNames.includes(section)) render();
    try {
      const result = await loading;
      if (inflight.get(section) !== loading) return;
      if (result.error) errors.set(section, result.error);
      else {
        errors.delete(section);
        storeCatalog(section, result.items);
      }
    } finally {
      if (inflight.get(section) === loading) {
        inflight.delete(section);
        if (section === currentPage || currentPage === listPage && catalogNames.includes(section)) render();
        if (catalogNames.includes(section)) {
          refreshHighlights();
          if (currentPage === "Início") renderHomeShelves();
        }
      }
    }
  }

  async function checkSeriesUpdates() {
    if (seriesUpdatesRequest || !catalogs.has("Séries")) return;
    const request = api("refresh_series_updates");
    seriesUpdatesRequest = request;
    try {
      const ids = new Set(await request);
      if (seriesUpdatesRequest !== request) return;
      for (const item of catalogs.get("Séries") || []) item.newEpisodes = ids.has(item.id);
      if (currentPage === "Séries") renderCatalog();
    } finally {
      if (seriesUpdatesRequest === request) seriesUpdatesRequest = undefined;
    }
  }

  function storeCatalog(section, items) {
    catalogs.set(section, items.map(item => ({...item, section, queryName: normalize(item.name)})));
  }

  function highlightName(value) {
    return normalize(value).replace(/\s*\[(?:l|leg|dub|dual)\]/g,"")
      .replace(/\s*\((?:19|20)\d{2}\)\s*$/,"").replace(/[^\p{L}\p{N}]+/gu," ").trim();
  }

  function highlightYear(item) {
    return Number(item.year || item.released?.slice(0,4) || item.name.match(/\((\d{4})\)\s*$/)?.[1]) || 0;
  }

  function trendingMatch(item, name, year) {
    const trends = homeTrends[item.section] || [];
    if (item.tmdbId && Number(item.tmdbId) > 0) return trends.find(trend => trend.id === item.tmdbId);
    if (!year) return;
    const matches = trends.filter(trend => Number(trend.released.slice(0,4)) === year && trend.names.includes(name));
    if (matches.length === 1) return matches[0];
  }

  function refreshHighlights() {
    const today = new Date();
    const day = 86400000;
    const recency = (timestamp, windowDays) => {
      const age = (today.getTime() - timestamp) / day;
      return age >= 0 && age < windowDays ? 1 - age / windowDays : 0;
    };
    const ranked = catalogNames.flatMap(section => (catalogs.get(section) || []).map(item => {
      const name = highlightName(item.name);
      const year = highlightYear(item);
      const trend = trendingMatch(item, name, year);
      const date = /^\d{4}-\d{2}-\d{2}$/.test(trend?.released || item.released) ?
        Date.parse(trend?.released || item.released) : NaN;
      const release = Number.isFinite(date) ? recency(date,365) * 34 :
        year === today.getFullYear() ? 24 : year === today.getFullYear() - 1 ? 10 : 0;
      const addedAt = item.added >= 1e12 ? item.added : item.added * 1000;
      const rating = (trend?.votes >= 20 && Number(trend.rating) > 0 ? trend.rating : item.rating) || 0;
      const score = release + recency(addedAt,150) * 29 + Math.min(10, Number(rating) || 0) * 2 +
        (trend ? 27 - trend.rank * 0.65 : 0) + Math.min(10,Math.log1p(item.popularity || 0) * 2) +
        (item.cover ? 2 : 0);
      return {item, score, name, year};
    })).sort((a,b) => b.score - a.score || b.item.added - a.item.added || b.year - a.year ||
      titleOrder.compare(a.item.name,b.item.name));
    const seen = new Set();
    const latest = [];
    for (const {item,name,year} of ranked) {
      const key = item.section + ":" + (name ? name + ":" + year : item.id);
      const external = Number(item.tmdbId) > 0 ? item.section + ":tmdb:" + item.tmdbId : "";
      if (seen.has(key) || (external && seen.has(external))) continue;
      seen.add(key);
      if (external) seen.add(external);
      latest.push(item);
      if (latest.length === 5) break;
    }
    const previouslyShown = highlights[highlight];
    highlights = latest;
    highlight = Math.max(0, latest.findIndex(item =>
      item.id === previouslyShown?.id && item.section === previouslyShown?.section));
    if (currentPage === "Início") renderHighlight();
  }

  async function loadHomeTrends() {
    const request = api("home_trending");
    trendRequest = request;
    try {
      const result = await request;
      if (trendRequest !== request) return;
      homeTrends = Object.fromEntries(catalogNames.map(section => [section, (result[section] || []).map(trend =>
        ({...trend, names:[highlightName(trend.name),highlightName(trend.original)]}))]));
      if (!catalogNames.some(section => inflight.has(section))) refreshHighlights();
    } catch {
      // The catalog ranking also works with metadata from the provider.
    }
  }

  async function updateHomeCatalogs() {
    if (!connected || currentPage !== "Início" || document.hidden || sourceBusy || homeRefreshRequest ||
        catalogNames.some(section => inflight.has(section)) ||
        Date.now() - lastHomeRefresh < homeRefreshInterval) return;
    lastHomeRefresh = Date.now();
    const request = api("refresh_home_catalogs");
    homeRefreshRequest = request;
    try {
      const result = await request;
      if (homeRefreshRequest !== request || result.error) return;
      for (const section of [...catalogNames,"TV ao vivo"]) {
        if (Array.isArray(result[section])) {
          storeCatalog(section,result[section]);
          errors.delete(section);
        }
      }
      highlightMetadata.clear();
      highlightAccents.clear();
      if (currentPage === "Início") renderHomeShelves();
      else render();
      refreshHighlights();
      checkSeriesUpdates().catch(()=>{});
      loadHomeTrends();
    } catch {
      // Keep the last catalog when the source is briefly unavailable.
    } finally {
      if (homeRefreshRequest === request) homeRefreshRequest = undefined;
    }
  }

  function renderHomeShelves() {
    const titles = catalogNames.flatMap(section => catalogs.get(section) || []);
    const unfinished = titles.filter(item => item.last && item.progress > 0 && item.progress < 1 && (!item.watched || item.newEpisodes))
      .sort((left,right) => right.last - left.last).slice(0,4);
    const recent = titles.filter(item => item.added > 0)
      .sort((left,right) => right.added - left.added).slice(0,11);
    renderHomeShelf(resumeShelf, homePreferences.resume !== false ? unfinished : [], true);
    renderHomeShelf(recentShelf, homePreferences.recent !== false ? recent : [], false);
    scheduleHomeFit();
  }

  function scheduleHomeFit() {
    if (currentPage !== "Início" || homeFitFrame) return;
    homeFitFrame = requestAnimationFrame(() => {
      homeFitFrame = undefined;
      if (currentPage === "Início") fitHome();
    });
  }

  function fitHome() {
    homeContent.dataset.density = homeContent.clientHeight < 480 ? "tight" :
      homeContent.clientHeight < 620 || homeContent.clientWidth < 900 ? "compact" : "normal";
    homeGuide.hidden = homePreferences.guide === false;

  }

  function renderHomeShelf(section, titles, isProgress) {
    section.hidden = !titles.length;
    const row = section.querySelector(".home-shelf-items");
    row.replaceChildren();
    for (const item of titles) {
      const button = element("button","home-item");
      button.type = "button";
      const cover = element("span","home-item-art");
      cover.setAttribute("aria-hidden","true");
      if (item.cover) cover.append(image(item.cover));
      if (!isProgress) {
        button.title = item.name;
        button.setAttribute("aria-label",item.name);
        button.append(cover);
        button.onclick = () => openTitle(item);
        row.append(button);
        continue;
      }
      const labels = element("span","home-item-labels");
      const type = translated(item.section === "Filmes" ? "Filme" : "Série");
      labels.append(element("strong","",item.name));
      if (isProgress) {
        const minutes = Math.ceil(item.remaining / 60000);
        const status = minutes > 0 ? translated(minutes===1 ? "{value} min restante" : "{value} min restantes",minutes)
          : Math.max(1, Math.round(item.progress * 100)) + "% assistido";
        const playback = element("span","home-item-progress");
        playback.append(progress(item.progress),element("span","meta",status));
        const indicator = element("i","resume-action");
        indicator.dataset.lucide = "play";
        indicator.setAttribute("aria-hidden","true");
        showControlIcon(indicator,"play");
        labels.append(playback,indicator);
      } else {
        labels.append(element("span","meta",[type,item.year].filter(Boolean).join(" · ")));
      }
      button.append(cover,labels);
      button.onclick = () => isProgress ? resumeFromHome(item) : openTitle(item);
      row.append(button);
    }
  }

  function renderHighlight() {
    find("[data-pause-highlights]").hidden = rotationSetting.disabled || highlights.length < 2;
    if (highlightMotion) return;
    const item = highlights[highlight];
    displayedHighlight = item || null;
    const key = item ? item.section + ":" + item.id : "";
    const extra = highlightMetadata.get(key);
    const poster = find(".home-poster");
    setImage(poster, item?.cover || extra?.cover || "");
    if (poster.firstElementChild) poster.firstElementChild.loading = "eager";
    renderHighlightBackdrop(item, key, extra);
    const suffix = item?.name.match(/\s*\((\d{4})\)\s*$/);
    const year = item?.year || extra?.year || suffix?.[1];
    const name = suffix && suffix[1] === String(year) ? item.name.slice(0,suffix.index).trim() : item?.name;
    find(".home-meta").textContent = translated(item ? "Destaque" : "Sua central de mídia");
    find("#cinenauta-hero-title").textContent = name?.replace(/\s+(\[[^\[\]\s]+\])$/u,"\u00a0$1") ||
      translated(restoringSource ? "Carregando sua fonte…" : "Seu espaço para assistir");
    const meta = find("[data-highlight-meta]");
    meta.hidden = !item;
    meta.textContent = item ? [translated(item.section === "Filmes" ? "Filme" : "Série"),
      extra?.genre,year].filter(Boolean).join(" · ") : "";
    const summary = find("[data-highlight-summary]");
    summary.textContent = item ? extra?.summary || "" :
      (restoringSource ? "" : translated(connected ? "Acesse os canais, filmes e séries da sua lista." : "Adicione uma lista Xtream Codes ou M3U para acessar seu conteúdo."));
    summary.hidden = !summary.textContent;
    find("[data-feature]").disabled = restoringSource;
    find("[data-feature]").textContent = translated(item ? "Ver detalhes" : connected ? "Abrir TV" : "Conectar fonte");
    renderHighlightDots();
    scheduleHomeFit();
    if (item && currentPage === "Início") {
      warmHighlight(item);
      for (const offset of [-1,1]) {
        const neighbor = highlights[(highlight + offset + highlights.length) % highlights.length];
        warmHighlightImage(neighbor.cover);
      }
    }
  }

  function warmHighlight(item) {
    for (const url of [item.cover,item.backdrop]) warmHighlightImage(url);
    const key = item.section + ":" + item.id;
    if (!highlightMetadata.has(key)) {
      const request = api("details",item.section,item.id);
      highlightMetadata.set(key,request);
      request.then(data => {
        if (highlightMetadata.get(key) === request) {
          highlightMetadata.set(key,data || {});
          for (const url of [data?.cover,data?.backdrop]) warmHighlightImage(url);
          if (displayedHighlight?.id === item.id && displayedHighlight.section === item.section) renderHighlight();
        }
      }).catch(() => {
        if (highlightMetadata.get(key) === request) {
          highlightMetadata.set(key,{});
          if (displayedHighlight?.id === item.id && displayedHighlight.section === item.section) renderHighlight();
        }
      });
    }
  }

  function warmHighlightImage(url) {
    if (!url || highlightImages.has(url)) return;
    if (highlightImages.size >= 18) highlightImages.delete(highlightImages.keys().next().value);
    const art = new Image();
    art.referrerPolicy = "no-referrer";
    art.decoding = "async";
    art.src = url;
    art.decode().catch(() => {});
    highlightImages.set(url,art);
  }

  function renderHighlightDots() {
    highlightDots.hidden = !highlights.length;
    while (highlightDots.children.length > highlights.length) highlightDots.lastElementChild.remove();
    highlights.forEach((item,index) => {
      let button = highlightDots.children[index];
      if (!button) {
        button = element("button","highlight-dot");
        button.type = "button";
        button.addEventListener("click", () => showHighlight(index,true));
        highlightDots.append(button);
      }
      button.setAttribute("aria-label",`Destaque ${index+1} de ${highlights.length}, ${item.name}`);
      if (index === highlight) button.setAttribute("aria-current","true");
      else button.removeAttribute("aria-current");
    });
  }

  function renderHighlightBackdrop(item, key, details) {
    const url = details?.backdrop || item?.backdrop || "";
    const surface = find(".hero-backdrop");
    if (backdropRequest?.key !== key || backdropRequest.url !== url) {
      const request = {key, url, failed:false};
      backdropRequest = request;
      delete surface.dataset.ready;
      surface.replaceChildren();
      if (url) {
        const art = image(url);
        art.loading = "eager";
        const ready = (width, height) => {
          if (backdropRequest !== request) return;
          if (width / height >= 1.45) {
            art.hidden = false;
            surface.dataset.ready = "true";
          } else showAccent();
        };
        const cached = highlightImages.get(url);
        art.hidden = true;
        art.addEventListener("load", () => ready(art.naturalWidth, art.naturalHeight), {once:true});
        art.onerror = showAccent;
        surface.append(art);
        if (cached?.complete && cached.naturalWidth) ready(cached.naturalWidth,cached.naturalHeight);
      }
      function showAccent() {
        if (backdropRequest !== request) return;
        request.failed = true;
        surface.replaceChildren();
        renderHighlight();
      }
    }
    const accent = highlightAccents.get(key);
    heroSlide.style.setProperty("--hero-accent", typeof accent === "string" ? accent : "");
    if (item && details && !(details instanceof Promise) && (!url || backdropRequest.failed) &&
        (item.cover || details.cover) && !highlightAccents.has(key)) {
      const request = api("highlight_accent",item.section,item.id);
      highlightAccents.set(key,request);
      request.then(color => {
        if (highlightAccents.get(key) !== request) return;
        highlightAccents.set(key,/^#[a-f0-9]{6}$/i.test(color) ? color : "");
        if (backdropRequest?.key === key) renderHighlight();
      }).catch(() => {
        if (highlightAccents.get(key) === request) highlightAccents.set(key,"");
      });
    }
  }

  async function refreshHomeGuide() {
    if (!connected || currentPage !== "Início" || !catalogs.has("TV ao vivo") || homeGuideRequest || homePreferences.guide === false) return;
    const note = find("[data-home-guide-note]");
    const list = homeGuideList;
    if (!list.children.length) note.textContent = translated("Carregando programação…");
    const request = api("home_guide");
    homeGuideRequest = request;
    try {
      const result = await request;
      if (homeGuideRequest !== request) return;
      list.replaceChildren();
      find(".guide-live").hidden = !result.channels.some(channel => channel.program);
      note.textContent = result.channels.length ?
        (result.favorites ? translated("Favoritos e programação ao vivo") : translated("Programação ao vivo")) : translated("Nenhum canal disponível para o guia.");
      for (const channel of result.channels) {
        const button = element("button","home-guide-item");
        button.title = [channel.name, channel.program].filter(Boolean).join(" · ");
        button.type = "button";
        const logo = element("span","home-channel-logo");
        if (channel.cover) logo.append(image(channel.cover));
        else logo.append(element("span","home-channel-monogram",channel.name.slice(0,2).toUpperCase()));
        logo.setAttribute("aria-hidden","true");
        const labels = element("span","home-channel-labels");
        labels.append(element("span","meta",channel.name),
          element("strong","",channel.program || translated("Programação indisponível")));
        button.append(logo, labels);
        button.onclick = async () => {
          await navigate("TV ao vivo");
          const selectedChannel = currentItems().find(item => item.id === channel.id);
          if (selectedChannel) await tune(selectedChannel);
        };
        list.append(button);
      }
    } catch {
      if (homeGuideRequest === request && !list.children.length) note.textContent = translated("Programação indisponível no momento.");
    } finally {
      if (homeGuideRequest === request) {
        homeGuideRequest = null;
        scheduleHomeFit();
      }
    }
  }

  function showHighlight(index, manual = false, offset = 0) {
    if (highlights.length < 2) return;
    if (manual) manualHighlightAt = Date.now();
    const next = (index + highlights.length) % highlights.length;
    if (next === highlight) return;
    if (highlightMotion) {
      queuedHighlight = {index,manual};
      return;
    }
    const direction = index > highlight ? 1 : -1;
    const staticInterface = root.hasAttribute("data-static-interface");
    const outgoing = staticInterface ? null : heroSlide.cloneNode(true);
    highlight = next;
    renderHighlight();
    if (!outgoing) return;
    outgoing.classList.add("hero-slide-outgoing");
    outgoing.inert = true;
    outgoing.setAttribute("aria-hidden","true");
    for (const node of outgoing.querySelectorAll("[id]")) node.removeAttribute("id");
    for (const art of outgoing.querySelectorAll("img")) art.loading = "eager";
    heroStage.append(outgoing);
    const distance = heroStage.clientWidth * direction;
    const slide = (node, start, end) => node.animate([
      {transform:`translate3d(${start}px,0,0)`},
      {transform:`translate3d(${end}px,0,0)`}
    ], {duration:360,easing:"cubic-bezier(.23,.75,.24,1)",fill:"both"});
    const incoming = slide(heroSlide,distance + offset,0);
    const leaving = slide(outgoing,offset,-distance);
    const motion = {incoming,leaving,outgoing};
    highlightMotion = motion;
    incoming.finished.then(() => {
      if (highlightMotion !== motion) return;
      clearHighlightMotion();
      const queued = queuedHighlight;
      queuedHighlight = undefined;
      if (queued) showHighlight(queued.index,queued.manual);
    }).catch(() => {});
  }

  function clearHighlightMotion() {
    if (!highlightMotion) return;
    const {incoming,leaving,outgoing} = highlightMotion;
    highlightMotion = undefined;
    incoming.cancel();
    leaving.cancel();
    outgoing.remove();
    renderHighlight();
  }

  function applyMotionSettings() {
    const staticInterface = lightModeSetting.checked || reduceMotion.matches;
    root.toggleAttribute("data-static-interface", staticInterface);
    if (staticInterface) {
      queuedHighlight = undefined;
      clearHighlightMotion();
    }
    space.dataset.motion = motionSetting.checked && !staticInterface ? "on" : "off";
    motionSetting.disabled = rotationSetting.disabled = staticInterface;
    const rotationButton = find("[data-pause-highlights]");
    rotationButton.hidden = staticInterface || highlights.length < 2;
    labelControl(rotationButton, rotationSetting.checked ? translated("Pausar destaques") : translated("Girar destaques"));
    showControlIcon(rotationButton.firstElementChild,rotationSetting.checked ? "pause" : "play");
    clearInterval(highlightTimer);
    if (rotationSetting.checked && !staticInterface) {
      highlightTimer = setInterval(() => {
        if (currentPage === "Início" && !find("dialog[open]") &&
            !hero.contains(document.activeElement) && !document.hidden && !highlightDrag &&
            Date.now() - manualHighlightAt >= 9000) showHighlight(highlight + 1);
      }, 9000);
    }
  }

  function render() {
    const home = currentPage === "Início";
    const live = currentPage === "TV ao vivo";
    const catalog = isCatalogPage(currentPage);
    const myList = currentPage === listPage;
    const toolbar = find(".toolbar");
    const searchParent = live ? find(".tuner") : catalog ? find(".catalog-options") : toolbar;
    if (searchField.parentElement !== searchParent) searchParent.firstElementChild.after(searchField);
    find(".shell").classList.toggle("is-home",home);
    find(".shell").classList.toggle("is-tv",live);
    find(".shell").classList.toggle("is-catalog",catalog);
    toolbar.hidden = home || live || catalog;
    searchField.hidden = home || myList && catalogTab === "queue";
    find("[data-heading]").textContent = labels()[["Início","TV ao vivo","Filmes","Séries"].indexOf(currentPage)] || currentPage;
    search.placeholder = labels()[live ? 11 : 10];
    search.setAttribute("aria-label", search.placeholder);
    find("[data-home]").hidden = !home;
    find(".live-layout").hidden = !live;
    find(".catalog-layout").hidden = !catalog;
    find(".catalog-layout").classList.toggle("is-personal-list",myList);
    find("#cinenauta-shelf-title").textContent = myList ? listLabel() : labels()[catalogNames.indexOf(currentPage)+2];
    find(".shelf").hidden = Boolean(detail);
    find(".movie-detail").hidden = !detail;
    for (const button of pages) {
      const active = button.dataset.page === currentPage;
      button.classList.toggle("active",active);
      if (active) button.setAttribute("aria-current","page");
      else button.removeAttribute("aria-current");
    }
    if (live) renderChannels();
    if (catalog) renderCatalog();
    if (home) renderHomeShelves();
    updateVideo();
  }

  async function navigate(page, stop = true) {
    if (page === currentPage) return;
    pageState.set(currentPage,{catalogTab,channelTab,catalogCategory,offset,query:search.value,
      sort:catalogSort.value,scroll:catalogScroll.scrollTop});
    if (tvExpanded) setTvFullscreen(false);
    const stopping = viewing && stop && !vodPip ? stopPlayback() : null;
    currentPage = page;
    if (page !== "Início") {
      queuedHighlight = undefined;
      clearHighlightMotion();
    }
    detail = null;
    const saved = pageState.get(page);
    catalogTab = saved?.catalogTab || (page === listPage ? "queue" : "all");
    channelTab = saved?.channelTab || "all";
    catalogCategory = saved?.catalogCategory || "";
    offset = saved?.offset || 0;
    search.value = saved?.query || "";
    catalogSort.value = saved?.sort || "";
    castResult = undefined;
    catalogScroll.scrollTop = 0;
    window.scrollTo(0,0);
    render();
    if (page === "Início") {
      renderHighlight();
      refreshHomeGuide();
      updateHomeCatalogs();
    }
    if (page === listPage) await Promise.all(catalogNames.map(name=>loadCatalog(name)));
    else if (catalogNames.includes(page) || page === "TV ao vivo") await loadCatalog(page);
    if (currentPage === page && saved?.scroll && isCatalogPage(page)) {
      while (catalogScroll.scrollHeight - catalogScroll.clientHeight < saved.scroll &&
          find(".cards").childElementCount < visibleCatalogItems.length) appendCatalogCards();
      catalogScroll.scrollTop = saved.scroll;
    }
    if (currentPage === page && search.value) queueCastSearch();
    await stopping;
  }

  function pagination(selector,count) {
    const controls = find(selector);
    const size = pageSize[currentPage];
    const pagesCount = Math.max(1,Math.ceil(count/size));
    offset = Math.min(offset,pagesCount-1);
    controls.hidden = pagesCount < 2;
    controls.querySelector("output").textContent = (offset+1) + " / " + pagesCount;
    controls.querySelector("[data-page-by='-1']").disabled = offset === 0;
    controls.querySelector("[data-page-by='1']").disabled = offset+1 >= pagesCount;
    return offset * size;
  }

  function emptyMessage(kind) {
    if (errors.has(currentPage)) return errors.get(currentPage);
    if (!connected) return translated("Conecte uma fonte para carregar o conteúdo.");
    if (inflight.has(currentPage)) return translated(kind === "canais" ? "Carregando canais…" : "Carregando títulos…");
    return kind === "canais" ? translated("Nenhum canal encontrado.") : library().notFound;
  }

  function renderChannels() {
    const entries = currentItems();
    const options = ["", ...new Set(entries.map(item => item.category))];
    if (category.dataset.size !== String(options.length)) {
      category.replaceChildren(...options.map(name => new Option(name || translated("Todas as categorias"), name)));
      category.dataset.size = String(options.length);
    }
    category.options[0].textContent = translated("Todas as categorias");
    category.value = catalogCategory;
    const query = normalize(search.value.trim());
    const filtered = entries.filter(item => (!catalogCategory || item.category === catalogCategory) &&
      (channelTab === "all" || item.favorite) && item.queryName.includes(query));
    find("[data-channel-count]").textContent = translated(filtered.length===1 ? "{value} canal" : "{value} canais",filtered.length);
    find("[data-no-channels]").hidden = filtered.length !== 0;
    find("[data-no-channels]").textContent = emptyMessage("canais");
    const recover = find("[data-tv-recover]");
    const failed = errors.has(currentPage);
    recover.hidden = Boolean(filtered.length || connected && !failed && !query && !catalogCategory && channelTab==="all" ||
      inflight.has(currentPage));
    recover.textContent = !connected ? translated("Conectar fonte") : translated(failed ? "Tentar novamente" : "Limpar filtros");
    recover.onclick = !connected ? showSourcePicker : failed ? ()=>loadCatalog("TV ao vivo",true) : ()=>{
      search.value = "";
      catalogCategory = "";
      channelTab = "all";
      offset = 0;
      renderChannels();
    };
    const start = pagination("[data-tv-pages]",filtered.length);
    const list = find(".channel-list");
    const scrollTop = list.scrollTop;
    const focusedId = document.activeElement?.dataset?.channel;
    list.replaceChildren();
    for (const item of filtered.slice(start,start+pageSize[currentPage])) {
      const button = element("button","channel");
      button.type = "button";
      button.dataset.channel = item.id;
      button.setAttribute("aria-pressed",String(selected?.id === item.id));
      const labels = element("span");
      labels.append(element("strong","",item.name),element("small","",item.category));
      button.append(element("span","channel-id",item.name.trim().split(/\s+/).slice(0,2).map(word=>word[0]).join("").toUpperCase()), labels);
      button.onclick = () => tune(item);
      list.append(button);
      if (item.id === focusedId) button.focus({preventScroll:true});
    }
    list.scrollTop = scrollTop;
    for (const button of all("[data-channel-filter]")) button.setAttribute("aria-pressed",String(button.dataset.channelFilter === channelTab));
    renderTvPlayer();
  }

  const isTvPlaying = () => viewing?.kind === "tv";
  function renderTvPlayer() {
    const playback = isTvPlaying() ? state.state : "idle";
    find(".screen-image").dataset.state = playback;
    find(".on-air").hidden = playback !== "playing";
    find(".tv-spinner").hidden = playback !== "loading";
    find(".screen-caption").classList.toggle("quiet",playback === "playing");
    find(".screen-caption").hidden = ["playing","paused"].includes(playback);
    find("[data-tv-status]").textContent = {loading:translated("Abrindo canal…"),paused:support()[21],
      idle:translated("Selecione um canal para assistir."),ended:translated("A transmissão foi interrompida."),
      error:state.message || translated("Não foi possível abrir este canal.")}[playback] || "";
    find("[data-tv-retry]").hidden = !selected || !["ended","error"].includes(playback);
    find("[data-toggle]").disabled = !["playing","paused"].includes(playback);
    labelControl(find("[data-toggle]"),support()[playback==="paused" ? 4 : 3]);
    find("[data-tv-play]").hidden = playback !== "paused";
    find("[data-tv-pause]").hidden = playback === "paused";
    find("[data-channel-title]").textContent = selected?.name || labels()[1];
    const now = Date.now()/1000;
    const current = guide.find(item=>item.start && item.end && item.start<=now && item.end>now);
    const next = guide.find(item=>item.start>now) || guide.find(item=>!item.current && !item.start);
    for (const [item,key,selector] of [[current,"now","program"],[next,"next","next"]]) {
      const title = find("[data-channel-"+selector+"]");
      title.textContent = item?.title || (key==="now" ? translated("Programação indisponível") : "");
      title.title = item?.title || "";
      const clock = find("[data-epg-"+key+"]");
      clock.textContent = item?.start ? new Date(item.start*1000).toLocaleTimeString(uiLanguage.value,{hour:"2-digit",minute:"2-digit"}) : "";
      clock.hidden = !item?.start;
    }
    find(".next-show").hidden = !next;
    const programProgress = find("[data-epg-progress]");
    programProgress.hidden = !current;
    if (current) {
      if (!programProgress.firstElementChild) {
        const bar = progress(0);
        bar.setAttribute("aria-label",translated("Progresso do programa atual"));
        programProgress.append(bar);
      }
      const percent = Math.round(100*(now-current.start)/(current.end-current.start));
      programProgress.firstElementChild.firstElementChild.style.width = percent+"%";
      programProgress.firstElementChild.setAttribute("aria-valuenow",String(percent));
    }
    const favorite = find("[data-favorite]");
    favorite.disabled = !selected;
    favorite.setAttribute("aria-pressed",String(Boolean(selected?.favorite)));
    labelControl(favorite,selected?.favorite ? translated("Remover canal dos favoritos") : translated("Adicionar canal aos favoritos"));
    showControlIcon(favorite.firstElementChild,selected?.favorite ? "star-filled" : "star");
  }

  async function tune(item) {
    if (currentPage !== "TV ao vivo") return;
    if (vodPip) await setVodPip(false,false);
    selected = item;
    guide = [];
    const request = {kind:"tv",item};
    viewing = request;
    state = {state:"loading"};
    showVideoControls();
    renderChannels();
    updateVideo();
    api("guide",item.id).catch(()=>[]).then(list => {
      if (selected === item) {guide = list; renderTvPlayer();}
    });
    if (currentVolume!==initialVolume) setVolume(initialVolume);
    const result = await api("play","TV ao vivo",item.id).catch(()=>({error:translated("Não foi possível abrir este canal.")}));
    if (viewing !== request) return;
    if (result.error) state = {state:"error",message:result.error};
    else request.revision = result.revision;
    renderTvPlayer();
  }

  const categoryCopy = {
    ...locales.categories,
    "pt-BR": ["Buscar categoria","Nenhuma categoria encontrada.","Acesso rápido","Gêneros","Tipos de série","Plataformas","Coleções","Idioma e qualidade","Outras categorias"],
    "en-US": ["Search categories","No categories found.","Quick access","Genres","Series types","Platforms","Collections","Language and quality","Other categories"],
    "es-ES": ["Buscar categoría","No se encontraron categorías.","Acceso rápido","Géneros","Tipos de series","Plataformas","Colecciones","Idioma y calidad","Otras categorías"]
  };
  const categoryKinds = ["quick","genres","types","platforms","collections","formats","other"];
  const quickCopy = {
    "pt-BR": {edit:"Personalizar acesso rápido",hint:"Escolha as categorias que ficam no topo desta seção.",empty:"Nenhuma categoria fixada.",save:"Salvar",reset:"Restaurar padrão",cancel:"Cancelar"},
    "en-US": {edit:"Customize quick access",hint:"Choose which categories appear at the top of this section.",empty:"No pinned categories.",save:"Save",reset:"Restore defaults",cancel:"Cancel"},
    "es-ES": {edit:"Personalizar acceso rápido",hint:"Elige las categorías que aparecen al principio de esta sección.",empty:"No hay categorías fijadas.",save:"Guardar",reset:"Restaurar valores predeterminados",cancel:"Cancelar"}
  };
  const quickDialog = find("[data-quick-categories]");
  const quickSearch = find("[data-quick-search]");
  const quickOptions = find("[data-quick-options]");
  let quickSelection;
  const genreNames = /\b(acao|accion|action|animacao|animation|infantil|aventura|adventure|comedia|comedy|crime|documentar\w*|drama|familia|family|fantasia|fantasy|faroeste|western|ficcao|fiction|guerra|war|misterio|mystery|musical|romance|suspense|thriller|terror|horror|religiosos?)\b/;
  const seriesTypes = /\b(animes?|desenhos|doramas?|k[- ]?dramas?|kids|manga|novelas?|reality|tokusatsu|turcas?|minisseries)\b/;
  const platforms = /\b(netflix|amazon|prime video|apple tv|disney|globoplay|crunchyroll|discovery|paramount|hbo|max|star|viki|sbt|brasil paralelo|claro video|univer|lionsgate|funimation|reelshort|outros streams|pluto|youtube|hulu|peacock|showtime|mubi)\b/;

  function classifyCategory(name, section) {
    const label = name.replace(/^(?:filmes?|movies?|s[ée]ries?|tv shows?)\s*[|:›–—-]\s*/i,"").trim() || name;
    const key = normalize(label).replace(/[^a-z0-9]+/g," ").trim();
    const collection = label.match(/^(?:coleç(?:ão|ões)|colec(?:ao|oes)|collections?|colecci[oó]n(?:es)?)\b\s*(?:[|:›–—-]\s*)?(.*)$/i);
    if (collection) {
      return {kind:"collections",label:collection[1].trim() || label};
    }
    if (/^(marvel|dc comics)$/.test(key)) return {kind:"collections",label};
    const quick = [/\b(lancamentos?|estrenos?|new releases?)\b/, /\b(tops?|em alta|popular|trending|destaques?|destacados?)\b/, /\b(classicos?|clasicos?|classics?)\b/];
    const rank = quick.findIndex(pattern=>pattern.test(key));
    if (rank>=0 && !seriesTypes.test(key)) return {kind:"quick",label,rank};
    if (/\b(4k|uhd|fhd|hdr|1080p|2160p|legendad[oa]s?|dublage[mn]|dub\w*|subtit\w*)\b/.test(key)) return {kind:"formats",label};
    if (seriesTypes.test(key)) return {kind:section==="Séries" ? "types" : "genres",label};
    if (platforms.test(key)) return {kind:"platforms",label};
    if (genreNames.test(key)) return {kind:"genres",label};
    return {kind:"other",label};
  }

  function chooseCategory(name) {
    catalogCategory = name;
    if (catalogTab==="queue") catalogTab = "all";
    search.value = "";
    castResult = undefined;
    catalogScroll.scrollTop = 0;
    detail = null;
    render();
    if (find(".catalog-layout").classList.contains("show-categories")) setCategoryPanel(false);
  }

  function setCategoryPanel(open) {
    const toggle = find("[data-show-categories]");
    find(".catalog-layout").classList.toggle("show-categories",open);
    toggle.setAttribute("aria-expanded",String(open));
    (open ? find(".category-all") : toggle).focus();
  }

  function filterCatalogCategories() {
    const query = normalize(categorySearch.value.trim());
    const list = find(".category-list");
    let matches = 0;
    for (const group of list.querySelectorAll(".category-group")) {
      const groupMatch = query && normalize(group.firstElementChild.textContent).includes(query);
      let visible = 0;
      for (const button of group.querySelectorAll("button")) {
        button.hidden = Boolean(query && !groupMatch && !button.dataset.categoryQuery.includes(query));
        if (!button.hidden) visible++;
      }
      matches += visible;
      group.hidden = group.dataset.kind !== "quick" && !visible;
    }
    const empty = list.querySelector(":scope > .category-empty");
    if (empty) empty.hidden = !query || matches>0;
  }

  function quickCategoryKey() {
    return "quickCategories:" + homeProfile + ":" + currentPage;
  }

  function savedQuickCategories() {
    try {
      const saved = JSON.parse(preferences.getItem(quickCategoryKey()));
      return Array.isArray(saved) ? saved.filter(name=>typeof name==="string") : null;
    } catch { return null; }
  }

  function filterQuickOptions() {
    const query = normalize(quickSearch.value.trim());
    let found = false;
    for (const option of quickOptions.children) {
      option.hidden = !option.dataset.categoryQuery.includes(query);
      found ||= !option.hidden;
    }
    find("[data-quick-no-results]").hidden = found;
  }

  function showQuickCategories(categories, pinned) {
    const copy = Object.fromEntries(Object.entries(quickCopy["pt-BR"]).map(([key,phrase])=>[key,translated(phrase)]));
    const strings = categoryCopy[uiLanguage.value] || categoryCopy["pt-BR"];
    find("#quick-categories-title").textContent = copy.edit;
    find("[data-quick-instructions]").textContent = copy.hint;
    find("[data-quick-save]").textContent = copy.save;
    find("[data-quick-default]").textContent = copy.reset;
    find("[data-quick-cancel]").textContent = copy.cancel;
    find("[data-quick-no-results]").textContent = strings[1];
    quickSearch.placeholder = strings[0];
    quickSearch.setAttribute("aria-label",strings[0]);
    quickSearch.value = "";
    quickSelection = new Set(pinned);
    quickOptions.replaceChildren();
    const labels = new Set();
    for (const {name,label} of categories) {
      const option = element("label","quick-category-option");
      option.dataset.categoryQuery = normalize(name+" "+label);
      const checkbox = element("input");
      checkbox.type = "checkbox";
      checkbox.value = name;
      checkbox.checked = quickSelection.has(name);
      checkbox.onchange = () => checkbox.checked ? quickSelection.add(name) : quickSelection.delete(name);
      option.append(checkbox,element("span","",labels.has(label) ? name : label));
      labels.add(label);
      quickOptions.append(option);
    }
    filterQuickOptions();
    quickDialog.showModal();
    quickOptions.scrollTop = 0;
  }

  function saveQuickCategories(selection) {
    preferences.setItem(quickCategoryKey(),JSON.stringify(selection));
    quickDialog.close();
    delete find(".category-list").dataset.categories;
    render();
    find("[data-edit-quick]")?.focus();
  }

  quickSearch.oninput = filterQuickOptions;
  find("[data-quick-form]").onsubmit = event => {
    event.preventDefault();
    saveQuickCategories([...quickSelection]);
  };
  find("[data-quick-default]").onclick = () => saveQuickCategories(null);
  find("[data-quick-cancel]").onclick = () => quickDialog.close();

  function renderCatalogCategories(catalog) {
    const categories = [...new Set(catalog.map(item=>item.category).filter(Boolean))];
    const list = find(".category-list");
    const strings = categoryCopy[uiLanguage.value] || categoryCopy["pt-BR"];
    const key = JSON.stringify([currentPage,homeProfile,uiLanguage.value,categories]);
    if (list.dataset.categories !== key) {
      if (list.dataset.section !== currentPage) {
        categorySearch.value = "";
        list.scrollTop = 0;
      }
      list.dataset.section = currentPage;
      list.dataset.categories = key;
      categorySearch.placeholder = strings[0];
      categorySearch.setAttribute("aria-label",strings[0]);
      const quickText = {edit:translated("Personalizar acesso rápido"),empty:translated("Nenhuma categoria fixada.")};
      const entries = categories.map(name=>({...classifyCategory(name,currentPage),name}));
      const automatic = entries.filter(entry=>entry.kind==="quick").sort((a,b)=>a.rank-b.rank).map(entry=>entry.name);
      const saved = savedQuickCategories();
      const pinned = saved ?? automatic;
      const byName = new Map(entries.map(entry=>[entry.name,entry]));
      const pinnedEntries = pinned.map(name=>byName.get(name)).filter(Boolean);
      const grouped = new Map(categoryKinds.map(kind=>[kind,[]]));
      grouped.set("quick",pinnedEntries);
      const pinnedNames = new Set(pinned);
      for (const entry of entries) {
        if (!pinnedNames.has(entry.name)) grouped.get(entry.kind==="quick" ? "other" : entry.kind).push(entry);
      }
      list.replaceChildren();
      for (const [index,kind] of categoryKinds.entries()) {
        const rowsInGroup = grouped.get(kind);
        if (!rowsInGroup.length && (kind!=="quick" || !entries.length)) continue;
        const group = element("section","category-group");
        group.dataset.group = currentPage + ":" + kind;
        group.dataset.kind = kind;
        const heading = element("h3","",strings[index+2]);
        const rows = element("div","category-group-items");
        const labels = new Set();
        for (const {label,name} of rowsInGroup) {
          const button = element("button","",labels.has(label) ? name : label);
          labels.add(label);
          button.type = "button";
          button.dataset.category = name;
          button.dataset.categoryQuery = normalize(label+" "+name);
          button.onclick = () => chooseCategory(name);
          rows.append(button);
        }
        if (!rowsInGroup.length) rows.append(element("p","category-empty",quickText.empty));
        group.append(heading,rows);
        if (kind==="quick") {
          const row = element("div","category-quick");
          const edit = element("button","quick-edit");
          edit.type = "button";
          edit.dataset.editQuick = "";
          edit.title = quickText.edit;
          edit.setAttribute("aria-label",quickText.edit);
          edit.onclick = () => showQuickCategories(entries,pinned);
          row.append(group,edit);
          list.append(row);
        } else list.append(group);
      }
      const empty = element("p","category-empty",strings[1]);
      empty.setAttribute("role","status");
      list.append(empty);
      filterCatalogCategories();
    }
    find(".category-all").textContent = library().all;
    for (const button of all(".catalog-categories [data-category]")) {
      button.setAttribute("aria-pressed",String(button.dataset.category===catalogCategory));
    }
  }

  categorySearch.oninput = filterCatalogCategories;
  find("[data-active-category]").onclick = () => {
    catalogCategory = "";
    catalogScroll.scrollTop = 0;
    renderCatalog();
    search.focus();
  };
  find("[data-show-categories]").onclick = () => setCategoryPanel(true);
  find("[data-close-categories]").onclick = () => setCategoryPanel(false);
  find(".category-all").onclick = () => {
    categorySearch.value = "";
    filterCatalogCategories();
    chooseCategory("");
  };

  function renderCatalog(refreshFolders = true) {
    const catalog = currentItems();
    const copy = library();
    const queueCount = find("[data-queue-count]");
    queueCount.hidden = !watchQueue.length;
    queueCount.textContent = watchQueue.length;
    if (catalogCategory && !catalog.some(item=>item.category===catalogCategory)) catalogCategory = "";
    renderCatalogCategories(catalog);
    if (detail) {renderDetail();return;}
    for (const button of all("[data-catalog-tab]")) button.setAttribute("aria-pressed",String(button.dataset.catalogTab===catalogTab));
    const cards = find(".cards");
    const empty = find("[data-catalog-empty]");
    const emptyText = find("[data-no-titles]");
    const recover = find("[data-catalog-recover]");
    const myList = currentPage === listPage;
    find(".list-navigation").hidden = !myList;
    const historyOpen = myList && catalogTab === "history";
    find(".catalog-layout").dataset.listView = myList ? listView : "";
    find(".list-filters").hidden = !historyOpen;
    find(".list-toolbar").hidden = !myList;
    for (const button of all("[data-history-filter]"))
      button.setAttribute("aria-pressed",String(button.dataset.historyFilter === historyFilter));
    for (const button of all("[data-list-view]"))
      button.setAttribute("aria-pressed",String(button.dataset.listView === listView));
    find(".catalog-tools").hidden = myList;
    const activeCategory = find("[data-active-category]");
    activeCategory.hidden = myList || !catalogCategory;
    activeCategory.firstElementChild.textContent = catalogCategory;
    labelControl(activeCategory,translated("Limpar categoria") + " · " + catalogCategory);
    searchField.hidden = myList && catalogTab === "queue";
    const queueOpen = myList && catalogTab === "queue";
    find(".queue-sidebar").hidden = !myList;
    find(".catalog-layout").classList.toggle("has-queue-sidebar",myList);
    if (myList && refreshFolders) renderQueueFolders();
    updateTitleSelection(queueOpen);
    const queueItems = find("[data-queue-items]");
    cards.hidden = queueOpen;
    queueItems.hidden = !queueOpen;
    if (queueOpen) {
      visibleCatalogItems = [];
      cards.replaceChildren();
      const items = queueFolder === "all" ? watchQueue : watchQueue.filter(item=>item.folder === queueFolder);
      empty.hidden = Boolean(items.length);
      emptyText.textContent = !connected ? emptyMessage("títulos") :
        queueFolder === "all" ? copy.emptyQueue : translated("Arraste títulos para esta pasta.");
      recover.hidden = connected;
      recover.textContent = translated("Conectar fonte");
      recover.onclick = showSourcePicker;
      find("[data-catalog-status]").textContent = `${items.length} ${items.length === 1 ? copy.title : copy.titles}`;
      renderQueue(items);
      return;
    }
    queueItems.replaceChildren();
    const query = normalize(search.value.trim());
    const matchedActors = castResult?.query === query ? castResult.ids : new Set();
    const filtered = catalog.filter(item => (!catalogCategory || item.category===catalogCategory) &&
      (!query || item.queryName.includes(query) || normalize(item.cast || "").includes(query) || matchedActors.has(item.id)) &&
      (!historyOpen || (historyFilter === "watched" ? isWatched(item) : item.last && !isWatched(item))) &&
      (!hideWatched.checked || catalogTab!=="all" || !item.watched || item.newEpisodes));
    if (historyOpen) filtered.sort((a,b)=>b.last-a.last);
    else if (catalogSort.value==="name") filtered.sort((a,b)=>a.name.localeCompare(b.name,uiLanguage.value));
    else if (catalogSort.value==="added") filtered.sort((a,b)=>b.added-a.added);
    cards.replaceChildren();
    empty.hidden = filtered.length !== 0;
    const failure = myList ? catalogNames.find(page=>errors.has(page)) : errors.has(currentPage) && currentPage;
    const loading = myList ? catalogNames.some(page=>inflight.has(page)) : inflight.has(currentPage);
    emptyText.textContent = !connected ? emptyMessage("títulos") : failure ? errors.get(failure) :
      loading ? translated("Carregando títulos…") : historyOpen && !query ?
        listCopy()[historyFilter === "watched" ? 6 : 5] : copy.notFound;
    recover.hidden = connected && !failure && (loading || !query && !catalogCategory);
    recover.textContent = !connected ? translated("Conectar fonte") : translated(failure ? "Tentar novamente" : "Limpar filtros");
    recover.onclick = !connected ? showSourcePicker : failure ? ()=>loadCatalog(failure,true) : ()=>{
      search.value = "";
      castResult = undefined;
      chooseCategory("");
    };
    visibleCatalogItems = filtered;
    find("[data-catalog-status]").textContent = `${filtered.length} ${filtered.length === 1 ? copy.title : copy.titles}` +
      (query && castResult?.query === query && castResult.limited ? " · " + copy.castLimited : "");
    appendCatalogCards();
  }

  function appendCatalogCards() {
    const cards = find(".cards");
    const copy = library();
    const start = cards.children.length;
    for (const item of visibleCatalogItems.slice(start,start+48)) {
      const card = element("button","poster");
      card.type = "button";
      card.dataset.titleId = item.id;
      card.dataset.titleSection = item.section;
      const art = element("span","poster-art");
      if (item.cover) art.append(image(item.cover));
      if (item.newEpisodes) {
        const badge = element("span","catalog-new",copy.newEpisodes);
        art.append(badge);
      }
      const label = element("span","poster-details");
      label.append(element("strong","",item.name));
      if (item.section !== "Filmes" && item.category) label.append(element("small","",item.category));
      const watched = currentPage === listPage ? isWatched(item) : item.watched && !item.newEpisodes;
      if (watched) art.append(watchedBadge(copy));
      if (item.progress && !watched) art.append(progress(item.progress));
      card.append(art,label);
      card.onclick = () => openTitle(item);
      const tile = element("div","catalog-tile");
      const star = element("button","icon-button list-star catalog-star");
      star.type = "button";
      star.dataset.savedSection = item.section;
      star.dataset.savedId = item.id;
      star.dataset.savedName = item.name;
      const icon = element("i");
      icon.dataset.lucide = "star";
      icon.setAttribute("aria-hidden","true");
      star.append(icon);
      updateListStar(star,item);
      star.onclick = ()=>toggleSaved(item);
      tile.append(card,star);
      cards.append(tile);
    }
  }

  const isSaved = item => watchQueue.some(entry=>entry.section===item.section && entry.id===item.id);

  const watchedBadge = copy => element("span","catalog-pill pill-watched","✓ " + copy.watched);
  const episodeQueueItem = (item,episode) => ({
    section:"Episódios", id:JSON.stringify([item.id,episode.id]), name:episode.name
  });

  function updateListStar(button,item) {
    const saved = isSaved(item);
    button.setAttribute("aria-pressed",String(saved));
    labelControl(button,saved ? library().remove : library().add);
    button.setAttribute("aria-label",button.title + " · " + item.name);
    showControlIcon(button.firstElementChild,saved ? "star-filled" : "star");
  }

  function syncListStars() {
    for (const button of all(".catalog-star,.episode-star")) {
      updateListStar(button,{section:button.dataset.savedSection,id:button.dataset.savedId,name:button.dataset.savedName});
    }
    if (detail) updateListStar(find("[data-film-queue]"),detail.item);
  }

  const toggleSaved = item => changeQueue(item,isSaved(item) ? "remove" : "add");

  function markQueueDrop(target, position) {
    if (markedDrop && markedDrop !== target) delete markedDrop.dataset.drop;
    markedDrop = target;
    if (target) target.dataset.drop = position;
  }

  function renderQueueFolders() {
    const folders = find("[data-queue-folders]");
    folders.replaceChildren();
    find("[data-new-folder]").disabled = !connected;
    const canEdit = catalogTab === "queue" && typeof queueFolder === "number";
    find(".queue-folder-actions").hidden = !canEdit;
    for (const {id,name,icon:folderIcon,color} of [{id:"all",name:translated("Todos os salvos")}, {id:null,name:translated("Sem pasta")}, ...queueFolders]) {
      const button = element("button","queue-folder");
      button.type = "button";
      const icon = element("i");
      icon.dataset.lucide = id === "all" ? "library-big" : id === null ? "clapperboard" : folderIcon || "folder";
      button.dataset.folderId = String(id);
      button.dataset.folderColor = color || "default";
      icon.setAttribute("aria-hidden","true");
      showControlIcon(icon,icon.dataset.lucide);
      const count = id === "all" ? watchQueue.length : watchQueue.filter(item=>item.folder === id).length;
      button.append(icon,element("span","queue-folder-name",name),element("span","queue-folder-count",String(count)));
      button.title = name;
      button.setAttribute("aria-pressed",String(catalogTab === "queue" && queueFolder === id));
      button.onclick = () => {
        resetTitleSelection();
        queueFolder = id;
        catalogTab = "queue";
        setFolderEditor();
        catalogScroll.scrollTop = 0;
        renderCatalog(false);
        for (const node of folders.children) node.setAttribute("aria-pressed",String(node===button));
        find(".queue-folder-actions").hidden = typeof id !== "number";
      };
      if (typeof id === "number") {
        button.ondblclick = () => {
          const folder = queueFolders.find(item=>item.id === id);
          if (folder) setFolderEditor(true,folder);
        };
      }
      if (id !== "all") {
        button.ondragover = event => {
          if (!queueDrag) return;
          event.preventDefault();
          event.dataTransfer.dropEffect = "move";
          markQueueDrop(button,"folder");
        };
        button.ondragleave = event => {
          if (!button.contains(event.relatedTarget)) delete button.dataset.drop;
        };
        button.ondrop = async event => {
          if (!queueDrag) return;
          event.preventDefault();
          const {titles} = queueDrag;
          finishQueueDrag();
          if (await updateQueue("organize_queue","folder",{titles,folder:id})) {
            resetTitleSelection();
            updateTitleSelection(currentPage === listPage && catalogTab === "queue" && !detail);
          }
        };
      }
      folders.append(button);
    }
  }

  function finishQueueDrag() {
    if (queueDrag) {
      for (const row of all(".queue-row.is-dragging")) row.classList.remove("is-dragging");
      delete queueDrag.source.dataset.dragCount;
      queueDrag = undefined;
    }
    markQueueDrop(null);
  }

  function queueDropPosition(event,row) {
    const box = row.getBoundingClientRect();
    return listView === "compact" ? event.clientY >= box.top + box.height/2 :
      event.clientX >= box.left + box.width/2;
  }

  function renderQueue(items) {
    const copy = library();
    const bySection = new Map(catalogNames.map(section=>[section,new Map((catalogs.get(section) || []).map(item=>[item.id,item]))]));
    const list = find("[data-queue-items]");
    list.replaceChildren();
    items.forEach((entry,index) => {
      const row = element("li","queue-row");
      row.draggable = true;
      row.dataset.queueKey = queueTitleKey(entry);
      row.ondragstart = event => {
        if (queueChanging || event.target.closest(".queue-remove")) {
          event.preventDefault();
          return;
        }
        const grouped = selectedTitles.has(row.dataset.queueKey);
        const titles = grouped ? [...selectedTitles.values()] : [[entry.section,entry.id]];
        queueDrag = {entry,titles,source:row};
        event.dataTransfer.setData("text/plain",titles.length > 1 ? `${titles.length} títulos` : entry.name);
        event.dataTransfer.effectAllowed = "move";
        if (titles.length > 1) row.dataset.dragCount = String(titles.length);
        for (const card of list.children) {
          if (card === row || grouped && selectedTitles.has(card.dataset.queueKey)) card.classList.add("is-dragging");
        }
      };
      row.ondragend = finishQueueDrag;
      row.ondragover = event => {
        if (!queueDrag || queueDrag.titles.length > 1 || queueDrag.entry === entry) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = "move";
        markQueueDrop(row,queueDropPosition(event,row) ? "after" : "before");
      };
      row.ondragleave = event => {
        if (!row.contains(event.relatedTarget)) delete row.dataset.drop;
      };
      row.ondrop = event => {
        if (!queueDrag || queueDrag.titles.length > 1 || queueDrag.entry === entry) return;
        event.preventDefault();
        const {section,id} = queueDrag.entry;
        finishQueueDrag();
        updateQueue("organize_queue","move",{
          section,id,targetSection:entry.section,targetId:entry.id,after:queueDropPosition(event,row)
        });
      };
      const episodeId = entry.section === "Episódios" ? JSON.parse(entry.id) : null;
      const item = episodeId ? bySection.get("Séries")?.get(episodeId[0]) : bySection.get(entry.section)?.get(entry.id);
      const title = element("button","queue-title");
      title.type = "button";
      title.setAttribute("aria-pressed",String(selectedTitles.has(row.dataset.queueKey)));
      const name = (episodeId ? entry.name : item?.name) || entry.name || copy.unavailable;
      const art = element("span","poster-art");
      if (item?.cover) {
        const cover = image(item.cover);
        cover.draggable = false;
        art.append(cover);
      }
      if (item && !episodeId && isWatched(item)) art.append(watchedBadge(copy));
      const text = element("span","queue-copy");
      const heading = element("strong","",name);
      heading.title = name;
      text.append(heading);
      const type = episodeId ? item?.name || support()[1] : labels()[entry.section === "Filmes" ? 2 : 3];
      if (entry.section !== "Filmes") text.append(element("span","meta",item ? type : copy.unavailable));
      else if (!item) title.title = copy.unavailable;
      if (item?.progress && !episodeId && !isWatched(item)) art.append(progress(item.progress));
      title.append(art,text);
      const check = element("span","queue-select-mark","✓");
      check.setAttribute("aria-hidden","true");
      art.append(check);
      const toggle = () => {
        if (queueChanging) return;
        const key = row.dataset.queueKey;
        if (selectedTitles.has(key)) selectedTitles.delete(key);
        else selectedTitles.set(key,[entry.section,entry.id]);
        updateTitleSelection(true);
      };
      title.onclick = event => {
        if (event.ctrlKey || event.metaKey) toggle();
        else if (item) {
          resetTitleSelection();
          openTitle(item,episodeId?.[1]);
        }
      };
      title.onkeydown = event => {
        if (event.code !== "Space" || !(event.ctrlKey || event.metaKey)) return;
        event.preventDefault();
        toggle();
      };
      const remove = element("button","icon-button queue-remove");
      remove.type = "button";
      const close = element("i");
      close.dataset.lucide = "close";
      close.setAttribute("aria-hidden","true");
      showControlIcon(close,"close");
      remove.append(close);
      labelControl(remove,copy.remove + " · " + name);
      remove.disabled = queueChanging;
      remove.onclick = async () => {
        if (!await changeQueue(entry,"remove")) return;
        (list.children[Math.min(index,list.children.length-1)]?.querySelector(".queue-remove") ||
          find('[data-catalog-tab="queue"]')).focus();
      };
      row.append(title);
      row.append(remove);
      list.append(row);
    });
  }

  async function loadWatchQueue() {
    const request = api("watch_queue");
    queueRequest = request;
    const result = await request.catch(()=>({}));
    if (queueRequest !== request || !Array.isArray(result.items)) return;
    watchQueue = result.items;
    queueFolders = result.folders || [];
    if (isCatalogPage(currentPage)) renderCatalog();
  }

  function changeQueue(item, action) {
    return updateQueue("change_queue",item.section,item.id,action);
  }

  async function updateQueue(method,...args) {
    if (queueChanging) return false;
    queueChanging = true;
    const profile = homeProfile;
    queueRequest = undefined;
    try {
      const result = await api(method,...args);
      if (homeProfile !== profile) return false;
      if (!Array.isArray(result.items)) {
        message(library().queue,result.error);
        return false;
      }
      watchQueue = result.items;
      if (result.folders) {
        queueFolders = result.folders;
        if (typeof queueFolder === "number" && !queueFolders.some(folder=>folder.id === queueFolder)) queueFolder = null;
      }
      return true;
    } catch {
      return false;
    } finally {
      queueChanging = false;
      if (currentPage === listPage && catalogTab === "queue" && !detail) renderCatalog();
      else syncListStars();
    }
  }

  function queueCastSearch() {
    clearTimeout(castWait);
    castResult = undefined;
    const raw = search.value.trim();
    const query = normalize(raw);
    const section = currentPage;
    if (!catalogNames.includes(section) || raw.length < 3) return;
    castWait = setTimeout(async () => {
      const result = await api("search_cast",section,raw).catch(()=>({ids:[],limited:true}));
      if (currentPage === section && normalize(search.value.trim()) === query) {
        castResult = {query,ids:new Set(result.ids),limited:result.limited};
        renderCatalog();
      }
    },350);
  }

  async function openTitle(item,episodeId) {
    if (item.section !== currentPage && currentPage !== listPage) await navigate(item.section);
    const request = {item, episodeArtwork: new Map(), scroll:catalogScroll.scrollTop};
    detail = request;
    find(".movie-detail").scrollTop = 0;
    episodeRail.scrollLeft = 0;
    render();
    find("[data-film-back]").focus();
    const result = await api("details",item.section,item.id).catch(()=>({error:translated("Não foi possível carregar os detalhes.")}));
    if (detail !== request) return;
    request.data = result;
    const episode = result.episodes?.find(candidate => candidate.id === episodeId);
    if (episode) request.season = episode.seasonNumber;
    renderDetail();
    if (episode) [...episodeRail.children].find(tile => tile.dataset.episodeId === episode.id)
      ?.scrollIntoView({block:"nearest",inline:"center"});
    if (document.activeElement===find("[data-film-back]") && !find("[data-film-play]").disabled) {
      find("[data-film-play]").focus();
    }
  }

  async function resumeFromHome(item) {
    const data = await api("details",item.section,item.id).catch(()=>null);
    if (currentPage !== "Início" || vodDialog.open) return;
    if (!data || data.error || item.section==="Séries" && !data.episodes?.length) return openTitle(item);
    const episode = resumeEpisode(data.episodes || []);
    await playTitle(item,episode,idLabel(item,episode),data.episodes);
  }

  function resumeEpisode(episodes) {
    const recent = [...episodes].filter(episode=>episode.last).sort((a,b)=>b.last-a.last)[0];
    if (!recent) return episodes[0];
    if (recent.watched >= recent.duration && !recent.resume) return episodes[episodes.indexOf(recent)+1] || recent;
    return recent;
  }

  function renderDetail() {
    const {item,data} = detail;
    const copy = library();
    const backdrop = find("[data-detail-backdrop]");
    const backdropUrl = data?.backdrop || item.backdrop;
    backdrop.hidden = !backdropUrl;
    setImage(backdrop,backdropUrl);
    find("#cinenauta-film-title").textContent = data?.name || item.name;
    find("[data-film-meta]").textContent = [data?.year || item.year,item.category].filter(Boolean).join(" · ");
    find("[data-film-summary]").textContent = !data ? copy.loadingDetails : data.error || data.summary || copy.noSummary;
    const retry = find("[data-details-retry]");
    retry.hidden = !data?.error;
    retry.onclick = () => openTitle(item);
    setImage(find("[data-detail-art]"),data?.cover || item.cover);
    const people = find(".people");
    people.replaceChildren();
    const request = detail;
    const cast = data?.cast || [];
    const missingNames = cast.filter(([,photo])=>!photo).map(([name])=>name);
    for (const [name,photo] of cast) {
      const person = element("button","person");
      person.type = "button";
      const portrait = element("span","portrait");
      portrait.setAttribute("aria-hidden","true");
      const fillPortrait = async () => {
        request.portraitRequests ??= new Map();
        const batch = photo ? [name] : missingNames;
        const key = JSON.stringify(batch);
        if (!request.portraitRequests.has(key)) {
          request.portraitRequests.set(key,api("portraits",item.section,item.id,batch).catch(()=>({})));
        }
        const {images} = await request.portraitRequests.get(key);
        if (detail !== request || !people.contains(person) || !images?.[name] || images[name] === photo) return;
        const fallback = image(images[name]);
        fallback.addEventListener("error",()=>fallback.remove(),{once:true});
        portrait.append(fallback);
      };
      if (photo) {
        const headshot = image(photo);
        headshot.addEventListener("error",()=>{
          headshot.remove();
          fillPortrait();
        },{once:true});
        portrait.append(headshot);
      } else {
        queueMicrotask(fillPortrait);
      }
      person.append(portrait,element("span","person-name",name));
      person.onclick = async () => {
        detail=null;
        if (currentPage===listPage) await navigate(item.section);
        if (currentPage !== listPage) catalogTab="all";
        search.value=name;
        catalogScroll.scrollTop=0;
        queueCastSearch();
        render();
        search.focus();
      };
      people.append(person);
    }
    people.parentElement.hidden = !people.children.length;
    const credits = find("[data-film-credits]");
    credits.hidden = !data?.credits;
    credits.textContent = data?.credits || "";
    const watched = find("[data-film-watched]");
    watched.setAttribute("aria-pressed",String(Boolean(item.watched && !item.newEpisodes)));
    watched.textContent = item.watched && !item.newEpisodes ? "✓ " + copy.watched : copy.mark;
    watched.disabled = !data || Boolean(data.error);
    const queue = find("[data-film-queue]");
    updateListStar(queue,item);
    queue.onclick = () => toggleSaved(item);
    const letterboxd = find("[data-film-letterboxd]");
    letterboxd.hidden = item.section !== "Filmes";
    letterboxd.disabled = !data;
    letterboxd.onclick = async () => {
      const result = await api("open_letterboxd",item.id).catch(()=>({error:translated("Não foi possível abrir o navegador.")}));
      if (result?.error) message("Letterboxd",result.error);
    };
    if (item.newEpisodes) find("[data-film-meta]").textContent += " · " + copy.newEpisodes;
    const episodes = data?.episodes || [];
    const next = resumeEpisode(episodes);
    const resume = next?.resume || data?.resume || 0;
    const play = find("[data-film-play]");
    play.disabled = !data || Boolean(data.error) || item.section==="Séries" && episodes.length===0;
    const episodeNumber = next ? `T${next.seasonNumber} · E${next.number}` : "";
    play.querySelector("span").textContent = [resume ? copy.resume + " " + timecode(resume) : next ? copy.episode : copy.watch,
      episodeNumber].filter(Boolean).join(" · ");
    play.onclick = () => playTitle(item,next,idLabel(item,next),episodes);
    renderEpisodes(episodes,next);
    const track = find("[data-film-progress]");
    track.replaceChildren();
    if (episodes.length) {
      const total=episodes.reduce((sum,episode)=>sum+episode.duration,0);
      const watched=episodes.reduce((sum,episode)=>sum+episode.watched,0);
      const fraction=episodes.every(episode=>episode.duration) ? watched/total :
        episodes.filter(episode=>episode.watched && !episode.resume).length/episodes.length;
      track.append(element("span","",translated("{value}% da série assistida",Math.min(100,Math.round(fraction*100)))),progress(fraction));
    } else if (data?.duration && item.progress) {
      track.append(element("span","",resume ? translated("Você parou em {value}",timecode(resume)) : library().watched),progress(item.progress));
    }
  }

  const episodeRail = find("#episode-rail");
  const episodeSteps = [...document.querySelectorAll("[data-episode-step]")];
  function updateEpisodeSteps() {
    for (const button of episodeSteps) {
      button.disabled = button.dataset.episodeStep === "-1" ? episodeRail.scrollLeft < 1 :
        episodeRail.scrollLeft + episodeRail.clientWidth >= episodeRail.scrollWidth - 1;
    }
  }
  for (const button of episodeSteps) button.onclick = () => episodeRail.scrollBy({
    left:Number(button.dataset.episodeStep) * episodeRail.clientWidth, behavior:"smooth"
  });
  episodeRail.addEventListener("scroll",updateEpisodeSteps,{passive:true});
  new ResizeObserver(updateEpisodeSteps).observe(episodeRail);
  const seasonPicker = find("[data-season]");
  seasonPicker.onchange = () => {
    detail.season = Number(seasonPicker.value);
    episodeRail.scrollLeft = 0;
    renderEpisodes(detail.data.episodes,resumeEpisode(detail.data.episodes));
  };

  function renderEpisodes(episodes,next) {
    const section = find("[data-episodes-section]");
    section.hidden = !episodes.length;
    if (section.hidden) return;
    const request = detail;
    const seasonLabel = translated("Temporada");
    const seasons = new Set(episodes.map(episode=>episode.seasonNumber));
    if (!seasons.has(request.season)) {
      request.season = (next || episodes[0]).seasonNumber;
    }
    const season = request.season;
    const selected = episodes.filter(episode=>episode.seasonNumber===season);
    const copy = library();
    seasonPicker.setAttribute("aria-label",seasonLabel);
    const options = [...seasons].map(number=>new Option(seasonLabel + " " + number, number));
    seasonPicker.replaceChildren(...options);
    seasonPicker.value = season;
    const artwork = request.episodeArtwork.get(season);
    episodeRail.replaceChildren();
    for (const episode of selected) {
      const tile = element("div","episode-tile");
      tile.dataset.episodeId = episode.id;
      const row = element("button","episode");
      row.type = "button";
      if (episode === next) row.setAttribute("aria-current","true");
      const preview = element("span","episode-preview");
      const photo = episode.cover || artwork?.[episode.number];
      if (photo) preview.append(image(photo));
      const playIcon = element("span","episode-play");
      playIcon.setAttribute("aria-hidden","true");
      preview.append(playIcon);
      const completed = Boolean(episode.watched && !episode.resume);
      if (completed) preview.append(watchedBadge(copy));
      else if (episode.new) preview.append(element("span","catalog-new",copy.newEpisodes));
      const label = element("span","episode-label");
      const title = element("strong","episode-title",episode.name);
      title.title = episode.name;
      label.append(title,element("span","meta",
        episode.resume ? copy.resume + " " + timecode(episode.resume) :
        episode.duration ? timecode(episode.duration) : ""));
      if (episode.duration && episode.resume) label.append(progress(episode.watched/episode.duration));
      row.append(preview,label);
      row.onclick = () => playTitle(request.item,episode,idLabel(request.item,episode),episodes);
      const actions = element("div","episode-actions");
      const watched = element("button","icon-button episode-watched","✓");
      watched.type = "button";
      watched.setAttribute("aria-pressed",String(completed));
      labelControl(watched,(completed ? translated("Desmarcar como assistido") : copy.mark) + " · " + episode.name);
      watched.onclick = async () => {
        watched.disabled = true;
        const result = await api("mark_episode_watched",request.item.id,episode.id,!completed).catch(()=>null);
        if (detail !== request) return;
        watched.disabled = false;
        if (!result?.episodes) return message("Histórico",result?.error || translated("Não foi possível atualizar o histórico."));
        const oldScroll = episodeRail.scrollLeft;
        const restoreFocus = document.activeElement === watched;
        if (completed) request.item.watched = false;
        request.data = result;
        renderDetail();
        episodeRail.scrollLeft = oldScroll;
        if (restoreFocus) [...episodeRail.children].find(card=>card.dataset.episodeId===episode.id)
          ?.querySelector(".episode-watched").focus({preventScroll:true});
      };
      const savedItem = episodeQueueItem(request.item,episode);
      const star = element("button","icon-button list-star episode-star");
      star.type = "button";
      star.dataset.savedSection = savedItem.section;
      star.dataset.savedId = savedItem.id;
      star.dataset.savedName = savedItem.name;
      const icon = element("i");
      icon.dataset.lucide = "star";
      icon.setAttribute("aria-hidden","true");
      star.append(icon);
      updateListStar(star,savedItem);
      star.onclick = () => toggleSaved(savedItem);
      actions.append(watched,star);
      tile.append(row,actions);
      episodeRail.append(tile);
    }
    requestAnimationFrame(updateEpisodeSteps);
    if (request.data.episodeArtAvailable && !request.episodeArtwork.has(season) && selected.some(episode=>!episode.cover)) {
      request.episodeArtwork.set(season,{});
      api("episode_artwork",request.item.id,season).then(result=>{
        request.episodeArtwork.set(season,result);
        if (detail === request && request.season === season) {
          request.data.episodes.filter(episode=>episode.seasonNumber===season).forEach((episode,index)=>{
            const photo = result?.[episode.number];
            if (!episode.cover && photo) episodeRail.children[index]?.querySelector(".episode-preview").prepend(image(photo));
          });
        }
      }).catch(()=>request.episodeArtwork.delete(season));
    }
  }

  const idLabel = (item,episode) => episode ? item.name+" · "+episode.name : item.name;

  async function markFavorite(item) {
    if (!item) return;
    const result = await api("favorite",item.section,item.id,!item.favorite);
    if (result.error) message("Favoritos",result.error);
    else {
      item.favorite=result.favorite;
      const updated = (catalogs.get(item.section) || []).find(entry=>entry.id===item.id);
      if (updated) updated.favorite = result.favorite;
      render();
    }
  }

  function showVod(name, newVideo = true) {
    if (newVideo) {
      rememberedVolume = initialVolume;
      setVolume(initialVolume);
    }
    find("#cinenauta-vod-title").textContent = name;
    find(".track-controls").hidden = true;
    find("[data-tracks]").setAttribute("aria-expanded","false");
    seek.value = "0";
    seek.max = "1";
    seek.disabled = true;
    changingTime = false;
    if (!vodDialog.open) vodDialog.showModal();
    state = {state:"loading"};
    showVideoControls();
    vodDialog.querySelector("[data-video-surface]").focus({preventScroll:true});
    renderVod();
    updateVideo();
  }

  async function playTitle(item,episode,name,episodes=[]) {
    if (vodPip) await setVodPip(false,false);
    const index = episodes.indexOf(episode);
    const request={kind:"vod",item,name,next:index>=0 ? episodes[index+1] : undefined,episodes};
    viewing=request;
    showVod(name);
    const result=await api("play",item.section,item.id,episode?.id || null).catch(()=>({error:support()[23]}));
    if (viewing!==request) return;
    if (result.error) {state={state:"error",message:result.error};renderVod();}
    else request.revision=result.revision;
  }

  function renderVod() {
    const strings = support();
    find("[data-vod-status]").textContent = {loading:strings[20],playing:"",paused:strings[21],
      ended:strings[22],error:state.message || strings[23]}[state.state] || "";
    const loading = state.state === "loading";
    find(".vod-message").classList.toggle("vod-loading",loading);
    find(".vod-spinner").hidden = !loading;
    find("[data-vod-status]").hidden = state.state === "paused";
    const resume = find("[data-vod-paused]");
    resume.hidden = state.state !== "paused";
    labelControl(resume,strings[4]);
    const action = find("[data-vod-action]");
    const next = state.state === "ended" && viewing?.next;
    action.hidden = !(state.state==="error" && viewing?.revision || next);
    action.firstElementChild.textContent = next ? translated("Próximo episódio") : translated("Tentar novamente");
    action.onclick = next ? ()=>playTitle(viewing.item,next,idLabel(viewing.item,next),viewing.episodes) : retryVod;
    find(".vod-message").hidden = state.state === "playing";
    seek.max=String(state.duration || 1);
    const active = ["playing","paused"].includes(state.state);
    seek.disabled = !active || !state.seekable || !state.duration;
    for (const button of all("[data-vod-skip]")) button.disabled = seek.disabled;
    if (!changingTime) seek.value=String(state.position || 0);
    find("[data-vod-position]").textContent=timecode(changingTime?Number(seek.value):state.position);
    find("[data-vod-duration]").textContent=timecode(state.duration);
    const toggle=find("[data-vod-toggle]");
    toggle.disabled = !active;
    find("[data-vod-pip]").disabled = toggle.disabled;
    find("[data-tracks]").disabled = toggle.disabled;
    if (!active) closeTracks();
    labelControl(toggle,state.state==="paused" ? strings[4] : strings[3]);
    showControlIcon(find("[data-vod-toggle-icon]"),state.state==="paused" ? "play" : "pause");
  }

  async function retryVod() {
    const request = viewing;
    if (!request || request.kind !== "vod" || state.state !== "error" || request.retrying) return;
    request.retrying = true;
    const position = request.position;
    showVod(request.name || find("#cinenauta-vod-title").textContent,false);
    const result = await api("retry_playback",request.revision,position || 0).catch(()=>null);
    request.retrying = false;
    if (viewing !== request) return;
    if (result?.revision) {
      request.revision = result.revision;
      request.retryPosition = result.seek_after_start ? position : 0;
    } else {
      state = {state:"error",message:result?.error};
      renderVod();
    }
  }

  function updateVideo() {
    let bounds = null;
    const masks = [];
    const fullscreen = tvExpanded || vodDialog.open && vodDialog.classList.contains("vod-expanded");
    const modal = settings.open || tour.open || sourceRename.open || sourcePicker.open || sourceDialog.open || playlistDialog.open || linkDialog.open || detailsDialog.open;
    if (!modal && viewing && ["loading","playing","paused"].includes(state.state)) {
      const surface = !vodPip && viewing.kind === "tv" && currentPage === "TV ao vivo" && !vodDialog.open ?
        find(".screen-image") : viewing.kind === "vod" && vodDialog.open ? find(".vod-art") : null;
      if (surface) {
        const rect=surface.getBoundingClientRect();
        const top = viewing.kind === "tv" && !tvExpanded ? find(".chrome").getBoundingClientRect().bottom : 0;
        if (rect.width && (fullscreen || rect.top>=top && rect.left>=0 && rect.bottom<=innerHeight+1)) {
          const pixels = values => values.map(value=>Math.round(value*devicePixelRatio));
          bounds=pixels(fullscreen ? [0,0,innerWidth,innerHeight] : [rect.left,rect.top,rect.width,rect.height]);
          for (const overlay of overlayFailed ? surface.parentElement.querySelectorAll("[data-video-controls]") : []) {
            if (overlay.hidden || getComputedStyle(overlay).visibility==="hidden") continue;
            const box = overlay.getBoundingClientRect();
            const left = Math.max(rect.left,box.left);
            const right = Math.min(rect.right,box.right);
            const upper = Math.max(rect.top,box.top);
            const lower = Math.min(rect.bottom,box.bottom);
            if (lower>upper && right>left) masks.push(pixels([left-rect.left,upper-rect.top,right-left,lower-upper]));
          }
        }
      }
    }
    const key=JSON.stringify([bounds,masks,fullscreen]);
    if (key!==lastBounds && window.pywebview?.api) {
      lastBounds=key;
      api("place_video",bounds,masks,fullscreen).catch(()=>{lastBounds="";});
    }
    refreshVideoOverlay(bounds);
  }

  function videoControls() {
    const player = viewing?.kind==="vod" && vodDialog.open ? vodDialog :
      viewing?.kind==="tv" && currentPage==="TV ao vivo" ? find(".screen-image") : null;
    return player ? [...player.querySelectorAll("[data-video-controls]")] : [];
  }

  function showVideoControls() {
    videoActivity = Date.now();
    root.classList.remove("controls-idle");
  }

  function refreshVideoOverlay(bounds) {
    if (!window.pywebview?.api || overlaySending || overlayFailed) return;
    const idle = Boolean(bounds && state.state==="playing" && !videoRange &&
      !document.activeElement?.closest("[data-video-controls]") &&
      find(".track-controls").hidden && Date.now()-videoActivity>3000);
    root.classList.toggle("controls-idle",idle);
    const frames = bounds && !idle ? window.drawVideoControls(videoControls(),devicePixelRatio) : [];
    if (frames.length===overlayFrames.length &&
        frames.every((frame,index)=>frame.every((value,key)=>value===overlayFrames[index][key]))) return;
    overlaySending = true;
    api("present_video_overlay",frames).then(()=>{
      overlayFrames = frames;
    }).catch(()=>{
      overlayFailed = true;
      overlayFrames = [];
      root.classList.remove("controls-idle");
      api("present_video_overlay",[]).catch(()=>{});
      lastBounds = "";
      updateVideo();
    }).finally(()=>{overlaySending=false;});
  }

  function moveVideoRange(control, x) {
    const box = control.getBoundingClientRect();
    const fraction = Math.min(1,Math.max(0,(x-box.left-6)/Math.max(1,box.width-12)));
    control.value = Number(control.min) + (Number(control.max)-Number(control.min))*fraction;
    control.dispatchEvent(new Event("input",{bubbles:true}));
  }

  function togglePlayback() {
    if (!viewing || !["playing","paused"].includes(state.state)) return;
    showVideoControls();
    api("pause");
  }

  function isVideoClick(hit) {
    if (!hit || hit.closest("button,input")) return false;
    if (state.state==="paused" && hit.closest(".vod-message,.screen-caption")) return true;
    return Boolean(hit.closest("[data-video-surface]") && !hit.closest("[data-video-controls]"));
  }

  let pendingVideoClick;
  function handleVideoClick(x,y) {
    if (viewing?.kind !== "vod") {
      togglePlayback();
      return;
    }
    const request = viewing;
    const previous = pendingVideoClick;
    if (previous) clearTimeout(previous.timer);
    pendingVideoClick = undefined;
    if (previous?.request === request && Math.hypot(x-previous.x,y-previous.y) < 12) {
      setVodFullscreen(!vodDialog.classList.contains("vod-expanded"));
      return;
    }
    if (previous?.request === request) togglePlayback();
    const timer = setTimeout(() => {
      pendingVideoClick = undefined;
      if (viewing === request && vodDialog.open) togglePlayback();
    },400);
    pendingVideoClick = {request,x,y,timer};
  }

  root.addEventListener("click",event=>{
    if (isVideoClick(event.target)) handleVideoClick(event.clientX,event.clientY);
  });
  window.addEventListener("cinenauta-video-click",event=>{
    const [x,y] = event.detail.map(value=>value/devicePixelRatio);
    const hit = document.elementFromPoint(x,y);
    const target = hit?.closest("button,input[type=range]");
    showVideoControls();
    if (isVideoClick(hit)) {
      if (viewing?.kind==="vod") find(".vod-art").focus({preventScroll:true});
      handleVideoClick(x,y);
      updateVideo();
      return;
    }
    if (!target?.closest("[data-video-controls]") || target.disabled) return;
    if (target.type==="range") {
      target.focus({preventScroll:true});
      videoRange = target;
      moveVideoRange(target,x);
    } else {
      target.focus({preventScroll:true});
      target.click();
    }
    updateVideo();
  });

  async function watchVideoPointer() {
    try {
      const pointer = viewing && !vodPip && window.pywebview?.api && await api("video_pointer");
      if (pointer && (!videoPointer || pointer.some((value,index)=>value!==videoPointer[index]))) {
        const hidden = root.classList.contains("controls-idle");
        showVideoControls();
        if (videoRange && pointer[2]) moveVideoRange(videoRange,pointer[0]/devicePixelRatio);
        if (hidden || videoRange) updateVideo();
      }
      if (videoRange && !pointer?.[2]) {
        videoRange.dispatchEvent(new Event("change",{bubbles:true}));
        videoRange = null;
      }
      videoPointer = pointer;
    } catch {
      videoRange = null;
      videoPointer = null;
    }
    setTimeout(watchVideoPointer,95);
  }

  async function stopPlayback() {
    const previous = viewing;
    if (vodPip) await setVodPip(false,false);
    viewing=null;
    videoRange=null;
    changingTime=false;
    state={};
    updateVideo();
    await api("stop");
    if (previous?.item && previous.kind==="vod") {
      await loadCatalog(previous.item.section,true);
      const request = detail;
      if (request?.item.id === previous.item.id && request.item.section === previous.item.section) {
        const data=await api("details",previous.item.section,previous.item.id);
        if (detail===request) {
          detail.item=(catalogs.get(previous.item.section) || []).find(item=>item.id===previous.item.id) || request.item;
          detail.data=data;
          renderDetail();
        }
      }
    }
    if (currentPage==="TV ao vivo") renderTvPlayer();
    if (currentPage==="Início") renderHomeShelves();
  }

  async function pollPlayback() {
    const request = viewing;
    if (request?.revision) {
      const latest = await api("status").catch(()=>null);
      if (viewing === request && latest?.revision === request.revision && !request.retrying) {
        if (latest.state==="playing" && state.state!=="playing") showVideoControls();
        state=latest;
        syncPipControls();
        if (latest.position>0) request.position=latest.position;
        if (latest.state==="playing" && latest.seekable && request.retryPosition) {
          const position = request.retryPosition;
          request.retryPosition = 0;
          api("seek",position);
        }
        if (viewing.kind==="tv") renderTvPlayer();
        else renderVod();
        updateVideo();
      }
    }
    setTimeout(pollPlayback,260);
  }

  function setVolume(value) {
    currentVolume=Number(value);
    volume.value=String(currentVolume);
    find("[data-vod-volume]").value=String(currentVolume);
    find("[data-mute]").setAttribute("aria-pressed",String(currentVolume===0));
    const vodMute = find("[data-vod-mute]");
    vodMute.setAttribute("aria-pressed",String(currentVolume===0));
    labelControl(vodMute,controlCopy()[currentVolume ? 0 : 1]);
    labelControl(find("[data-mute]"),controlCopy()[currentVolume ? 0 : 1]);
    showControlIcon(find("[data-vod-volume-icon]"),currentVolume ? "volume-2" : "volume-x");
    find("[data-volume-on]").hidden=currentVolume===0;
    find("[data-volume-off]").hidden=currentVolume!==0;
    api("set_volume",currentVolume);
  }

  async function connect(result) {
    if (!result.connected) return;
    if (vodPip) await setVodPip(false,false);
    connected=true;
    viewing=null;
    state={};
    homeProfile=result.profile || "default";
    pageState.clear();
    loadHomePreferences();
    watchQueue=[];
    queueFolders=[];
    queueFolder="all";
    resetTitleSelection();
    setFolderEditor();
    queueRequest=undefined;
    catalogs.clear();
    seriesUpdatesRequest=undefined;
    inflight.clear();
    errors.clear();
    selected=null;
    guide=[];
    detail=null;
    highlights=[];
    highlightMetadata.clear();
    highlightAccents.clear();
    highlightImages.clear();
    queuedHighlight = undefined;
    clearHighlightMotion();
    homeTrends = {};
    trendRequest = undefined;
    homeRefreshRequest = undefined;
    lastHomeRefresh = Date.now();
    backdropRequest = null;
    homeGuideRequest=null;
    find(".guide-live").hidden=true;
    find(".home-guide-list").replaceChildren();
    highlight=0;
    category.dataset.size="";
    renderHighlight();
    render();
    const profile = homeProfile;
    const films = loadCatalog("Filmes");
    const series = loadCatalog("Séries");
    Promise.allSettled([films,series]).then(()=>{
      if (!connected || homeProfile !== profile) return;
      loadHomeTrends();
      checkSeriesUpdates().catch(()=>{});
    });
    loadCatalog("TV ao vivo").then(refreshHomeGuide).catch(()=>{});
    loadWatchQueue();
  }

  function loadHomePreferences() {
    try { homePreferences=JSON.parse(preferences.getItem("home:" + homeProfile) || "{}") || {}; }
    catch { homePreferences={}; }
    if (homePreferences.recent === undefined && homePreferences.movies === false && homePreferences.series === false) {
      homePreferences.recent = false;
    }
    for (const checkbox of all("[data-home-section]")) checkbox.checked=homePreferences[checkbox.dataset.homeSection] !== false;
  }

  function saveHomePreferences() {
    preferences.setItem("home:" + homeProfile,JSON.stringify(homePreferences));
    render();
    refreshHomeGuide();
  }

  function showSettings(tab = "sources") {
    settingsSourceMenu.open=false;
    for (const button of all("[data-settings-tab]")) {
      button.setAttribute("aria-pressed",String(button.dataset.settingsTab === tab));
    }
    for (const panel of all("[data-settings-panel]")) panel.hidden=panel.dataset.settingsPanel !== tab;
    if (!settings.open) settings.showModal();
    if (tab === "sources") refreshSourceSettings();
    if (tab === "about" && latestUpdate) renderUpdateStatus(latestUpdate);
    if (tab === "metadata") api("metadata_settings").then(showMetadataStatus).catch(()=>{});
    updateVideo();
  }

  function showSourcePicker() {
    if (!sourcePicker.open) sourcePicker.showModal();
    updateVideo();
  }

  function showMetadataStatus(result) {
    find("[data-metadata-status]").textContent = result.error ||
      (result.configured ? translated("Catálogo disponível. Inclui os títulos preparados para esta versão.") : translated("Catálogo ainda indisponível."));
  }

  async function refreshSourceSettings() {
    const result=await api("sources");
    const list=find("[data-saved-sources]");
    if (result.error) {
      const status=find("[data-sources-status]");
      status.hidden=false;
      status.textContent=result.error;
      return;
    }
    find("[data-active-source]").hidden=Boolean(result.active);
    const focused=document.activeElement?.closest(".settings-source-row");
    const rows=[];
    for (const source of result.entries) {
      const row=find("[data-saved-source-template]").content.firstElementChild.cloneNode(true);
      const active=source.id===result.active;
      row.dataset.sourceId=source.id;
      row.querySelector("strong").textContent=source.name;
      const type=source.kind==="m3u" ? "M3U" : "Xtream Codes";
      row.querySelector("small").textContent=source.temporary ? type+" · "+translated("Só nesta sessão") : type;
      showControlIcon(row.querySelector(".source-type-icon"),source.kind==="m3u" ? "list-video" : "tv-minimal");
      const indicator=row.querySelector(".settings-source-active");
      indicator.hidden=!active;
      indicator.textContent=sourceLabels()[0];
      const use=row.querySelector("[data-use-saved]");
      use.hidden=active;
      use.textContent=sourceLabels()[1];
      use.onclick=()=>sourceAction("use_saved_source",source.id);
      const refresh=row.querySelector("[data-reload-source]");
      refresh.hidden=!active;
      labelControl(refresh,support()[19]);
      refresh.onclick=()=>sourceAction("reload_source");
      const rename=row.querySelector("[data-rename-source]");
      rename.hidden=Boolean(source.temporary);
      labelControl(rename,translated("Renomear {value}",source.name));
      rename.onclick=()=>editSavedSource(source, false);
      const remove=row.querySelector("[data-remove-source]");
      remove.hidden=Boolean(source.temporary);
      labelControl(remove,translated("Remover {value}",source.name));
      remove.onclick=()=>editSavedSource(source, true);
      row.querySelectorAll("[data-lucide]").forEach(icon=>showControlIcon(icon,icon.dataset.lucide));
      rows.push(row);
    }
    list.replaceChildren(...rows);
    if (focused) {
      const row=rows.find(node=>node.dataset.sourceId===focused.dataset.sourceId);
      (row?.querySelector("button:not([hidden])") || settingsSourceMenu.querySelector("summary")).focus();
    }
  }

  const sourceLabels = () => [translated("Ativa"),translated("Usar")];

  const sourceRenameForm=find("[data-rename-source-form]");
  function editSavedSource(source, removing) {
    sourceRenameForm.dataset.id=source.id;
    sourceRenameForm.dataset.remove=String(removing);
    sourceRenameForm.querySelector("h2").textContent=removing ? translated("Remover fonte") : translated("Renomear fonte");
    sourceRenameForm.elements.name.value=source.name;
    sourceRenameForm.elements.name.parentElement.hidden=removing;
    sourceRenameForm.elements.name.required=!removing;
    const status=find("[data-rename-source-status]");
    status.hidden=!removing;
    status.textContent=removing ? translated("Remover “{value}” das fontes salvas?",source.name) : "";
    sourceRenameForm.querySelector("[type=submit]").textContent=removing ? translated("Remover") : translated("Salvar");
    sourceRename.showModal();
    if (!removing) sourceRenameForm.elements.name.select();
  }

  sourceRenameForm.onsubmit=async event=>{
    event.preventDefault();
    if (sourceBusy) return;
    sourceBusy=true;
    const removing=sourceRenameForm.dataset.remove==="true";
    const status=find("[data-rename-source-status]");
    try {
      const id=sourceRenameForm.dataset.id;
      const result=removing ? await api("forget_source",id) :
        await api("rename_source",id,sourceRenameForm.elements.name.value);
      if (result.error) {
        status.hidden=false;
        status.textContent=result.error;
        return;
      }
      sourceRename.close();
      await refreshSourceSettings();
    } finally {
      sourceBusy=false;
    }
  };
  find("[data-cancel-source-edit]").onclick=()=>sourceRename.close();

  function renderTour() {
    const [language,skip,back,next,add,divider,...steps]=locales.tours[uiLanguage.value];
    const [title,description]=steps[tourStep];
    find("#tour-title").textContent=title;
    find("[data-tour-description]").textContent=description;
    find("[data-tour-step]").textContent=(tourStep+1)+" "+divider+" "+steps.length;
    find("[data-tour-language]").hidden=tourStep!==0;
    find("#tour-language-label").textContent=language;
    for (const flag of tourFlags.children) {
      flag.setAttribute("aria-pressed",String(flag.dataset.tourLocale===uiLanguage.value));
    }
    find("[data-skip-tour]").textContent=skip;
    const backButton=find("[data-back-tour]");
    backButton.hidden=tourStep===0;
    backButton.textContent=back;
    find("[data-next-tour]").textContent=tourStep===steps.length-1 ? add : next;
    all(".tour-dots span").forEach((dot,index)=>dot.classList.toggle("current",index===tourStep));
  }

  function openTour(firstVisit) {
    firstTour=firstVisit;
    tourStep=0;
    renderTour();
    tour.showModal();
    updateVideo();
  }

  function finishTour(addSource) {
    preferences.setItem("introComplete","true");
    tour.close();
    if (addSource) showSourcePicker();
  }

  find("[data-next-tour]").onclick=()=>{
    if (tourStep===find(".tour-dots").childElementCount-1) finishTour(true);
    else {tourStep++;renderTour();}
  };
  find("[data-back-tour]").onclick=()=>{
    tourStep--;
    renderTour();
    if (tourStep===0) find("[data-next-tour]").focus();
  };
  find("[data-skip-tour]").onclick=()=>finishTour(firstTour);
  tour.addEventListener("cancel",event=>{event.preventDefault();finishTour(firstTour);});
  find("[data-replay-tour]").onclick=()=>{
    settings.close();
    openTour(false);
  };

  function renderUpdateStatus(result) {
    const states={
      available:translated("Versão {value} disponível.",result.version),
      current:translated("Você já tem a versão mais recente."),
      unpublished:translated("Ainda não há uma versão estável publicada."),
      unavailable:translated("Não foi possível consultar o GitHub agora.")
    };
    const status=find("[data-update-status]");
    status.hidden=false;
    status.textContent=states[result.state];
    find("[data-view-update]").hidden=result.state!=="available";
  }

  async function checkUpdate(manual=false) {
    const button=find("[data-check-update]");
    if (!updateRequest) updateRequest=api("check_update").catch(()=>({state:"unavailable"}))
      .finally(()=>{updateRequest=undefined;});
    if (manual) {
      const status=find("[data-update-status]");
      status.hidden=false;
      status.textContent=translated("Verificando…");
      button.disabled=true;
    }
    const result=await updateRequest;
    button.disabled=false;
    latestUpdate=result.state==="available" ? result : undefined;
    const settingsButton=find("[data-settings]");
    settingsButton.toggleAttribute("data-update-available",Boolean(latestUpdate));
    labelControl(settingsButton,latestUpdate ? labels()[4]+" · "+translated("Atualização disponível") : labels()[4]);
    if (manual || (latestUpdate && !find("[data-settings-panel=about]").hidden)) renderUpdateStatus(result);
  }

  find("[data-check-update]").onclick=()=>checkUpdate(true);
  find("[data-view-update]").onclick=async()=>{
    if (!latestUpdate) return;
    const result=await api("open_update",latestUpdate.version);
    if (result.error) find("[data-update-status]").textContent=result.error;
  };

  async function sourceAction(name, ...args) {
    if (sourceBusy || restoringSource) return;
    sourceBusy=true;
    const status=find("[data-sources-status]");
    status.hidden=false;
    status.textContent=translated("Aguarde…");
    try {
      const result=await api(name,...args);
      if (result.connected) await connect(result);
      status.textContent=result.error || result.notice || translated("Fonte atualizada.");
      await refreshSourceSettings();
    } finally {
      sourceBusy=false;
    }
  }

  function openSource() {
    if (settings.open) settings.close();
    if (!sourceDialog.open) sourceDialog.showModal();
    updateVideo();
  }

  for (const node of all("[data-lucide]")) showControlIcon(node,node.dataset.lucide);
  for (const button of pages) button.onclick=()=>navigate(button.dataset.page);
  for (const button of all("[data-page-by]")) button.onclick=()=>{offset+=Number(button.dataset.pageBy);render();};
  for (const button of all("[data-channel-filter]")) button.onclick=()=>{channelTab=button.dataset.channelFilter;offset=0;render();};
  for (const button of all("[data-catalog-tab]")) button.onclick=()=>{resetTitleSelection();catalogTab=button.dataset.catalogTab;search.value="";castResult=undefined;catalogScroll.scrollTop=0;render();};
  catalogSort.value = "";
  const sortPicker = catalogSort.parentElement;
  sortPicker.addEventListener("toggle", () => {
    for (const option of catalogSort.children) option.setAttribute("aria-pressed",String(option.value === catalogSort.value));
  });
  catalogSort.onclick = event => {
    const option = event.target.closest("button");
    if (!option) return;
    catalogSort.value = option.value;
    sortPicker.open = false;
    sortPicker.firstElementChild.focus();
    catalogScroll.scrollTop = 0;
    renderCatalog();
  };
  document.addEventListener("click", event => { if (!sortPicker.contains(event.target)) sortPicker.open = false; });
  sortPicker.onkeydown = event => {
    if (event.key === "Escape") { sortPicker.open = false; sortPicker.firstElementChild.focus(); }
  };
  function updateFolderLook() {
    const icon = folderForm.elements.icon.value;
    const color = folderForm.elements.color.value;
    const trigger = find(".folder-look-trigger");
    trigger.dataset.folderColor = color;
    showControlIcon(trigger.querySelector("i"),icon);
    for (const option of all("[data-folder-icon]"))
      option.setAttribute("aria-pressed",String(option.dataset.folderIcon === icon));
    for (const option of all("#folder-look [data-folder-color]"))
      option.setAttribute("aria-pressed",String(option.dataset.folderColor === color));
  }

  find("#folder-look").onclick = event => {
    const option = event.target.closest("[data-folder-icon],[data-folder-color]");
    if (!option) return;
    if (option.dataset.folderIcon) folderForm.elements.icon.value = option.dataset.folderIcon;
    if (option.dataset.folderColor) folderForm.elements.color.value = option.dataset.folderColor;
    updateFolderLook();
  };

  function setFolderEditor(open = false, folder = null) {
    editingFolder = folder;
    if (find("#folder-look").matches(":popover-open")) find("#folder-look").hidePopover();
    folderForm.reset();
    folderForm.hidden = !open;
    find("[data-new-folder]").setAttribute("aria-expanded",String(open && !folder));
    if (!open) return;
    if (folder) {
      folderForm.elements.name.value = folder.name;
      folderForm.elements.icon.value = folder.icon;
      folderForm.elements.color.value = folder.color;
    }
    updateFolderLook();
    folderForm.elements.name.focus();
    folderForm.elements.name.select();
  }

  find("[data-new-folder]").onclick = () => setFolderEditor(folderForm.hidden || Boolean(editingFolder));
  find("[data-edit-folder]").onclick = () => {
    const folder = queueFolders.find(item=>item.id === queueFolder);
    if (folder) setFolderEditor(true,folder);
  };
  function resetTitleSelection() {
    if (titleMarquee) finishTitleMarquee();
    selectedTitles.clear();
  }

  function updateTitleSelection(queueOpen) {
    const remove = find("[data-remove-titles]");
    const count = selectedTitles.size;
    const available = queueOpen && count > 0;
    remove.setAttribute("aria-hidden",String(!available));
    remove.disabled = !available || queueChanging;
    labelControl(remove,translated("Remover")+" · "+translated(count===1 ? "{value} título selecionado" : "{value} títulos selecionados",count)+" (Delete)");
    for (const row of all(".queue-row")) {
      row.querySelector(".queue-title").setAttribute("aria-pressed",String(selectedTitles.has(row.dataset.queueKey)));
    }
  }

  const marqueeBox = find(".queue-marquee");
  function updateTitleMarquee() {
    const drag = titleMarquee;
    const viewport = catalogScroll.getBoundingClientRect();
    const anchorY = drag.startY - (catalogScroll.scrollTop - drag.scrollTop);
    const y = Math.max(viewport.top,Math.min(viewport.bottom,drag.y));
    const x = Math.max(viewport.left,Math.min(viewport.right,drag.x));
    const left = Math.min(drag.startX,x), right = Math.max(drag.startX,x);
    const top = Math.min(anchorY,y), bottom = Math.max(anchorY,y);
    if (!drag.moved && Math.hypot(x-drag.startX,y-drag.startY) < 4) return;
    drag.moved = true;
    const visibleTop = Math.max(viewport.top,top);
    const visibleBottom = Math.min(viewport.bottom,bottom);
    Object.assign(marqueeBox.style,{
      left:left+"px",top:visibleTop+"px",width:(right-left)+"px",height:(visibleBottom-visibleTop)+"px"
    });
    marqueeBox.hidden = false;
    selectedTitles.clear();
    for (const [key,value] of drag.initial) selectedTitles.set(key,value);
    for (const row of all(".queue-row")) {
      const box = row.getBoundingClientRect();
      if (box.left < right && box.right > left && box.top < bottom && box.bottom > top) {
        const key = row.dataset.queueKey;
        selectedTitles.set(key,JSON.parse(key));
      }
    }
    updateTitleSelection(true);
  }

  function finishTitleMarquee() {
    const drag = titleMarquee;
    titleMarquee = null;
    marqueeBox.hidden = true;
    catalogScroll.classList.remove("queue-marquee-active");
    clearInterval(drag.autoScroll);
    if (catalogScroll.hasPointerCapture(drag.pointer)) catalogScroll.releasePointerCapture(drag.pointer);
  }

  catalogScroll.addEventListener("pointerdown",event=>{
    if (event.button !== 0 || event.pointerType !== "mouse" || queueChanging || currentPage !== listPage ||
        catalogTab !== "queue" || detail || !find(".queue-row") || event.target.closest(".queue-row,button,input")) return;
    const viewport = catalogScroll.getBoundingClientRect();
    if (event.clientX >= viewport.left + catalogScroll.clientWidth) return;
    const initial = event.ctrlKey || event.metaKey ? new Map(selectedTitles) : new Map();
    if (!initial.size) selectedTitles.clear();
    titleMarquee = {pointer:event.pointerId,startX:event.clientX,startY:event.clientY,x:event.clientX,y:event.clientY,
      scrollTop:catalogScroll.scrollTop,initial,moved:false,
      autoScroll:setInterval(()=>{
        if (!titleMarquee?.moved) return;
        const box = catalogScroll.getBoundingClientRect();
        const y = titleMarquee.y;
        const distance = y < box.top + 18 ? y - box.top - 18 : y > box.bottom - 18 ? y - box.bottom + 18 : 0;
        if (distance) catalogScroll.scrollTop += Math.max(-22,Math.min(22,distance/2));
      },16)};
    if (event.isTrusted) catalogScroll.setPointerCapture(event.pointerId);
    catalogScroll.classList.add("queue-marquee-active");
    catalogScroll.focus({preventScroll:true});
    event.preventDefault();
    updateTitleSelection(true);
  });
  catalogScroll.addEventListener("pointermove",event=>{
    if (titleMarquee?.pointer !== event.pointerId) return;
    titleMarquee.x = event.clientX;
    titleMarquee.y = event.clientY;
    updateTitleMarquee();
  });
  catalogScroll.addEventListener("scroll",()=>{
    if (titleMarquee?.moved) updateTitleMarquee();
  },{passive:true});
  for (const type of ["pointerup","pointercancel","lostpointercapture"]) catalogScroll.addEventListener(type,event=>{
    if (titleMarquee?.pointer === event.pointerId) finishTitleMarquee();
  });

  async function removeSelectedTitles() {
    if (!selectedTitles.size) return;
    if (!await updateQueue("organize_queue","remove_titles",{titles:[...selectedTitles.values()]})) return;
    resetTitleSelection();
    if (currentPage === listPage && catalogTab === "queue" && !detail) {
      renderCatalog();
      find('[data-catalog-tab="queue"]').focus();
    }
  }

  find("[data-remove-titles]").onclick = removeSelectedTitles;
  find("[data-delete-folders]").onclick = async () => {
    if (typeof queueFolder !== "number") return;
    if (!await updateQueue("organize_queue","delete",{folder:queueFolder})) return;
    resetTitleSelection();
    setFolderEditor();
    if (currentPage === listPage && catalogTab === "queue" && !detail) {
      renderCatalog();
      find("[data-new-folder]").focus();
    }
  };

  document.addEventListener("keydown",event=>{
    if (!selectedTitles.size || currentPage !== listPage || catalogTab !== "queue" || detail ||
        find("dialog[open]") || event.target.closest?.("input,textarea,select,[contenteditable],.queue-folder-form")) return;
    if (event.key === "Escape") {
      event.preventDefault();
      resetTitleSelection();
      renderCatalog();
      find('[data-catalog-tab="queue"]').focus();
    } else if (event.key === "Delete" && !event.repeat && selectedTitles.size) {
      event.preventDefault();
      removeSelectedTitles();
    }
  });
  folderForm.onkeydown = event => {
    if (event.key !== "Escape" || find("#folder-look").matches(":popover-open")) return;
    event.preventDefault();
    const button = find(editingFolder ? "[data-edit-folder]" : "[data-new-folder]");
    setFolderEditor();
    button.focus();
  };
  folderForm.onsubmit = async event => {
    event.preventDefault();
    const folder = editingFolder;
    const name = folderForm.elements.name.value.trim();
    const icon = folderForm.elements.icon.value;
    const color = folderForm.elements.color.value;
    if (!name || !await updateQueue("organize_queue",folder ? "rename" : "create",{
      name,icon,color,folder:folder?.id
    })) return;
    setFolderEditor();
    find(folder ? "[data-edit-folder]" : "[data-new-folder]").focus();
  };
  for (const button of all("[data-history-filter]")) button.onclick=()=>{
    historyFilter = button.dataset.historyFilter;
    catalogScroll.scrollTop = 0;
    renderCatalog();
  };
  for (const button of all("[data-list-view]")) button.onclick=()=>{
    listView = button.dataset.listView;
    preferences.setItem("personalListView",listView);
    catalogScroll.scrollTop = 0;
    renderCatalog();
  };
  search.oninput=()=>{offset=0;catalogScroll.scrollTop=0;queueCastSearch();render();};
  const staticCopy = new Map();
  const staticAttributes = [];
  function collectStaticCopy() {
    for (const group of [uiText,supportingText,listViewText,categoryCopy,controlLabels,pipLabels,libraryText]) {
      for (const [key,phrase] of Object.entries(group["pt-BR"])) {
        const values=localeAliases.get(phrase) || {};
        for (const [locale,translations] of Object.entries(group)) {
          if (translations[key]) values[locale]=translations[key];
        }
        localeAliases.set(phrase,values);
      }
    }
    for (const element of all("[title], [aria-label], [placeholder], [alt]")) {
      for (const attribute of ["title","aria-label","placeholder","alt"]) {
        const phrase=element.getAttribute(attribute)?.trim();
        if (phrase) staticAttributes.push([element,attribute,phrase]);
      }
    }
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{
      acceptNode: node => node.parentElement.closest("[data-ui-language], [data-synopsis-language], template")
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
    });
    while (walker.nextNode()) {
      const node=walker.currentNode;
      const phrase=node.textContent.trim();
      if (phrase && !node.parentElement.closest("script,style")) staticCopy.set(node,{phrase,rendered:phrase});
    }
  }

  function applyMenuLanguage() {
    document.documentElement.lang=uiLanguage.value;
    for (const [node,copy] of staticCopy) {
      if (node.isConnected && node.textContent.trim()===copy.rendered) {
        copy.rendered=translated(copy.phrase);
        node.textContent=copy.rendered;
      }
    }
    for (const [element,attribute,phrase] of staticAttributes) {
      if (locales.languages.some(([code])=>locales.translate(phrase,code)!==phrase) || localeAliases.has(phrase)) {
        element.setAttribute(attribute,translated(phrase));
      }
    }
    const strings=labels();
    all(".chrome nav button").forEach(button=>{
      const index = ["Início","TV ao vivo","Filmes","Séries"].indexOf(button.dataset.page);
      button.querySelector("span").textContent = index<0 ? listLabel() : strings[index];
    });
    const settingsButton=find("[data-settings]");
    labelControl(settingsButton,latestUpdate ? strings[4]+" · "+translated("Atualização disponível") : strings[4]);
    find(".catalog-categories h2").textContent=strings[5];
    labelControl(find("[data-show-categories]"),strings[5]);
    labelControl(find("[data-close-categories]"),support()[8]);
    const personal = listCopy();
    const tabs={history:personal[0],queue:library().queue};
    all("[data-history-filter]").forEach((button,index)=>{button.textContent=personal[index+1];});
    all("[data-list-view]").forEach((button,index)=>labelControl(button,personal[index+3]));
    all("[data-catalog-tab]").forEach(button=>{
      const label = button.firstElementChild || button;
      label.textContent=tabs[button.dataset.catalogTab];
    });
    const phrases = support();
    const elements = [
      null, "[data-episodes-section] h2", null, null, null,
      null, null, null, null, null,
      "[data-settings-tab=sources]", "[data-settings-tab=home]", "[data-settings-tab=playback]",
      "[data-settings-tab=performance]", "[data-settings-tab=language]"
    ];
    function setLabelText(selector,label) {
      const node = selector && find(selector);
      if (!node) return;
      if (node.childElementCount) {
        const text = [...node.childNodes].find(child=>child.nodeType===Node.TEXT_NODE && child.textContent.trim());
        if (text) text.textContent = " " + label;
      } else node.textContent = label;
    }
    elements.forEach((selector,index)=>setLabelText(selector,phrases[index]));
    const sourceLabelsBySelector = {
      "[data-settings-tab=metadata]":"Metadados",
      "[data-settings-tab=about]":"Sobre",
      "[data-sources-heading]":"Fontes de conteúdo",
      "[data-add-source-label]":"Adicionar fonte",
      "[data-playlist]":"Lista M3U",
      "[data-active-source]":"Nenhuma fonte ativa",
      "[data-video-heading]":"Abrir vídeo",
      "[data-open-local]":"Deste PC",
      "[data-settings-panel=sources] [data-link]":"Por link"
    };
    for (const [selector,phrase] of Object.entries(sourceLabelsBySelector)) {
      setLabelText(selector,translated(phrase));
    }
    find("#cinenauta-settings-title").textContent=strings[4];
    labelControl(find("[data-close-settings]"),phrases[8]);
    for (const control of all("[data-source-picker] form button, [data-source-dialog] .source-dialog-heading button, [data-playlist-dialog] .source-dialog-heading button")) {
      labelControl(control,phrases[8]);
    }
    all("[data-reload-source]").forEach(button=>labelControl(button,phrases[19]));
    find(".people").parentElement.querySelector("h2").textContent=phrases[2];
    labelControl(find("[data-film-back]"),phrases[0]);
    labelControl(find("[data-vod-dialog] form button"),phrases[0]);
    labelControl(find("[data-close-vod]"),(pipLabels[uiLanguage.value] || pipLabels["pt-BR"])[2]);
    labelControl(find("[data-tracks]"),phrases[5]);
    labelControl(find("[data-tv-fullscreen]"),phrases[tvExpanded ? 7 : 6]);
    labelControl(find("[data-mute]"),controlCopy()[currentVolume ? 0 : 1]);
    labelControl(find("[data-vod-mute]"),controlCopy()[currentVolume ? 0 : 1]);
    labelControl(find("[data-expand-vod]"),phrases[vodDialog.classList.contains("vod-expanded") ? 7 : 6]);
    labelControl(find("[data-vod-pip]"),controlCopy()[2]);
    all("[data-vod-skip]").forEach((button,index)=>labelControl(button,controlCopy()[index+3]));
    all("[data-page-by]").forEach((button,index)=>labelControl(button,controlCopy()[index+5]));
    find("[data-vod-volume]").setAttribute("aria-label",phrases[9]);
    for (const [input,index] of [[autoWatched,15],[hideWatched,16]]) {
      const label=input.parentElement;
      label.replaceChildren(input,document.createTextNode(" " + phrases[index]));
    }
  }
  uiLanguage.onchange=()=>{
    preferences.setItem("uiLanguage",uiLanguage.value);
    applyMenuLanguage();
    if (tour.open) renderTour();
    if (settings.open && !find("[data-settings-panel=sources]").hidden) refreshSourceSettings().catch(()=>{});
    render();
    if (currentPage==="Início") renderHighlight();
    if (vodPip) syncPipControls(true);
  };
  catalogScroll.addEventListener("scroll",()=>{
    if (catalogScroll.scrollHeight - catalogScroll.scrollTop - catalogScroll.clientHeight < 480) appendCatalogCards();
  },{passive:true});
  autoWatched.checked=preferences.getItem("autoWatched")!=="off";
  hideWatched.checked=preferences.getItem("hideWatched")==="on";
  autoWatched.onchange=()=>{
    preferences.setItem("autoWatched",autoWatched.checked?"on":"off");
    api("set_auto_watched",autoWatched.checked);
  };
  hideWatched.onchange=()=>{
    preferences.setItem("hideWatched",hideWatched.checked?"on":"off");
    render();
  };
  category.onchange=()=>{catalogCategory=category.value;offset=0;render();};
  find("[data-feature]").onclick=()=>displayedHighlight ? openTitle(displayedHighlight) : connected ? navigate("TV ao vivo") : showSourcePicker();
  find("[data-pause-highlights]").onclick=()=>{
    rotationSetting.checked = !rotationSetting.checked;
    rotationSetting.dispatchEvent(new Event("change"));
  };
  highlightDots.addEventListener("keydown", event => {
    const keys = {"ArrowLeft":highlight-1,"ArrowRight":highlight+1,"Home":0,"End":highlights.length-1};
    if (!Object.hasOwn(keys,event.key)) return;
    event.preventDefault();
    showHighlight(keys[event.key],true);
    highlightDots.children[(keys[event.key] + highlights.length) % highlights.length]?.focus();
  });
  hero.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0 || highlights.length < 2 || highlightMotion ||
        event.target.closest("button")) return;
    highlightDrag = {id:event.pointerId,x:event.clientX,y:event.clientY};
  });
  hero.addEventListener("pointermove", event => {
    if (highlightDrag?.id !== event.pointerId) return;
    const dx = event.clientX - highlightDrag.x;
    const dy = event.clientY - highlightDrag.y;
    if (Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) {
      if (!hero.hasPointerCapture(event.pointerId)) {
        hero.setPointerCapture(event.pointerId);
        const selection = window.getSelection();
        if (selection?.anchorNode && hero.contains(selection.anchorNode)) selection.removeAllRanges();
      }
      hero.classList.add("is-dragging");
      hero.style.setProperty("--drag-shift",Math.max(-110,Math.min(110, dx * .58))+"px");
    }
  });
  function endHighlightDrag(event) {
    if (highlightDrag?.id !== event.pointerId) return;
    const dx = event.clientX - highlightDrag.x;
    const dy = event.clientY - highlightDrag.y;
    const shift = parseFloat(hero.style.getPropertyValue("--drag-shift")) || 0;
    highlightDrag = undefined;
    hero.classList.remove("is-dragging");
    hero.style.removeProperty("--drag-shift");
    if (event.type === "pointerup" && Math.abs(dx) >= 46 && Math.abs(dx) > Math.abs(dy)) {
      showHighlight(highlight + (dx < 0 ? 1 : -1),true,shift);
    } else if (shift && !root.hasAttribute("data-static-interface")) {
      heroSlide.animate([{transform:`translate3d(${shift}px,0,0)`},{transform:"none"}],
        {duration:170,easing:"ease-out"});
    }
  }
  for (const type of ["pointerup","pointercancel","lostpointercapture"]) hero.addEventListener(type,endHighlightDrag);
  hero.addEventListener("pointerleave", event => {
    if (!hero.hasPointerCapture(event.pointerId)) endHighlightDrag(event);
  });
  hero.addEventListener("dragstart", event => event.preventDefault());
  lightModeSetting.checked = preferences.getItem("lightMode") === "on";
  motionSetting.checked = preferences.getItem("motion") !== "off";
  rotationSetting.checked = preferences.getItem("automaticHighlights") !== "off";
  for (const [setting, key] of [[lightModeSetting, "lightMode"], [motionSetting, "motion"],
    [rotationSetting, "automaticHighlights"]]) {
    setting.onchange = () => {
      preferences.setItem(key, setting.checked ? "on" : "off");
      applyMotionSettings();
    };
  }
  reduceMotion.addEventListener("change", applyMotionSettings);
  const synopsisLanguage=find("[data-synopsis-language]");
  const savedSynopsis = preferences.getItem("synopsisLanguage");
  synopsisLanguage.value = {pt:"pt-BR",en:"en-US"}[savedSynopsis] || savedSynopsis || "pt-BR";
  synopsisLanguage.onchange=async()=>{
    preferences.setItem("synopsisLanguage",synopsisLanguage.value);
    await api("set_language",synopsisLanguage.value);
    highlightMetadata.clear();
    highlightAccents.clear();
    loadHomeTrends();
    if (detail) await openTitle(detail.item);
    if (currentPage==="Início") renderHighlight();
  };
  find("[data-settings]").onclick=()=>showSettings(latestUpdate ? "about" : "sources");
  for (const tab of all("[data-settings-tab]")) tab.onclick=()=>showSettings(tab.dataset.settingsTab);
  settings.addEventListener("pointerdown",event=>{
    if (!settingsSourceMenu.contains(event.target)) settingsSourceMenu.open=false;
  });
  settings.addEventListener("keydown",event=>{
    if (event.key !== "Escape" || !settingsSourceMenu.open) return;
    event.preventDefault();
    settingsSourceMenu.open=false;
    settingsSourceMenu.querySelector("summary").focus();
  });
  settings.addEventListener("close",()=>{settingsSourceMenu.open=false;});
  for (const checkbox of all("[data-home-section]")) checkbox.onchange=()=>{
    homePreferences[checkbox.dataset.homeSection]=checkbox.checked;
    saveHomePreferences();
  };
  find("[data-reset-home]").onclick=()=>{
    homePreferences={};
    for (const checkbox of all("[data-home-section]")) checkbox.checked=true;
    saveHomePreferences();
  };
  function openPlaylist() {
    if (settings.open) settings.close();
    playlistDialog.showModal();
    updateVideo();
  }
  find("[data-playlist]").onclick=openPlaylist;
  for (const button of all("[data-pick-source]")) button.onclick=()=>{
    sourcePicker.close();
    ({xtream:openSource,m3u:openPlaylist,local:openLocalVideo})[button.dataset.pickSource]();
  };
  const playlistForm=find("[data-playlist-form]");
  async function addPlaylist(kind) {
    if (sourceBusy || restoringSource) return;
    sourceBusy=true;
    const status=find("[data-playlist-status]");
    status.hidden=false;
    status.textContent=translated("Abrindo lista…");
    try {
      const {name,remember,location}=playlistForm.elements;
      const result=kind==="file" ? await api("add_playlist_file",remember.checked,name.value) :
        await api("add_playlist_url",location.value,remember.checked,name.value);
      status.textContent=result.error || "";
      status.hidden=!result.error;
      if (result.connected) {
        playlistForm.reset();
        playlistDialog.close();
        await connect(result);
        if (result.notice) message("Lista M3U",result.notice);
      }
    } finally {
      sourceBusy=false;
    }
  }
  playlistForm.onsubmit=event=>{event.preventDefault();addPlaylist("url");};
  find("[data-playlist-file]").onclick=()=>addPlaylist("file");
  function reflectInitialVolume() {
    find("[data-default-volume-value]").textContent=defaultVolume.value+"%";
    defaultVolume.style.setProperty("--volume-fill",defaultVolume.value+"%");
  }
  defaultVolume.value=String(initialVolume);
  reflectInitialVolume();
  defaultVolume.oninput=()=>{
    reflectInitialVolume();
    initialVolume=Number(defaultVolume.value);
    preferences.setItem("initialVolume",defaultVolume.value);
    setVolume(initialVolume);
  };
  liveFormat.value=preferences.getItem("liveFormat") || "auto";
  liveFormat.onchange=()=>{
    preferences.setItem("liveFormat",liveFormat.value);
    api("set_live_format",liveFormat.value);
  };
  find("[data-source]").onclick=openSource;
  find("[data-source-form]").onsubmit=async event=>{
    event.preventDefault();
    if (sourceBusy || restoringSource) return;
    sourceBusy=true;
    const form=event.currentTarget;
    const submit=form.querySelector("[type=submit]");
    const output=find("[data-source-status]");
    submit.disabled=true;
    output.hidden=false;
    output.textContent=translated("Conectando…");
    try {
      const result=await api("connect",form.elements.server.value,form.elements.user.value,
                             form.elements.password.value,form.elements.remember.checked,form.elements.name.value);
      form.elements.password.value="";
      if (result.error) output.textContent=result.error;
      else {form.reset();output.hidden=true;sourceDialog.close();await connect(result);if(result.notice)message(translated("Conexão"),result.notice);}
    } finally {submit.disabled=false;sourceBusy=false;}
  };
  for (const button of all("[data-link]")) button.onclick=()=>{
    if (settings.open) settings.close();
    linkDialog.showModal();
    updateVideo();
  };
  find("[data-close-link]").onclick=()=>linkDialog.close();
  find("[data-link-form]").onsubmit=async event=>{
    event.preventDefault();
    const result=await api("open_link",event.currentTarget.elements.source.value);
    if (result.error) {find("[data-link-status]").textContent=result.error;return;}
    if (vodPip) await setVodPip(false,false);
    linkDialog.close();
    viewing={kind:"vod",revision:result.revision,name:translated("Vídeo por link")};
    showVod(viewing.name);
  };
  async function openLocalVideo() {
    const result=await api("open_file");
    if (result.revision) {
      if (vodPip) await setVodPip(false,false);
      viewing={kind:"vod",revision:result.revision,name:result.name};
      showVod(result.name);
    }
  }
  find("[data-open-local]").onclick=()=>{
    settings.close();
    openLocalVideo();
  };
  find("[data-credits]").onclick=()=>{
    settings.close();
    message("Créditos",translated("Cinenauta · Ícones Lucide · Reprodução LibVLC.")+" This product uses the TMDB API but is not endorsed or certified by TMDB.");
    find(".dialog-art").hidden=false;
    setImage(find(".dialog-art"),"tmdb-logo.png");
  };
  function backToCatalog() {
    if (!detail) return;
    const {item,scroll} = detail;
    detail = null;
    render();
    while (catalogScroll.scrollHeight - catalogScroll.clientHeight < scroll &&
        find(".cards").childElementCount < visibleCatalogItems.length) appendCatalogCards();
    catalogScroll.scrollTop = scroll;
    const card = all(".cards .poster").find(node=>node.dataset.titleId===item.id && node.dataset.titleSection===item.section);
    (card || find(currentPage===listPage ? ".catalog-tabs [aria-pressed=true]" : ".catalog-options input"))?.focus({preventScroll:true});
  }
  find("[data-film-back]").onclick=backToCatalog;
  find("[data-film-watched]").onclick=async()=>{
    const item=detail?.item;
    if (!item) return;
    const result=await api("mark_watched",item.section,item.id,!item.watched || item.newEpisodes);
    if (result.error) message("Histórico",result.error);
    else {
      item.watched=result.watched;
      item.newEpisodes=false;
      const updated = (catalogs.get(item.section) || []).find(entry=>entry.id===item.id);
      if (updated) {updated.watched=result.watched;updated.newEpisodes=false;}
      if (detail?.item===item) {
        for (const episode of detail.data?.episodes || []) episode.new = false;
        renderDetail();
      }
    }
  };
  find("[data-favorite]").onclick=()=>markFavorite(selected);
  find("[data-toggle]").onclick=togglePlayback;
  find("[data-vod-toggle]").onclick=togglePlayback;
  find("[data-vod-paused]").onclick=togglePlayback;
  find("[data-tv-retry]").onclick=()=>selected && tune(selected);
  for (const button of all("[data-vod-skip]")) {
    button.onclick=()=>api("seek",Math.max(0,Math.min(state.duration,state.position+Number(button.dataset.vodSkip)*1000)));
  }
  function setVodFullscreen(expanded) {
    const toggle=find("[data-expand-vod]");
    vodDialog.classList.toggle("vod-expanded",expanded);
    labelControl(toggle,support()[expanded ? 7 : 6]);
    showControlIcon(find("[data-vod-fullscreen-icon]"),expanded ? "minimize" : "maximize");
    toggle.setAttribute("aria-pressed",String(expanded));
    api("set_vod_fullscreen",expanded).catch(()=>{});
    showVideoControls();
    updateVideo();
  }
  const controlLabels = {
    ...locales.controls,
    "pt-BR":["Silenciar","Ativar som","Janela flutuante (PiP)","Voltar 10 segundos","Avançar 10 segundos","Página anterior","Próxima página"],
    "en-US":["Mute","Unmute","Picture-in-picture","Rewind 10 seconds","Forward 10 seconds","Previous page","Next page"],
    "es-ES":["Silenciar","Activar sonido","Ventana flotante (PiP)","Retroceder 10 segundos","Avanzar 10 segundos","Página anterior","Página siguiente"]
  };
  const controlCopy = () => controlLabels[uiLanguage.value] || controlLabels["pt-BR"];
  let pipControlKey = "";
  const pipLabels = {
    ...locales.pip,
    "pt-BR":["Pausar / continuar","Voltar ao player","Fechar"],
    "en-US":["Pause / resume","Return to player","Close"],
    "es-ES":["Pausar / reanudar","Volver al reproductor","Cerrar"]
  };
  function pipInterfaceLabels() {
    const controls=pipLabels[uiLanguage.value];
    return [support()[4],controls[1],controls[2],translated("Mover janela (Ctrl + setas)"),
      translated("Redimensionar janela (Ctrl + Shift + setas)"),"Cinenauta · "+controlCopy()[2]];
  }

  function syncPipControls(refreshLabels=false) {
    if (!vodPip) return;
    const playing=state.state==="playing";
    const key=uiLanguage.value+":"+playing;
    if (!refreshLabels && key===pipControlKey) return;
    pipControlKey=key;
    api("update_pip_playback",playing,support()[playing ? 3 : 4],refreshLabels ? pipInterfaceLabels() : null)
      .catch(()=>{pipControlKey="";});
  }

  async function setVodPip(enabled, restore = true) {
    if (enabled === vodPip || pipTransition) return;
    pipTransition = true;
    try {
      await api("set_vod_pip",enabled,pipInterfaceLabels());
      vodPip = enabled;
      lastBounds = "";
      pipControlKey="";
      if (enabled) {
        syncPipControls();
        setVodFullscreen(false);
        keepVodOnClose = true;
        vodDialog.close();
      } else if (restore) {
        vodDialog.showModal();
        showVideoControls();
        renderVod();
        find("[data-vod-pip]").focus();
      }
      updateVideo();
    } finally {
      pipTransition = false;
    }
  }
  const openVodPip = () => setVodPip(true).catch(()=>message("PiP",translated("Não foi possível abrir a janela flutuante.")));
  find("[data-vod-pip]").onclick = openVodPip;
  find("[data-close-vod]").onclick = () => vodDialog.close();
  vodDialog.addEventListener("click",event=>{
    if (event.target !== vodDialog || vodDialog.classList.contains("vod-expanded") ||
        find("[data-vod-pip]").disabled) return;
    const box = vodDialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX >= box.right ||
        event.clientY < box.top || event.clientY >= box.bottom) openVodPip();
  });
  window.addEventListener("cinenauta-pip-pause",()=>api("pause"));
  window.addEventListener("cinenauta-pip-return",()=>setVodPip(false));
  window.addEventListener("cinenauta-pip-close",()=>stopPlayback());
  find("[data-expand-vod]").onclick=()=>setVodFullscreen(!vodDialog.classList.contains("vod-expanded"));
  vodDialog.addEventListener("cancel",event=>{
    if (!find(".track-controls").hidden) {
      event.preventDefault();
      closeTracks();
      updateVideo();
      find("[data-tracks]").focus();
      return;
    }
    if (!vodDialog.classList.contains("vod-expanded")) return;
    event.preventDefault();
    setVodFullscreen(false);
  });
  vodDialog.addEventListener("keydown",event=>{
    if (event.altKey || event.ctrlKey || event.metaKey || event.target.closest("input,select,textarea")) return;
    const actions = {KeyK:"[data-vod-toggle]",KeyJ:"[data-vod-skip='-10']",KeyL:"[data-vod-skip='10']",
      KeyM:"[data-vod-mute]",KeyF:"[data-expand-vod]"};
    const control = actions[event.code] && find(actions[event.code]);
    if (!control && (event.code!=="Space" || event.target.closest("button"))) return;
    event.preventDefault();
    if (event.repeat) return;
    if (control) control.click();
    else togglePlayback();
  });
  function setTvFullscreen(enabled) {
    tvExpanded = enabled;
    root.classList.toggle("tv-expanded",enabled);
    const toggle = find("[data-tv-fullscreen]");
    toggle.setAttribute("aria-pressed",String(enabled));
    labelControl(toggle,support()[enabled?7:6]);
    showControlIcon(toggle.firstElementChild,enabled ? "minimize" : "maximize");
    api("set_vod_fullscreen",enabled).catch(()=>{});
    showVideoControls();
    updateVideo();
  }
  find("[data-tv-fullscreen]").onclick=()=>setTvFullscreen(!tvExpanded);
  function toggleMute() {
    if (currentVolume) {rememberedVolume=currentVolume;setVolume(0);}
    else setVolume(rememberedVolume || 75);
  }
  find("[data-mute]").onclick=toggleMute;
  find("[data-vod-mute]").onclick=toggleMute;
  volume.oninput=()=>setVolume(volume.value);
  find("[data-vod-volume]").oninput=event=>setVolume(event.target.value);
  seek.oninput=()=>{changingTime=true;renderVod();};
  seek.onchange=()=>{changingTime=false;api("seek",Number(seek.value));};
  vodDialog.addEventListener("close",()=>{
    if (keepVodOnClose) {
      keepVodOnClose = false;
      return;
    }
    if(vodDialog.classList.contains("vod-expanded")) setVodFullscreen(false);
    stopPlayback();
  });
  new ResizeObserver(updateVideo).observe(find(".vod-frame"));
  new ResizeObserver(updateVideo).observe(find(".vod-overlay"));
  new ResizeObserver(updateVideo).observe(find(".player-row"));
  for (const dialog of [settings,tour,sourceRename,sourcePicker,sourceDialog,playlistDialog,linkDialog,detailsDialog]) dialog.addEventListener("close",updateVideo);
  let trackRequest = 0;
  function closeTracks() {
    if (find(".track-controls").hidden) return;
    trackRequest += 1;
    find(".track-controls").hidden = true;
    find("[data-tracks]").setAttribute("aria-expanded","false");
  }
  find("[data-tracks]").onclick=async()=>{
    const tracks=find(".track-controls");
    if (!tracks.hidden) {
      closeTracks();
      updateVideo();
      return;
    }
    const generation = ++trackRequest;
    tracks.hidden=false;
    find("[data-tracks]").setAttribute("aria-expanded","true");
    showVideoControls();
    updateVideo();
    const playback = viewing;
    for (const [selector,subtitles] of [["[data-audio]",false],["[data-subtitles]",true]]) {
      const picker=find(selector);
      picker.replaceChildren();
      const {values,selected} = await api("tracks",subtitles).catch(()=>({values:[]}));
      if (generation!==trackRequest || tracks.hidden || playback!==viewing) return;
      if (!values.length) {
        const empty=element("span","meta",translated("Não há faixas disponíveis"));
        empty.dataset.overlayText="";
        picker.replaceChildren(empty);
        continue;
      }
      picker.replaceChildren(...values.map(([id,name])=>{
        const button = element("button","track-option");
        button.type = "button";
        button.setAttribute("aria-pressed",String(id===selected));
        const label = element("span","",translated(name));
        label.dataset.overlayLabel = "";
        button.append(label);
        button.onclick=async()=>{
          if (!await api("set_track",Number(id),subtitles).catch(()=>false) || playback!==viewing) return;
          for (const choice of picker.children) choice.setAttribute("aria-pressed",String(choice===button));
          updateVideo();
        };
        return button;
      }));
    }
    updateVideo();
  };
  const directions = {ArrowUp:[1,-1],ArrowDown:[1,1],ArrowLeft:[0,-1],ArrowRight:[0,1]};
  document.addEventListener("keydown",event=>{
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
    if (viewing && !vodPip && (vodDialog.open || currentPage==="TV ao vivo")) {
      showVideoControls();
      updateVideo();
    }
    if (event.key==="MediaPlayPause" && ["playing","paused"].includes(state.state)) {
      event.preventDefault();
      if (!event.repeat) api("pause");
      return;
    }
    if (["Escape","BrowserBack","GoBack"].includes(event.key) && !find("dialog[open]")) {
      if (tvExpanded) setTvFullscreen(false);
      else if (find(".show-categories")) setCategoryPanel(false);
      else if (detail) backToCatalog();
      else return;
      event.preventDefault();
      return;
    }
    const direction = directions[event.key];
    if (!direction) return;
    const [axis,sign] = direction;
    const active = document.activeElement;
    if ((axis===0 && active.matches("input,textarea")) ||
        (axis===1 && active.matches("select"))) return;
    const scope = all("dialog[open]").at(-1) || find(".catalog-layout.show-categories .catalog-categories") ||
      (tvExpanded ? find(".screen") : root);
    const controls = [...scope.querySelectorAll("button,input,select,a[href],textarea")].filter(node=>
      !node.disabled && node.tabIndex>=0 && node.getClientRects().length && getComputedStyle(node).visibility==="visible");
    if (!controls.length) return;
    if (!controls.includes(active)) {
      controls[0].focus();
      event.preventDefault();
      return;
    }
    const origin = active.getBoundingClientRect();
    const center = rect => [(rect.left+rect.right)/2,(rect.top+rect.bottom)/2];
    const start = center(origin);
    let best;
    let bestScore = Infinity;
    for (const control of controls) {
      if (control===active) continue;
      const rect = control.getBoundingClientRect();
      const point = center(rect);
      const distance = (point[axis]-start[axis])*sign;
      if (distance<5) continue;
      const overlap = axis===0 ? Math.min(rect.bottom,origin.bottom)-Math.max(rect.top,origin.top) :
        Math.min(rect.right,origin.right)-Math.max(rect.left,origin.left);
      const lateral = Math.abs(point[1-axis]-start[1-axis]);
      const score = distance + (overlap>0 ? lateral*.35 : lateral*2+40);
      if (score<bestScore) {best=control;bestScore=score;}
    }
    if (best) {
      best.focus({preventScroll:true});
      best.scrollIntoView({block:"nearest",inline:"nearest"});
    }
    event.preventDefault();
  });
  window.addEventListener("resize",()=>{
    if (innerWidth>720 && find(".show-categories")) setCategoryPanel(false);
    updateVideo();
  });
  root.addEventListener("pointermove",event=>{
    if (event.target.closest("[data-video-surface],[data-video-controls]")) showVideoControls();
  });
  root.addEventListener("pointerdown",event=>{
    if (event.target.closest("[data-video-surface],[data-video-controls]")) showVideoControls();
  });
  root.addEventListener("focusin",event=>{
    if (event.target.closest("[data-video-controls]")) {showVideoControls();updateVideo();}
  });
  window.addEventListener("resize",scheduleHomeFit);
  new ResizeObserver(scheduleHomeFit).observe(homeContent);
  const scrollingTimers = new WeakMap();
  document.addEventListener("scroll",event=>{
    const area = event.target === document ? document.documentElement : event.target;
    if (!(area instanceof Element)) return;
    clearTimeout(scrollingTimers.get(area));
    area.classList.add("scrolling");
    scrollingTimers.set(area,setTimeout(()=>area.classList.remove("scrolling"),650));
  },{capture:true,passive:true});
  window.addEventListener("scroll",updateVideo,{passive:true});
  setInterval(refreshHomeGuide,90000);
  setInterval(updateHomeCatalogs,60000);
  document.addEventListener("visibilitychange",updateHomeCatalogs);
  loadHomePreferences();
  collectStaticCopy();
  applyMenuLanguage();
  render();
  renderHighlight();
  applyMotionSettings();
  const startButton = find("[data-feature]");
  startButton.hidden = false;
  startButton.disabled = restoringSource;
  root.dataset.ready = "true";
  async function start() {
    try {
      pollPlayback();
      watchVideoPointer();
      api("installed_version").then(version=>{find("[data-installed-version]").textContent=translated("Versão {value}",version);}).catch(()=>{});
      const today=new Date().toDateString();
      if (preferences.getItem("releaseCheckDate")!==today) {
        preferences.setItem("releaseCheckDate",today);
        checkUpdate();
      }
      setVolume(currentVolume);
      const [result] = await Promise.all([
        api("restore"),
        api("set_auto_watched",autoWatched.checked).catch(()=>{}),
        api("set_live_format",liveFormat.value).catch(()=>{}),
        savedSynopsis && api("set_language",synopsisLanguage.value).catch(()=>{})
      ]);
      restoringSource = false;
      if (result.connected) await connect(result);
      else if (result.error) message(translated("Fonte salva"),result.error);
      else if (!preferences.getItem("introComplete") && !find("dialog[open]")) {
        const sources=await api("sources");
        if (!sources.error && !sources.entries.length && !find("dialog[open]")) openTour(true);
      }
    } catch {
      message(translated("Fonte salva"),translated("Não foi possível restaurar a fonte. Tente abri-la em Configurações → Fontes."));
    } finally {
      restoringSource = false;
      renderHighlight();
      if (settings.open && !find("[data-settings-panel=sources]").hidden) {
        refreshSourceSettings().catch(()=>{});
      }
    }
  }
  if (window.pywebview?.api) start();
  else window.addEventListener("pywebviewready",start,{once:true});
})();
