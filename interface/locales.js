window.CinenautaLocales = (() => {
  const languages = [
    ["pt-BR","Português (Brasil)",'<path fill="#009739" d="M0 0h30v20H0z"/><path fill="#ffdf00" d="m15 2 12 8-12 8L3 10z"/><circle cx="15" cy="10" r="4.7" fill="#002776"/><path d="M10.5 9q5-1 9 2" fill="none" stroke="#fff" stroke-width="1.2"/>'],
    ["en-US","English",'<path fill="#fff" d="M0 0h30v20H0z"/><path stroke="#b31942" stroke-width="1.55" d="M0 .77h30M0 3.85h30M0 6.92h30M0 10h30M0 13.08h30M0 16.15h30M0 19.23h30"/><path fill="#3c3b6e" d="M0 0h13v10.8H0z"/><path stroke="#fff" stroke-width="1.1" stroke-linecap="round" d="M2 2h.1m3 0h.1m3 0h.1m3 0h.1M3.5 4.4h.1m3 0h.1m3 0h.1M2 7h.1m3 0h.1m3 0h.1m3 0h.1"/>'],
    ["es-ES","Español",'<path fill="#aa151b" d="M0 0h30v20H0z"/><path fill="#f1bf00" d="M0 5h30v10H0z"/><path fill="#aa151b" d="M8 8h4v4l-2 1-2-1z"/>'],
    ["fr-FR","Français",'<path fill="#0055a4" d="M0 0h10v20H0z"/><path fill="#fff" d="M10 0h10v20H10z"/><path fill="#ef4135" d="M20 0h10v20H20z"/>'],
    ["de-DE","Deutsch",'<path fill="#161616" d="M0 0h30v7H0z"/><path fill="#dd0000" d="M0 7h30v6H0z"/><path fill="#ffce00" d="M0 13h30v7H0z"/>'],
    ["it-IT","Italiano",'<path fill="#009246" d="M0 0h10v20H0z"/><path fill="#fff" d="M10 0h10v20H10z"/><path fill="#ce2b37" d="M20 0h10v20H20z"/>']
  ];
  const tours = {
    "pt-BR": ["Idioma da interface","Pular tour","Voltar","Continuar","Adicionar fonte","de",
      ["Bem-vindo ao Cinenauta","Adicione suas fontes M3U ou Xtream Codes. Dê um nome a cada uma para alternar entre suas listas com facilidade."],
      ["Encontre o que assistir","Explore TV ao vivo, filmes e séries. Use a busca e as categorias para encontrar seus títulos."],
      ["Guarde para depois","Use a estrela para salvar títulos em Minha lista. Organize-os em pastas e retome do ponto em que parou."]],
    "en-US": ["Interface language","Skip tour","Back","Continue","Add source","of",
      ["Welcome to Cinenauta","Add your M3U or Xtream Codes sources. Name each one to switch between your playlists easily."],
      ["Find something to watch","Explore live TV, movies and series. Use search and categories to find titles."],
      ["Save it for later","Use the star to save titles to My list. Organize them in folders and pick up where you left off."]],
    "es-ES": ["Idioma de la interfaz","Omitir recorrido","Volver","Continuar","Añadir fuente","de",
      ["Te damos la bienvenida a Cinenauta","Añade tus fuentes M3U o Xtream Codes. Ponles un nombre para cambiar fácilmente entre tus listas."],
      ["Encuentra qué ver","Explora la televisión en directo, las películas y las series. Usa la búsqueda y las categorías."],
      ["Guárdalo para después","Usa la estrella para guardar títulos en Mi lista. Organízalos en carpetas y continúa donde lo dejaste."]],
    "fr-FR": ["Langue de l’interface","Passer la visite","Retour","Continuer","Ajouter une source","sur",
      ["Bienvenue dans Cinenauta","Ajoutez vos sources M3U ou Xtream Codes. Donnez-leur un nom pour passer facilement d’une liste à l’autre."],
      ["Trouvez quoi regarder","Explorez la télévision en direct, les films et les séries. Utilisez la recherche et les catégories."],
      ["À regarder plus tard","Utilisez l’étoile pour ajouter des titres à Ma liste. Classez-les dans des dossiers et reprenez la lecture où vous l’avez laissée."]],
    "de-DE": ["Sprache der Benutzeroberfläche","Tour überspringen","Zurück","Weiter","Quelle hinzufügen","von",
      ["Willkommen bei Cinenauta","Füge deine M3U- oder Xtream-Codes-Quellen hinzu. Vergib Namen, um einfach zwischen deinen Listen zu wechseln."],
      ["Finde etwas zum Ansehen","Entdecke Live-TV, Filme und Serien. Nutze die Suche und die Kategorien, um Titel zu finden."],
      ["Für später speichern","Speichere Titel mit dem Stern in Meine Liste. Sortiere sie in Ordnern und sieh dort weiter, wo du aufgehört hast."]],
    "it-IT": ["Lingua dell’interfaccia","Salta il tour","Indietro","Continua","Aggiungi fonte","di",
      ["Ti diamo il benvenuto su Cinenauta","Aggiungi le tue fonti M3U o Xtream Codes. Assegna un nome a ciascuna per passare facilmente da una lista all’altra."],
      ["Trova cosa guardare","Esplora TV in diretta, film e serie. Usa la ricerca e le categorie per trovare i titoli."],
      ["Salva per dopo","Usa la stella per salvare i titoli in La mia lista. Organizzali in cartelle e riprendi da dove eri rimasto."]]
  };

  const messages = {
    "Minha lista":["My list","Mi lista","Ma liste","Meine Liste","La mia lista"],
    "Metadados":["Metadata","Metadatos","Métadonnées","Metadaten","Metadati"],
    "Sobre":["About","Acerca de","À propos","Über","Informazioni"],
    "Fontes de conteúdo":["Content sources","Fuentes de contenido","Sources de contenu","Medienquellen","Fonti multimediali"],
    "Lista M3U":["M3U playlist","Lista M3U","Liste M3U","M3U-Wiedergabeliste","Playlist M3U"],
    "Nenhuma fonte ativa":["No active source","Ninguna fuente activa","Aucune source active","Keine aktive Quelle","Nessuna fonte attiva"],
    "Abrir vídeo":["Open video","Abrir vídeo","Ouvrir une vidéo","Video öffnen","Apri video"],
    "Deste PC":["From this PC","Desde este PC","Sur cet ordinateur","Von diesem PC","Da questo PC"],
    "Por link":["From a link","Por enlace","Depuis un lien","Über einen Link","Da un link"],
    "Escolha o formato da sua lista.":["Choose your playlist format.","Elige el formato de tu lista.","Choisissez le format de votre liste.","Wähle das Format deiner Liste.","Scegli il formato della tua lista."],
    "Servidor, usuário e senha":["Server, username and password","Servidor, usuario y contraseña","Serveur, identifiant et mot de passe","Server, Benutzername und Passwort","Server, nome utente e password"],
    "Link ou arquivo de playlist":["Playlist link or file","Enlace o archivo de lista","Lien ou fichier de liste","Link oder Wiedergabelistendatei","Link o file della playlist"],
    "Abrir vídeo deste PC":["Open a video from this PC","Abrir vídeo desde este PC","Ouvrir une vidéo sur cet ordinateur","Video von diesem PC öffnen","Apri video da questo PC"],
    "Conexão Xtream Codes":["Xtream Codes connection","Conexión Xtream Codes","Connexion Xtream Codes","Xtream-Codes-Verbindung","Connessione Xtream Codes"],
    "Adicionar lista M3U":["Add M3U playlist","Añadir lista M3U","Ajouter une liste M3U","M3U-Wiedergabeliste hinzufügen","Aggiungi playlist M3U"],
    "Nome da fonte":["Source name","Nombre de la fuente","Nom de la source","Name der Quelle","Nome della fonte"],
    "Nome da lista":["Playlist name","Nombre de la lista","Nom de la liste","Name der Wiedergabeliste","Nome della playlist"],
    "Endereço da lista":["Playlist address","Dirección de la lista","Adresse de la liste","Adresse der Wiedergabeliste","Indirizzo della playlist"],
    "Servidor":["Server","Servidor","Serveur","Server","Server"],
    "Usuário":["Username","Usuario","Identifiant","Benutzername","Nome utente"],
    "Senha":["Password","Contraseña","Mot de passe","Passwort","Password"],
    "Lembrar neste computador":["Remember on this computer","Recordar en este equipo","Mémoriser sur cet ordinateur","Auf diesem PC speichern","Ricorda su questo computer"],
    "Escolher arquivo":["Choose file","Elegir archivo","Choisir un fichier","Datei auswählen","Scegli file"],
    "Conectar":["Connect","Conectar","Connecter","Verbinden","Connetti"],
    "Abrir URL":["Open URL","Abrir URL","Ouvrir l’URL","URL öffnen","Apri URL"],
    "Personalizar Início":["Customize Home","Personalizar Inicio","Personnaliser l’accueil","Startseite anpassen","Personalizza la home"],
    "Escolha as seções que aparecem na tela inicial.":["Choose the sections shown on Home.","Elige las secciones de inicio.","Choisissez les sections de l’accueil.","Wähle die Bereiche der Startseite.","Scegli le sezioni della home."],
    "Agora na TV":["On TV now","Ahora en TV","En ce moment à la télé","Jetzt im TV","Ora in TV"],
    "Continuar assistindo":["Continue watching","Seguir viendo","Reprendre la lecture","Weiterschauen","Continua a guardare"],
    "Adicionados recentemente":["Recently added","Añadidos recientemente","Ajouts récents","Kürzlich hinzugefügt","Aggiunti di recente"],
    "Restaurar seções padrão":["Restore default sections","Restaurar secciones predeterminadas","Rétablir les sections par défaut","Standardbereiche wiederherstellen","Ripristina sezioni predefinite"],
    "Volume inicial":["Initial volume","Volumen inicial","Volume initial","Startlautstärke","Volume iniziale"],
    "Ao clicar fora do player":["When clicking outside the player","Al hacer clic fuera del reproductor","Au clic en dehors du lecteur","Beim Klicken außerhalb des Players","Al clic fuori dal lettore"],
    "Fechar o vídeo":["Close video","Cerrar el vídeo","Fermer la vidéo","Video schließen","Chiudi il video"],
    "Usado ao abrir um vídeo ou canal.":["Used when opening a video or channel.","Se aplica al abrir un vídeo o canal.","Appliqué à l’ouverture d’une vidéo ou d’une chaîne.","Beim Öffnen eines Videos oder Senders.","Usato all’apertura di un video o canale."],
    "Formato preferido de TV":["Preferred TV format","Formato de TV preferido","Format TV préféré","Bevorzugtes TV-Format","Formato TV preferito"],
    "Automático":["Automatic","Automático","Automatique","Automatisch","Automatico"],
    "Modo leve":["Lightweight mode","Modo ligero","Mode léger","Sparmodus","Modalità leggera"],
    "Desativa as animações da interface. Os avisos de carregamento continuam visíveis.":["Disables interface animations. Loading notices remain visible.","Desactiva las animaciones. Los avisos de carga siguen visibles.","Désactive les animations. Les messages de chargement restent visibles.","Deaktiviert Animationen. Ladehinweise bleiben sichtbar.","Disattiva le animazioni. Gli avvisi di caricamento restano visibili."],
    "Estrelas cadentes":["Shooting stars","Estrellas fugaces","Étoiles filantes","Sternschnuppen","Stelle cadenti"],
    "Girar destaques automaticamente":["Rotate highlights automatically","Rotar destacados automáticamente","Faire défiler les sélections automatiquement","Highlights automatisch wechseln","Ruota automaticamente i contenuti in evidenza"],
    "Escolha separadamente o idioma da interface e das sinopses.":["Choose separate languages for the interface and synopses.","Elige por separado el idioma de la interfaz y de las sinopsis.","Choisissez séparément la langue de l’interface et des résumés.","Wähle die Sprache für Oberfläche und Zusammenfassungen getrennt.","Scegli separatamente la lingua dell’interfaccia e delle sinossi."],
    "Idioma dos menus":["Interface language","Idioma de la interfaz","Langue de l’interface","Sprache der Benutzeroberfläche","Lingua dell’interfaccia"],
    "Idioma da sinopse":["Synopsis language","Idioma de la sinopsis","Langue des résumés","Sprache der Zusammenfassungen","Lingua delle sinossi"],
    "Complementa os retratos do elenco.":["Complements cast portraits.","Complementa los retratos del reparto.","Complète les portraits de la distribution.","Ergänzt die Fotos der Besetzung.","Completa le foto del cast."],
    "Sobre o Cinenauta":["About Cinenauta","Acerca de Cinenauta","À propos de Cinenauta","Über Cinenauta","Informazioni su Cinenauta"],
    "Atualizações":["Updates","Actualizaciones","Mises à jour","Updates","Aggiornamenti"],
    "Verificar":["Check","Buscar","Vérifier","Suchen","Verifica"],
    "Abrir release":["Open release page","Abrir página de la versión","Ouvrir la page de la version","Versionsseite öffnen","Apri pagina della versione"],
    "Primeiro acesso":["Getting started","Primer acceso","Premiers pas","Erste Schritte","Primo accesso"],
    "Ver tour":["View tour","Ver recorrido","Voir la visite","Tour ansehen","Vedi il tour"],
    "Projeto e bibliotecas":["Project and libraries","Proyecto y bibliotecas","Projet et bibliothèques","Projekt und Bibliotheken","Progetto e librerie"],
    "Créditos":["Credits","Créditos","Crédits","Mitwirkende","Crediti"],
    "Ativa":["Active","Activa","Active","Aktiv","Attiva"],
    "Usar":["Use","Usar","Utiliser","Verwenden","Usa"],
    "Temporada":["Season","Temporada","Saison","Staffel","Stagione"],
    "Marcar temporada":["Mark season","Marcar temporada","Marquer la saison","Staffel markieren","Segna stagione"],
    "Temporada assistida":["Season watched","Temporada vista","Saison vue","Staffel gesehen","Stagione vista"],
    "Marcar temporada como assistida":["Mark season as watched","Marcar la temporada como vista","Marquer la saison comme vue","Staffel als gesehen markieren","Segna la stagione come vista"],
    "Marcar temporada como assistida?":["Mark season as watched?","¿Marcar la temporada como vista?","Marquer la saison comme vue ?","Staffel als gesehen markieren?","Segnare la stagione come vista?"],
    "Marcar como assistida":["Mark as watched","Marcar como vista","Marquer comme vue","Als gesehen markieren","Segna come vista"],
    "Todos os episódios desta temporada serão marcados como assistidos.":["All episodes in this season will be marked as watched.","Todos los episodios de esta temporada se marcarán como vistos.","Tous les épisodes de cette saison seront marqués comme vus.","Alle Folgen dieser Staffel werden als gesehen markiert.","Tutti gli episodi di questa stagione verranno segnati come visti."],
    "Temporada ou histórico indisponível.":["The season or watch history is unavailable.","La temporada o el historial no están disponibles.","La saison ou l’historique est indisponible.","Die Staffel oder der Verlauf ist nicht verfügbar.","La stagione o la cronologia non è disponibile."],
    "Destaque":["Featured","Destacado","À la une","Highlight","In evidenza"],
    "Sua central de mídia":["Your media hub","Tu centro multimedia","Votre espace multimédia","Deine Medienzentrale","Il tuo centro multimediale"],
    "Abrir TV":["Open TV","Abrir TV","Ouvrir la télé","TV öffnen","Apri TV"],
    "Acesse os canais, filmes e séries da sua lista.":["Browse the channels, movies and series in your list.","Explora los canales, las películas y las series de tu lista.","Explorez les chaînes, films et séries de votre liste.","Entdecke die Sender, Filme und Serien deiner Liste.","Esplora i canali, i film e le serie della tua lista."],
    "Carregando sua fonte…":["Loading your source…","Cargando tu fuente…","Chargement de votre source…","Deine Quelle wird geladen…","Caricamento della fonte…"],
    "Ordem da fonte":["Source order","Orden de la fuente","Ordre de la source","Reihenfolge der Quelle","Ordine della fonte"],
    "Data de lançamento":["Release date","Fecha de estreno","Date de sortie","Veröffentlichungsdatum","Data di uscita"],
    "Título A–Z":["Title A–Z","Título A–Z","Titre A–Z","Titel A–Z","Titolo A–Z"],
    "Ver detalhes":["View details","Ver detalles","Voir les détails","Details anzeigen","Vedi dettagli"],
    "Seu espaço para assistir":["Your space to watch","Tu espacio para ver","Votre espace de visionnage","Dein Platz zum Anschauen","Il tuo spazio per guardare"],
    "Adicione uma lista Xtream Codes ou M3U para acessar seu conteúdo.":["Add an Xtream Codes or M3U playlist to access your content.","Añade una lista Xtream Codes o M3U para acceder a tu contenido.","Ajoutez une liste Xtream Codes ou M3U pour accéder à votre contenu.","Füge eine Xtream-Codes- oder M3U-Liste hinzu, um auf deine Inhalte zuzugreifen.","Aggiungi una lista Xtream Codes o M3U per accedere ai tuoi contenuti."],
    "Conectar fonte":["Connect source","Conectar fuente","Connecter une source","Quelle verbinden","Connetti fonte"]
  };

  const menu = {
    "fr-FR":["Accueil","Télé en direct","Films","Séries","Paramètres","Catégories","Catalogue","Favoris","Historique","Visionnés","Rechercher un titre ou un artiste","Rechercher une chaîne"],
    "de-DE":["Startseite","Live-TV","Filme","Serien","Einstellungen","Kategorien","Katalog","Favoriten","Verlauf","Angesehen","Titel oder Besetzung suchen","Sender suchen"],
    "it-IT":["Home","TV in diretta","Film","Serie","Impostazioni","Categorie","Catalogo","Preferiti","Cronologia","Visti","Cerca per titolo o attore","Cerca canali"]
  };
  const support = {
    "fr-FR":["Retour au catalogue","Épisodes","Distribution","Pause","Reprendre","Audio et sous-titres","Plein écran","Quitter le plein écran","Fermer","Volume","Sources","Accueil","Lecture","Performances","Langue","Marquer automatiquement comme visionné","Masquer les titres visionnés","Ajouter Xtream Codes","Ajouter une liste M3U","Actualiser la source active","Ouverture de la vidéo…","Lecture en pause","Lecture terminée.","Impossible d’ouvrir cette vidéo.","Choisir une piste"],
    "de-DE":["Zurück zum Katalog","Folgen","Besetzung","Pause","Fortsetzen","Audio und Untertitel","Vollbild","Vollbild beenden","Schließen","Lautstärke","Quellen","Startseite","Wiedergabe","Leistung","Sprache","Automatisch als angesehen markieren","Angesehene Titel ausblenden","Xtream Codes hinzufügen","M3U-Liste hinzufügen","Aktive Quelle aktualisieren","Video wird geöffnet…","Wiedergabe pausiert","Wiedergabe beendet.","Video konnte nicht geöffnet werden.","Spur auswählen"],
    "it-IT":["Torna al catalogo","Episodi","Cast","Pausa","Riprendi","Audio e sottotitoli","Schermo intero","Esci da schermo intero","Chiudi","Volume","Fonti","Home","Riproduzione","Prestazioni","Lingua","Segna automaticamente come visto","Nascondi i titoli visti","Aggiungi Xtream Codes","Aggiungi playlist M3U","Aggiorna la fonte attiva","Apertura video…","Riproduzione in pausa","Riproduzione terminata.","Impossibile aprire il video.","Seleziona traccia"]
  };
  const libraryKeys = ["all","queue","add","remove","up","down","emptyQueue","unavailable","favorited","favorite","watched","mark","newEpisodes","titles","title","loadingDetails","noSummary","castLimited","notFound","watch","episode","resume"];
  const libraryRows = {
    "fr-FR":["Tous","Enregistrés","Ajouter à Ma liste","Retirer de Ma liste","Monter","Descendre","Utilisez l’étoile pour enregistrer des films et des séries ici.","Indisponible dans cette source","En favori","Ajouter aux favoris","Visionné","Marquer comme visionné","Nouveaux épisodes","titres","titre","Chargement des détails…","Résumé indisponible.","La recherche utilise les données locales de distribution.","Aucun titre trouvé.","Regarder","Regarder l’épisode","Reprendre à"],
    "de-DE":["Alle","Gespeichert","Zu Meine Liste hinzufügen","Aus Meine Liste entfernen","Nach oben","Nach unten","Speichere Filme und Serien mit dem Stern hier.","In dieser Quelle nicht verfügbar","Favorit","Zu Favoriten hinzufügen","Angesehen","Als angesehen markieren","Neue Folgen","Titel","Titel","Details werden geladen…","Keine Zusammenfassung verfügbar.","Die Suche verwendet lokale Besetzungsdaten.","Keine Titel gefunden.","Ansehen","Folge ansehen","Fortsetzen bei"],
    "it-IT":["Tutti","Salvati","Aggiungi a La mia lista","Rimuovi da La mia lista","Sposta su","Sposta giù","Usa la stella per salvare film e serie qui.","Non disponibile in questa fonte","Preferito","Aggiungi ai preferiti","Visto","Segna come visto","Nuovi episodi","titoli","titolo","Caricamento dettagli…","Sinossi non disponibile.","La ricerca usa i dati locali del cast.","Nessun titolo trovato.","Guarda","Guarda episodio","Riprendi da"]
  };
  const library = Object.fromEntries(Object.entries(libraryRows).map(([code,values])=>[
    code,Object.fromEntries(libraryKeys.map((key,index)=>[key,values[index]]))
  ]));
  const list = {
    "fr-FR":["Historique","En cours","Visionnés","Affiches","Liste","Aucun titre en cours.","Aucun titre visionné."],
    "de-DE":["Verlauf","In Arbeit","Angesehen","Cover","Liste","Keine begonnenen Titel.","Keine angesehenen Titel."],
    "it-IT":["Cronologia","In corso","Visti","Copertine","Elenco","Nessun titolo in corso.","Nessun titolo visto."]
  };
  const categories = {
    "fr-FR":["Rechercher une catégorie","Aucune catégorie trouvée.","Accès rapide","Genres","Types de séries","Plateformes","Collections","Langue et qualité","Autres catégories"],
    "de-DE":["Kategorien suchen","Keine Kategorien gefunden.","Schnellzugriff","Genres","Serientypen","Plattformen","Sammlungen","Sprache und Qualität","Weitere Kategorien"],
    "it-IT":["Cerca categorie","Nessuna categoria trovata.","Accesso rapido","Generi","Tipi di serie","Piattaforme","Raccolte","Lingua e qualità","Altre categorie"]
  };
  const controls = {
    "fr-FR":["Couper le son","Rétablir le son","Image dans l’image","Reculer de 10 secondes","Avancer de 10 secondes","Page précédente","Page suivante"],
    "de-DE":["Stummschalten","Ton einschalten","Bild im Bild","10 Sekunden zurück","10 Sekunden vor","Vorherige Seite","Nächste Seite"],
    "it-IT":["Disattiva audio","Attiva audio","Picture-in-picture","Indietro di 10 secondi","Avanti di 10 secondi","Pagina precedente","Pagina successiva"]
  };
  const pip = {
    "fr-FR":["Pause / reprendre","Revenir au lecteur","Fermer"],
    "de-DE":["Pause / fortsetzen","Zum Player zurückkehren","Schließen"],
    "it-IT":["Pausa / riprendi","Torna al lettore","Chiudi"]
  };

  const extra = Object.fromEntries(`
Progresso assistido|Watch progress|Progreso de reproducción|Progression de la lecture|Wiedergabefortschritt|Avanzamento
Carregando…|Loading…|Cargando…|Chargement…|Lädt…|Caricamento…
Buscando imagens…|Looking for images…|Buscando imágenes…|Recherche d’images…|Bilder werden gesucht…|Ricerca immagini…
Sem imagem|No image|Sin imagen|Sans image|Kein Bild|Nessuna immagine
Falha ao carregar|Load failed|Error al cargar|Échec du chargement|Ladefehler|Errore di caricamento
Carregando programação…|Loading TV guide…|Cargando la programación…|Chargement du programme TV…|TV-Programm wird geladen…|Caricamento guida TV…
Favoritos e programação ao vivo|Favorites and live TV guide|Favoritos y programación en directo|Favoris et programme TV|Favoriten und TV-Programm|Preferiti e guida TV
Programação ao vivo|Live TV guide|Programación en directo|Programme TV en direct|Live-TV-Programm|Guida TV in diretta
Nenhum canal disponível para o guia.|No channels available for the guide.|No hay canales para la guía.|Aucune chaîne disponible pour le guide.|Keine Sender für das Programm verfügbar.|Nessun canale disponibile per la guida.
Programação indisponível|No TV guide available|Programación no disponible|Programme indisponible|Kein TV-Programm verfügbar|Programmazione non disponibile
Programação indisponível no momento.|TV guide currently unavailable.|Programación no disponible en este momento.|Programme TV momentanément indisponible.|TV-Programm derzeit nicht verfügbar.|Programmazione al momento non disponibile.
Pausar destaques|Pause highlights|Pausar destacados|Mettre les sélections en pause|Highlights anhalten|Metti in pausa i contenuti in evidenza
Girar destaques|Rotate highlights|Rotar destacados|Faire défiler les sélections|Highlights wechseln|Ruota i contenuti in evidenza
Conecte uma fonte para carregar o conteúdo.|Connect a source to load content.|Conecta una fuente para cargar el contenido.|Connectez une source pour charger le contenu.|Verbinde eine Quelle, um Inhalte zu laden.|Connetti una fonte per caricare i contenuti.
Todas as categorias|All categories|Todas las categorías|Toutes les catégories|Alle Kategorien|Tutte le categorie
Fechar|Close|Cerrar|Fermer|Schließen|Chiudi
Não conseguimos baixar as informações.|We couldn’t download the information.|No pudimos descargar la información.|Nous n’avons pas pu télécharger les informations.|Die Informationen konnten nicht heruntergeladen werden.|Non siamo riusciti a scaricare le informazioni.
Se o problema continuar, entre em contato com o suporte do seu serviço.|If the problem persists, contact your service provider’s support team.|Si el problema persiste, contacta con el soporte de tu servicio.|Si le problème persiste, contactez l’assistance de votre service.|Wenn das Problem weiterhin besteht, wende dich an den Support deines Anbieters.|Se il problema persiste, contatta l’assistenza del tuo servizio.
Anterior|Previous|Anterior|Précédent|Zurück|Precedente
Próximo|Next|Siguiente|Suivant|Weiter|Successivo
Fixar categoria|Pin category|Fijar categoría|Épingler la catégorie|Kategorie anheften|Fissa categoria
Desafixar categoria|Unpin category|Desfijar categoría|Détacher la catégorie|Kategorie lösen|Rimuovi categoria fissata
Ver episódios|View episodes|Ver episodios|Voir les épisodes|Folgen ansehen|Vedi episodi
Nenhum episódio disponível.|No episodes available.|No hay episodios disponibles.|Aucun épisode disponible.|Keine Folgen verfügbar.|Nessun episodio disponibile.
Tentar novamente|Try again|Reintentar|Réessayer|Erneut versuchen|Riprova
Limpar filtros|Clear filters|Borrar filtros|Effacer les filtres|Filter zurücksetzen|Azzera filtri
Abrindo canal…|Opening channel…|Abriendo canal…|Ouverture de la chaîne…|Sender wird geöffnet…|Apertura canale…
Selecione um canal para assistir.|Select a channel to watch.|Elige un canal para ver.|Sélectionnez une chaîne à regarder.|Wähle einen Sender aus.|Seleziona un canale da guardare.
A transmissão foi interrompida.|The stream was interrupted.|Se interrumpió la emisión.|La diffusion a été interrompue.|Die Übertragung wurde unterbrochen.|La trasmissione è stata interrotta.
Não foi possível abrir este canal.|Couldn’t open this channel.|No se pudo abrir este canal.|Impossible d’ouvrir cette chaîne.|Sender konnte nicht geöffnet werden.|Impossibile aprire questo canale.
Progresso do programa atual|Current program progress|Progreso del programa actual|Progression du programme en cours|Fortschritt der aktuellen Sendung|Avanzamento del programma attuale
Remover canal dos favoritos|Remove channel from favorites|Quitar canal de favoritos|Retirer la chaîne des favoris|Sender aus Favoriten entfernen|Rimuovi il canale dai preferiti
Adicionar canal aos favoritos|Add channel to favorites|Añadir canal a favoritos|Ajouter la chaîne aux favoris|Sender zu Favoriten hinzufügen|Aggiungi il canale ai preferiti
Limpar categoria|Clear category|Quitar categoría|Effacer la catégorie|Kategorie zurücksetzen|Azzera categoria
Em Todos os salvos, abra as ações de um título e escolha Mover para pasta.|In All saved, open a title’s actions and choose Move to folder.|En Todos los guardados, abre las acciones de un título y elige Mover a carpeta.|Dans Tous les titres enregistrés, ouvrez les actions d’un titre et choisissez Déplacer vers un dossier.|Öffne unter Alle gespeicherten Titel die Aktionen eines Titels und wähle In Ordner verschieben.|In Tutti i titoli salvati, apri le azioni di un titolo e scegli Sposta nella cartella.
Carregando títulos…|Loading titles…|Cargando títulos…|Chargement des titres…|Titel werden geladen…|Caricamento titoli…
Todos os salvos|All saved|Todos los guardados|Tous les titres enregistrés|Alle gespeicherten Titel|Tutti i salvati
Sem pasta|No folder|Sin carpeta|Sans dossier|Ohne Ordner|Senza cartella
Não foi possível carregar os detalhes.|Couldn’t load details.|No se pudieron cargar los detalles.|Impossible de charger les détails.|Details konnten nicht geladen werden.|Impossibile caricare i dettagli.
Não foi possível abrir o navegador.|Couldn’t open the browser.|No se pudo abrir el navegador.|Impossible d’ouvrir le navigateur.|Browser konnte nicht geöffnet werden.|Impossibile aprire il browser.
{value}% da série assistida|{value}% of series watched|{value}% de la serie visto|{value} % de la série visionnée|{value} % der Serie angesehen|{value}% della serie visto
Você parou em {value}|You stopped at {value}|Te quedaste en {value}|Vous vous êtes arrêté à {value}|Du hast bei {value} aufgehört|Ti sei fermato a {value}
Desmarcar como assistido|Mark as unwatched|Marcar como no visto|Marquer comme non visionné|Als ungesehen markieren|Segna come non visto
Não foi possível atualizar o histórico.|Couldn’t update watch history.|No se pudo actualizar el historial.|Impossible de mettre à jour l’historique.|Verlauf konnte nicht aktualisiert werden.|Impossibile aggiornare la cronologia.
Próximo episódio|Next episode|Siguiente episodio|Épisode suivant|Nächste Folge|Prossimo episodio
Catálogo disponível. Inclui os títulos preparados para esta versão.|Metadata catalog available for this version.|Catálogo de metadatos disponible para esta versión.|Catalogue de métadonnées disponible pour cette version.|Metadatenkatalog für diese Version verfügbar.|Catalogo dei metadati disponibile per questa versione.
Catálogo ainda indisponível.|Metadata catalog not yet available.|Catálogo de metadatos aún no disponible.|Catalogue de métadonnées pas encore disponible.|Metadatenkatalog noch nicht verfügbar.|Catalogo dei metadati non ancora disponibile.
Só nesta sessão|This session only|Solo en esta sesión|Cette session uniquement|Nur für diese Sitzung|Solo in questa sessione
Remover fonte|Remove source|Eliminar fuente|Supprimer la source|Quelle entfernen|Rimuovi fonte
Renomear fonte|Rename source|Cambiar nombre de la fuente|Renommer la source|Quelle umbenennen|Rinomina fonte
Renomear {value}|Rename {value}|Renombrar {value}|Renommer {value}|{value} umbenennen|Rinomina {value}
Remover {value}|Remove {value}|Quitar {value}|Supprimer {value}|{value} entfernen|Rimuovi {value}
Remover “{value}” das fontes salvas?|Remove “{value}” from saved sources?|¿Quitar «{value}» de las fuentes guardadas?|Supprimer « {value} » des sources enregistrées ?|„{value}“ aus den gespeicherten Quellen entfernen?|Rimuovere «{value}» dalle fonti salvate?
Remover|Remove|Quitar|Supprimer|Entfernen|Rimuovi
Salvar|Save|Guardar|Enregistrer|Speichern|Salva
Versão {value} disponível.|Version {value} is available.|La versión {value} está disponible.|La version {value} est disponible.|Version {value} ist verfügbar.|È disponibile la versione {value}.
Baixando a versão {value}…|Downloading version {value}…|Descargando la versión {value}…|Téléchargement de la version {value}…|Version {value} wird heruntergeladen…|Download della versione {value}…
Versão {value} pronta. O Cinenauta vai fechar e reabrir após a instalação.|Version {value} is ready. Cinenauta will close and reopen after installation.|Versión {value} lista. Cinenauta se cerrará y volverá a abrirse tras la instalación.|Version {value} prête. Cinenauta se fermera puis se rouvrira après l’installation.|Version {value} ist bereit. Cinenauta wird geschlossen und nach der Installation neu geöffnet.|Versione {value} pronta. Cinenauta si chiuderà e si riaprirà dopo l’installazione.
Instalar e reiniciar|Install and restart|Instalar y reiniciar|Installer et redémarrer|Installieren und neu starten|Installa e riavvia
Instalando a atualização…|Installing the update…|Instalando la actualización…|Installation de la mise à jour…|Update wird installiert…|Installazione dell’aggiornamento…
Não foi possível preparar a atualização. Tente novamente.|Couldn’t prepare the update. Try again.|No se pudo preparar la actualización. Inténtalo de nuevo.|Impossible de préparer la mise à jour. Réessayez.|Das Update konnte nicht vorbereitet werden. Versuche es erneut.|Impossibile preparare l’aggiornamento. Riprova.
Versão {value}|Version {value}|Versión {value}|Version {value}|Version {value}|Versione {value}
O que há de novo|What’s new|Novedades|Nouveautés|Was ist neu?|Novità
Entendi|Got it|Entendido|J’ai compris|Verstanden|Ho capito
Ver novidades|View changes|Ver cambios|Voir les changements|Änderungen ansehen|Vedi le modifiche
O Cinenauta foi atualizado.|Cinenauta has been updated.|Cinenauta se ha actualizado.|Cinenauta a été mis à jour.|Cinenauta wurde aktualisiert.|Cinenauta è stato aggiornato.
Fixe suas categorias favoritas no topo do Início.|Pin your favorite categories to the top of Home.|Fija tus categorías favoritas en la parte superior de Inicio.|Épinglez vos catégories préférées en haut de l’accueil.|Hefte deine Lieblingskategorien oben auf der Startseite an.|Fissa le categorie preferite in alto nella schermata iniziale.
Melhoramos o carregamento de séries e a retomada de episódios após falhas de conexão.|We improved series loading and episode playback after connection failures.|Hemos mejorado la carga de series y la reanudación de episodios tras fallos de conexión.|Le chargement des séries et la reprise des épisodes après une coupure de connexion ont été améliorés.|Serien laden besser und Folgen lassen sich nach Verbindungsabbrüchen zuverlässiger fortsetzen.|Abbiamo migliorato il caricamento delle serie e la ripresa degli episodi dopo problemi di connessione.
O app baixa novas versões em segundo plano. Para concluir, escolha Instalar e reiniciar em Configurações → Sobre.|The app downloads updates in the background. To finish, select Install and restart in Settings → About.|La app descarga las actualizaciones en segundo plano. Para terminar, elige Instalar y reiniciar en Ajustes → Acerca de.|L’application télécharge les mises à jour en arrière-plan. Pour terminer, choisissez Installer et redémarrer dans Paramètres → À propos.|Die App lädt Updates im Hintergrund herunter. Wähle zum Abschluss unter Einstellungen → Über die Option Installieren und neu starten.|L’app scarica gli aggiornamenti in background. Per completare, scegli Installa e riavvia in Impostazioni → Informazioni.
Você já tem a versão mais recente.|You have the latest version.|Ya tienes la última versión.|Vous utilisez la dernière version.|Du hast die neueste Version.|Hai già la versione più recente.
Ainda não há uma versão estável publicada.|No stable release has been published yet.|Aún no se ha publicado una versión estable.|Aucune version stable n’a encore été publiée.|Noch keine stabile Version veröffentlicht.|Non è ancora stata pubblicata una versione stabile.
Não foi possível consultar o GitHub agora.|Couldn’t reach GitHub right now.|No se pudo consultar GitHub en este momento.|Impossible de joindre GitHub pour le moment.|GitHub ist derzeit nicht erreichbar.|Impossibile raggiungere GitHub al momento.
Verificando…|Checking…|Comprobando…|Vérification…|Wird geprüft…|Verifica in corso…
Atualização disponível|Update available|Actualización disponible|Mise à jour disponible|Update verfügbar|Aggiornamento disponibile
Aguarde…|Please wait…|Espera…|Veuillez patienter…|Bitte warten…|Attendi…
Fonte atualizada.|Source updated.|Fuente actualizada.|Source actualisée.|Quelle aktualisiert.|Fonte aggiornata.
{value} título selecionado|{value} title selected|{value} título seleccionado|{value} titre sélectionné|{value} Titel ausgewählt|{value} titolo selezionato
{value} títulos selecionados|{value} titles selected|{value} títulos seleccionados|{value} titres sélectionnés|{value} Titel ausgewählt|{value} titoli selezionati
Abrindo lista…|Opening playlist…|Abriendo lista…|Ouverture de la liste…|Wiedergabeliste wird geöffnet…|Apertura playlist…
Conectando…|Connecting…|Conectando…|Connexion…|Verbindung wird hergestellt…|Connessione…
Conexão|Connection|Conexión|Connexion|Verbindung|Connessione
Vídeo por link|Video from link|Vídeo por enlace|Vidéo depuis un lien|Video über Link|Video da link
Não foi possível abrir a janela flutuante.|Couldn’t open picture-in-picture.|No se pudo abrir la ventana flotante.|Impossible d’ouvrir l’image dans l’image.|Bild im Bild konnte nicht geöffnet werden.|Impossibile aprire la finestra PiP.
Fonte salva|Saved source|Fuente guardada|Source enregistrée|Gespeicherte Quelle|Fonte salvata
Não foi possível restaurar a fonte. Tente abri-la em Configurações → Fontes.|Couldn’t restore the source. Try opening it in Settings → Sources.|No se pudo restaurar la fuente. Ábrela en Ajustes → Fuentes.|Impossible de restaurer la source. Ouvrez-la dans Paramètres → Sources.|Quelle konnte nicht wiederhergestellt werden. Öffne sie unter Einstellungen → Quellen.|Impossibile ripristinare la fonte. Aprila in Impostazioni → Fonti.
Mover janela (Ctrl + setas)|Move window (Ctrl + arrow keys)|Mover ventana (Ctrl + flechas)|Déplacer la fenêtre (Ctrl + flèches)|Fenster verschieben (Strg + Pfeiltasten)|Sposta finestra (Ctrl + frecce)
Ir para o conteúdo|Skip to content|Saltar al contenido|Aller au contenu|Zum Inhalt springen|Vai al contenuto
Redimensionar janela (Ctrl + Shift + setas)|Resize window (Ctrl + Shift + arrow keys)|Cambiar tamaño (Ctrl + Mayús + flechas)|Redimensionner (Ctrl + Maj + flèches)|Größe ändern (Strg + Umschalt + Pfeiltasten)|Ridimensiona (Ctrl + Maiusc + frecce)
Não há faixas disponíveis|No tracks available|No hay pistas disponibles|Aucune piste disponible|Keine Spuren verfügbar|Nessuna traccia disponibile
Desativar legendas|Turn subtitles off|Desactivar subtítulos|Désactiver les sous-titres|Untertitel ausschalten|Disattiva sottotitoli
Áudio|Audio|Audio|Audio|Audio|Audio
Legendas|Subtitles|Subtítulos|Sous-titres|Untertitel|Sottotitoli
Área do vídeo|Video area|Área del vídeo|Zone vidéo|Videobereich|Area video
Minutagem da reprodução|Playback position|Posición de reproducción|Position de lecture|Wiedergabeposition|Posizione di riproduzione
Fechar player|Close player|Cerrar reproductor|Fermer le lecteur|Player schließen|Chiudi lettore
Abrir no Letterboxd|Open in Letterboxd|Abrir en Letterboxd|Ouvrir dans Letterboxd|In Letterboxd öffnen|Apri in Letterboxd
Abrir link|Open link|Abrir enlace|Ouvrir un lien|Link öffnen|Apri link
Endereço do vídeo|Video address|Dirección del vídeo|Adresse de la vidéo|Videoadresse|Indirizzo del video
Abrir|Open|Abrir|Ouvrir|Öffnen|Apri
Cancelar|Cancel|Cancelar|Annuler|Abbrechen|Annulla
Editar|Edit|Editar|Modifier|Bearbeiten|Modifica
Excluir pasta|Delete folder|Eliminar carpeta|Supprimer le dossier|Ordner löschen|Elimina cartella
Nova pasta|New folder|Nueva carpeta|Nouveau dossier|Neuer Ordner|Nuova cartella
Nome da pasta|Folder name|Nombre de la carpeta|Nom du dossier|Ordnername|Nome cartella
Salvar pasta|Save folder|Guardar carpeta|Enregistrer le dossier|Ordner speichern|Salva cartella
Aparência da pasta|Folder appearance|Apariencia de la carpeta|Apparence du dossier|Ordnerdarstellung|Aspetto della cartella
Personalizar ícone e cor|Customize icon and color|Personalizar icono y color|Personnaliser l’icône et la couleur|Symbol und Farbe anpassen|Personalizza icona e colore
Pasta|Folder|Carpeta|Dossier|Ordner|Cartella
Pastas|Folders|Carpetas|Dossiers|Ordner|Cartelle
Ícone|Icon|Icono|Icône|Symbol|Icona
Cor do ícone|Icon color|Color del icono|Couleur de l’icône|Symbolfarbe|Colore icona
Casa|Home|Casa|Maison|Haus|Casa
Cinema|Cinema|Cine|Cinéma|Kino|Cinema
Coleção|Collection|Colección|Collection|Sammlung|Raccolta
Estrela|Star|Estrella|Étoile|Stern|Stella
Caveira · Terror|Skull · Horror|Calavera · Terror|Crâne · Horreur|Totenkopf · Horror|Teschio · Horror
Coração · Romance|Heart · Romance|Corazón · Romance|Cœur · Romance|Herz · Romanze|Cuore · Romance
Fantasma · Sobrenatural|Ghost · Supernatural|Fantasma · Sobrenatural|Fantôme · Surnaturel|Geist · Übernatürlich|Fantasma · Soprannaturale
Foguete · Ficção científica|Rocket · Science fiction|Cohete · Ciencia ficción|Fusée · Science-fiction|Rakete · Science-Fiction|Razzo · Fantascienza
Montanha · Aventura|Mountain · Adventure|Montaña · Aventura|Montagne · Aventure|Berg · Abenteuer|Montagna · Avventura
Estrelas · Fantasia|Stars · Fantasy|Estrellas · Fantasía|Étoiles · Fantastique|Sterne · Fantasy|Stelle · Fantasy
Lupa · Mistério|Magnifying glass · Mystery|Lupa · Misterio|Loupe · Mystère|Lupe · Mystery|Lente · Mistero
Máscaras · Drama|Masks · Drama|Máscaras · Drama|Masques · Drame|Masken · Drama|Maschere · Dramma
Nota musical · Musicais|Note · Musicals|Nota · Musicales|Note · Comédies musicales|Note · Musicals|Nota · Musical
Pata · Animais|Paw · Animals|Pata · Animales|Patte · Animaux|Pfote · Tiere|Zampa · Animali
Raio · Ação|Lightning · Action|Rayo · Acción|Éclair · Action|Blitz · Action|Fulmine · Azione
Sorriso · Comédia|Smile · Comedy|Sonrisa · Comedia|Sourire · Comédie|Lächeln · Komödie|Sorriso · Commedia
Padrão|Default|Predeterminado|Par défaut|Standard|Predefinito
Azul|Blue|Azul|Bleu|Blau|Blu
Roxo|Purple|Morado|Violet|Violett|Viola
Rosa|Pink|Rosa|Rose|Rosa|Rosa
Dourado|Gold|Dorado|Doré|Gold|Oro
Verde|Green|Verde|Vert|Grün|Verde
Exibição da minha lista|My list tabs|Pestañas de mi lista|Onglets de Ma liste|Tabs für Meine Liste|Schede di La mia lista
Filtrar histórico|Filter history|Filtrar historial|Filtrer l’historique|Verlauf filtern|Filtra cronologia
Visualização|View|Vista|Affichage|Ansicht|Visualizzazione
Remover selecionados|Remove selected|Quitar selección|Retirer la sélection|Auswahl entfernen|Rimuovi selezionati
Ordenar títulos|Sort titles|Ordenar títulos|Trier les titres|Titel sortieren|Ordina titoli
Episódios anteriores|Previous episodes|Episodios anteriores|Épisodes précédents|Vorherige Folgen|Episodi precedenti
Próximos episódios|Next episodes|Próximos episodios|Épisodes suivants|Nächste Folgen|Prossimi episodi
Canais|Channels|Canales|Chaînes|Sender|Canali
Todos os canais|All channels|Todos los canales|Toutes les chaînes|Alle Sender|Tutti i canali
Lista de canais|Channel list|Lista de canales|Liste des chaînes|Senderliste|Elenco canali
Canais de TV|TV channels|Canales de TV|Chaînes TV|TV-Sender|Canali TV
Categoria de canais|Channel category|Categoría de canales|Catégorie de chaînes|Senderkategorie|Categoria canali
Canais e player|Channels and player|Canales y reproductor|Chaînes et lecteur|Sender und Player|Canali e lettore
Player de TV|TV player|Reproductor de TV|Lecteur TV|TV-Player|Lettore TV
Controles da TV|TV controls|Controles de TV|Commandes TV|TV-Steuerung|Controlli TV
Programação do canal|Channel schedule|Programación del canal|Programme de la chaîne|Senderprogramm|Programmazione canale
Nenhum canal encontrado.|No channels found.|No se encontraron canales.|Aucune chaîne trouvée.|Keine Sender gefunden.|Nessun canale trovato.
Notícias|News|Noticias|Actualités|Nachrichten|Notizie
Esportes|Sports|Deportes|Sports|Sport|Sport
Documentários|Documentaries|Documentales|Documentaires|Dokumentationen|Documentari
A seguir|Up next|A continuación|À suivre|Als Nächstes|A seguire
AO VIVO|LIVE|EN DIRECTO|EN DIRECT|LIVE|IN DIRETTA
Carregando o Cinenauta…|Loading Cinenauta…|Cargando Cinenauta…|Chargement de Cinenauta…|Cinenauta wird geladen…|Caricamento di Cinenauta…
Destaque de filmes e séries|Movie and series highlights|Películas y series destacadas|Films et séries à la une|Film- und Serien-Highlights|Film e serie in evidenza
Escolher destaque|Choose highlight|Elegir destacado|Choisir un titre à la une|Highlight wählen|Scegli contenuto in evidenza
Preparando a interface.|Preparing the interface.|Preparando la interfaz.|Préparation de l’interface.|Oberfläche wird vorbereitet.|Preparazione dell’interfaccia.
Conecte sua lista para ver a programação.|Connect your playlist to view the guide.|Conecta tu lista para ver la programación.|Connectez votre liste pour consulter le programme.|Verbinde deine Liste, um das Programm zu sehen.|Connetti la tua lista per vedere la programmazione.
Seções|Sections|Secciones|Sections|Bereiche|Sezioni
Seções de configurações|Settings sections|Secciones de ajustes|Sections des paramètres|Einstellungsbereiche|Sezioni delle impostazioni
Cinenauta, voltar ao início|Cinenauta, back to Home|Cinenauta, volver a Inicio|Cinenauta, retour à l’accueil|Cinenauta, zurück zur Startseite|Cinenauta, torna alla home
Ex. Canais de notícias|E.g. News channels|P. ej. Canales de noticias|Ex. Chaînes d’info|Z. B. Nachrichtensender|Es. Canali di notizie
Ex. TV de casa|E.g. Home TV|P. ej. TV de casa|Ex. Télé à la maison|Z. B. Fernsehen zu Hause|Es. TV di casa
Verificando catálogo…|Checking catalog…|Comprobando el catálogo…|Vérification du catalogue…|Katalog wird geprüft…|Verifica catalogo…
Catálogo de filmes e séries|Movie and series catalog|Catálogo de películas y series|Catalogue de films et séries|Film- und Serienkatalog|Catalogo di film e serie
Personalizar acesso rápido|Customize quick access|Personalizar acceso rápido|Personnaliser l’accès rapide|Schnellzugriff anpassen|Personalizza l’accesso rapido
Escolha as categorias que ficam no topo desta seção.|Choose which categories appear first.|Elige qué categorías aparecen primero.|Choisissez les catégories à afficher en premier.|Wähle die Kategorien für den oberen Bereich.|Scegli le categorie da mostrare in alto.
Nenhuma categoria fixada.|No pinned categories.|No hay categorías fijadas.|Aucune catégorie épinglée.|Keine angehefteten Kategorien.|Nessuna categoria fissata.
Restaurar padrão|Restore defaults|Restaurar valores predeterminados|Rétablir les valeurs par défaut|Standardeinstellungen wiederherstellen|Ripristina valori predefiniti
Não foi possível concluir a solicitação ao provedor.|Couldn’t complete the request to the provider.|No se pudo completar la solicitud al proveedor.|Impossible de terminer la requête auprès du fournisseur.|Anfrage an den Anbieter konnte nicht abgeschlossen werden.|Impossibile completare la richiesta al fornitore.
Preencha o usuário e a senha.|Enter the username and password.|Introduce el usuario y la contraseña.|Saisissez le nom d’utilisateur et le mot de passe.|Gib Benutzername und Passwort ein.|Inserisci nome utente e password.
Informe um endereço HTTP ou HTTPS válido para o servidor.|Enter a valid HTTP or HTTPS server address.|Introduce una dirección HTTP o HTTPS válida para el servidor.|Saisissez une adresse HTTP ou HTTPS valide pour le serveur.|Gib eine gültige HTTP- oder HTTPS-Serveradresse ein.|Inserisci un indirizzo HTTP o HTTPS valido per il server.
O servidor não aceitou o usuário ou a senha. Confira os dados.|The server rejected the username or password. Check your details.|El servidor rechazó el usuario o la contraseña. Comprueba los datos.|Le serveur a refusé le nom d’utilisateur ou le mot de passe. Vérifiez vos identifiants.|Der Server hat den Benutzernamen oder das Passwort abgelehnt. Prüfe deine Angaben.|Il server ha rifiutato il nome utente o la password. Verifica i dati.
A conta está inativa no servidor.|The account is inactive on the server.|La cuenta está inactiva en el servidor.|Le compte est inactif sur le serveur.|Das Konto ist auf dem Server inaktiv.|L’account non è attivo sul server.
O servidor recusou o acesso. Confira os dados da fonte.|The server denied access. Check the source details.|El servidor denegó el acceso. Comprueba los datos de la fuente.|Le serveur a refusé l’accès. Vérifiez les données de la source.|Der Server hat den Zugriff verweigert. Prüfe die Angaben zur Quelle.|Il server ha negato l’accesso. Verifica i dati della fonte.
Não foi possível acessar o servidor. Confira o endereço e tente novamente.|Couldn’t reach the server. Check the address and try again.|No se pudo acceder al servidor. Comprueba la dirección y vuelve a intentarlo.|Impossible de joindre le serveur. Vérifiez l’adresse et réessayez.|Der Server ist nicht erreichbar. Prüfe die Adresse und versuche es erneut.|Impossibile raggiungere il server. Verifica l’indirizzo e riprova.
O servidor respondeu com HTTP {value}.|The server returned HTTP {value}.|El servidor respondió con HTTP {value}.|Le serveur a renvoyé HTTP {value}.|Der Server meldete HTTP {value}.|Il server ha risposto con HTTP {value}.
Não foi possível abrir a versão no navegador.|Couldn’t open the release in your browser.|No se pudo abrir la versión en el navegador.|Impossible d’ouvrir la version dans le navigateur.|Version konnte nicht im Browser geöffnet werden.|Impossibile aprire la versione nel browser.
Fonte aberta. Não foi possível salvá-la.|Source opened. It couldn’t be saved.|Fuente abierta. No se pudo guardar.|Source ouverte. Impossible de l’enregistrer.|Quelle geöffnet. Speichern fehlgeschlagen.|Fonte aperta. Impossibile salvarla.
Fonte aberta. Não foi possível guardar a seleção.|Source opened. Your selection couldn’t be saved.|Fuente abierta. No se pudo guardar la selección.|Source ouverte. Impossible d’enregistrer le choix.|Quelle geöffnet. Auswahl konnte nicht gespeichert werden.|Fonte aperta. Impossibile salvare la selezione.
Essa fonte não está salva.|This source isn’t saved.|Esta fuente no está guardada.|Cette source n’est pas enregistrée.|Diese Quelle ist nicht gespeichert.|Questa fonte non è salvata.
Adicione uma fonte primeiro.|Add a source first.|Añade una fuente primero.|Ajoutez d’abord une source.|Füge zuerst eine Quelle hinzu.|Aggiungi prima una fonte.
Informe um nome para a fonte.|Enter a source name.|Introduce un nombre para la fuente.|Saisissez un nom pour la source.|Gib einen Namen für die Quelle ein.|Inserisci un nome per la fonte.
Não foi possível renomear a fonte.|Couldn’t rename the source.|No se pudo renombrar la fuente.|Impossible de renommer la source.|Quelle konnte nicht umbenannt werden.|Impossibile rinominare la fonte.
Não foi possível remover a fonte salva.|Couldn’t remove the saved source.|No se pudo quitar la fuente guardada.|Impossible de supprimer la source enregistrée.|Gespeicherte Quelle konnte nicht entfernt werden.|Impossibile rimuovere la fonte salvata.
Fonte removida das fontes salvas.|Source removed from saved sources.|Fuente quitada de las fuentes guardadas.|Source retirée des sources enregistrées.|Quelle aus gespeicherten Quellen entfernt.|Fonte rimossa dalle fonti salvate.
Informe uma lista M3U válida.|Enter a valid M3U playlist.|Introduce una lista M3U válida.|Indiquez une liste M3U valide.|Gib eine gültige M3U-Liste an.|Inserisci una playlist M3U valida.
Informe uma URL HTTP ou HTTPS para a lista.|Enter an HTTP or HTTPS playlist URL.|Introduce una URL HTTP o HTTPS para la lista.|Saisissez une URL HTTP ou HTTPS pour la liste.|Gib eine HTTP- oder HTTPS-Adresse für die Liste ein.|Inserisci un URL HTTP o HTTPS per la playlist.
A lista excede o tamanho aceito.|The playlist exceeds the supported size.|La lista supera el tamaño admitido.|La liste dépasse la taille autorisée.|Die Liste überschreitet die unterstützte Größe.|La playlist supera la dimensione consentita.
O endereço retornou uma página, em vez de uma lista M3U.|The address returned a webpage instead of an M3U playlist.|La dirección devolvió una página en lugar de una lista M3U.|L’adresse a renvoyé une page au lieu d’une liste M3U.|Die Adresse lieferte eine Webseite statt einer M3U-Liste.|L’indirizzo ha restituito una pagina web invece di una playlist M3U.
A lista não contém endereços de mídia compatíveis.|The playlist contains no supported media addresses.|La lista no contiene enlaces de medios compatibles.|La liste ne contient aucun lien multimédia compatible.|Die Liste enthält keine unterstützten Medienadressen.|La playlist non contiene indirizzi multimediali compatibili.
Informe um endereço HTTP ou HTTPS válido.|Enter a valid HTTP or HTTPS address.|Introduce una dirección HTTP o HTTPS válida.|Saisissez une adresse HTTP ou HTTPS valide.|Gib eine gültige HTTP- oder HTTPS-Adresse ein.|Inserisci un indirizzo HTTP o HTTPS valido.
A transmissão encerrou.|The stream has ended.|La emisión terminó.|La diffusion est terminée.|Die Übertragung ist beendet.|La trasmissione è terminata.
Não foi possível iniciar a reprodução.|Couldn’t start playback.|No se pudo iniciar la reproducción.|Impossible de démarrer la lecture.|Wiedergabe konnte nicht gestartet werden.|Impossibile avviare la riproduzione.
A reprodução foi interrompida.|Playback was interrupted.|Se interrumpió la reproducción.|La lecture a été interrompue.|Die Wiedergabe wurde unterbrochen.|La riproduzione è stata interrotta.
Não foi possível iniciar o VLC.|Couldn’t start VLC.|No se pudo iniciar VLC.|Impossible de démarrer VLC.|VLC konnte nicht gestartet werden.|Impossibile avviare VLC.
O canal não abriu em HLS nem TS.|The channel couldn’t open using HLS or TS.|El canal no se pudo abrir ni con HLS ni con TS.|Impossible d’ouvrir la chaîne en HLS ou en TS.|Sender konnte weder mit HLS noch mit TS geöffnet werden.|Impossibile aprire il canale con HLS o TS.
A reprodução não está mais disponível.|Playback is no longer available.|La reproducción ya no está disponible.|La lecture n’est plus disponible.|Wiedergabe ist nicht mehr verfügbar.|La riproduzione non è più disponibile.
Selecione um título disponível.|Select an available title.|Elige un título disponible.|Sélectionnez un titre disponible.|Wähle einen verfügbaren Titel.|Seleziona un titolo disponibile.
Selecione um episódio disponível.|Select an available episode.|Elige un episodio disponible.|Sélectionnez un épisode disponible.|Wähle eine verfügbare Folge.|Seleziona un episodio disponibile.
Histórico indisponível.|Watch history unavailable.|Historial no disponible.|Historique indisponible.|Verlauf nicht verfügbar.|Cronologia non disponibile.
Histórico local indisponível.|Local watch history unavailable.|Historial local no disponible.|Historique local indisponible.|Lokaler Verlauf nicht verfügbar.|Cronologia locale non disponibile.
Episódio ou histórico indisponível.|Episode or watch history unavailable.|Episodio o historial no disponible.|Épisode ou historique indisponible.|Folge oder Verlauf nicht verfügbar.|Episodio o cronologia non disponibile.
Título ou histórico local indisponível.|Title or local watch history unavailable.|Título o historial local no disponible.|Titre ou historique local indisponible.|Titel oder lokaler Verlauf nicht verfügbar.|Titolo o cronologia locale non disponibile.
Filme indisponível.|Movie unavailable.|Película no disponible.|Film indisponible.|Film nicht verfügbar.|Film non disponibile.
Título indisponível.|Title unavailable.|Título no disponible.|Titre indisponible.|Titel nicht verfügbar.|Titolo non disponibile.
Episódio inválido.|Invalid episode.|Episodio no válido.|Épisode non valide.|Ungültige Folge.|Episodio non valido.
Minha lista indisponível.|My list is unavailable.|Mi lista no está disponible.|Ma liste est indisponible.|Meine Liste ist nicht verfügbar.|La mia lista non è disponibile.
Não foi possível carregar a fila.|Couldn’t load the saved list.|No se pudo cargar la lista guardada.|Impossible de charger la liste enregistrée.|Gespeicherte Liste konnte nicht geladen werden.|Impossibile caricare la lista salvata.
Não foi possível atualizar a fila.|Couldn’t update the saved list.|No se pudo actualizar la lista guardada.|Impossible de mettre à jour la liste enregistrée.|Gespeicherte Liste konnte nicht aktualisiert werden.|Impossibile aggiornare la lista salvata.
Não foi possível organizar a lista.|Couldn’t organize the list.|No se pudo organizar la lista.|Impossible d’organiser la liste.|Liste konnte nicht organisiert werden.|Impossibile organizzare la lista.
Operação de fila inválida.|Invalid list operation.|Operación de lista no válida.|Opération de liste non valide.|Ungültige Listenaktion.|Operazione non valida.
Não foi possível abrir o Letterboxd no navegador.|Couldn’t open Letterboxd in your browser.|No se pudo abrir Letterboxd en el navegador.|Impossible d’ouvrir Letterboxd dans le navigateur.|Letterboxd konnte nicht im Browser geöffnet werden.|Impossibile aprire Letterboxd nel browser.
Não foi possível salvar nos favoritos.|Couldn’t save to favorites.|No se pudo guardar en favoritos.|Impossible d’ajouter aux favoris.|Konnte nicht in Favoriten gespeichert werden.|Impossibile salvare nei preferiti.
Carregando canais…|Loading channels…|Cargando canales…|Chargement des chaînes…|Sender werden geladen…|Caricamento canali…
{value} canal|{value} channel|{value} canal|{value} chaîne|{value} Sender|{value} canale
{value} canais|{value} channels|{value} canales|{value} chaînes|{value} Sender|{value} canali
{value} min restante|{value} min left|Queda {value} min|{value} min restante|Noch {value} Min.|{value} min rimanente
{value} min restantes|{value} min left|Quedan {value} min|{value} min restantes|Noch {value} Min.|{value} min rimanenti
T{season} · E{episode}|S{season} · E{episode}|T{season} · E{episode}|S{season} · E{episode}|S{season} · F{episode}|S{season} · E{episode}
Filme|Movie|Película|Film|Film|Film
Série|Series|Serie|Série|Serie|Serie
Destaque {value}|Highlight {value}|Destacado {value}|À la une {value}|Highlight {value}|In evidenza {value}
Informe o nome da pasta.|Enter a folder name.|Introduce el nombre de la carpeta.|Saisissez le nom du dossier.|Gib den Ordnernamen ein.|Inserisci il nome della cartella.
A fonte mudou.|The source changed.|La fuente cambió.|La source a changé.|Die Quelle wurde gewechselt.|La fonte è cambiata.
Cinenauta · Ícones Lucide · Reprodução LibVLC.|Cinenauta · Lucide icons · LibVLC playback.|Cinenauta · Iconos Lucide · Reproducción LibVLC.|Cinenauta · Icônes Lucide · Lecture LibVLC.|Cinenauta · Lucide-Symbole · LibVLC-Wiedergabe.|Cinenauta · Icone Lucide · Riproduzione LibVLC.
Há dados locais que não puderam ser carregados.|Some local data couldn’t be loaded.|No se pudieron cargar algunos datos locales.|Impossible de charger certaines données locales.|Einige lokale Daten konnten nicht geladen werden.|Impossibile caricare alcuni dati locali.
Informe um nome para a pasta.|Enter a folder name.|Introduce un nombre para la carpeta.|Saisissez un nom pour le dossier.|Gib einen Namen für den Ordner ein.|Inserisci un nome per la cartella.
A pasta não existe.|The folder doesn’t exist.|La carpeta no existe.|Le dossier n’existe pas.|Der Ordner existiert nicht.|La cartella non esiste.
A lista de remoção é inválida.|The removal list is invalid.|La lista de elementos que quitar no es válida.|La liste de suppression n’est pas valide.|Die Löschliste ist ungültig.|L’elenco da rimuovere non è valido.
A lista de títulos é inválida.|The title list is invalid.|La lista de títulos no es válida.|La liste de titres n’est pas valide.|Die Titelliste ist ungültig.|L’elenco dei titoli non è valido.
Operação de pasta inválida.|Invalid folder operation.|Operación de carpeta no válida.|Opération de dossier non valide.|Ungültige Ordneraktion.|Operazione sulla cartella non valida.
Digite um nome de até 60 caracteres para a pasta.|Enter a folder name of up to 60 characters.|Introduce un nombre de carpeta de hasta 60 caracteres.|Saisissez un nom de dossier de 60 caractères maximum.|Gib einen Ordnernamen mit maximal 60 Zeichen ein.|Inserisci un nome per la cartella di massimo 60 caratteri.
Ícone ou cor inválidos.|Invalid icon or color.|Icono o color no válido.|Icône ou couleur non valide.|Ungültiges Symbol oder ungültige Farbe.|Icona o colore non validi.
Já existe uma pasta com esse nome.|A folder with this name already exists.|Ya existe una carpeta con ese nombre.|Un dossier porte déjà ce nom.|Ein Ordner mit diesem Namen existiert bereits.|Esiste già una cartella con questo nome.
Pasta indisponível.|Folder unavailable.|Carpeta no disponible.|Dossier indisponible.|Ordner nicht verfügbar.|Cartella non disponibile.
Selecione os títulos que deseja organizar.|Select the titles you want to organize.|Selecciona los títulos que quieres organizar.|Sélectionnez les titres à organiser.|Wähle die Titel aus, die du organisieren möchtest.|Seleziona i titoli da organizzare.
Operação de lista inválida.|Invalid list operation.|Operación de lista no válida.|Opération de liste non valide.|Ungültige Listenaktion.|Operazione non valida.
Um dos títulos saiu da lista.|One of the titles is no longer in your list.|Uno de los títulos ya no está en la lista.|Un des titres ne figure plus dans votre liste.|Einer der Titel ist nicht mehr in deiner Liste.|Uno dei titoli non è più nella lista.
Este título saiu da lista.|This title is no longer in your list.|Este título ya no está en la lista.|Ce titre ne figure plus dans votre liste.|Dieser Titel ist nicht mehr in deiner Liste.|Questo titolo non è più nella lista.
Destino indisponível.|Destination unavailable.|Destino no disponible.|Destination indisponible.|Ziel nicht verfügbar.|Destinazione non disponibile.
Instale o VLC 3 de 64 bits para reproduzir vídeos.|Install 64-bit VLC 3 to play videos.|Instala VLC 3 de 64 bits para reproducir vídeos.|Installez VLC 3 en 64 bits pour lire les vidéos.|Installiere VLC 3 (64 Bit), um Videos abzuspielen.|Installa VLC 3 a 64 bit per riprodurre i video.
O VLC não conseguiu iniciar.|VLC couldn’t start.|VLC no pudo iniciarse.|VLC n’a pas pu démarrer.|VLC konnte nicht gestartet werden.|Impossibile avviare VLC.
O VLC não conseguiu criar o player.|VLC couldn’t create the player.|VLC no pudo crear el reproductor.|VLC n’a pas pu créer le lecteur.|VLC konnte keinen Player erstellen.|VLC non ha potuto creare il lettore.
Não foi possível abrir a mídia.|Couldn’t open the media.|No se pudo abrir el archivo multimedia.|Impossible d’ouvrir le média.|Medium konnte nicht geöffnet werden.|Impossibile aprire il contenuto multimediale.
Carregando mais vídeo…|Buffering…|Cargando más vídeo…|Mise en mémoire tampon…|Video wird gepuffert…|Buffering…
Reconectando à transmissão…|Reconnecting to the stream…|Reconectando a la emisión…|Reconnexion au direct…|Verbindung zum Stream wird wiederhergestellt…|Riconnessione alla trasmissione…
Ações do título|Title actions|Acciones del título|Actions du titre|Titelaktionen|Azioni del titolo
Mover para pasta|Move to folder|Mover a carpeta|Déplacer vers un dossier|In Ordner verschieben|Sposta nella cartella
Mover|Move|Mover|Déplacer|Verschieben|Sposta
Reordenar|Reorder|Reordenar|Réorganiser|Neu anordnen|Riordina
Antes do anterior|Before previous|Antes del anterior|Avant le titre précédent|Vor den vorherigen Titel|Prima del precedente
Depois do próximo|After next|Después del siguiente|Après le titre suivant|Nach dem nächsten Titel|Dopo il successivo
No início|At the beginning|Al principio|Au début|An den Anfang|All’inizio
No fim|At the end|Al final|À la fin|Ans Ende|Alla fine
Aplicar|Apply|Aplicar|Appliquer|Anwenden|Applica
Selecionar título|Select title|Seleccionar título|Sélectionner le titre|Titel auswählen|Seleziona titolo
Desmarcar título|Deselect title|Deseleccionar título|Désélectionner le titre|Titel abwählen|Deseleziona titolo
Guia de programação|TV guide|Guía de programación|Programme TV|TV-Programm|Guida TV
Guia XMLTV (opcional)|XMLTV guide (optional)|Guía XMLTV (opcional)|Guide XMLTV (facultatif)|XMLTV-Programm (optional)|Guida XMLTV (facoltativa)
Informe uma URL HTTP ou HTTPS para o guia XMLTV.|Enter an HTTP or HTTPS URL for the XMLTV guide.|Introduce una URL HTTP o HTTPS para la guía XMLTV.|Saisissez une URL HTTP ou HTTPS pour le guide XMLTV.|Gib eine HTTP- oder HTTPS-Adresse für das XMLTV-Programm ein.|Inserisci un URL HTTP o HTTPS per la guida XMLTV.
Concluir filme perto do fim|Mark movies complete early|Completar películas cerca del final|Marquer les films comme vus avant la fin|Filme kurz vor dem Ende abschließen|Completa i film vicino alla fine
Créditos ou fim|Credits or end|Créditos o final|Générique ou fin|Abspann oder Ende|Titoli di coda o fine
Até 2 min antes|Up to 2 min early|Hasta 2 min antes|Jusqu’à 2 min avant la fin|Bis zu 2 Min. vorher|Fino a 2 min prima
Até 5 min antes|Up to 5 min early|Hasta 5 min antes|Jusqu’à 5 min avant la fin|Bis zu 5 Min. vorher|Fino a 5 min prima
Até 10 min antes|Up to 10 min early|Hasta 10 min antes|Jusqu’à 10 min avant la fin|Bis zu 10 Min. vorher|Fino a 10 min prima
Áudio preferido|Preferred audio|Audio preferido|Audio préféré|Bevorzugte Audiosprache|Audio preferito
Legenda preferida|Preferred subtitles|Subtítulos preferidos|Sous-titres préférés|Bevorzugte Untertitelsprache|Sottotitoli preferiti
Abrir legenda externa|Open external subtitles|Abrir subtítulos externos|Ouvrir des sous-titres externes|Externe Untertitel öffnen|Apri sottotitoli esterni
Atraso do áudio|Audio delay|Retraso de audio|Décalage audio|Audioverzögerung|Ritardo audio
Atraso da legenda|Subtitle delay|Retraso de subtítulos|Décalage des sous-titres|Untertitelverzögerung|Ritardo sottotitoli
Aumentar atraso|Increase delay|Aumentar retraso|Augmenter le décalage|Verzögerung erhöhen|Aumenta ritardo
Diminuir atraso|Decrease delay|Reducir retraso|Réduire le décalage|Verzögerung verringern|Riduci ritardo
Legenda adicionada.|Subtitles added.|Subtítulos añadidos.|Sous-titres ajoutés.|Untertitel hinzugefügt.|Sottotitoli aggiunti.
Não foi possível abrir a legenda.|Couldn’t open subtitles.|No se pudieron abrir los subtítulos.|Impossible d’ouvrir les sous-titres.|Untertitel konnten nicht geöffnet werden.|Impossibile aprire i sottotitoli.
Ver mais títulos em andamento|See more titles in progress|Ver más títulos en curso|Voir plus de titres en cours|Weitere begonnene Titel ansehen|Vedi altri titoli in corso
Ver mais adicionados recentemente|See more recent additions|Ver más añadidos recientemente|Voir plus d’ajouts récents|Weitere kürzlich hinzugefügte Titel|Vedi altri titoli aggiunti di recente
Canal|Channel|Canal|Chaîne|Sender|Canale
Grade de horários|Schedule grid|Parrilla de horarios|Grille horaire|Programmübersicht|Palinsesto
Usando a última cópia local do TMDB.|Using the last local TMDB copy.|Usando la última copia local de TMDB.|Utilisation de la dernière copie locale de TMDB.|Die letzte lokale TMDB-Kopie wird verwendet.|Uso dell’ultima copia locale di TMDB.
Usando o catálogo incluído no aplicativo.|Using the catalog bundled with the app.|Usando el catálogo incluido en la aplicación.|Utilisation du catalogue inclus dans l’application.|Der mitgelieferte Katalog wird verwendet.|Uso del catalogo incluso nell’app.
Início em {value} s|Started in {value} s|Inicio en {value} s|Démarrage en {value} s|Start nach {value} s|Avvio in {value} s
Pausas de carregamento: {value}|Buffering events: {value}|Pausas de carga: {value}|Mises en mémoire tampon : {value}|Puffervorgänge: {value}|Pause di buffering: {value}
`.trim().split("\n").map(line=>{
    const [key,...values]=line.split("|");
    return [key,values];
  }));

  function translate(text, code) {
    const index=languages.findIndex(([locale])=>locale===code)-1;
    if (text==="Adicionar fonte") return tours[code]?.[4] || text;
    if (text==="Reprodução") return support[code]?.[12] || ({ "en-US":"Playback","es-ES":"Reproducción" })[code] || text;
    if (text==="Desempenho") return support[code]?.[13] || ({ "en-US":"Performance","es-ES":"Rendimiento" })[code] || text;
    if (text==="Idioma") return support[code]?.[14] || ({ "en-US":"Language","es-ES":"Idioma" })[code] || text;
    return (messages[text] || extra[text])?.[index] || text;
  }

  return {languages,tours,menu,support,library,list,categories,controls,pip,translate};
})();
