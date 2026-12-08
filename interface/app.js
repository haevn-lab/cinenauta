(() => {
  "use strict";
  const root = document.getElementById("cinenauta-windows");
  const find = (selector) => root.querySelector(selector);
  const all = (selector) => [...root.querySelectorAll(selector)];
  const pages = all("[data-page]");
  const search = find("input[type=search]");
  const searchField = find(".search");
  const uiLanguage = find("[data-ui-language]");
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
    "pt-BR":["Início","TV","Filmes","Séries","Astroteca","Configurações","Categorias","Catálogo","Favoritos","Assistidos recentemente","Assistidos","Buscar título ou ator","Buscar canais"],
    "en-US":["Home","TV","Movies","Series","Astro Library","Settings","Categories","Library","Favorites","Recently watched","Watched","Search title or actor","Search channels"],
    "es-ES":["Inicio","TV","Películas","Series","Astroteca","Ajustes","Categorías","Catálogo","Favoritos","Vistos recientemente","Vistos","Buscar título o actor","Buscar canales"]
  };
  uiLanguage.value = preferences.getItem("uiLanguage") || "pt-BR";
  const labels = () => uiText[uiLanguage.value] || uiText["pt-BR"];
  const libraryText = {
    "pt-BR": {all:"Todas",queue:"Fila",queued:"Na fila",add:"Adicionar à fila",remove:"Remover da fila",up:"Subir",down:"Descer",
      emptyQueue:"Adicione filmes ou séries à fila para organizar o que assistir.",unavailable:"Indisponível na fonte",
      favorited:"Favoritado",favorite:"Favoritar",watched:"Assistido",mark:"Marcar como assistido",newEpisodes:"Novos episódios",
      titles:"títulos",title:"título",loadingDetails:"Carregando detalhes…",noSummary:"Sinopse indisponível.",castLimited:"Busca limitada ao elenco da lista e do cache local. Configure o TMDB em Configurações → Idioma.",
      notFound:"Nenhum título encontrado.",watch:"Assistir",episode:"Assistir episódio",resume:"Retomar em"},
    "en-US": {all:"All",queue:"Queue",queued:"Queued",add:"Add to queue",remove:"Remove from queue",up:"Move up",down:"Move down",
      emptyQueue:"Add movies or series to arrange what to watch next.",unavailable:"Unavailable from this source",
      favorited:"Favorited",favorite:"Add to favorites",watched:"Watched",mark:"Mark as watched",newEpisodes:"New episodes",
      titles:"titles",title:"title",loadingDetails:"Loading details…",noSummary:"Synopsis unavailable.",castLimited:"Search uses local cast metadata. Configure TMDB in Settings → Language.",
      notFound:"No titles found.",watch:"Watch",episode:"Watch episode",resume:"Resume at"},
    "es-ES": {all:"Todas",queue:"Cola",queued:"En cola",add:"Añadir a la cola",remove:"Quitar de la cola",up:"Subir",down:"Bajar",
      emptyQueue:"Añade películas o series para organizar qué ver después.",unavailable:"No disponible en esta fuente",
      favorited:"Favorito",favorite:"Añadir a favoritos",watched:"Visto",mark:"Marcar como visto",newEpisodes:"Episodios nuevos",
      titles:"títulos",title:"título",loadingDetails:"Cargando detalles…",noSummary:"Sinopsis no disponible.",castLimited:"La búsqueda usa el reparto local. Configura TMDB en Ajustes → Idioma.",
      notFound:"No se encontraron títulos.",watch:"Ver",episode:"Ver episodio",resume:"Reanudar en"}
  };
  const library = () => libraryText[uiLanguage.value] || libraryText["pt-BR"];
  const supportingText = {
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
  let queueRequest;
  let queueChanging = false;
  const category = find(".tuner select");
  const settings = find("[data-settings-dialog]");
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
  const homeLayout = find(".home-layout");
  const homeShelves = find(".home-shelves");
  const resumeShelf = find("[data-continue-shelf]");
  const recentShelf = find("[data-recent-shelf]");
  const homeGuide = find(".home-guide");
  const homeGuideList = find(".home-guide-list");
  const catalogNames = ["Filmes", "Séries"];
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
  let currentPage = "Início";
  let catalogTab = "all";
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
  let currentVolume = Number(preferences.getItem("initialVolume") ?? 75);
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

  const api = (name, ...args) => window.pywebview.api[name](...args);
  const normalize = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  const currentItems = () => catalogs.get(currentPage) || [];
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
    bar.setAttribute("aria-label", "Progresso assistido");
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");
    bar.setAttribute("aria-valuenow", String(value));
    const fill = element("span");
    fill.style.width = value + "%";
    bar.append(fill);
    return bar;
  }

  function message(title, text) {
    find("#cinenauta-details-title").textContent = title;
    const art = find(".dialog-art");
    art.hidden = true;
    setImage(art,"");
    find(".dialog-body p").textContent = text;
    if (!detailsDialog.open) detailsDialog.showModal();
    updateVideo();
  }

  async function loadCatalog(section, refresh = false) {
    if (!connected) return;
    if (inflight.has(section)) return inflight.get(section);
    if (catalogs.has(section) && !refresh) return;
    const loading = api("catalog", section);
    inflight.set(section, loading);
    if (section === currentPage) render();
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
        if (section === currentPage) render();
        if (catalogNames.includes(section) && !catalogNames.some(name => inflight.has(name))) {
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
      .sort((left,right) => right.added - left.added).slice(0,4);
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
    const resumeCards = [...resumeShelf.querySelector(".home-shelf-items").children];
    const recentCards = [...recentShelf.querySelector(".home-shelf-items").children];
    const channels = [...homeGuideList.children];
    const wideHome = homeContent.clientWidth >= 650;
    const variants = [
      ["normal",4,4,4], ["compact",4,4,4], ["compact",2,4,3],
      ["tight",2,3,2], ["tight",2,2,1], ["tight",1,2,1],
      ["tight",2,0,1], ["tight",2,0,0], ["tight",1,0,0], ["tight",0,0,0]
    ];
    const maxBottom = homeContent.getBoundingClientRect().bottom;

    for (const [density,resumeLimit,recentLimit,channelLimit] of variants) {
      homeContent.dataset.density = density;
      resumeShelf.hidden = !resumeCards.length || !resumeLimit;
      recentShelf.hidden = !recentCards.length || !recentLimit;
      homeGuide.hidden = homePreferences.guide === false || !channelLimit;
      homeShelves.hidden = resumeShelf.hidden && recentShelf.hidden;
      homeLayout.hidden = homeGuide.hidden && homeShelves.hidden;
      for (const [items, limit] of [[resumeCards,resumeLimit],
        [recentCards,wideHome ? recentLimit : Math.min(3,recentLimit)],[channels,channelLimit]]) {
        items.forEach((item, index) => { item.hidden = index >= limit; });
      }
      const last = homeLayout.hidden ? hero : homeLayout;
      if (last.getBoundingClientRect().bottom <= maxBottom + 0.5) return;
    }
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
      if (!isProgress && item.backdrop) {
        const panoramic = image(item.backdrop);
        panoramic.hidden = true;
        panoramic.addEventListener("load", () => {
          if (panoramic.naturalWidth / panoramic.naturalHeight >= 1.45) {
            panoramic.hidden = false;
            cover.replaceChildren(panoramic);
            cover.classList.add("has-backdrop");
          } else panoramic.remove();
        }, {once:true});
        panoramic.loading = "eager";
        cover.append(panoramic);
      }
      const labels = element("span","home-item-labels");
      const type = item.section === "Filmes" ? "Filme" : "Série";
      labels.append(element("strong","",item.name));
      if (isProgress) {
        const minutes = Math.ceil(item.remaining / 60000);
        const status = minutes > 0 ? minutes + (minutes === 1 ? " min restante" : " min restantes")
          : Math.max(1, Math.round(item.progress * 100)) + "% assistido";
        const playback = element("span","home-item-progress");
        playback.append(progress(item.progress),element("span","meta",status));
        labels.append(playback);
      } else {
        labels.append(element("span","meta",[type,item.year].filter(Boolean).join(" · ")));
      }
      button.append(cover,labels);
      button.onclick = () => openTitle(item);
      row.append(button);
    }
  }

  function renderHighlight() {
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
    find(".home-meta").textContent = item ? "Destaque" : "Sua central de mídia";
    find("#cinenauta-hero-title").textContent = name?.replace(/\s+(\[[^\[\]\s]+\])$/u,"\u00a0$1") ||
      "Seu espaço para assistir";
    const meta = find("[data-highlight-meta]");
    meta.hidden = !item;
    meta.textContent = item ? [item.section === "Filmes" ? "Filme" : "Série",
      extra?.genre,year].filter(Boolean).join(" · ") : "";
    const summary = find("[data-highlight-summary]");
    summary.textContent = item ? extra?.summary || "" :
      (connected ? "Acesse os canais, filmes e séries da sua lista." : "Adicione uma lista Xtream Codes ou M3U para acessar seu conteúdo.");
    summary.hidden = !summary.textContent;
    find("[data-feature]").textContent = item ? "Ver detalhes" : connected ? "Abrir TV" : "Conectar fonte";
    renderHighlightDots();
    scheduleHomeFit();
    if (item && currentPage === "Início") {
      warmHighlight(item);
      for (const offset of [-1,1]) warmHighlight(highlights[(highlight + offset + highlights.length) % highlights.length]);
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
    highlightDots.style.setProperty("--active-dot",highlight);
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
    if (!connected || currentPage !== "Início" || homeGuideRequest || homePreferences.guide === false) return;
    const note = find("[data-home-guide-note]");
    const list = homeGuideList;
    if (!list.children.length) note.textContent = "Carregando programação…";
    const request = api("home_guide");
    homeGuideRequest = request;
    try {
      const result = await request;
      if (homeGuideRequest !== request) return;
      list.replaceChildren();
      find(".guide-live").hidden = !result.channels.some(channel => channel.program);
      note.textContent = result.channels.length ?
        (result.favorites ? "Seus canais favoritos" : "Canais em destaque") : "Nenhum canal disponível para o guia.";
      for (const channel of result.channels) {
        const button = element("button","home-guide-item");
        button.type = "button";
        const logo = element("span","home-channel-logo");
        if (channel.cover) logo.append(image(channel.cover));
        else logo.append(element("span","home-channel-monogram",channel.name.slice(0,2).toUpperCase()));
        logo.setAttribute("aria-hidden","true");
        const labels = element("span","home-channel-labels");
        labels.append(element("span","meta",channel.name),
          element("strong","",channel.program || "Programação indisponível"));
        button.append(logo, labels);
        button.onclick = async () => {
          await navigate("TV ao vivo");
          const selectedChannel = currentItems().find(item => item.id === channel.id);
          if (selectedChannel) await tune(selectedChannel);
        };
        list.append(button);
      }
    } catch {
      if (homeGuideRequest === request && !list.children.length) note.textContent = "Programação indisponível no momento.";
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
    const astro = currentPage === "Astroteca";
    const catalog = catalogNames.includes(currentPage);
    const toolbar = find(".toolbar");
    const searchParent = live ? find(".tuner") : catalog ? find(".catalog-options") : toolbar;
    if (searchField.parentElement !== searchParent) searchParent.firstElementChild.after(searchField);
    find(".shell").classList.toggle("is-home",home);
    find(".shell").classList.toggle("is-tv",live);
    find(".shell").classList.toggle("is-catalog",catalog);
    toolbar.hidden = home || live || catalog;
    searchField.hidden = home || astro;
    find("[data-heading]").textContent = labels()[["Início","TV ao vivo","Filmes","Séries","Astroteca"].indexOf(currentPage)] || currentPage;
    search.placeholder = labels()[live ? 12 : 11];
    search.setAttribute("aria-label", search.placeholder);
    find("[data-home]").hidden = !home;
    find(".live-layout").hidden = !live;
    find(".catalog-layout").hidden = !catalog;
    find(".astro-layout").hidden = !astro;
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
    const stopping = viewing && stop ? stopPlayback() : null;
    currentPage = page;
    if (page !== "Início") {
      queuedHighlight = undefined;
      clearHighlightMotion();
    }
    detail = null;
    catalogTab = "all";
    channelTab = "all";
    catalogCategory = "";
    offset = 0;
    search.value = "";
    castResult = undefined;
    catalogScroll.scrollTop = 0;
    window.scrollTo(0,0);
    render();
    if (page === "Início") {
      renderHighlight();
      refreshHomeGuide();
      updateHomeCatalogs();
    }
    await loadCatalog(page);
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
    if (!connected) return "Adicione sua lista em Configurações → Fontes.";
    if (inflight.has(currentPage)) return "Carregando " + kind + "…";
    return "Nenhum " + (kind === "canais" ? "canal encontrado." : "título encontrado.");
  }

  function renderChannels() {
    const entries = currentItems();
    const options = ["", ...new Set(entries.map(item => item.category))];
    if (category.dataset.size !== String(options.length)) {
      category.replaceChildren(...options.map(name => new Option(name || "Todas as categorias", name)));
      category.dataset.size = String(options.length);
    }
    category.value = catalogCategory;
    const query = normalize(search.value.trim());
    const filtered = entries.filter(item => (!catalogCategory || item.category === catalogCategory) &&
      (channelTab === "all" || item.favorite) && item.queryName.includes(query));
    find("[data-channel-count]").textContent = filtered.length + (filtered.length===1 ? " canal" : " canais");
    find("[data-no-channels]").hidden = filtered.length !== 0;
    find("[data-no-channels]").textContent = emptyMessage("canais");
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
    find(".screen-caption").hidden = playback === "playing";
    find("[data-tv-status]").textContent = {loading:"Abrindo canal…",paused:"Reprodução pausada",
      idle:"Selecione um canal para assistir.",ended:"A transmissão foi interrompida.",
      error:state.message || "Não foi possível abrir este canal."}[playback] || "";
    find("[data-toggle]").disabled = !["playing","paused"].includes(playback);
    find("[data-toggle]").setAttribute("aria-label", playback === "paused" ? "Continuar" : "Pausar");
    find("[data-tv-play]").hidden = playback !== "paused";
    find("[data-tv-pause]").hidden = playback === "paused";
    find("[data-channel-title]").textContent = selected?.name || "TV ao vivo";
    find("[data-channel-program]").textContent = guide.find(item => item.current)?.title || "Programação indisponível";
    find("[data-channel-next]").textContent = guide.find(item => !item.current)?.title || "Programação indisponível";
    const favorite = find("[data-favorite]");
    favorite.disabled = !selected;
    favorite.setAttribute("aria-pressed",String(Boolean(selected?.favorite)));
    favorite.setAttribute("aria-label",selected?.favorite ? "Remover canal dos favoritos" : "Adicionar canal aos favoritos");
  }

  async function tune(item) {
    if (currentPage !== "TV ao vivo") return;
    selected = item;
    guide = [];
    const request = {kind:"tv",item};
    viewing = request;
    state = {state:"loading"};
    renderChannels();
    updateVideo();
    api("guide",item.id).then(list => {
      if (selected === item) {guide = list; renderTvPlayer();}
    });
    const result = await api("play","TV ao vivo",item.id);
    if (viewing !== request) return;
    if (result.error) state = {state:"error",message:result.error};
    else request.revision = result.revision;
    renderTvPlayer();
  }

  function renderCatalog() {
    const catalog = currentItems();
    const copy = library();
    const favoriteCount = catalog.filter(item=>item.favorite).length;
    const favoriteTab = find('[data-catalog-tab="favorites"]');
    favoriteTab.hidden = favoriteCount === 0;
    find("[data-favorites-count]").textContent = favoriteCount;
    if (favoriteTab.hidden && catalogTab === "favorites") catalogTab = "all";
    const queueCount = find("[data-queue-count]");
    queueCount.hidden = !watchQueue.length;
    queueCount.textContent = watchQueue.length;
    const categories = ["", ...new Set(catalog.map(item => item.category))].sort((a,b)=>a.localeCompare(b,"pt-BR"));
    const list = find(".category-list");
    const categoryKey = JSON.stringify([currentPage,uiLanguage.value,categories]);
    if (list.dataset.categories !== categoryKey) {
      list.dataset.section = currentPage;
      list.dataset.categories = categoryKey;
      list.replaceChildren();
      for (const name of categories) {
        const button = element("button","",name || copy.all);
        button.type = "button";
        button.dataset.category = name;
        button.onclick = () => {catalogCategory=name;if(catalogTab==="queue")catalogTab="all";search.value="";castResult=undefined;catalogScroll.scrollTop=0;detail=null;render();};
        list.append(button);
      }
    }
    for (const button of list.children) button.setAttribute("aria-pressed",String(button.dataset.category===catalogCategory));
    if (detail) {renderDetail();return;}
    for (const button of all("[data-catalog-tab]")) button.setAttribute("aria-pressed",String(button.dataset.catalogTab===catalogTab));
    const cards = find(".cards");
    const empty = find("[data-no-titles]");
    const queueOpen = catalogTab === "queue";
    const queueItems = find("[data-queue-items]");
    cards.hidden = queueOpen;
    queueItems.hidden = !queueOpen;
    if (queueOpen) {
      visibleCatalogItems = [];
      cards.replaceChildren();
      empty.hidden = Boolean(watchQueue.length);
      empty.textContent = copy.emptyQueue;
      find("[data-catalog-status]").textContent = `${watchQueue.length} ${watchQueue.length === 1 ? copy.title : copy.titles}`;
      renderQueue();
      return;
    }
    queueItems.replaceChildren();
    const query = normalize(search.value.trim());
    const matchedActors = castResult?.query === query ? castResult.ids : new Set();
    const filtered = catalog.filter(item => (query || !catalogCategory || item.category===catalogCategory) &&
      (!query || item.queryName.includes(query) || normalize(item.cast || "").includes(query) || matchedActors.has(item.id)) &&
      (query || catalogTab!=="favorites" || item.favorite) &&
      (query || catalogTab!=="recent" || item.last || item.watched) &&
      (query || catalogTab!=="watched" || item.watched) &&
      (!hideWatched.checked || catalogTab!=="all" || !item.watched || item.newEpisodes));
    if (catalogTab==="recent") filtered.sort((a,b)=>b.last-a.last);
    cards.replaceChildren();
    empty.hidden = filtered.length !== 0;
    empty.textContent = !connected || inflight.has(currentPage) || errors.has(currentPage) ? emptyMessage("títulos") : copy.notFound;
    visibleCatalogItems = filtered;
    find("[data-catalog-status]").textContent = `${filtered.length} ${filtered.length === 1 ? copy.title : copy.titles}` +
      (query && castResult?.query === query && castResult.limited ? " · " + copy.castLimited : "");
    appendCatalogCards();
  }

  function appendCatalogCards() {
    const cards = find(".cards");
    const copy = library();
    const queued = new Set(watchQueue.map(item=>item.section + ":" + item.id));
    const start = cards.children.length;
    for (const item of visibleCatalogItems.slice(start,start+48)) {
      const card = element("button","poster");
      card.type = "button";
      const art = element("span","poster-art");
      if (item.cover) art.append(image(item.cover));
      if (item.newEpisodes) {
        const badge = element("span","catalog-new",copy.newEpisodes);
        art.append(badge);
      }
      const label = element("span","poster-details");
      label.append(element("strong","",item.name),element("small","",item.category));
      const pills = element("span","catalog-pills");
      if (item.watched && !item.newEpisodes) pills.append(element("span","catalog-pill pill-watched","✓ " + copy.watched));
      if (item.favorite) pills.append(element("span","catalog-pill pill-favorite","★ " + copy.favorited));
      if (queued.has(item.section + ":" + item.id)) pills.append(element("span","catalog-pill pill-queue",copy.queued));
      if (pills.children.length) label.append(pills);
      if (item.progress && (!item.watched || item.newEpisodes)) label.append(progress(item.progress));
      card.append(art,label);
      card.onclick = () => openTitle(item);
      cards.append(card);
    }
  }

  function renderQueue() {
    const copy = library();
    const bySection = new Map(catalogNames.map(section=>[section,new Map((catalogs.get(section) || []).map(item=>[item.id,item]))]));
    const list = find("[data-queue-items]");
    list.replaceChildren();
    watchQueue.forEach((entry,index) => {
      const row = element("li","queue-row");
      const item = bySection.get(entry.section)?.get(entry.id);
      const title = element("button","queue-title");
      title.type = "button";
      title.disabled = !item;
      title.append(element("strong","",item?.name || entry.name));
      title.append(element("span","meta",labels()[entry.section === "Filmes" ? 2 : 3] + (item ? "" : " · " + copy.unavailable)));
      if (item) title.onclick = () => openTitle(item);
      const actions = element("div","queue-actions");
      for (const [action, glyph, label, disabled] of [
        ["up","↑",copy.up,index === 0], ["down","↓",copy.down,index === watchQueue.length-1], ["remove","×",copy.remove,false]
      ]) {
        const button = element("button","secondary",glyph);
        button.type = "button";
        button.dataset.queueAction = action;
        button.setAttribute("aria-label",label + ": " + entry.name);
        button.disabled = disabled || queueChanging;
        button.onclick = async () => {
          if (!await changeQueue(entry,action)) return;
          const moved = watchQueue.findIndex(item=>item.section===entry.section && item.id===entry.id);
          const row = list.children[moved < 0 ? Math.min(index,list.children.length-1) : moved];
          const control = row?.querySelector(`[data-queue-action="${action}"]:not(:disabled)`);
          (control || row?.querySelector("[data-queue-action=remove]") || find('[data-catalog-tab="queue"]')).focus();
        };
        actions.append(button);
      }
      row.append(title,actions);
      list.append(row);
    });
  }

  async function loadWatchQueue() {
    const request = api("watch_queue");
    queueRequest = request;
    const result = await request.catch(()=>({}));
    if (queueRequest !== request || !Array.isArray(result.items)) return;
    watchQueue = result.items;
    if (catalogNames.includes(currentPage)) renderCatalog();
  }

  async function changeQueue(item, action) {
    if (queueChanging) return false;
    queueChanging = true;
    const profile = homeProfile;
    queueRequest = undefined;
    try {
      const result = await api("change_queue",item.section,item.id,action);
      if (homeProfile !== profile) return false;
      if (!Array.isArray(result.items)) {
        message(library().queue,result.error);
        return false;
      }
      watchQueue = result.items;
      return true;
    } catch {
      return false;
    } finally {
      queueChanging = false;
      if (catalogNames.includes(currentPage)) renderCatalog();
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

  async function openTitle(item) {
    const fromQueue = catalogTab === "queue";
    if (item.section !== currentPage) await navigate(item.section);
    if (fromQueue) catalogTab = "queue";
    const request = {item, episodeArtwork: new Map()};
    detail = request;
    find(".movie-detail").scrollTop = 0;
    episodeRail.scrollLeft = 0;
    render();
    const result = await api("details",item.section,item.id);
    if (detail !== request) return;
    request.data = result;
    renderDetail();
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
    find("#cinenauta-film-title").textContent = data?.name || item.name;
    find("[data-film-meta]").textContent = [data?.year || item.year,item.category].filter(Boolean).join(" · ");
    find("[data-film-summary]").textContent = !data ? copy.loadingDetails : data.error || data.summary || copy.noSummary;
    setImage(find("[data-detail-art]"),data?.cover || item.cover);
    const people = find(".people");
    people.replaceChildren();
    for (const [name,photo] of (data?.cast || [])) {
      const person = element("button","person");
      person.type = "button";
      const initials = name.trim().split(/\s+/).slice(0,2).map(word=>word[0]).join("");
      const portrait = element("span","portrait",initials);
      portrait.setAttribute("aria-hidden","true");
      if (photo) portrait.append(image(photo));
      person.append(portrait,element("span","person-name",name));
      person.onclick = () => {
        detail=null;
        catalogTab="all";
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
    const favorite = find("[data-film-favorite]");
    favorite.setAttribute("aria-pressed",String(Boolean(item.favorite)));
    favorite.querySelector("span").textContent = item.favorite ? copy.favorited : copy.favorite;
    const watched = find("[data-film-watched]");
    watched.setAttribute("aria-pressed",String(Boolean(item.watched && !item.newEpisodes)));
    watched.textContent = item.watched && !item.newEpisodes ? "✓ " + copy.watched : copy.mark;
    watched.disabled = !data || Boolean(data.error);
    const queue = find("[data-film-queue]");
    const queued = watchQueue.some(entry=>entry.section===item.section && entry.id===item.id);
    queue.setAttribute("aria-pressed",String(queued));
    queue.textContent = queued ? copy.queued : copy.add;
    queue.setAttribute("aria-label",queued ? copy.remove : copy.add);
    queue.onclick = () => changeQueue(item,queued ? "remove" : "add");
    if (item.newEpisodes) find("[data-film-meta]").textContent += " · " + copy.newEpisodes;
    const episodes = data?.episodes || [];
    const next = resumeEpisode(episodes);
    const resume = next?.resume || data?.resume || 0;
    const play = find("[data-film-play]");
    play.disabled = !data || Boolean(data.error) || item.section==="Séries" && episodes.length===0;
    play.querySelector("span").textContent = resume ? copy.resume + " " + timecode(resume) : next ? copy.episode : copy.watch;
    play.onclick = () => playTitle(item,next,idLabel(item,next));
    renderEpisodes(episodes,next);
    const track = find("[data-film-progress]");
    track.replaceChildren();
    if (episodes.length) {
      const total=episodes.reduce((sum,episode)=>sum+episode.duration,0);
      const watched=episodes.reduce((sum,episode)=>sum+episode.watched,0);
      const fraction=episodes.every(episode=>episode.duration) ? watched/total :
        episodes.filter(episode=>episode.watched && !episode.resume).length/episodes.length;
      track.append(element("span","",Math.min(100,Math.round(fraction*100))+"% da série assistida"),progress(fraction));
    } else if (data?.duration && item.progress) {
      track.append(element("span","",resume ? "Você parou em "+timecode(resume) : "Assistido"),progress(item.progress));
    }
  }

  const episodeRail = find("#episode-rail");
  const seasonPicker = find("[data-season]");
  const episodeArrows = all("[data-episode-scroll]");
  const seasonLabels = {
    "pt-BR": ["Temporada","Episódios anteriores","Próximos episódios"],
    "en-US": ["Season","Previous episodes","Next episodes"],
    "es-ES": ["Temporada","Episodios anteriores","Próximos episodios"]
  };

  function updateEpisodeArrows() {
    episodeArrows[0].disabled = episodeRail.scrollLeft < 1;
    episodeArrows[1].disabled = episodeRail.scrollLeft + episodeRail.clientWidth >= episodeRail.scrollWidth - 1;
  }

  episodeRail.addEventListener("scroll",updateEpisodeArrows,{passive:true});
  new ResizeObserver(updateEpisodeArrows).observe(episodeRail);
  for (const arrow of episodeArrows) {
    arrow.onclick = () => episodeRail.scrollBy({
      left: Number(arrow.dataset.episodeScroll) * episodeRail.clientWidth,
      behavior: lightModeSetting.checked || reduceMotion.matches ? "instant" : "smooth"
    });
  }
  seasonPicker.onchange = () => {
    detail.season = Number(seasonPicker.value);
    episodeRail.scrollLeft = 0;
    renderEpisodes(detail.data.episodes);
  };

  function renderEpisodes(episodes,next) {
    const section = find("[data-episodes-section]");
    section.hidden = !episodes.length;
    if (section.hidden) return;
    const request = detail;
    const labels = seasonLabels[uiLanguage.value] || seasonLabels["pt-BR"];
    const seasons = new Set(episodes.map(episode=>episode.seasonNumber));
    if (!seasons.has(request.season)) {
      request.season = (episodes.find(episode=>episode.new) || next || episodes[0]).seasonNumber;
    }
    const season = request.season;
    const selected = episodes.filter(episode=>episode.seasonNumber===season);
    const copy = library();
    const left = episodeRail.scrollLeft;
    seasonPicker.setAttribute("aria-label",labels[0]);
    episodeArrows.forEach((button,index)=>button.setAttribute("aria-label",labels[index+1]));
    const options = [...seasons].map(number=>new Option(labels[0] + " " + number, number));
    seasonPicker.replaceChildren(...options);
    seasonPicker.value = season;
    const artwork = request.episodeArtwork.get(season);
    episodeRail.replaceChildren();
    for (const episode of selected) {
      const row = element("button","episode");
      row.type = "button";
      const preview = element("span","episode-preview");
      const photo = episode.cover || artwork?.[episode.number];
      if (photo) preview.append(image(photo));
      const playIcon = element("span","episode-play");
      playIcon.setAttribute("aria-hidden","true");
      preview.append(playIcon);
      if (episode.new) preview.append(element("span","catalog-new",copy.newEpisodes));
      const label = element("span","episode-label");
      label.append(element("strong","",episode.name),element("span","meta",
        episode.resume ? copy.resume + " " + timecode(episode.resume) : episode.watched ? copy.watched :
        episode.duration ? timecode(episode.duration) : ""));
      if (episode.duration && episode.watched) label.append(progress(episode.watched/episode.duration));
      row.append(preview,label);
      row.onclick = () => playTitle(request.item,episode,idLabel(request.item,episode));
      episodeRail.append(row);
    }
    episodeRail.scrollLeft = left;
    updateEpisodeArrows();
    if (request.data.episodeArtAvailable && !request.episodeArtwork.has(season) && selected.some(episode=>!episode.cover)) {
      request.episodeArtwork.set(season,{});
      api("episode_artwork",request.item.id,season).then(result=>{
        request.episodeArtwork.set(season,result);
        if (detail === request && request.season === season) {
          selected.forEach((episode,index)=>{
            const photo = result?.[episode.number];
            if (!episode.cover && photo) episodeRail.children[index].firstElementChild.prepend(image(photo));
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

  function showVod(name) {
    find("#cinenauta-vod-title").textContent = name;
    find(".track-controls").hidden = true;
    seek.value = "0";
    seek.max = "1";
    seek.disabled = true;
    if (!vodDialog.open) vodDialog.showModal();
    state = {state:"loading"};
    renderVod();
    updateVideo();
  }

  async function playTitle(item,episode,name) {
    const request={kind:"vod",item};
    viewing=request;
    showVod(name);
    const result=await api("play",item.section,item.id,episode?.id || null);
    if (viewing!==request) return;
    if (result.error) {state={state:"error",message:result.error};renderVod();}
    else request.revision=result.revision;
  }

  function renderVod() {
    const strings = support();
    find("[data-vod-status]").textContent = {loading:strings[20],playing:"",paused:strings[21],
      ended:strings[22],error:state.message || strings[23]}[state.state] || "";
    find("[data-vod-status]").hidden = state.state === "playing";
    seek.max=String(state.duration || 1);
    seek.disabled = !state.seekable || !state.duration || state.state==="loading";
    if (!changingTime) seek.value=String(state.position || 0);
    find("[data-vod-position]").textContent=timecode(changingTime?Number(seek.value):state.position);
    find("[data-vod-duration]").textContent=timecode(state.duration);
    const toggle=find("[data-vod-toggle]");
    toggle.disabled = !["playing","paused"].includes(state.state);
    toggle.textContent = state.state==="paused" ? strings[4] : strings[3];
  }

  function updateVideo() {
    let bounds = null;
    const modal = settings.open || sourceDialog.open || playlistDialog.open || linkDialog.open || detailsDialog.open;
    if (!modal && viewing && ["playing","paused"].includes(state.state)) {
      const surface = viewing.kind === "tv" && currentPage === "TV ao vivo" && !vodDialog.open ?
        find(".screen-image") : viewing.kind === "vod" && vodDialog.open ? find(".vod-art") : null;
      if (surface) {
        const rect=surface.getBoundingClientRect();
        const top = viewing.kind === "tv" ? find(".chrome").getBoundingClientRect().bottom : 0;
        if (rect.width && rect.top>=top && rect.left>=0 && rect.bottom<=innerHeight+1) {
          bounds=[rect.left,rect.top,rect.width,rect.height].map(value=>Math.round(value*devicePixelRatio));
        }
      }
    }
    const key=JSON.stringify(bounds);
    if (key!==lastBounds && window.pywebview?.api) {
      lastBounds=key;
      api("place_video",bounds).catch(()=>{lastBounds="";});
    }
  }

  async function stopPlayback() {
    const previous = viewing;
    viewing=null;
    state={};
    updateVideo();
    await api("stop");
    if (previous?.item && previous.kind==="vod") {
      await loadCatalog(previous.item.section,true);
      if (detail?.item.id === previous.item.id && currentPage === previous.item.section) {
        const data=await api("details",currentPage,previous.item.id);
        if (detail?.item.id===previous.item.id && detail.item.section===previous.item.section) {
          detail.item=(catalogs.get(previous.item.section) || []).find(item=>item.id===previous.item.id) || detail.item;
          detail.data=data;
          renderDetail();
        }
      }
    }
    if (currentPage==="TV ao vivo") renderTvPlayer();
  }

  async function pollPlayback() {
    if (viewing?.revision) {
      const latest = await api("status").catch(()=>null);
      if (latest?.revision === viewing?.revision) {
        state=latest;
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
    find("[data-volume-on]").hidden=currentVolume===0;
    find("[data-volume-off]").hidden=currentVolume!==0;
    api("set_volume",currentVolume);
  }

  async function connect(result) {
    if (!result.connected) return;
    connected=true;
    viewing=null;
    state={};
    homeProfile=result.profile || "default";
    loadHomePreferences();
    watchQueue=[];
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
    loadCatalog("TV ao vivo");
    loadCatalog("Filmes");
    loadCatalog("Séries").then(checkSeriesUpdates).catch(()=>{});
    loadWatchQueue();
    loadHomeTrends();
    refreshHomeGuide();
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
    for (const button of all("[data-settings-tab]")) {
      button.setAttribute("aria-pressed",String(button.dataset.settingsTab === tab));
    }
    for (const panel of all("[data-settings-panel]")) panel.hidden=panel.dataset.settingsPanel !== tab;
    if (!settings.open) settings.showModal();
    if (tab === "sources") refreshSourceSettings();
    if (tab === "language") api("metadata_settings").then(showMetadataStatus).catch(()=>{});
    updateVideo();
  }

  function showMetadataStatus(result) {
    find("[data-clear-tmdb]").disabled = !result.saved;
    find("[data-metadata-status]").textContent = result.error ||
      (result.configured ? "TMDB configurado." : "TMDB não configurado. A busca usa o elenco disponível na lista.");
  }

  async function saveMetadataToken(token) {
    const result = await api("set_tmdb_token",token);
    showMetadataStatus(result);
    if (result.error) return;
    find("[data-metadata-form]").reset();
    highlightMetadata.clear();
    highlightAccents.clear();
    loadHomeTrends();
    queueCastSearch();
    if (detail) await openTitle(detail.item);
    else if (currentPage === "Início") renderHighlight();
  }

  async function refreshSourceSettings() {
    const result=await api("sources");
    find("[data-active-source]").textContent=result.active ?
      "Fonte ativa: " + (result.active==="m3u" ? "Lista M3U" : "Xtream Codes") : "Nenhuma fonte ativa.";
    find("[data-reload-source]").disabled=!result.active;
    for (const row of all("[data-saved-row]")) row.hidden=!result[row.dataset.savedRow];
  }

  async function sourceAction(name, ...args) {
    if (sourceBusy) return;
    sourceBusy=true;
    const status=find("[data-sources-status]");
    status.hidden=false;
    status.textContent="Aguarde…";
    try {
      const result=await api(name,...args);
      if (result.connected) await connect(result);
      status.textContent=result.error || result.notice || "Fonte atualizada.";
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

  for (const node of all("[data-lucide]")) node.style.setProperty("--icon","url(icons/"+node.dataset.lucide+".svg)");
  for (const button of pages) button.onclick=()=>navigate(button.dataset.page);
  for (const button of all("[data-page-by]")) button.onclick=()=>{offset+=Number(button.dataset.pageBy);render();};
  for (const button of all("[data-channel-filter]")) button.onclick=()=>{channelTab=button.dataset.channelFilter;offset=0;render();};
  for (const button of all("[data-catalog-tab]")) button.onclick=()=>{catalogTab=button.dataset.catalogTab;search.value="";castResult=undefined;catalogScroll.scrollTop=0;render();};
  search.oninput=()=>{offset=0;if(catalogTab==="queue" && search.value)catalogTab="all";catalogScroll.scrollTop=0;queueCastSearch();render();};
  function applyMenuLanguage() {
    const strings=labels();
    all(".chrome nav button span").forEach((span,index)=>{span.textContent=strings[index];});
    const settingsButton=find("[data-settings]");
    settingsButton.replaceChildren(settingsButton.querySelector("i"),document.createTextNode(strings[5]));
    find(".catalog-categories h2").textContent=strings[6];
    const tabs={all:strings[7],favorites:strings[8],recent:strings[9],watched:strings[10],queue:library().queue};
    all("[data-catalog-tab]").forEach(button=>{
      const label = button.firstElementChild || button;
      label.textContent=tabs[button.dataset.catalogTab];
    });
    const phrases = support();
    const elements = [
      "[data-film-back]", "[data-episodes-section] h2", null, "[data-vod-toggle]", null,
      "[data-tracks]", "[data-expand-vod]", null, "[data-vod-dialog] form button", ".vod-volume",
      "[data-settings-tab=sources]", "[data-settings-tab=home]", "[data-settings-tab=playback]",
      "[data-settings-tab=performance]", "[data-settings-tab=language]", null,null,
      "[data-source]", "[data-playlist]", "[data-reload-source]"
    ];
    elements.forEach((selector,index) => {
      const node = selector && find(selector);
      if (!node) return;
      if (node.childElementCount) {
        const text = [...node.childNodes].find(child=>child.nodeType===Node.TEXT_NODE && child.textContent.trim());
        if (text) text.textContent = phrases[index] + " ";
      } else node.textContent = phrases[index];
    });
    find(".people").parentElement.querySelector("h2").textContent=phrases[2];
    for (const [input,index] of [[autoWatched,15],[hideWatched,16]]) {
      const label=input.parentElement;
      label.replaceChildren(input,document.createTextNode(" " + phrases[index]));
    }
  }
  uiLanguage.onchange=()=>{
    preferences.setItem("uiLanguage",uiLanguage.value);
    applyMenuLanguage();
    render();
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
  find(".channel-list").onkeydown = event => {
    if (!["ArrowDown","ArrowUp"].includes(event.key)) return;
    const row=event.target.closest(".channel");
    if (!row) return;
    event.preventDefault();
    (event.key==="ArrowDown"?row.nextElementSibling:row.previousElementSibling)?.focus();
  };
  find("[data-feature]").onclick=()=>displayedHighlight ? openTitle(displayedHighlight) : connected ? navigate("TV ao vivo") : showSettings();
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
  find("[data-settings]").onclick=()=>showSettings();
  find("[data-metadata-form]").onsubmit=event=>{
    event.preventDefault();
    const token=event.currentTarget.elements.token.value.trim();
    if (token) saveMetadataToken(token).catch(()=>{find("[data-metadata-status]").textContent="Não foi possível salvar o token.";});
  };
  find("[data-clear-tmdb]").onclick=()=>saveMetadataToken("").catch(()=>{find("[data-metadata-status]").textContent="Não foi possível remover o token.";});
  for (const tab of all("[data-settings-tab]")) tab.onclick=()=>showSettings(tab.dataset.settingsTab);
  for (const checkbox of all("[data-home-section]")) checkbox.onchange=()=>{
    homePreferences[checkbox.dataset.homeSection]=checkbox.checked;
    saveHomePreferences();
  };
  find("[data-reset-home]").onclick=()=>{
    homePreferences={};
    for (const checkbox of all("[data-home-section]")) checkbox.checked=true;
    saveHomePreferences();
  };
  for (const button of all("[data-use-saved]")) button.onclick=()=>sourceAction("use_saved_source",button.dataset.useSaved);
  find("[data-reload-source]").onclick=()=>sourceAction("reload_source");
  find("[data-forget-m3u]").onclick=()=>sourceAction("forget_playlist");
  find("[data-playlist]").onclick=()=>{
    settings.close();
    playlistDialog.showModal();
    updateVideo();
  };
  find("[data-close-playlist]").onclick=()=>playlistDialog.close();
  const playlistForm=find("[data-playlist-form]");
  async function addPlaylist(kind) {
    if (sourceBusy) return;
    sourceBusy=true;
    const status=find("[data-playlist-status]");
    status.textContent="Abrindo lista…";
    try {
      const remember=playlistForm.elements.remember.checked;
      const result=kind==="file" ? await api("add_playlist_file",remember) :
        await api("add_playlist_url",playlistForm.elements.location.value,remember);
      status.textContent=result.error || "";
      if (result.connected) {
        playlistForm.elements.location.value="";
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
  defaultVolume.value=String(currentVolume);
  find("[data-default-volume-value]").textContent=currentVolume+"%";
  defaultVolume.oninput=()=>{find("[data-default-volume-value]").textContent=defaultVolume.value+"%";};
  defaultVolume.onchange=()=>{
    preferences.setItem("initialVolume",defaultVolume.value);
    setVolume(defaultVolume.value);
  };
  liveFormat.value=preferences.getItem("liveFormat") || "auto";
  liveFormat.onchange=()=>{
    preferences.setItem("liveFormat",liveFormat.value);
    api("set_live_format",liveFormat.value);
  };
  find("[data-source]").onclick=openSource;
  find("[data-close-source]").onclick=()=>sourceDialog.close();
  find("[data-forget]").onclick=async()=>{
    const result=await api("forget");
    find("[data-source-status]").textContent=result.error || result.notice;
  };
  find("[data-source-form]").onsubmit=async event=>{
    event.preventDefault();
    const form=event.currentTarget;
    const submit=form.querySelector("[type=submit]");
    const output=find("[data-source-status]");
    submit.disabled=true;
    output.textContent="Conectando…";
    try {
      const result=await api("connect",form.elements.server.value,form.elements.user.value,
                             form.elements.password.value,form.elements.remember.checked);
      form.elements.password.value="";
      if (result.error) output.textContent=result.error;
      else {sourceDialog.close();await connect(result);if(result.notice)message("Conexão",result.notice);}
    } finally {submit.disabled=false;}
  };
  find("[data-link]").onclick=()=>{settings.close();linkDialog.showModal();updateVideo();};
  find("[data-close-link]").onclick=()=>linkDialog.close();
  find("[data-link-form]").onsubmit=async event=>{
    event.preventDefault();
    const result=await api("open_link",event.currentTarget.elements.source.value);
    if (result.error) {find("[data-link-status]").textContent=result.error;return;}
    linkDialog.close();
    viewing={kind:"vod",revision:result.revision};
    showVod("Vídeo por link");
  };
  async function openLocalVideo() {
    const result=await api("open_file");
    if (result.revision) {
      viewing={kind:"vod",revision:result.revision};
      showVod(result.name);
    }
  }
  find("[data-astro=local]").onclick=openLocalVideo;
  find("[data-settings-file]").onclick=()=>{settings.close();openLocalVideo();};
  find("[data-astro=network]").onclick=()=>message("Astroteca pela rede","A biblioteca compartilhada está planejada para uma próxima versão.");
  find("[data-credits]").onclick=()=>{
    settings.close();
    message("Créditos","Interface Cinenauta · Ícones Lucide · Reprodução LibVLC. This product uses the TMDB API but is not endorsed or certified by TMDB.");
    find(".dialog-art").hidden=false;
    setImage(find(".dialog-art"),"tmdb-logo.png");
  };
  find("[data-film-back]").onclick=()=>{detail=null;render();};
  find("[data-film-favorite]").onclick=()=>markFavorite(detail?.item);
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
  find("[data-toggle]").onclick=()=>api("pause");
  find("[data-vod-toggle]").onclick=()=>api("pause");
  function setVodFullscreen(expanded) {
    const toggle=find("[data-expand-vod]");
    vodDialog.classList.toggle("vod-expanded",expanded);
    toggle.textContent=support()[expanded ? 7 : 6];
    toggle.setAttribute("aria-pressed",String(expanded));
    api("set_vod_fullscreen",expanded).catch(()=>{});
    updateVideo();
  }
  find("[data-expand-vod]").onclick=()=>setVodFullscreen(!vodDialog.classList.contains("vod-expanded"));
  vodDialog.addEventListener("cancel",event=>{
    if (!vodDialog.classList.contains("vod-expanded")) return;
    event.preventDefault();
    setVodFullscreen(false);
  });
  vodDialog.addEventListener("keydown",event=>{
    if (event.altKey || event.ctrlKey || event.metaKey || event.target.closest("button,input,select")) return;
    if (event.code==="Space" && ["playing","paused"].includes(state.state)) {
      event.preventDefault();
      api("pause");
    }
    if (state.seekable && state.duration && ["ArrowLeft","ArrowRight"].includes(event.key)) {
      event.preventDefault();
      const delta=event.key==="ArrowLeft"?-10000:10000;
      api("seek",Math.max(0,Math.min(state.duration,state.position+delta)));
    }
  });
  find("[data-tv-fullscreen]").onclick=()=>api("fullscreen");
  find("[data-mute]").onclick=()=>{
    if (currentVolume) {rememberedVolume=currentVolume;setVolume(0);}
    else setVolume(rememberedVolume || 75);
  };
  volume.oninput=()=>setVolume(volume.value);
  find("[data-vod-volume]").oninput=event=>setVolume(event.target.value);
  seek.oninput=()=>{changingTime=true;renderVod();};
  seek.onchange=()=>{changingTime=false;api("seek",Number(seek.value));};
  vodDialog.addEventListener("close",()=>{
    if(vodDialog.classList.contains("vod-expanded")) setVodFullscreen(false);
    stopPlayback();
  });
  new ResizeObserver(updateVideo).observe(find(".vod-frame"));
  for (const dialog of [settings,sourceDialog,playlistDialog,linkDialog,detailsDialog]) dialog.addEventListener("close",updateVideo);
  find("[data-tracks]").onclick=async()=>{
    const tracks=find(".track-controls");
    tracks.hidden=!tracks.hidden;
    if (tracks.hidden) return;
    for (const [selector,subtitles] of [["[data-audio]",false],["[data-subtitles]",true]]) {
      const picker=find(selector);
      const values=await api("tracks",subtitles);
      picker.replaceChildren(new Option(support()[24],""), ...values.map(([id,name])=>new Option(name,String(id))));
      picker.onchange=()=>{if(picker.value!=="")api("set_track",Number(picker.value),subtitles);};
    }
  };
  window.addEventListener("resize",updateVideo);
  window.addEventListener("resize",scheduleHomeFit);
  new ResizeObserver(scheduleHomeFit).observe(homeContent);
  window.addEventListener("scroll",updateVideo,{passive:true});
  setInterval(refreshHomeGuide,90000);
  setInterval(updateHomeCatalogs,60000);
  document.addEventListener("visibilitychange",updateHomeCatalogs);
  loadHomePreferences();
  applyMenuLanguage();
  render();
  renderHighlight();
  applyMotionSettings();
  const startButton = find("[data-feature]");
  startButton.hidden = false;
  startButton.disabled = false;
  root.dataset.ready = "true";
  async function start() {
    try {
      pollPlayback();
      setVolume(currentVolume);
      await api("set_auto_watched",autoWatched.checked);
      await api("set_live_format",liveFormat.value);
      if (savedSynopsis) {
        await api("set_language",synopsisLanguage.value);
      }
      const result=await api("restore");
      if (result.connected) await connect(result);
      else if (result.error) message("Fonte salva",result.error);
    } catch {
      message("Fonte salva","Não foi possível restaurar a fonte. Tente abri-la em Configurações → Fontes.");
    }
  }
  if (window.pywebview?.api) start();
  else window.addEventListener("pywebviewready",start,{once:true});
})();
