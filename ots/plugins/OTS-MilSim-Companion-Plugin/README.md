# OTS-MilSim-Companion-Plugin

**MilSim Soft-Air Companion** per **OpenTAKServer** (>= 1.7): un unico plugin che
unisce il calendario eventi con presenze/punteggi/gradi (ex OTS-EventCalendar-Plugin,
fino alla 2.3.0), le **modalità di gioco** con template di missione e Play
(ex OTS-GameMode-Plugin) e l'integrazione **SkyFi + missioni Data Sync + stato
mappe PCN** (ex OTS-SkyFi-Plugin). Usa il login e gli utenti di OpenTAKServer.

> **Migrazione**: le tabelle DB (`ec_*`, `gm_*`) e le chiavi di `config.yml`
> (`OTS_EVENTCALENDAR_*`, `OTS_SKYFI_PLUGIN_API_KEY`) sono invariate: dati e
> configurazione sopravvivono. Lo script di install disinstalla da solo i
> vecchi pacchetti (EventCalendar, GameMode, SkyFi). Cambia l'URL della UI
> (vedi sotto): i link `#event-<id>` condivisi in precedenza vanno rigenerati.

## Funzionalità

### Calendario eventi
- Ogni evento ha: **sede di gioco** (dall'anagrafica campi), **data/ora di inizio**,
  **data/ora di fine**, titolo e **descrizione**.
- Gli **amministratori** creano/modificano/eliminano gli eventi dalla UI.
- Import eventi da **Google Calendar** (URL iCal/ICS, deduplicato per UID: si può
  rilanciare per sincronizzare) o da **file CSV**
  (`title,description,field,start,end`, date ISO, separatore `,` o `;`).

### Anagrafica giocatori
- Presenze, classifica, punti e gradi fanno riferimento all'**anagrafica giocatori**
  (tab "Giocatori", admin), parallela agli account OTS: si registrano i giocatori con
  nome/cognome/callsign anche se non hanno un account.
- Un giocatore può essere **associato a un account OTS** (opzionale, un account per
  giocatore): serve solo a permettergli di dichiarare da solo la propria presenza dal
  link dell'evento.

### Presenze
- Il calendario completo è visibile **solo agli admin**: gli operatori ricevono il link
  del singolo evento (es. sul gruppo WhatsApp) e vedono una **pagina dedicata a quell'evento**.
- Lì il giocatore con account associato dichiara: **Presente / Non presente / In dubbio**;
  il default è **Non configurato**.
- Nella tab Presenze l'admin vede **tutta la squadra** (giocatori attivi) e può confermare
  chiunque, anche chi non ha dichiarato nulla; il bottone **"Tutta la squadra presente"**
  conferma tutti in un colpo (e c'è l'annulla-tutto simmetrico).
- Chiunque sia loggato può registrare sull'evento un **ospite "in prova"** con nome e
  cognome (senza account): compare nella lista presenze dell'admin, che può confermarne
  la presenza (senza punti). L'ospite può essere rimosso da chi l'ha registrato o da un admin.
- Gli operatori admin, sul campo, **confermano le presenze** effettive dalla scheda
  "Presenze": la conferma assegna i punti (revocabile, i punti vengono tolti).

### Punteggi e gradi
- Ogni presenza confermata incrementa lo **score** dell'utente
  (`OTS_EVENTCALENDAR_POINTS_PER_PRESENCE`, default 10, configurabile in `config.yml`).
- Sezione amministrativa **Gradi e badge**: gradi aderenti alla gerarchia dell'Esercito
  Italiano (seed automatico al primo avvio, modificabili), per ognuno si configura il
  **badge (immagine)** e il **punteggio minimo** per ottenerlo.
- Il grado di un operatore è il più alto con soglia ≤ punti; dalla **Classifica** l'admin
  può anche **assegnare manualmente un grado** a un utente (override) o correggere i punti.

### Anagrafica campi da gioco
- CRUD dei campi (nome, indirizzo, coordinate, note, attivo/disattivo), riservato agli admin.

### Replay giocata (admin)
- Bottone **"▶ Giocata"** su ogni evento: apre un **player su mappa** (Leaflet + OpenStreetMap)
  che rigioca i movimenti degli EUD collegati al server durante l'evento, con velocità
  regolabile **1x / 3x / 5x / 10x / 100x**, slider temporale, scia del percorso e
  legenda con on/off per singolo EUD.
- Insieme agli EUD ATAK (●) compaiono i **tag LoRa Meshtastic** (◆, scia tratteggiata, etichetta
  📡 col nome del tag), sia rilanciati da un ATAK sia arrivati dal gateway MQTT: le due strade
  dello stesso tag sono un'unica traccia. Le tracce sono **colorate per squadra** (Team A rosso,
  Team B blu, osservatori grigio; senza squadra colori liberi) e la legenda è raggruppata per
  squadra. La squadra è quella **di quel momento**, dallo storico squadre (tabella
  `ms_membership_history`: gruppi degli utenti, proprietario dei tag, mappatura Team, ognuno con
  intervallo di validità); se qualcuno cambia squadra durante la giocata la traccia prende quella in
  cui è stato più a lungo. Il replay partita usa i gruppi Team A/B/osservatori salvati nella partita.
  Lo storico è allineato ogni 30 s dal loop del motore partite (cattura anche le modifiche fatte dalla
  web UI di OpenTAKServer) e subito dopo ogni cambio fatto dal plugin; per i momenti precedenti alla
  sua nascita (installazione della 3.29.0) si usa la squadra attuale, e il replay lo segnala.
- **⬇ Esporta KML** scarica tutte le posizioni registrate nella finestra (non diradate come nel player):
  una cartella per squadra e per operatore, con il percorso e ogni posizione con orario UTC, velocità,
  direzione e batteria. Le radio abbinate a un telefono ci sono ma sono spente all'apertura.
- Le tracce vengono lette dalle tabelle `points`/`euds` di OpenTAKServer (popolate dal
  processo `cot_parser`): nessuna tabella aggiuntiva, funziona retroattivamente su tutti
  i dati già registrati. Gli orari degli eventi sono interpretati nel fuso
  `OTS_EVENTCALENDAR_TIMEZONE` (default `Europe/Rome`), i punti CoT sono in UTC.
- Richiede la connessione internet nel browser (libreria mappa da CDN e tile OSM) e una
  retention adeguata sul job `delete_old_data` di OTS, altrimenti le giocate vecchie
  spariscono.

### Modalità di gioco: anagrafica

Definita in [`ots_milsim_companion_plugin/game_modes.py`](ots_milsim_companion_plugin/game_modes.py):
ogni modalità dichiara i tipi di marker e di area richiesti (con min/max).

| Modalità | Marker richiesti | Aree |
|---|---|---|
| 🚩 **Capture the Flag** | Spawn A, Spawn B, 1–8 Bandiere (rinominabili) | Perimetro campo (opz.) |
| 💣 **Bomb Defusal** | Spawn A, Spawn B, Bomb site A, Bomb site B | **Area valida ordigni**, perimetro (opz.) |
| ⚔️ **Team Deathmatch** | Spawn A, Spawn B | Perimetro campo (opz.) |
| 🏰 **Dominio** | Spawn A, Spawn B, 2–8 Punti di dominio | **Un'area di validità per ogni punto** (verificato al Play), perimetro (opz.) |

In Dominio la meccanica di cattura dei punti da parte delle squadre non è
ancora implementata: per ora il Play pusha punti e aree, la presa è gestita
a voce/arbitro (vedi Roadmap, orchestratore in campo).

Resa su ATAK/WinTAK (simbologia nativa dove i colori coincidono):

| Marker | Colore | Su ATAK | CoT |
|---|---|---|---|
| Spawn Team A | rosso | rombo (ostile) | `a-h-G` |
| Spawn Team B | blu | quadrato (amico) | `a-f-G` |
| Bandiera | giallo | simbolo sconosciuto | `a-u-G` |
| Bomb site A/B | viola | spot marker colorato | `b-m-p-s-m` |
| Punto di dominio | arancione | spot marker colorato | `b-m-p-s-m` |
| Aree | viola / arancione / verde | poligono colorato | `u-d-f` |

### Template di missione ed editor su mappa

Tab **Template missioni**: titolo, descrizione, modalità, durata, **campo da
gioco** opzionale (dall'anagrafica: centra la mappa dell'editor sul campo, con
📍, così non si cerca ogni volta), data package da annunciare al Play, e
l'**editor su mappa** (Leaflet da CDN, layer OSM +
satellite Esri — serve internet nel browser): si clicca il tipo di marker
nella palette e poi sulla mappa; i marker si trascinano, le aree si disegnano
a vertici. La palette mostra i conteggi rispetto ai limiti della modalità e il
template si può salvare anche incompleto (il Play però richiede i minimi).
Dalla card del template, **👁 Anteprima** mostra su mappa marker, aree e campo
senza aprire l'editor. Con «🎯 Crea missione» attivo, i data package del
template non vengono fileshareati al Play ma finiscono tra i **contenuti della
missione Data Sync**: i giocatori li ricevono iscrivendosi (🎯 Assegna missione).

Si è scelto l'editing da browser invece dei data package con nomi standard:
meno passaggi e meno errori per l'utente finale, nessun round-trip
ATAK→server, validazione immediata contro l'anagrafica della modalità.

### Play, luce verde e match engine

Il ciclo di vita di una partita ha due passi, gestiti dal server:

1. **▶ Play** su un template completo **prepara la partita** (stato *pronta*,
   link al template in `template_id`): marker e aree vengono pushati come CoT
   ai destinatari (stale provvisorio di 24 h), ogni data package assegnato
   viene annunciato con un CoT `b-f-t-r` (fileshare) e in **chat generale**
   esce l'invito a raggiungere gli spawn. Il timer NON parte. Se il template
   ha il flag **🎯 Crea missione**, nasce anche una **missione Data Sync**
   collegata alla partita (nome `<titolo>-<run>`, salvato in
   `gm_matches.mission_name`): l'admin può definirne i dataset dal tab
   Missioni o da ATAK, e con **🎯 Assegna missione** (accanto alla luce verde,
   nel tab **Sessione**) gli EUD dei team ricevono l'invito `t-x-m-i` con
   token a iscriversi.
2. **🚦 Inizia partita** (tab Sessione) dà la **luce verde**: annuncio 🟢 in chat,
   `started_at`/`ends_at` fissati, marker ripubblicati con lo stale vero
   (fine partita +2') e da lì **il tempo lo tiene il server**.

Il **match engine** è un thread con tick da 1 secondo (avviato in `activate()`,
con un lease su DB — `gm_engine_lease` — che garantisce una sola istanza attiva
anche se OTS carica il plugin in più processi): allo scadere di `ends_at`
chiude la partita da solo, cancella i marker dagli EUD (`t-x-d-d`) e annuncia
🏁 l'esito deciso dall'**arbitro tipizzato** della modalità (`engine.py`):

- **CTF / TDM / Dominio**: si chiude solo a tempo (esito sul campo; per
  Dominio il punteggio server con target 100 arriverà con l'orchestratore);
- **Bomb Defusal**: può finire **prima del tempo** — gli eventi 💣 Piazzata /
  ✂️ Disinnescata (vincono i difensori) / 💥 Esplosa (vincono gli attaccanti)
  sono bottoni del GM nella tab Sessione oggi, e la stessa API
  (`POST /matches/<id>/event`) domani la chiamerà l'orchestratore in campo;
  a tempo scaduto senza esplosione vincono i difensori.

Nella tab Sessione: countdown live, eventi di partita, **📡 Ripubblica** (stessi
UID, per gli EUD entrati dopo), **⏹ Termina / 🚫 Annulla** manuali; nello
storico esito (vincitore + motivo: tempo/obiettivo/manuale) e **▶ Replay
partita**: il player su mappa filtrato esattamente sulla finestra
`started_at → ended_at` tenuta dal server (già in UTC come i punti CoT).

### Team e destinatari dei CoT

**Composizione delle squadre (dalla 3.13.1).** La tab si chiama *Mappatura Team* e
oltre a scegliere Team A / Team B / osservatori permette di **aggiungere e togliere
utenti dai gruppi** senza passare dalla pagina Groups di OpenTAKServer.

**Assegnare a una squadra è automatico.** Mettendo qualcuno in Team A o Team B
il server applica da solo la regola, in una sola operazione:

1. lo **toglie dall'altra squadra** — si sta in una squadra sola;
2. gli dà **IN + OUT** sulla squadra scelta: riceve i compagni ed è visto da loro;
3. gli dà **solo IN** sul gruppo osservatori: pubblica agli arbitri **senza
   riceverli**.

Il punto 3 è quello che tiene separate le squadre. Se i giocatori avessero anche
`OUT` sul gruppo osservatori, Alpha riceverebbe tutto quello che pubblica Bravo
e le due squadre si vedrebbero fra loro — che è l'errore facile da fare
assegnando i gruppi a mano.

Lo schema che ne esce:

| chi | Alpha | Bravo | Osservatori |
|---|---|---|---|
| giocatore Alpha | IN + OUT | — | IN |
| giocatore Bravo | — | IN + OUT | IN |
| osservatore | — | — | IN + OUT |

Gli arbitri vedono entrambe le squadre e restano invisibili ai giocatori. Un
arbitro può scendere in campo (assegnandolo a una squadra) senza perdere il
ruolo: uscendo dalla squadra torna arbitro completo.

Togliendo qualcuno da una squadra smette anche di pubblicare agli osservatori —
a meno che sia lui stesso un osservatore, nel qual caso il suo `IN` resta.

Le regole stanno in `teams.py` come funzioni pure (`plan_assign`, `plan_remove`)
e sono coperte dai test: `app.py` esegue soltanto il piano che decidono. Sui
gruppi che non hanno un ruolo nella Mappatura Team (visibili con «mostra tutti i
gruppi») resta l'aggiunta semplice IN + OUT, senza regole di partita.

Due cose da sapere, entrambe imposte da come OTS modella i gruppi:

- **L'appartenenza è per utente, non per EUD.** La tabella `groups_users` ha
  `(user_id, group_id, direction)` e la stessa API di OTS lo dichiara: *«this will
  allow all the user's EUDs to subscribe and unsubscribe»*. Aggiungendo un utente
  entrano in squadra **tutti i suoi dispositivi**; per avere due EUD della stessa
  persona in squadre diverse servono due account OTS.
- **Le due direzioni fanno mestieri opposti.** `OUT` = gli EUD dell'utente
  **ricevono** il traffico del gruppo (binding della coda in `EudHandler`), `IN`
  = i CoT di quegli EUD **vengono visti** da quel gruppo (`route_cot`). La UI
  mostra il ruolo di ciascuno: `👁 osserva` per chi riceve, `📡 pubblica` per chi
  è solo visto, e un avviso solo quando in una squadra ne manca una.

**Effetto immediato anche sugli EUD collegati.** OpenTAKServer lega le code al
gruppo *solo quando l'EUD si connette*: con la sua API, aggiungere un utente a un
gruppo non cambia nulla finché non si riavvia ATAK (togliendolo invece sbinda
subito). Il plugin fa il `queue_bind` sull'exchange `groups` nel momento stesso
dell'aggiunta, così il cambio di squadra vale all'istante. Un EUD che non si è mai
collegato non ha ancora una coda: il bind non riesce, la UI lo dice e quel
dispositivo verrà legato da solo al primo avvio.

Con LDAP attivo (`OTS_ENABLE_LDAP`) la modifica è rifiutata, come fa OTS: i gruppi
si gestiscono sul server LDAP.


I destinatari sono i **gruppi ATAK** definiti sul server: la tabella `groups`
di OpenTAKServer, gestita dalla pagina **Groups** della web UI di OTS (lì si
creano i gruppi e si assegnano gli utenti; il plugin li **legge soltanto**).
Gli EUD di un gruppo sono i dispositivi degli utenti assegnati
(`groups_users` → `EUD.user_id`).

Nel tab **Team** si configura la **mappatura dei ruoli** con tre menu — quale
gruppo ATAK è il **Team A**, quale il **Team B** e quale fa da **osservatore
broadcast** — salvata in `config.yml`; sotto, i gruppi con i loro utenti/EUD
per il controllo pre-partita. Il pannello del **Play si apre già
precompilato** con questa mappatura, modificabile per la singola partita:

- **Team A / Team B**: lo spawn di un team lo vede **solo quel gruppo**
  (+ osservatori) — il Team B non sa dove spawna il Team A;
- **bandiere, bomb site, punti di dominio, aree, chat e data package** vanno a
  tutti i gruppi coinvolti (l'audience è dichiarata per tipo di marker
  nell'anagrafica, campo `audience` in `game_modes.py`);
- **osservatori** (broadcast): il gruppo che vede tutto, es. headquarter/admin;
- senza gruppi selezionati la missione va **a tutti** gli EUD (comportamento
  storico).

La consegna mirata pubblica ogni CoT sull'exchange **`dms`** di OTS con
routing key = uid dell'EUD (la coda di ogni EUD è legata lì): i cambi di
appartenenza ai gruppi valgono subito, anche a partita in corso con
«Ripubblica». Il broadcast senza gruppi usa invece `cot_parser` + `firehose`
come l'endpoint `DELETE /api/markers` di OTS. Nota: i CoT mirati non passano
dal `cot_parser`, quindi non vengono persistiti nella tabella markers di OTS
(lo stato della partita vive nel plugin).

### SkyFi: ordini e asset satellitari (tab SkyFi)

Ereditato dal fork OTS-SkyFi-Plugin (upstream brian7704, che non distribuisce la UI):

- lista ordini SkyFi **paginata** con ricerca, **anteprime**, stato delivery e costo;
- **download dei deliverable** (image / payload / COG / view-ready) via **proxy
  backend**: l'API key SkyFi non arriva mai al browser;
- **📦 Data package ATAK**: crea un data package OTS con i tile WMTS dell'ordine
  (layer SkyFi + Google Hybrid), scaricabile dagli EUD. Pesa pochi KB perché
  contiene solo l'XML della sorgente: ATAK scarica i tile da SkyFi in streaming
  (serve rete) e allo zoom massimo sono più sgranati dell'immagine originale;
- **🛰 Mappa offline HD**: il server scarica il GeoTIFF dell'ordine e lo
  converte con GDAL in un **GeoPackage** a tile EPSG:3857 dentro un data
  package: su ATAK la mappa si vede senza rete e alla risoluzione piena.
  - **Sorgente**: di default il **COG**, l'originale senza perdita; il
    view-ready è la stessa immagine già compressa da SkyFi in JPEG (ordine
    26383Z2P, 3 km²: COG 1,2 GB LZW contro view-ready 97 MB JPEG q95, stessi
    15798×22130 pixel da 10,5 cm a terra). Il payload (bande grezze) non si usa.
  - **Formato**: di default **GeoTIFF COG senza perdita** (DEFLATE, overview
    interne, niente tile), che ATAK apre come immagine nativa e mostra al
    dettaglio pieno (verificato su ATAK-CIV); in alternativa GeoPackage con
    tile PNG senza perdita, JPEG 95 o JPEG 85. Motivo: il GeoPackage PNG
    dell'ordine 26383Z2P conteneva lo zoom 20 completo (3715 tile, 264 MB) ma
    ATAK-CIV lo mostrava a blocchi da ~0,9 m (zoom 17). Sullo stesso COG il
    GeoTIFF viene 455 MB in 21 s, pixel identici.
  - Pipeline in `offline_map.py`: riproiezione con `-tr` pari alla risoluzione
    esatta del livello di zoom subito più fine del nativo e `-tap` (un solo
    ricampionamento cubico); se il sorgente è già sulla griglia di quel livello
    — i deliverable SkyFi lo sono: EPSG:3857, pixel dello zoom 20, origine su un
    pixel intero — si usa `near` e con le tile PNG i **pixel sono identici**
    all'originale. 16 bit → 8 bit con stretch media ± 2,5σ per banda, livelli
    inferiori con `gdaladdo`. Sulla card: zoom, cm/pixel a terra, sorgente e
    se i pixel sono stati copiati identici.
  - Zoom massimo sceglibile (ogni livello in meno divide la dimensione per 4);
    limite 2 GB per pacchetto (`data_packages.size` di OTS è un intero a 32
    bit). Gira in background, un job alla volta, con avanzamento sulla card;
    lo stato dei job è in memoria e si perde al riavvio di OTS. Serve
    `gdal-bin` sul server (lo script di install lo installa se manca).
  - Oltre lo zoom nativo ATAK può solo ingrandire i pixel: nessun formato
    aggiunge dettaglio che l'immagine non ha.
  - **Prodotto «Stato della vegetazione»**: dalla banda infrarossa del COG
    (la quarta, `nir` nei metadati SkyFi) il plugin calcola l'**NDVI** =
    (NIR − Rosso) / (NIR + Rosso) e lo colora (blu acqua, marrone suolo nudo,
    rosso/arancio vegetazione scarsa, giallo intermedia, verdi fitta). Solo
    comandi GDAL, niente numpy: un VRT con le funzioni pixel `diff`/`sum`/`div`,
    poi `gdaldem color-relief -alpha`, poi la stessa conversione GeoTIFF del
    visibile (pixel sulla griglia di ATAK). Fuori area (0/0) GDAL dà inf o NaN
    secondo la versione: la tavolozza rende trasparente tutto ciò che è sopra 1
    e il nodata. Scala **relativa** (default: i colori della vegetazione fra il
    2° e il 98° percentile dell'NDVI della scena, da una copia a 1/8) o
    **assoluta** (soglie fisse). Nel pacchetto c'è anche `Legenda
    vegetazione.png` (Pillow; font DejaVu installato dallo script). Ordine
    2639L3JY (Emilia-Romagna, 6 aprile 2023): 727 MB, 141 s sul PC di prova.
    Misura la vegetazione vista dall'alto: non dice se sotto gli alberi si passa.
- **🎯 Missione**: scarica il deliverable sul server e lo aggiunge ai contenuti di
  una missione **Data Sync**, replicando il flusso di `/Marti/sync/upload` +
  `PUT /Marti/api/missions/<name>/contents` (dedup per sha256, MissionChange
  ADD_CONTENT, CoT `t-x-m-c` sull'exchange `missions`): gli EUD iscritti vengono
  notificati e scaricano il file;
- configurazione **API key** nel tab stesso (si genera su app.skyfi.com → Profile
  → API Key, account SkyFi Pro; salvata in `config.yml`).

### Missioni Data Sync (tab Missioni)

La web UI di OTS non mostra i contenuti (dataset) delle missioni Data Sync:
questo tab li elenca per missione — con anteprima delle immagini, dimensione,
autore e data — e permette **download dal browser** e **rimozione** (replica di
`DELETE /Marti/api/missions/<name>/contents`: si toglie solo il link
contenuto↔missione con MissionChange REMOVE_CONTENT e notifica agli EUD, il
file resta su disco per lo storico).

In cima al tab c'è lo **stato mappe PCN** (Geoportale Italia): il pulsante
«Verifica adesso» chiede una vera tile `GetMap` (WMS 1.1.1, EPSG:3857) a
ciascuno dei 5 servizi usati nei data package del gruppo (IGM 25/100/250k,
ortofoto 2006/2012), perché il catalogo del PCN risponde anche quando la
generazione delle immagini è rotta: quando il servizio è giù, su ATAK/WinTAK
le mappe restano verdi/vuote senza alcun errore, e il semaforo permette di
distinguere subito il guasto del Ministero da un problema nostro.
Nessun automatismo: il check parte solo dal pulsante.

### Data package: scadenza delle entità e riparazione (tab Data Package)

Il **Data Package tool di WinTAK** scrive le aree disegnate (`u-d-f` e in
genere `u-d-*`) con `stale` = creazione **+ 7 giorni**, i marker (`a-*`)
con + 1 anno. Passata la settimana **ATAK-CIV scarta le aree all'import** perché
scadute: in Data Package tool compaiono righe «Map Item» con «Not Found» in
rosso e in mappa arrivano solo i marker. In più ogni `.cot` di WinTAK inizia
con un BOM UTF-8 e alcuni hanno `<?visible true?>` dopo la dichiarazione XML.
È la correzione manuale del Manuale Operatore (Rev 17, sez. 7), resa un bottone.

Il tab elenca i data package del server e, aprendo ogni zip **in sola lettura**,
mostra per ogni `.cot` uid, tipo, callsign, stale e uno stato:
✅ valida · ⚠️ scade entro 7 giorni · ❌ scaduta (ATAK la scarta) · 🟠 BOM o
processing instruction · ⛔ XML non leggibile. Badge riassuntivo per pacchetto
(«4 scadute su 7»), dettaglio espandibile; mappe, PDF e immagini compaiono
come «file», senza stato. Anche le incoerenze fra manifest e contenuto (voce
del manifest senza file e viceversa, manifest assente) sono segnalate ⛔.

**🔧 Ripara** apre un'anteprima prima/dopo (stale vecchio → nuovo per ogni
entità) con la durata (default `OTS_MILSIM_DP_FIX_STALE_YEARS` = 5 anni) e la
scelta fra *solo scadute e in scadenza* e *tutte*. La conferma crea un
**nuovo** data package, l'originale non viene toccato:

- in ogni `.cot`: `time` e `start` = adesso, `stale` = adesso + N anni sul solo
  tag `<event>` (riscrittura testuale: uid, punti, colori e tutto il resto
  restano byte per byte), BOM e `<?visible true?>` tolti;
- nel manifest: `name` con suffisso `_vN` e `uid` nuovo, così ATAK non riusa il
  pacchetto rotto già importato;
- nuovo zip salvato come `UPLOAD_FOLDER/<sha256>.zip`, nuova riga `data_packages`
  con filename `<originale>_vN.zip` (primo N libero) e gli stessi keywords,
  tool, expiration e flag di installazione dell'originale. `creator_uid` è
  l'ultimo EUD dell'utente corrente (FK verso `euds.uid`, come per SkyFi).

Dopo la riparazione il tab propone di **scaricare** riparato e originale e di
**eliminare l'originale** (doppia conferma). L'eliminazione cancella riga e
file come `DELETE /api/data_packages` di OTS, ma **rifiuta** se il pacchetto è
ancora agganciato a una missione Data Sync o a un template di missione, e non
tocca mai i pacchetti di connessione al server (`*_CONFIG.zip`, certificati).
Un «nascondi» non c'è: in OTS 1.7.13 `/Marti/sync/search` non filtra per
`tool`, quindi marcare il pacchetto non lo toglierebbe dalla lista di ATAK.

Sugli EUD che hanno già importato il pacchetto rotto: eliminarlo da Data
Package tool prima di importare la versione `_vN`.

Zip rifiutati in blocco: non validi o troncati, voci con percorso assoluto o
`..` (zip-slip), voci cifrate o duplicate, oltre 100 MB compressi, 300 MB
decompressi o 2000 voci. Nessun file viene mai estratto su disco. La logica
sta in `datapackage.py` (nessuna dipendenza da Flask o dal DB), coperta dai
test con il pacchetto reale `tests/fixtures/TacticalScoutCodogno.zip`.

Verificato solo il comportamento di **ATAK-CIV**; come iTAK e WinTAK trattino
all'import le entità scadute non è stato provato.

#### Rinomina

**✏️ Rinomina** cambia il nome sul server **e dentro lo zip**: ATAK, una volta
installato il pacchetto, mostra il `name` del manifest, non il nome del server.
Lo zip viene riscritto con il name nuovo e **lo stesso uid** (riscaricandolo,
ATAK sostituisce il pacchetto già installato invece di affiancarne un secondo);
tutto il resto è copiato identico. Cambiando lo zip cambia l'hash: riga
`data_packages`, contenuti delle missioni e template passano al nuovo hash
nella stessa transazione, poi il vecchio file viene cancellato. L'estensione
`.zip` resta sempre; nome già usato → 409. I pacchetti di connessione al
server non si rinominano.

#### File da consultare (PDF, immagini, documenti)

- **📎 Aggiungi file** su un pacchetto: crea una **nuova versione `_vN`** con
  tutto il contenuto dell'originale (voci copiate identiche, a blocchi: va bene
  anche per le mappe offline da GB) più i file scelti; name e uid del manifest
  cambiano, così ATAK non riusa il pacchetto già importato. Stessi keywords,
  tool e flag di installazione dell'originale, che resta sul server finché non
  lo elimini.
- **➕ Nuovo data package**: un pacchetto da zero con solo i file caricati.
- Ogni file finisce in `<uid>/<nome>` ed è elencato nel manifest, come fa ATAK
  (due file con lo stesso nome non si pestano). Nomi ripuliti (solo il
  basename, niente separatori), massimo 50 file per volta e 500 MB per file.
  Su ATAK i file si aprono dal Data Package tool con l'app del telefono.
- Se nginx rifiuta l'upload (413) il limite è `client_max_body_size` del
  server web, non del plugin.

### Meshtastic / TAK tracker (tab Meshtastic e Canali Meshtastic)

Monitor operativo dei tag Meshtastic che arrivano al server e instradamento
**canale Meshtastic → gruppo TAK**, senza alcuna modifica a OpenTAKServer.
L'analisi completa dell'architettura (verificata sul sorgente di OTS 1.7.13 e
del plugin Meshtastic per ATAK) è in
[`docs/meshtastic-architettura.md`](../../../docs/meshtastic-architettura.md).

**Come osserva.** L'API plugin di OTS non ha hook sui CoT: il monitor consuma
una coda esclusiva legata all'exchange **`firehose`** (fanout, dichiarato da
OTS proprio «per i plugin»), quindi vede ogni CoT senza sottrarne a nessuno.
Facoltativamente osserva anche il traffico MQTT grezzo su `amq.topic`.

**Due strade, informazioni molto diverse:**

| | Path A — relay ATAK | Path B — MQTT diretto |
|---|---|---|
| Come arriva | tag → LoRa → nodo su Android → plugin Meshtastic di ATAK → *Relay to Server* | tag → LoRa → gateway → MQTT → RabbitMQ |
| Riconoscimento | `<__meshtastic/>` nel `<detail>` | `<takv platform="Meshtastic">` / `<contact endpoint="MQTT">` |
| uid e callsign del tracker | **sì** (uid stabile, non riscritto con quello dell'EUD) | sì |
| posizione, batteria, team ATAK | **sì** | sì |
| **canale Meshtastic** | **NO** — `<__meshtastic/>` è vuoto | **sì** (sta nella routing key MQTT) |
| node id, RSSI, SNR, hop | **NO** | sì |

> ⚠️ Il canale Meshtastic **non sopravvive** al relay ATAK. Il plugin non lo
> deduce mai (nemmeno dal callsign del tag): lo mostra come `UNKNOWN` e applica
> la politica di fallback scelta dall'amministratore, oppure la dichiarazione
> manuale fatta sul singolo tag.

**Live Monitor** — si aggiorna da solo (polling incrementale ogni 2 s, lo stato
vive in memoria: nessuna query per tag a ogni refresh). In alto le card
*active / known tags, RX negli ultimi 60 s, unknown channel, routing errors* e i
semafori di plugin, RabbitMQ, firehose, observer MQTT e Meshtastic nativo di OTS.
Poi la tabella dei tag (stato LIVE/RECENT/STALE, canale, gruppo OTS, ultimo
contatto, GPS, RSSI, SNR, sorgente) con filtri, e la console eventi con filtri,
pausa, pulisci e auto-scroll (cronologia limitata in memoria, nessuna tabella di
log che cresce all'infinito).

**Dettaglio tag** — anagrafica completa (solo i valori realmente disponibili:
quello che il transport non porta è marcato «non disponibile», mai inventato),
**strade di ricezione** (lo stesso tag ricevuto da più gateway resta un solo
oggetto logico), **traccia della decisione di instradamento** passo per passo
(ricevuto via → EUD sorgente e suoi gruppi → canale → mappatura o fallback →
gruppo finale → esito), **dichiarazione manuale** del canale/gruppo e
**packet inspector** con «View Raw CoT».

**Sanificazione.** Il CoT mostrato nella UI di debug passa da un filtro che
oscura ogni attributo o elemento il cui nome somigli a un segreto (`psk`,
`password`, `token`, `api_key`, `cookie`, `certificate`…): PSK dei canali
Meshtastic, credenziali MQTT e token non possono finire sullo schermo. Il CoT
**instradato** agli EUD resta invece l'originale, intatto.

**Instradamento e isolamento.** La consegna usa `basic_publish(exchange="groups",
routing_key="<gruppo>.OUT")` — esattamente il meccanismo di `cot_parser`: valgono
le normali autorizzazioni di gruppo, chi non è nel gruppo non riceve il tag.
Nessun broadcast a tutti i client.

**Limitazione nota:** il plugin può solo *aggiungere* la consegna al gruppo
mappato, non può togliere quella nativa. OTS instrada comunque il CoT rilanciato
ai gruppi dell'EUD che l'ha rilanciato (decisione presa dentro `route_cot()`, in
un altro processo, senza punti di estensione). Un tag su canale BRAVO rilanciato
da un telefono di ALPHA sarà quindi visto da BRAVO *e* da ALPHA; chi non sta in
nessuno dei due non lo vede. Per evitare la doppia consegna, quando il gruppo
mappato coincide con quello dell'EUD sorgente il plugin non ripubblica.

### Chat Meshtastic (pannello nella tab Meshtastic)

Chat dei canali Meshtastic in stile messaggistica: si sceglie il canale, si
leggono i messaggi di testo della mesh e si scrive. Codice in
[`ots_milsim_companion_plugin/chat.py`](ots_milsim_companion_plugin/chat.py).

- **Ricezione.** L'observer MQTT (`OTS_MILSIM_MESH_MQTT_OBSERVER`, deve essere
  acceso) passa ogni pacchetto dei gateway alla chat. I pacchetti sono quasi
  sempre cifrati: si decifrano con la **PSK del canale** (AES-CTR del firmware,
  nonce = id pacchetto + mittente, come fa OpenTAKServer). I `TEXT_MESSAGE_APP`
  finiscono in `msh_chat_messages`; lo stesso pacchetto sentito da più gateway
  resta un solo messaggio (chiave mittente + id). Gli altri payload decifrati
  tornano al Live Monitor, che così vede posizione e nome anche dei pacchetti
  cifrati. Le GeoChat di ATAK che OTS gira sulla mesh compaiono con «da ATAK».
- **Invio.** Il messaggio parte dal **nodo virtuale** del server
  (`OTS_MILSIM_MESH_CHAT_NODE_ID`, default `!4d494c53` «MilSim HQ»), cifrato con
  la PSK e pubblicato su `amq.topic` con la stessa routing key dei gateway
  (`<topic radice>.2.e.<canale>.<!nodo>`). Arriva in aria tramite un gateway con
  **downlink abilitato** sul canale; OTS, se il canale è fra i suoi, lo gira
  anche agli ATAK come GeoChat. Ogni 3 ore si invia anche il NODEINFO del nodo
  virtuale, così le radio mostrano il nome invece di un id. Chi ha scritto resta
  nello storico del pannello. Limite: 200 byte (le lettere accentate ne valgono 2).
- **Stato dei propri messaggi.** ✓ = pubblicato sul broker; ✓✓ = un gateway
  l'ha rivisto passare in radio (quindi è davvero in aria).
- **PSK.** Nella tab **Canali Meshtastic**, colonna «PSK (chat)» della mappatura
  (base64 come nell'app Meshtastic, `AQ==` = chiave di default). Se è vuota si
  usa quella dello stesso canale in `meshtastic_channels` di OpenTAKServer. La
  chiave non torna mai al browser. Il pannello conta i pacchetti che **non** si
  decifrano: se crescono, la PSK è sbagliata.
- **Topic radice.** Si impara dal primo pacchetto che un gateway pubblica sul
  canale (es. `msh/EU_868`) e si salva su DB; un canale mai visto usa la radice
  comune degli altri. Se non è mai arrivato niente, si imposta a mano
  (`OTS_MILSIM_MESH_CHAT_ROOT_TOPIC`, tab Canali Meshtastic).
- Storico cancellato oltre `OTS_MILSIM_MESH_CHAT_RETENTION_DAYS` (180, 0 = mai).

### Stato servizi (tab Manutenzione)

Il quadro dei servizi da cui dipende tutto il resto, senza aprire una sessione SSH.

Il plugin gira come utente `ots` dentro il processo web: **non può usare
`systemctl`**. Ma non serve — a RabbitMQ si possono fare domande migliori di
«l'unit è attiva?»:

- `queue_declare(passive=True)` sulla coda **`cot_parser`** dice quanti
  **consumer** ci sono e quanti messaggi sono in attesa. Zero consumer significa
  che nessuno sta smistando i CoT, ed è il guasto vero: una unit «active» con il
  processo figlio morto darebbe comunque zero qui.
- la stessa domanda sulla coda di un EUD dice se quel dispositivo è **davvero
  collegato**, senza `ss` da root. «Collegato» qui è un fatto, non una deduzione
  dall'ultima posizione ricevuta — a patto che il server chiuda le connessioni
  morte, cosa che fa solo il fork `novatia/OpenTAKServer` (`OTS_EUD_IDLE_TIMEOUT`, default 900 s).
- il controllo **Server OpenTAKServer** dice se è installato il fork con i fix
  (lo riconosce dalla chiave `OTS_EUD_IDLE_TIMEOUT` nella configurazione) e il
  controllo **Retention dati** giudica le chiavi `OTS_DELETE_OLD_DATA_*`.

Cosa mostra: smistamento CoT, scrittura a database (età dell'ultimo CoT),
EUD collegati, RabbitMQ, e gli osservatori del plugin (firehose e MQTT).
Sotto, la tabella dei dispositivi con chi è collegato e quanti messaggi ha in
attesa in coda.

I giudizi sono calibrati per non gridare al lupo: senza EUD collegati la
tabella `cot` è ferma per forza e non viene segnalata; una coda EUD inesistente
vuol dire «mai collegato», non «guasto»; una coda che si accumula con un
consumer attivo è un avviso, non un errore. Stanno in `health.py` come funzioni
pure e sono coperti dai test.

Per **riavviare** un servizio serve comunque il server: la pagina dice cosa non
va e con quale comando, ma non ha i privilegi per farlo. La riparazione
automatica è compito di `ots/scripts/check-services.sh` (vedi il README del
repo), che gira come root da un timer.

## Installazione

Sul server, da root (lo stesso script fa anche l'update alle versioni successive
e disinstalla i vecchi OTS-EventCalendar-Plugin / OTS-GameMode-Plugin):

```bash
git clone https://github.com/novatia/atakcivsaas.git
cd atakcivsaas/ots/scripts
chmod +x install-milsim-companion-plugin.sh
./install-milsim-companion-plugin.sh            # git pull del repo, poi installa + restart + verifica
./install-milsim-companion-plugin.sh --no-pull  # reinstalla quello che c'è nel clone, senza pull
./install-milsim-companion-plugin.sh --check    # mostra solo la versione installata
```

Equivalente manuale, come utente `ots`:

```bash
cd atakcivsaas/ots/plugins/OTS-MilSim-Companion-Plugin
sudo -u ots /home/ots/.opentakserver_venv/bin/pip uninstall --yes OTS-EventCalendar-Plugin OTS-GameMode-Plugin
sudo -u ots /home/ots/.opentakserver_venv/bin/pip install --upgrade .
sudo systemctl restart opentakserver
```

Al primo avvio il plugin crea le proprie tabelle (`ec_*` e `gm_*`) nel database di OTS,
fa il seed dei gradi di default e migra la cartella badge dal vecchio nome del plugin.

## Accesso alla UI

- Admin: web UI di OTS → **Plugins** → OTS-MilSim-Companion-Plugin.
- Tutti gli utenti loggati: `https://<server>/api/plugins/ots_milsim_companion_plugin/ui`
  (comodo da linkare nel menu o come location nginx dedicata, es. `/companion`).

### Link diretto a un evento (WhatsApp)

Ogni evento ha il bottone **📋 Copia link**, che mette negli appunti un messaggio pronto da
incollare (titolo, campo, orari) con il link diretto `…/ui#event-<id>`. Chi apre il link
arriva sulla pagina con l'evento evidenziato; se non è loggato vede l'invito al login di
OpenTAKServer (la pagina è pubblica, i dati restano protetti dalle API).

## Configurazione (`~/ots/config.yml`)

Il prefisso `OTS_EVENTCALENDAR_` è storico (il plugin nasce come calendario): le chiavi
restano invariate per compatibilità con i config esistenti.

| Chiave | Default | Descrizione |
|---|---|---|
| `OTS_EVENTCALENDAR_PLUGIN_ENABLED` | `true` | Abilita il plugin |
| `OTS_EVENTCALENDAR_POINTS_PER_PRESENCE` | `10` | Punti per presenza confermata |
| `OTS_EVENTCALENDAR_TIMEZONE` | `Europe/Rome` | Fuso orario degli orari del calendario (per il replay: i punti CoT sono in UTC) |
| `OTS_EVENTCALENDAR_GM_CALLSIGN` | `Game Master` | Firma di marker, chat e fileshare al Play |
| `OTS_EVENTCALENDAR_GM_SERVER_ADDRESS` | `""` | Hostname/IP per i download dei data package (vuoto = host della web UI) |
| `OTS_SKYFI_PLUGIN_API_KEY` | `""` | API key SkyFi (stessa chiave del vecchio OTS-SkyFi-Plugin) |
| `OTS_EVENTCALENDAR_GM_TEAM_A_ID` | `0` | Gruppo ATAK di default del Team A (id `groups` di OTS, 0 = non impostato) |
| `OTS_EVENTCALENDAR_GM_TEAM_B_ID` | `0` | Gruppo ATAK di default del Team B |
| `OTS_EVENTCALENDAR_GM_OBSERVER_TEAM_IDS` | `[]` | Gruppo ATAK osservatore broadcast di default |
| `OTS_MILSIM_TEAM_A_COLOR` | `#E53935` | Colore del Team A (replay, tab Team), dal selettore nella Mappatura Team |
| `OTS_MILSIM_TEAM_B_COLOR` | `#1E88E5` | Colore del Team B |
| `OTS_MILSIM_OBSERVERS_COLOR` | `#616161` | Colore degli osservatori |
| `OTS_MILSIM_MESH_ENABLED` | `true` | Monitor Meshtastic attivo (osserva il firehose CoT) |
| `OTS_MILSIM_MESH_MQTT_OBSERVER` | `false` | Osserva anche il traffico MQTT grezzo: unica strada da cui arrivano canale, node id, RSSI/SNR |
| `OTS_MILSIM_MESH_LIVE_SECONDS` | `60` | Sotto questa età il tag è LIVE |
| `OTS_MILSIM_MESH_RECENT_SECONDS` | `300` | Sotto questa età è RECENT, oltre STALE |
| `OTS_MILSIM_MESH_GPS_STALE_SECONDS` | `120` | Oltre questa età la posizione è «stale» |
| `OTS_MILSIM_MESH_FALLBACK_POLICY` | `source_eud_group` | Canale non determinabile: `source_eud_group`, `default_group`, `meshtastic_group`, `ignore` |
| `OTS_MILSIM_MESH_DEFAULT_GROUP_ID` | `0` | Gruppo per la politica `default_group` (id `groups` di OTS) |
| `OTS_MILSIM_MESH_CHAT_NODE_ID` | `!4d494c53` | Nodo virtuale che firma i messaggi della chat (diverso da ogni radio vera) |
| `OTS_MILSIM_MESH_CHAT_LONG_NAME` | `MilSim HQ` | Nome del nodo virtuale (NODEINFO) |
| `OTS_MILSIM_MESH_CHAT_SHORT_NAME` | `HQ` | Sigla del nodo virtuale (1-4 caratteri) |
| `OTS_MILSIM_MESH_CHAT_ROOT_TOPIC` | `""` | Topic radice MQTT, es. `msh/EU_868` (vuoto = imparato dai gateway) |
| `OTS_MILSIM_MESH_CHAT_HOP_LIMIT` | `3` | Hop limit dei messaggi inviati (0-7) |
| `OTS_MILSIM_MESH_CHAT_RETENTION_DAYS` | `180` | Giorni di storico chat (0 = mai cancellare) |
| `OTS_MILSIM_DP_FIX_STALE_YEARS` | `5` | Anni di validità scritti dalla riparazione dei data package (1–50) |

## API (prefisso `/api/plugins/ots_milsim_companion_plugin`)

| Metodo e rotta | Ruolo | Descrizione |
|---|---|---|
| `GET /me` | utente | Profilo: punti, grado, ruoli |
| `GET /events` · `POST /events` | admin | Lista eventi (con propria RSVP e conteggi) · creazione |
| `PUT/DELETE /events/<id>` | admin | Modifica / eliminazione evento |
| `POST /events/<id>/rsvp` | utente | `{"status": "present\|absent\|maybe\|not_configured"}` |
| `GET/POST /events/<id>/attendance` | admin | Elenco presenze · conferma `{"player_id", "confirmed"}` |
| `GET /events/<id>/replay` | admin | Tracce GPS di EUD e tag Meshtastic nella finestra dell'evento, con squadra (`?step=N` = max un punto ogni N s per traccia, default 5; `?format=kml` = file KML con tutte le posizioni) |
| `GET /fields` · `POST/PUT/DELETE /fields…` | utente · admin | Anagrafica campi da gioco |
| `POST /import/ics` | admin | `{"url": "…", "default_field_id": n}` o file `.ics` |
| `POST /import/csv` | admin | multipart `file` + `default_field_id` |
| `GET /ranks` · `POST/PUT/DELETE /ranks…` | utente · admin | Gradi |
| `POST /ranks/<id>/badge` | admin | Upload immagine badge (multipart `file`) |
| `GET /badges/<file>` | utente | Immagine badge |
| `GET /leaderboard` | utente | Classifica con grado risolto |
| `POST /players/<id>/rank` | admin | Override manuale del grado (`rank_id` o `null`) |
| `POST /players/<id>/score` | admin | Correzione manuale del punteggio |
| `GET /modes` | admin | Anagrafica modalità/marker/aree |
| `GET/POST /templates` · `PUT/DELETE /templates/<id>` | admin | CRUD template di missione |
| `POST /templates/<id>/duplicate` | admin | Copia di un template |
| `GET /datapackages` | admin | Data package OTS disponibili |
| `GET /datapackages/status` | admin | Tutti i data package con lo stato delle entità CoT (scadute, in scadenza, BOM/PI, errori) |
| `GET /datapackages/<hash>/download` | admin | Download dello zip dal browser |
| `POST /datapackages/<hash>/repair/preview` | admin | Anteprima prima/dopo della riparazione `{"years", "mode": "expired\|all"}` |
| `POST /datapackages/<hash>/repair` | admin | Crea la copia riparata `_vN` (l'originale resta) |
| `POST /datapackages/<hash>/files` | admin | Multipart `files` (multiplo): nuova versione `_vN` con i file aggiunti |
| `POST /datapackages` | admin | Multipart `name` + `files`: nuovo data package con i soli file caricati |
| `PATCH /datapackages/<hash>` | admin | `{"filename"}`: rinomina sul server e nel manifest (stesso uid, hash nuovo propagato a missioni e template) |
| `DELETE /datapackages/<hash>` | admin | Elimina riga e file; 409 se usato da missioni o template |
| `GET /groups` | admin | Gruppi ATAK di OTS con utenti ed EUD (sola lettura) |
| `POST /templates/<id>/play` | admin | Prepara la missione (stato *pronta*) e pusha ai destinatari; body opzionale `{"team_a_id", "team_b_id", "observer_team_ids"}` (id della tabella groups di OTS) |
| `GET /matches` | admin | Partite (pronte, in corso e storico) |
| `POST /matches/<id>/start` | admin | 🚦 Luce verde: annuncio + timer del server (chiusura automatica) |
| `POST /matches/<id>/invite` | admin | 🎯 Invita gli EUD dei team alla missione Data Sync della partita |
| `POST /matches/<id>/event` | admin | Evento arbitro (`{"event": "bomb_planted\|bomb_defused\|bomb_exploded"}`) |
| `POST /matches/<id>/republish` | admin | Ripubblica marker/aree (stessi UID) |
| `POST /matches/<id>/end` | admin | Termina/annulla manualmente: cancella i marker dagli EUD |
| `DELETE /matches/<id>` | admin | Elimina una sessione terminata dallo storico (replay compreso) |
| `GET /matches/<id>/replay` | admin | Tracce GPS nella finestra `started_at → ended_at` (`?step=N`, `?format=kml`) |
| `GET /orders` · `GET /orders/<uid>` | admin | Ordini SkyFi (paginati, `?search=`) · dettaglio |
| `GET /orders/<uid>/image` | admin | Anteprima ordine (data-URI, via proxy) |
| `GET /orders/<uid>/download/<tipo>` | admin | Proxy del deliverable (image/payload/cog/view-ready) |
| `POST /orders/<uid>/data_package` | admin | Data package ATAK con i tile WMTS dell'ordine |
| `POST /orders/<uid>/offline_map` | admin | `{"max_zoom": "native"\|10-22, "source": "cog"\|"view-ready", "format": "png"\|"jpeg95"\|"jpeg85"\|"geotiff", "product": "visible"\|"vegetation", "scale": "relativa"\|"assoluta"}`: avvia la mappa offline HD (202) |
| `GET /orders/offline_maps` | admin | Stato dei job mappa offline + comandi GDAL mancanti |
| `POST /orders/<uid>/mission` | admin | `{"mission", "deliverable_type"}`: asset nella missione Data Sync |
| `GET /missions` · `GET /missions/<nome>/contents` | admin | Missioni Data Sync · contenuti condivisi |
| `GET /missions/<nome>/contents/<hash>/download` · `/preview` | admin | Download / anteprima immagine di un contenuto |
| `DELETE /missions/<nome>/contents/<hash>` | admin | Rimuove il contenuto dalla missione (notifica EUD) |
| `GET /pcn/status` | admin | Semaforo WMS PCN (una GetMap di prova per servizio) |
| `GET /maintenance/health` | admin | Stato dei servizi critici: coda cot_parser, flusso CoT, EUD davvero collegati |
| `POST /groups/<id>/members` | admin | Aggiunge un utente (e tutti i suoi EUD) al gruppo, direzioni IN+OUT, con bind immediato delle code |
| `DELETE /groups/<id>/members/<user_id>` | admin | Toglie l'utente dal gruppo e sbinda le code |
| `GET /meshtastic/state?since=<seq>` | admin | Snapshot del monitor (card, semafori, tag) + delta del log eventi |
| `GET /meshtastic/tags/<key>` | admin | Dettaglio tag: anagrafica, strade di ricezione, traccia di routing, pacchetti recenti |
| `POST /meshtastic/tags/<key>` | admin | Dichiarazione manuale di canale/gruppo per quel tag |
| `DELETE /meshtastic/tags/<key>` | admin | Dimentica il tag (elenco conosciuti + dichiarazioni manuali) |
| `GET /meshtastic/assignable-tags` | admin | Tag conosciuti con canale effettivo, se il canale è mappato e a chi sono assegnati (tab Team) |
| `POST /meshtastic/tag-owner` | admin | Assegna `{tag_key, user_id}` un tag a un utente OTS, `user_id: null` lo libera |
| `GET/POST /meshtastic/mappings` · `PUT/DELETE /meshtastic/mappings/<id>` | admin | Mappature canale → gruppo TAK |
| `POST /meshtastic/events/clear` | admin | Svuota la console eventi |
| `GET /meshtastic/chat/channels` | admin | Canali della chat: sorgente PSK, topic, se si può scrivere, pacchetti decifrati/falliti |
| `GET /meshtastic/chat?channel=&after_id=` | admin | Messaggi del canale (con `after_id` solo i nuovi) |
| `POST /meshtastic/chat` | admin | Invia `{channel, text}` dal nodo virtuale |

I badge caricati vengono salvati in
`~/ots/plugins/ots_milsim_companion_plugin/badges/` (inclusi nel backup di `update-ots.sh`).

## Test

```bash
cd ots/plugins/OTS-MilSim-Companion-Plugin
python -m pytest tests -q
```

I test dell'integrazione Meshtastic girano senza OpenTAKServer installato
(`tests/conftest.py` sostituisce `pika`, `flask` e `opentakserver.extensions`
con stub e l'accesso al DB con monkeypatch) e coprono: rilevamento del tag e
identità stabile, posizione, mappatura esplicita del canale, canali multipli
senza incroci, canale sconosciuto con tutte le politiche di fallback, relay
ATAK (identità del tracker distinta da quella dell'EUD), ricezione duplicata da
più gateway, invecchiamento LIVE→RECENT→STALE, isolamento fra gruppi e
sanificazione dei payload di debug.

`tests/test_datapackage.py` usa un data package reale di WinTAK
(`tests/fixtures/TacticalScoutCodogno.zip`) con "adesso" iniettato: conteggio
delle scadute, riparazione (BOM e `<?visible?>` tolti, uid e resto dei byte
invariati, manifest con name/uid nuovi, round-trip parsabile), file non CoT
copiati identici, zip malformati, zip-slip e limiti di dimensione.

`tests/test_offline_map.py` copre scelta del sorgente, livelli di zoom,
argomenti GDAL (bande, stretch 16→8 bit, alfa, nodata), avanzamento e errori
dei comandi, manifest e zip. Se sono installati i comandi GDAL e la libreria
Python `osgeo`, converte anche due GeoTIFF sintetici (UInt16 RGB+NIR con nodata,
Byte RGBA) e controlla nel GeoPackage zoom massimo, risoluzione esatta,
tile JPEG, bordi trasparenti e stretch; altrimenti quei test vengono saltati.

## Changelog

- **3.40.0** — replay evento e partita: bottone **⬇ Esporta KML** con tutte le posizioni GPS registrate
  (`?format=kml`, `kml.py`): percorso e posizioni con orario per ogni operatore, squadre e colori del player.
- **3.39.1** — strumenti diagnostici: un telefono conta come nodo LoRa (raggio, bolla, rete stimata) solo se una
  radio ce l'aveva di sicuro, cioè se ha rilanciato tag al server o ha una radio abbinata; un telefono con ATAK e
  basta non parla LoRa. Nel pannello: riga «Radio LoRa» per i telefoni e, per un tag non riconosciuto come radio
  di nessuno, il telefono candidato con i suoi numeri e la soglia che non passa (`pairing_candidate`).
- **3.39.0** — strumenti diagnostici del replay: **rete stimata**. In ogni istante una linea fra ogni coppia
  di nodi LoRa attivi (tag e telefoni con un dato negli ultimi 2 minuti, più il QG) che secondo il modello si
  sentivano: perdita lungo la linea (due raggi + vegetazione attraversata) entro il budget del preset; verde con
  margine di almeno 6 dB, gialla al limite, margine nel tooltip. Nel pannello dettagli la riga «Rete stimata»
  dice se l'operatore arrivava direttamente a un telefono che rilanciava al server, in quanti salti e tramite
  chi, o se era isolato (con avviso oltre i 3 salti di default di Meshtastic). È una stima: i dati del relay
  ATAK non dicono il percorso vero dei pacchetti.
- **3.38.4** — replay: altitudine e dati della diagnostica restavano fermi su «avvio» anche a scarico finito.
  Il contrassegno del replay veniva incrementato dopo aver avviato i caricamenti in background, che al secondo
  controllo si credevano di un replay vecchio e smettevano di aggiornarsi. Ora è preso all'apertura del replay.
- **3.38.3** — dati satellitari e terreno: tolto `GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR` (e
  `CPL_VSIL_CURL_ALLOWED_EXTENSIONS`) da gdalwarp. Vale anche per i file locali: con l'uscita ENVI (dati + `.hdr`)
  gdalwarp creava il file e usciva con codice 1 senza messaggio. Diagnosticato col log della 3.38.2: la lettura via
  rete andava (HTTP 206), lo stesso comando senza quelle opzioni da shell funzionava.
- **3.38.2** — dati satellitari e terreno: quando `gdalwarp` fallisce senza messaggio (visto sul server: codice 1,
  nessun output, mentre `gdalinfo` sullo stesso URL da shell funziona) il log riporta in automatico lo stesso
  comando rilanciato con `--debug on` catturando stdout/stderr, le variabili d'ambiente GDAL/PROJ del processo
  OTS, `gdalinfo` e `projinfo EPSG:4326` e una GET diretta all'URL. Tolto `-q` da gdalwarp.
- **3.38.1** — tab Manutenzione: **log dati satellitari e terreno** (stato di ogni scarico, errore completo
  col comando GDAL e il suo output, ↻ Riprova) e **autotest dal server** (comandi e versione di GDAL, formati,
  raggiungibilità dei quattro host, lettura vera di una finestra del DEM via /vsicurl). Nel pannello dettagli
  del replay gli errori lunghi vanno a capo invece di uscire dal bordo.
- **3.38.0** — pannello dettagli del replay: **altitudine e dislivello**. Le quote vengono dal modello del
  terreno Copernicus DEM GLO-30 (30 m, pubblico su AWS, scaricato in background una volta per zona) nella
  posizione di ogni punto, non dal GPS: la quota GPS è rumorosa e i tag rilanciati da ATAK non la
  trasmettono. Il DEM è un modello di superficie: l'altezza delle chiome al margine dei boschi viene
  misurata zona per zona e tolta se supera 3 m (sul campo del 2026-10-11 è 0-1 m: il DEM segue già il
  terreno). Grafico dell'altitudine, quota min-max, dislivello misurato (soglia di isteresi 2 m) e, con le
  interruzioni, dislivello stimato dalla pendenza media locale per la distanza stimata, mai sotto la
  differenza di quota fra il punto prima e quello dopo (minimo certo).
- **3.37.0** — **strumenti diagnostici del replay** (spenti di default, tab Manutenzione): raggio radio
  teorico in campo aperto per preset LoRa (link budget di Meshtastic, modello a due raggi con antenne a
  1,5 m), **bolla** di portata che toglie l'attenuazione della vegetazione attraversata (Weissberger;
  densità da ESA WorldCover × NDVI Sentinel-2) e layer **Sentinel-2** a colori veri. La scena è quella
  del giorno della giocata o la più vicina prima o dopo, entro 20 giorni (configurabile), scartando quelle
  coperte sulla zona; i dati si scaricano dai bucket pubblici AWS (nessun account) una volta per zona e
  data. Parametri configurabili: preset, potenza, antenna, perdita del corpo, margine, altezza. **Quartier
  generale** sulla mappa: dalla posizione fissa trasmessa dal gateway meshtasticd (node id) o scritta a
  mano, con la sua bolla all'altezza dell'antenna. Sentinel-3 escluso: pixel da 300 m.
- **3.36.0** — pannello dettagli del replay: riga **Stima totale** dei km quando ci sono interruzioni.
  Per ogni interruzione (oltre 2 min senza dati): velocità media effettiva, soste comprese, nei 15 minuti
  prima e dopo, moltiplicata per la durata; mai meno della linea d'aria fra il punto prima e quello dopo
  (percorsa per forza); senza dati attorno, media effettiva della sessione. Mostra anche il «minimo certo»
  (misurato + linee d'aria) per far vedere quanto pesa la stima.
- **3.35.0** — replay: **pannello dettagli** accanto alla mappa (sotto, su schermi stretti). Si apre
  cliccando un operatore sulla mappa o il suo nome in legenda: utente, squadra, node id, da chi è stato
  ricevuto (telefoni che l'hanno rilanciato / gateway MQTT, in percentuale), posizione, velocità, direzione e
  batteria all'istante del player, riepilogo della sessione (percorso, interruzioni, consumo %/h) e grafici
  di batteria e velocità con la linea del momento; passando il mouse si leggono ora e valori, cliccando il
  player salta a quell'istante. **Radio abbinata**: un tag rilanciato per almeno l'80% da un telefono e
  entro 30 m da lui nell'80% dei campioni (minimo 10) è la radio Bluetooth di quel telefono: la sua traccia è
  nascosta (si può rimostrare), in legenda compare accanto al telefono (🔗) e il grafico della batteria del
  telefono mostra anche quella della radio. Il pannello dice sempre perché li ha abbinati. Punti del replay
  ora `[t, lat, lon, speed, direzione, batteria]`.
- **3.34.0** — replay: **orologio di gioco** in alto a destra sulla mappa, con l'ora grande, il tempo
  trascorso dall'inizio (`T+hh:mm:ss`, dall'inizio evento o dalla luce verde della partita), stato ▶/⏸ e
  velocità. L'ora è nel fuso del calendario (`OTS_EVENTCALENDAR_TIMEZONE`), non in quello del PC da cui si
  guarda; vale anche per l'orologio piccolo nella barra.
- **3.33.0** — editor delle modalità di gioco: le **aree in cui conta la presenza** (area valida ordigni,
  area punto di dominio) devono contenere un **cerchio di almeno 20 m di raggio**. Il GPS dei tag
  Meshtastic sbaglia di 3-5 m in campo aperto e 5-10 m nel bosco, e tra un invio e l'altro chi cammina
  si sposta di 15-20 m: sotto questa misura un giocatore risulterebbe dentro o fuori a caso. Si misura il
  raggio interno (polylabel), non la superficie, così un'area lunga e stretta non passa. L'editor non
  chiude un'area troppo piccola e il popup ne mostra il raggio; il server rifiuta il salvataggio e il Play
  (anche per i template salvati prima). Il perimetro del campo non ha minimo.
- **3.32.0** — replay: appena un operatore (EUD o tag) si muove il suo simbolo diventa un **triangolo
  orientato verso la direzione di marcia**. La direzione è calcolata dal server per ogni punto: vale il `course`
  del GPS solo sopra 0,7 m/s (da fermo è rumore; `course` esattamente 0 è il «non disponibile» di OTS),
  altrimenti lo spostamento quando supera 8 m dall'ultimo punto affidabile; se nessuna delle due è
  affidabile resta l'ultima direzione buona. Dopo un buco di oltre 2 minuti la misura riparte da capo.
  È la direzione in cui si cammina, non dove si guarda: i tag non hanno bussola. Punti del replay ora
  `[t, lat, lon, speed, direzione]`.
- **3.31.0** — **colori delle squadre** configurabili: un selettore accanto a Team A, Team B e osservatori
  nella Mappatura Team (tab Team). Valgono per le tracce e la legenda del replay e per le etichette TEAM A/B
  nella tab Team (testo chiaro o scuro in base al colore). Il replay li legge da `config.yml`, così un
  cambio vale subito anche negli altri processi di OTS. I marker di spawn su ATAK restano rosso/blu: sono
  simboli di affiliazione, non colori liberi.
- **3.30.0** — tab Eventi: **casella di ricerca** sopra la lista. Filtra mentre scrivi su titolo,
  descrizione, sede, indirizzo e data (es. `06/12`), senza distinguere maiuscole e accenti; con più parole
  devono esserci tutte. Durante la ricerca sono compresi anche gli eventi passati.
- **3.29.0** — **storico delle squadre**: nuova tabella `ms_membership_history` con gli intervalli di
  validità di appartenenza utente→gruppo, proprietario di ogni tag Meshtastic e mappatura Team A/B/
  osservatori. Il replay colora ogni traccia con la squadra del momento invece di quella attuale
  (prevale la squadra in cui il giocatore è stato più a lungo nella finestra). Allineamento ogni 30 s nel
  loop del motore partite e immediato dopo cambio squadra, assegnazione tag e salvataggio mappatura dal
  plugin; la mappatura è letta da `config.yml`, perché `app.config` è aggiornato solo nel processo che
  ha ricevuto il salvataggio.
- **3.28.1** — storico partite: i nomi di Team A/B/osservatori venivano cercati nella tabella `teams` di OTS
  (i colori ATAK) invece che nei gruppi ATAK in cui la partita li salva, quindi uscivano sbagliati o
  vuoti e una partita a squadre poteva comparire come «📢 broadcast a tutti gli EUD».
- **3.28.0** — replay evento e partita: compaiono anche i **tag LoRa Meshtastic**, con l'etichetta del
  tag, e tutte le tracce sono colorate per squadra (legenda raggruppata per squadra). Prima il replay
  raggruppava i punti per mittente (`points.device_uid`): un tag rilanciato da un ATAK finiva nella
  traccia del telefono (che «saltava» sul tag), e così anche i marker piazzati dal telefono. Ora
  `replay.py` attribuisce ogni punto a chi descrive: PLI dell'EUD, tag (msh_tags, righe `euds`
  Meshtastic, CoT con `<__meshtastic/>`), mentre i marker vengono scartati.
- **3.27.1** — tab Team: il menu «📡 assegna tag LoRa» è sempre visibile e propone tutti i tag liberi
  (prima quelli dei canali mappati, poi gli altri). Nella 3.27.0 spariva dopo ogni riavvio di OTS: il canale
  di un tag si impara dal feed MQTT e finché il tag non ritrasmette non risultava su un canale mappato.
- **3.27.0** — tab Team: sotto ogni utente si può assegnare un **tag LoRa Meshtastic** fra quelli visti
  sui canali mappati (tab Canali Meshtastic), e liberarlo con ✕. Il tag segue la squadra dell'utente come
  un suo EUD ATAK: la posizione va ai gruppi IN dell'utente (stessa regola di `route_cot` di OTS), con
  precedenza sulla mappatura del canale; vince solo il gruppo forzato a mano sul tag. Se l'utente non è in
  nessun gruppo si torna alla mappatura del canale. Assegnazione in `msh_tags.owner_user_id` (migrazione
  automatica) e copiata su `euds.user_id` della riga che OTS crea per il nodo dal feed MQTT: OTS la
  azzera a ogni NODEINFO (`insert_or_update_eud` fa UPDATE con `user_id: None`), quindi il plugin la
  riallinea al massimo ogni 30 s per tag. I nodi Meshtastic non vengono legati alle code dei gruppi né
  ricevono marker/inviti di partita (non hanno coda).
- **3.26.1** — tab Giocatori: il bottone «💶 Segna pagata» nella colonna della quota dell'anno
  apre la stessa finestra della tab Quote (importo, data, metodo); «✅ Pagata» la riapre per correggere.
- **3.26.0** — Presenze: la colonna «Dichiarazione» è un menu (Non configurato / Presente /
  Non presente / In dubbio) con cui l'admin registra la risposta di chi non usa l'app (WhatsApp,
  a voce). Rotta `POST /events/<id>/attendance/rsvp` (solo admin); la conferma sul campo e i
  punti restano separati.
- **3.25.0** — **tessere, quote associative ed eventi a pagamento**. Giocatori: nuovo campo
  «numero di tessera» (univoco, anche nell'import CSV con la colonna `tessera`) e stato della quota
  dell'anno in corso. Nuova tab **Quote**: per ogni anno, chi ha pagato e chi no, importo, data e
  metodo del pagamento, totale incassato e atteso; quota di default `OTS_MILSIM_ANNUAL_FEE` (50 €),
  modificabile dalla tab. Eventi: spunta «💶 A pagamento» con la quota di partecipazione (es. 20 €);
  in Presenze compare la colonna «Quota pagata» per giocatori e ospiti, con il totale incassato, e
  il giocatore vede sulla card se la sua quota risulta pagata. Migrazione automatica delle colonne
  (`ec_players.membership_number`, `ec_events.paid/fee`, `ec_attendances.fee_paid*`,
  `ec_event_guests.fee_paid*`) e nuova tabella `ec_membership_payments`.
- **3.24.0** — tab Giocatori: bottone **✏️ Modifica** (anche sui disattivati) che apre una
  finestra con nome, cognome, callsign, account OTS, note e stato attivo; il backend normalizza i
  campi e rifiuta un giocatore senza nome/cognome né callsign. Tab Presenze: il menu mostra solo
  gli eventi di oggi e futuri e preseleziona quello in corso/di oggi o il prossimo; gli eventi
  passati si vedono con la spunta «Mostra eventi passati».
- **3.23.1** — chat: il topic radice MQTT imparato dai gateway si salva su DB
  (`msh_chat_roots`) e sopravvive ai riavvii; un canale mai visto usa la radice
  comune degli altri canali. Prima, dopo ogni riavvio l'invio restava bloccato
  («topic MQTT non ancora visto») finché un gateway non trasmetteva.
- **3.23.0** — **chat Meshtastic** nella tab Meshtastic: scelta del canale,
  messaggi della mesh decifrati con la PSK del canale, invio dal nodo virtuale
  «MilSim HQ» con stato ✓/✓✓, storico su `msh_chat_messages`. PSK per canale
  nella tab Canali Meshtastic (fallback su quella di OpenTAKServer) e impostazioni
  del nodo virtuale. Il Live Monitor ora legge anche i pacchetti cifrati dei
  canali con PSK (posizione, nome, batteria).
- **3.22.2** — **sicurezza**: 82 rotte su 94 avevano `@roles_accepted` /
  `@auth_required` SOPRA `@blueprint.route`, quindi Flask registrava la funzione
  senza controllo e rispondevano a chiunque senza login (compresi `/config` con la
  chiave SkyFi, le partite, i giocatori, i canali Meshtastic). Decoratori spostati
  sotto la route; `tests/test_route_auth.py` fallisce se l'ordine torna sbagliato.
- **3.22.1** — testi della tab Manutenzione e del README: non citano più il
  branch `n3` (sul master upstream non rilasciato, ritirato) ma il fork in
  generale; in produzione il backend viene da `n3-1.7.13`.
- **3.22.0** — tab Manutenzione allineata al server OTS del fork
  `novatia/OpenTAKServer` (branch `n3`, issue #1–#6 del fork): nuovi controlli
  **Server OpenTAKServer** (fork installato? timeout di inattività attivo?) e
  **Retention dati** (`delete_old_data`: a 0 è un ERRORE sull'upstream, che
  cancella tutto, e «conserva tutto» sul fork; sotto 30 giorni avviso perché i
  replay spariscono). Il «collegato» degli EUD è di nuovo un fatto: il server
  chiude da solo le connessioni mute.
- **3.21.0** — mappa offline HD: prodotto **Stato della vegetazione** (NDVI
  dalla banda infrarossa del COG, scala relativa o assoluta) come GeoTIFF in un
  data package, con la legenda PNG nel pacchetto. `gdaldem` fra i comandi
  richiesti; lo script di install aggiunge `fonts-dejavu-core`.
- **3.20.1** — mappa offline HD: GeoTIFF COG formato di default (verificato su
  ATAK-CIV: dettaglio pieno, circa un terzo del COG di SkyFi).
- **3.20.0** — mappa offline HD: formato **GeoTIFF COG senza perdita** (niente
  tile, ATAK lo apre come immagine nativa), perché ATAK-CIV mostrava il
  GeoPackage PNG allo zoom 17 pur avendo lo zoom 20 completo.
- **3.19.1** — mappa offline HD: il GeoPackage nel pacchetto porta il nome
  unico del pacchetto. Con due pacchetti dello stesso ordine il file aveva lo
  stesso nome di quello già installato e in uso su ATAK: l'import falliva e
  ATAK riscaricava in loop (il download da 299 MB arrivava sempre intero).
- **3.19.0** — mappa offline HD: sorgente di default il **COG** (originale
  senza perdita) invece del view-ready già JPEG, tile **PNG senza perdita** di
  default (JPEG 95/85 a scelta), pixel copiati identici (`near`) quando il
  sorgente è già sulla griglia di ATAK come i deliverable SkyFi; la card
  mostra cm/pixel a terra, sorgente e formato.
- **3.18.1** — la rinomina cambia anche il `name` del manifest dentro lo zip
  (quello che ATAK mostra da installato), con lo stesso uid; il nuovo hash
  viene propagato a contenuti delle missioni e template.
- **3.18.0** — tab Data Package: **✏️ Rinomina** (nome sul server e nei
  contenuti delle missioni; zip e hash invariati).
- **3.17.0** — tab Data Package: **📎 Aggiungi file** (PDF, immagini,
  documenti) a un pacchetto, in una nuova versione `_vN` accanto
  all'originale, e **➕ Nuovo data package** da zero con i file caricati.
- **3.16.1** — mappa offline HD: dentro OTS (eventlet/gevent) il pipe dei
  comandi GDAL è non bloccante e la lettura dell'avanzamento falliva con
  «[Errno 11] Resource temporarily unavailable»; ora si riprova dopo una pausa.
  Il timeout dei comandi vale anche durante la lettura dell'output.
- **3.16.0** — tab SkyFi: **🛰 Mappa offline HD**, data package con il
  GeoPackage dell'immagine originale convertita da GDAL (risoluzione piena,
  senza rete), job in background con avanzamento. La tab Data Package analizza
  anche pacchetti oltre i 100 MB (legge solo indice e XML); la riparazione
  resta limitata. Nuova dipendenza di sistema `gdal-bin`.
- **3.15.0** — tab **Data Package**: stato delle entità CoT di ogni pacchetto
  (scadute, in scadenza, BOM/PI, errori), riparazione in una copia `_vN` con
  anteprima prima/dopo, download ed eliminazione dell'originale. Nuova chiave
  `OTS_MILSIM_DP_FIX_STALE_YEARS`.

## Roadmap

- **Orchestratore in campo** (Raspberry + LoRaWAN): le partite sono già
  interrogabili via API (`GET /matches`), un dispositivo in campo potrà
  leggere lo stato della partita e comparire come marker/entità attiva sulla
  mappa (es. l'ordigno stesso che trasmette il proprio stato).
- **Cattura dei punti di dominio**: registrare quale squadra controlla ogni
  punto (dall'orchestratore in campo o manualmente dal Game Master) e
  aggiornarne il colore sugli EUD.
- Punteggi di fine partita agganciati all'anagrafica giocatori.
- **Canale Meshtastic nel relay ATAK**: proporre al plugin Meshtastic per ATAK
  di valorizzare `<__meshtastic channel="…" channel_name="…" node_id="…"/>`
  invece dell'elemento vuoto di oggi. Il parser del monitor legge già quegli
  attributi: il giorno che arrivassero, il routing per canale funzionerebbe
  anche via relay senza dichiarazioni manuali.

## Esempio CSV

Vedi [`examples/eventi-esempio.csv`](examples/eventi-esempio.csv).

## Licenza

GPL-3.0-or-later (requisito per i plugin OpenTAKServer distribuiti pubblicamente).
