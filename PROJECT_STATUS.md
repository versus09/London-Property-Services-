# London Property Services — registro operativo centrale

> Scopo: mantenere la continuità del progetto tra conversazioni e sessioni. Questo file è il punto di ripartenza operativo: prima di assegnare attività, consultarlo e confrontarlo con lo stato reale dei servizi.
>
> **Regola obbligatoria:** non chiedere all'utente di ripetere un'attività già verificata. Non trasformare un'attività discussa in un'attività completata. Non dichiarare completato ciò che non è stato testato. Aggiornare questo registro dopo ogni modifica o verifica significativa.

Ultimo aggiornamento: **24 dicembre 2026**  
Repository: [versus09/London-Property-Services-](https://github.com/versus09/London-Property-Services-)  
Branch di questo registro: `security/hubspot-intake-hardening`

## 1. Obiettivo e decisioni di progetto

- Attività: London Property Services, servizi professionali a Londra.
- Modello commerciale: **Contractor → Subcontractor → Margin**.
- **Nessun dipendente**: utilizzare subappaltatori.
- Priorità commerciale: acquisizione diretta di clienti, in particolare estate agencies, property managers, facility management, hotel, uffici, aziende, negozi e privati.
- L'utente contatta personalmente i potenziali clienti; automazioni e CRM sono strumenti di supporto.
- Servizi considerati: manutenzione, montaggio, pittura/decorazione, giardinaggio e pulizie professionali.
- Non acquistare Claude/Claude Code salvo nuova richiesta esplicita.
- Non modificare sito pubblico, branch di produzione, CRM o configurazioni live senza autorizzazione esplicita e specifica.

## 2. Architettura e risorse

| Componente | Identificativo / URL | Stato noto |
|---|---|---|
| Sito pubblico Render | https://london-property-services.onrender.com | Static site, branch `main` |
| Backend intake Render | https://lps-hubspot-intake.onrender.com | Web service `lps-hubspot-intake`, root `backend` |
| Repository GitHub | `versus09/London-Property-Services-` | Branch di produzione sito: `main` |
| Branch backend collegato a Render | `integration/hubspot-intake` | Configurazione verificata il 24/12/2026 |
| Branch tecnico di hardening | `security/hubspot-intake-hardening` | Esiste; non è collegato al servizio Render |
| Pull request | https://github.com/versus09/London-Property-Services-/pull/1 | Aperta, **draft**, non merged |

Dettagli backend Render verificati:
- Service ID: `srv-dcm48o6gekts738bnj30`.
- Branch: `integration/hubspot-intake`.
- Auto deploy: attivo.
- Root directory: `backend`.
- Build: `pip install -r requirements.txt`.
- Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`.
- Health check: `/healthz`.
- Una sola istanza; non aumentare il numero di istanze finché il rate limit/lock non usa uno store condiviso.

## 3. Stato verificato — 24 dicembre 2026

### GitHub / codice / test

- PR #1: `[DRAFT] Harden HubSpot intake with Turnstile`.
- Head branch: `security/hubspot-intake-hardening`.
- Base branch: `integration/hubspot-intake`.
- PR aperta in draft; non unita.
- Ultimo run GitHub Actions verificato: run **#8**, ID `51659537641`, conclusione `success`.
- Job `backend-tests`: completato con successo.
- Step verificati: `Check browser JavaScript syntax` e `Run backend unit tests`, entrambi success.
- Questo attesta i test automatici CI, **non** un test end-to-end nel browser né una verifica reale di creazione/associazione record in HubSpot.

File toccati nel lavoro di hardening (secondo il checkpoint tecnico):
- `backend/app.py`
- `contact.js`
- `backend/tests/test_security.py`
- `backend/README.md`
- `.github/workflows/backend-security-tests.yml`

### Render / variabili d'ambiente

Controllo eseguito direttamente sul servizio Render `srv-dcm48o6gekts738bnj30` il 24/12/2026:
- Variabili presenti: `HUBSPOT_SERVICE_KEY`.
- `TURNSTILE_SITE_KEY`: **assente**.
- `TURNSTILE_SECRET_KEY`: **assente**.
- Il servizio è ancora sul branch `integration/hubspot-intake`.
- Ultimo deploy live verificato: `dep-dcm52i3rjlhs73a4vcmg`, commit `7dd338b85d2efff9630fa8d514edf818d6bc2369`, branch `integration/hubspot-intake`.
- Nessuna evidenza che il branch tecnico sia stato deployato su Render.
- I valori delle variabili non sono leggibili tramite il connettore; il controllo verifica solo i nomi.

### Turnstile / HubSpot

- Widget Cloudflare Turnstile creato dall'utente; hostname previsto: `london-property-services.onrender.com`; modalità Managed.
- La chiave segreta non deve essere richiesta in chat, inserita nel repository, nel browser o in GitHub. Deve restare in una variabile segreta di Render.
- La chiave pubblica site key è destinata al browser, ma la sua presenza/configurazione effettiva nel servizio live non è verificata.
- **Limite di sicurezza noto:** l'attuale integrazione Turnstile del branch tecnico verifica il token dopo l'evento di successo del modulo HubSpot. Quindi protegge la successiva operazione backend/Deal, ma non impedisce da sola che HubSpot crei o aggiorni prima il Contact.
- Prima del rollout serve attivare e verificare anche la protezione antispam nativa HubSpot, oppure riprogettare il flusso in modo che il controllo avvenga prima della creazione del Contact.
- Rate limit e lock attuali sono in memoria e per singola istanza; mantenere una sola istanza fino a introduzione di storage condiviso/controllo atomico.

## 4. Registro attività e prove

| Data | Attività | Stato | Evidenza / nota |
|---|---|---|---|
| 23/12/2026 | Backend intake e collegamento HubSpot su branch di integrazione | Verificato come deployato | Deploy Render live del commit `7dd338b...` |
| 24/12/2026 | Branch tecnico di hardening Turnstile | Verificato come esistente | `security/hubspot-intake-hardening` |
| 24/12/2026 | PR di hardening | Verificato | PR #1 aperta, draft, non merged |
| 24/12/2026 | Test CI backend e sintassi JavaScript | Verificato | GitHub Actions run #8, success |
| 24/12/2026 | Variabili Turnstile su Render backend | Non configurate al controllo | Mancano entrambi i nomi variabile |
| 24/12/2026 | Deploy del branch di hardening su Render | Non eseguito | Render ancora su `integration/hubspot-intake` |
| 24/12/2026 | Test end-to-end modulo → HubSpot Contact → backend/Deal | Non verificato | Non dichiarare il flusso funzionante fino a prova reale |
| 24/12/2026 | Protezione antispam HubSpot nativa | Da verificare/configurare | Necessaria per coprire lo spam sul Contact |

## 5. Attività aperte — ordine di lavoro

Queste sono attività residue, non istruzioni da ripetere automaticamente all'utente.

1. **Verifica configurazione antispam HubSpot:** la ricerca su protezione nativa/reCAPTCHA è già stata svolta e non va ripetuta come nuova attività. Resta da verificare soltanto se sia effettivamente attiva sul form, perché la ricerca documentale non prova l'avvenuta configurazione.
2. **Preparazione configurazione Turnstile:** stabilire valori e requisiti completi delle variabili richieste dal codice del branch tecnico, inclusi eventuali `TURNSTILE_EXPECTED_HOSTNAME` e `TURNSTILE_ACTION` indicati nella PR. Verificare il codice effettivo prima di definire la lista finale.
3. **Configurazione Render:** le variabili Turnstile non risultano presenti al controllo del 24/12. L'utente non deve reinserirle alla cieca: prima di ogni richiesta rifare una verifica dei nomi presenti. Non chiedere mai la secret in chat.
4. **Revisione tecnica PR:** verificare che codice, README, test e configurazione siano coerenti; in particolare ordine degli eventi HubSpot, gestione token e sicurezza.
5. **Autorizzazione e rollout:** non cambiare il branch Render, non unire la PR e non deployare il branch tecnico finché l'utente non autorizza esplicitamente il passaggio dopo aver ricevuto la valutazione dei rischi.
6. **Test end-to-end:** solo dopo rollout autorizzato, testare invio legittimo e rifiuto token non valido/scaduto, comportamento HubSpot Contact, Deal e notifiche. Registrare evidenze senza esporre dati personali o segreti.

## 6. Protocollo per ogni nuova sessione

Prima di proporre qualsiasi azione:
1. Leggere questo registro.
2. Verificare la situazione corrente sulle piattaforme coinvolte (GitHub, Render, HubSpot) quando gli strumenti sono disponibili.
3. Confrontare i risultati con la tabella del registro.
4. Non riproporre attività già completate e verificate.
5. Se un'attività è stata discussa ma non eseguita, dirlo chiaramente e indicare la prova mancante.
6. Chiedere all'utente solo un'azione indispensabile, dopo aver verificato che non sia già stata eseguita.
7. Dopo il lavoro, aggiornare questo file con data, stato, identificativi di commit/deploy/run e risultati.
8. Non dichiarare "completato", "risolto", "live" o "verificato" senza evidenza corrispondente.

## 7. Limiti e qualità delle evidenze

Questo registro è un documento storico-operativo versionato, non una sincronizzazione automatica con i servizi. I dati dinamici (deploy, variabili, PR, test, CRM) devono essere ricontrollati prima di ogni azione che dipende dal loro stato. Se il registro e il servizio reale non coincidono, prevale lo stato reale e il registro va corretto.

Le voci storiche qui sotto derivano dalle conversazioni recuperate e dai controlli tecnici disponibili. Quando non esiste una prova diretta (log, commit, deploy, schermata o test ripetibile), la voce è marcata come riferita/dichiarata o non verificata. Il registro non può garantire di contenere conversazioni non recuperabili o attività senza evidenza: eventuali lacune devono essere dichiarate, non colmate con supposizioni.


## 8. Ricerca e revisione tecnica aggiuntiva — 24 dicembre 2026

### Documentazione ufficiale HubSpot verificata

- La documentazione HubSpot "Prevent and filter spam in form submissions" (aggiornata 22 settembre 2026) conferma che reCAPTCHA è disponibile per i form e che chi non supera/non completa il CAPTCHA non può inviare il modulo.
- Nell'editor aggiornato, reCAPTCHA si aggiunge da Marketing > Forms > modifica form > pulsante + > Other > Security & Privacy > trascinare reCAPTCHA nel modulo > Review and update.
- HubSpot documenta reCAPTCHA v2 (challenge visibile quando necessario) e v3 (controllo invisibile in background). La sensibilità globale si configura in Settings > Tools > Marketing > Forms > Submissions Settings, con soglia da 0.1 a 0.9.
- La documentazione avverte che l'attivazione CAPTCHA impedisce invii effettuati tramite Submit data for a form API o altre integrazioni. Il sito attuale usa l'embed nativo HubSpot Forms V4, non invia il form tramite quell'API: la compatibilità del percorso attuale è plausibile, ma va verificata in un test reale prima di dichiararla confermata.
- La documentazione HubSpot Forms V4 conferma gli eventi globali `on-ready`, `on-submission:success`, `on-submission:failed` e gli altri eventi di navigazione; conferma anche `getFormFromEvent` e `getConversionId` dopo l'invio riuscito.

Fonti:
- https://knowledge.hubspot.com/forms/prevent-spam-form-submissions
- https://knowledge.hubspot.com/forms/verify-form-submissions-with-recaptcha-v3
- https://developers.hubspot.com/docs/api-reference/latest/marketing/forms/global-form-events

### Revisione statica del codice del branch tecnico

- Confermato nel codice: Turnstile è eseguito nel listener `hs-form-event:on-submission:success`; quindi non blocca la creazione/aggiornamento iniziale del Contact da parte del form HubSpot.
- Punto da correggere prima del rollout: in `contact.js`, `forwardedConversions.add(conversionId)` viene eseguito prima di ottenere il token e prima della chiamata backend. Se `getTurnstileToken()` o la richiesta fallisce e si entra nel `catch`, la conversione non viene rimossa dal Set; il tentativo non può essere ripetuto nella stessa pagina. Il catch inoltre non espone un messaggio all'utente e non registra un esito diagnostico utilizzabile. Correggere la gestione retry/error/reset prima del rollout.
- Il codice server verifica correttamente `success`, hostname e action nella risposta Siteverify e fallisce in modo chiuso se manca il secret.
- Il codice richiede `TURNSTILE_SITE_KEY` su `/security-config` e `/readyz`; `TURNSTILE_SECRET_KEY` è richiesto da Siteverify e readiness. `TURNSTILE_EXPECTED_HOSTNAME` e `TURNSTILE_ACTION` hanno default espliciti nel codice: non sono obbligatori se si accettano esattamente quei default.
- La revisione è statica dei file, non un test end-to-end.

### Decisione tecnica proposta (non ancora applicata)

Valutare l'attivazione di HubSpot reCAPTCHA nativo sul form esistente, preferibilmente v3 per ridurre l'attrito utente, mantenendo la verifica Turnstile backend come secondo livello per la creazione Deal. La scelta v2/v3 e l'attivazione effettiva richiedono verifica nel form editor e test reale; nessuna modifica HubSpot è stata effettuata in questa sessione.


## 9. Cronologia decisioni e interventi recuperati — 22–24 dicembre 2026

Questa sezione registra attività già svolte o discusse nelle conversazioni precedenti. Non sono nuove ricerche né istruzioni a ripetere configurazioni. Le date sono quelle delle conversazioni recuperate.

### 22 dicembre 2026 — avvio/verifica HubSpot e requisiti del modulo

- Inizialmente l'utente ha chiesto di verificare l'esistenza dell'account HubSpot prima di crearne uno nuovo. Era presente un'e-mail di verifica Gmail del 19/12/2026, ma questa da sola non dimostrava che l'account fosse stato completato; HubSpot inizialmente mostrava che non risultava un account.
- Successivamente è stata guidata la creazione/accesso al workspace HubSpot. Il portale identificato nelle conversazioni è **London Property Services**, Portal ID **150048872**, dominio **london-property-services.onrender.com**. Il piano Free è stato riferito come confermato nella schermata dell'account; non risultano decisioni di acquistare piani a pagamento.
- È stato definito il modulo commerciale previsto, denominato **“London Property Services – Customer Enquiry”**. I campi iniziali discussi erano nome, email, telefono, tipo cliente, servizio richiesto, postcode dell'immobile e descrizione del lavoro. In seguito i requisiti sono stati ampliati: tipo di immobile/cliente, dimensioni, data richiesta e distinzione tra intervento singolo o continuativo.
- La creazione del modulo completo fu inizialmente sospesa in attesa di verificare le capacità del piano gratuito. Una successiva indicazione di creare un form standard embedded non costituisce prova che tutti i campi siano stati creati o pubblicati.

### 23 dicembre 2026 — Gmail, CRM, modulo e test reali

- L'utente ha riferito di aver creato l'indirizzo aziendale **londonpropertyservicesw.uk@gmail.com** e completato il collegamento a HubSpot. Il collegamento è stato dichiarato completato; il test dell'intero ciclo di invio, risposta e registrazione automatica nello storico CRM non è stato confermato.
- Era stato pianificato un test email da HubSpot verso **codreanuvasile@gmail.com**, con risposta da Gmail e successiva verifica della registrazione nello storico HubSpot. La selezione del destinatario non è stata confermata con certezza nelle conversazioni recuperate. Quindi invio, risposta e logging automatico restano **non verificati**.
- È stato eseguito un test controllato di scrittura sul CRM, autorizzato dall'utente: creazione del contatto **“TEST CHATGPT HUBSPOT”**. La creazione è fallita perché HubSpot richiedeva il campo `hs_legal_basis`; il risultato registrato è che **nessun contatto di test è stato creato**. Non è stato ripetuto il tentativo e non sono stati modificati contatti esistenti.
- È stato inoltre verificato un test reale del modulo **“Request a Quote”** pubblicato sul sito Render: invio dal sito, contatto aggiornato in HubSpot e notifica email ricevuta. In quel momento il modulo aveva soltanto nome, cognome ed email. La decisione conseguente è stata sostituire quel modulo essenziale con un modulo commerciale più completo, mantenendo l'architettura sito Render + HubSpot. La modifica completa non risultava ancora pubblicata nel momento del checkpoint recuperato.
- È stato identificato che il form sul sito era un **embed HubSpot**, non un form HTML locale. Le API/connettore CRM possono aggiornare proprietà e record ma non aggiungere campi al modulo embedded: per i nuovi campi è necessario intervenire nella definizione del form, non tentare di aggiungerli con l'API V4.

### 23 dicembre 2026 — limiti Forms V4, ricerca Fillout e antispam già studiati

- Ricerca già svolta sulla documentazione **HubSpot Forms V4 / Global Form Events**: eventi documentati tra cui `on-ready`, `on-submission:success`, `on-submission:failed` e navigazione; API disponibili includono recupero del form dall'evento, conversion ID, redirect URL, impostazione di valori su campi già presenti e metadati extra. La API non permette di aggiungere nuovi campi al form embedded. Questa conclusione è già acquisita e non va ripresentata come nuova scoperta.
- **Fillout** è già stato ricercato come integrazione/alternativa per form collegati a HubSpot. Le informazioni raccolte indicavano creazione/aggiornamento contatti, mapping delle risposte su proprietà HubSpot, aggiornamento del contatto quando l'email coincide, form embedded e logica condizionale; piano gratuito indicato con limite di 1.000 risposte al mese. È una ricerca già effettuata, non una nuova proposta. Non risulta un'implementazione Fillout.
- La protezione antispam nativa HubSpot / reCAPTCHA è già stata ricercata e discussa più volte, inclusa la documentazione e le modalità v2/v3. **Non ripetere questa ricerca come attività nuova.** La ricerca documentale non prova però che reCAPTCHA sia stato effettivamente inserito/attivato nel form del portale.
- Vincolo tecnico già identificato: il CAPTCHA HubSpot può interferire con invii effettuati tramite la Submit data for a form API o altre integrazioni. Il percorso del sito è un embed HubSpot Forms V4; la compatibilità operativa deve essere considerata non confermata fino a un test reale dopo un'eventuale configurazione.

### 23 dicembre 2026 — connettore HubSpot e credenziali backend

- Il connettore HubSpot è stato disconnesso/ricollegato e reinstallato nel corso dei tentativi di risoluzione. I controlli mostravano che la verifica degli scope OAuth restava vuota (`granted_scopes: []`), nonostante alcune letture CRM funzionassero. Non dichiarare risolto il problema dei permessi di scrittura.
- È stato preparato/inviato un messaggio a OpenAI Support per il problema di registrazione degli scope OAuth. La risposta del supporto, con riferimento pratica **23940648**, non ha confermato una procedura di reset o riparazione lato Support; ha indicato di mantenere la connessione esistente e usare le operazioni di lettura funzionanti, eseguendo le modifiche direttamente in HubSpot. Nessun reset è stato effettuato.
- È stata proposta la creazione di una HubSpot Service Key per l'integrazione backend e l'impostazione della variabile Render `HUBSPOT_SERVICE_KEY`. Il successivo controllo Render ha rilevato il nome variabile presente; non registrare mai il valore segreto nel repository o in questo documento.

### 24 dicembre 2026 — hardening Turnstile e stato tecnico

- È stato creato il branch `security/hubspot-intake-hardening` e aperta la PR draft #1 verso `integration/hubspot-intake`. Il lavoro comprende verifica Turnstile server-side tramite Siteverify, controlli di hostname/action, rifiuto in assenza del secret, rate limit, limite dimensione body, token inviato dal browser dopo il successo del form HubSpot e test automatici.
- Il widget Cloudflare Turnstile è stato creato dall'utente per hostname `london-property-services.onrender.com`, modalità Managed. La chiave pubblica è stata condivisa nella conversazione; la secret non è stata condivisa in chat e non deve essere richiesta. Al controllo Render del 24/12, le variabili `TURNSTILE_SITE_KEY` e `TURNSTILE_SECRET_KEY` risultavano assenti.
- GitHub Actions run #8, ID `51659537641`, è stato verificato con esito success: test backend e controllo sintassi JavaScript superati. Questo non equivale a test end-to-end browser/CRM.
- Il servizio backend Render è rimasto collegato al branch `integration/hubspot-intake`; il branch tecnico non è stato unito né deployato. La PR resta draft e non merged.
- Revisione statica successiva: nel file `contact.js`, la conversione viene aggiunta a `forwardedConversions` prima del recupero token e della chiamata backend; se una delle due operazioni fallisce, il Set può impedire il retry nella stessa pagina. È un difetto da correggere prima del rollout. Il controllo è statico, non un test runtime.

## 10. Decisioni consolidate e non ripetere

1. Non ripetere la ricerca HubSpot reCAPTCHA/native spam protection, Forms V4 o Fillout come se non fosse mai stata fatta. Se si riprende il tema, partire dal risultato già acquisito e verificare solo lo stato di configurazione o una specifica lacuna.
2. Non tentare di aggiungere campi al form embedded via Forms V4 API: il limite è già stato identificato. I campi devono essere definiti nel form HubSpot o tramite una soluzione di form separata già valutata.
3. Il test reale del modulo Request a Quote con nome/cognome/email e notifica ricevuta è già stato eseguito; non va ripetuto come test iniziale. Il modulo completo richiesto resta una modifica distinta, non risultava pubblicata al checkpoint.
4. Il test di creazione contatto API “TEST CHATGPT HUBSPOT” è fallito per `hs_legal_basis`; nessun contatto è stato creato. Non ripetere la creazione o modificare record senza nuova autorizzazione.
5. Il problema OAuth del connettore HubSpot non è stato risolto: scope vuoti nonostante alcune letture funzionanti. Non ripetere cicli di disconnessione/riconnessione senza una nuova diagnosi tecnica.
6. Fillout è stato studiato ma non implementato.
7. Il branch di hardening Turnstile e la PR sono lavoro tecnico separato e non sono live. Non fare merge, cambiare branch Render o deployare senza autorizzazione esplicita.
8. Nessuna credenziale segreta deve essere riportata in questo registro, in chat o nei file versionati.

## 11. Lacune residue della ricostruzione storica

- La cronologia sopra è la ricostruzione più completa ottenuta dalle conversazioni recuperabili in questa sessione e dai controlli GitHub/Render già registrati; **non è possibile garantire che rappresenti ogni singolo messaggio o click storico**.
- Non è stata recuperata una prova diretta che reCAPTCHA nativo sia stato attivato sul form.
- Non è stata recuperata una prova diretta del test email completo HubSpot → Gmail → risposta → timeline CRM.
- Non è stata recuperata una prova della pubblicazione del modulo commerciale completo con tutti i campi richiesti.
- Non è stata recuperata prova di implementazione o uso live di Fillout.
- Per ogni nuova sessione, le voci dinamiche devono essere verificate nuovamente; le decisioni e ricerche storiche non devono essere rifatte senza motivo.


## 12. Verifica di ripresa — 24 dicembre 2026, sessione successiva

### Verifiche read-only eseguite

- Render elenca tre servizi:
  - sito pubblico `london-property-services`: static site, branch `main`, URL `https://london-property-services.onrender.com`;
  - backend `lps-hubspot-intake`: web service, branch `integration/hubspot-intake`, root `backend`, URL `https://lps-hubspot-intake.onrender.com`;
  - preview `lps-intake-preview`: static site, branch `integration/hubspot-intake`, URL `https://lps-intake-preview.onrender.com`.
- Il backend continua ad avere il solo nome variabile `HUBSPOT_SERVICE_KEY` visibile nell'elenco Render. I valori non sono leggibili tramite lo strumento.
- Il backend attuale su `integration/hubspot-intake` espone `/healthz` e `/readyz`; `/readyz` controlla soltanto che la variabile non sia vuota, non verifica che il token sia accettato da HubSpot. Quindi la presenza della variabile **non dimostra** l'autenticazione reale.
- La cronologia dei log Render disponibile restituisce richieste periodiche `GET /healthz` con 200 del 23/12; non risultano log request per invii del form nel periodo interrogato. Questo non dimostra che non vi siano state prove al di fuori di quella finestra o che non siano state registrate altrove.
- Il connettore HubSpot ha restituito `CONTACT` e `DEAL` con `readAccess=AVAILABLE` e `writeAccess=AVAILABLE` nel controllo schema. È un'autorizzazione del connettore, **non** una verifica della Service Key configurata su Render.

### Disallineamento frontend/backend individuato

- `contact.html` del branch pubblico `main` incorpora il form HubSpot con ID `deca9d4f-46b5-4f3c-9c9f-74ec3c34306f`.
- `contact.js` del branch pubblico `main` contiene soltanto inizializzazione anno e menu; **non** ascolta l'evento `hs-form-event:on-submission:success` e non invia dati a `/api/hubspot/form-submission`.
- `contact.js` del branch `integration/hubspot-intake` contiene invece il listener V4 e invia i dati al backend Render.
- Quindi il sito pubblico attualmente su `main` non inoltra le submission al backend che crea/associa il Deal. L'esistenza del backend live non equivale a un'integrazione attiva sul sito pubblico.
- Il branch `integration/hubspot-intake` è collegato a un servizio statico separato di preview e al backend; non è il branch del sito pubblico.
- Questo è il prossimo punto tecnico da risolvere e testare sul preview prima di qualunque promozione a produzione.

### Stato e autorizzazioni

- Tutte le verifiche sopra sono read-only. Nessun file di codice, servizio Render, modulo HubSpot o configurazione live è stato modificato in questa verifica.
- Non eseguire merge, cambiare branch del sito pubblico o deployare la preview in produzione senza autorizzazione esplicita.
- Prossima sequenza tecnica: verificare la risposta reale del backend a una chiamata di test controllata senza creare record CRM; aggiungere/validare un controllo di autenticazione effettiva della Service Key in un percorso diagnostico sicuro, se necessario; correggere e testare l'inoltro V4 sul preview; soltanto dopo, preparare un piano di promozione del frontend e del backend.


## 13. Correzione retry frontend — 24 dicembre 2026

- Nel branch isolato `security/hubspot-intake-hardening` è stata corretta la gestione del retry dopo errore di inoltro della submission.
- Prima correzione: il listener rimuove `conversionId` da `forwardedConversions` anche quando il recupero del token Turnstile o la richiesta backend generano un'eccezione. In questo modo la conversione non resta bloccata nel Set.
- Seconda correzione: se il caricamento dello script Turnstile o il recupero di `/security-config` falliscono, le rispettive Promise condivise vengono azzerate; un tentativo successivo può quindi riprovare invece di riutilizzare una Promise già rejected.
- Commit 1: `4c998940270aa3eaa4041d8ee00394f584bad026` — `fix: allow retry after intake forwarding failures`.
- Commit 2: `b6721f980a5257ce22768d2330980d837903528e` — `fix: reset failed Turnstile setup promises for retries`.
- La versione aggiornata è stata riletta da GitHub e le due modifiche risultano presenti.
- La ricerca di workflow associati al commit ha restituito zero run; non si dichiara quindi un test CI eseguito per questi commit.
- Tentativo di individuare file test/workflow nei percorsi standard `.github/workflows/ci.yml`, `.github/workflows/ci.yaml`, `.github/workflows/tests.yaml`, `tests/test_app.py`, `test_app.py` e `requirements.txt` nel branch tecnico: nessun file trovato in quei percorsi. Questo non esclude percorsi diversi.
- Nessun deploy o merge eseguito. Le correzioni sono esclusivamente nel branch tecnico e non sono live.


## 14. Verifica proprietà HubSpot usate dal backend — 24 dicembre 2026

- Lettura definizioni proprietà Deal eseguita tramite connettore HubSpot, senza modificare record.
- Tutte le proprietà usate dal backend e richieste nella verifica esistono: `dealname`, `dealstage`, `pipeline`, `description`, `tipologia_di_intervento`, `frequenza_del_servizio`, `data_prevista_di_avvio_del_servizio`. Risultato `propertiesNotFound=[]`.
- Le opzioni enum verificate corrispondono ai valori emessi dal backend:
  - `dealstage=appointmentscheduled` è un'opzione valida;
  - `pipeline=default` è valida;
  - `tipologia_di_intervento`: pulizia, manutenzione, gestione_del_verde, gestione_rifiuti, servizio_integrato, altro;
  - `frequenza_del_servizio`: una_tantum, giornaliera, settimanale, mensile, personalizzata.
- `data_prevista_di_avvio_del_servizio` è di tipo date; il backend converte la data ISO in millisecondi Unix, coerente con il formato API HubSpot per date.
- Questo controllo valida le definizioni delle proprietà, non prova che la Service Key Render possa leggerle/scriverle né che una submission completa crei correttamente il Deal.


## 15. CI failure diagnostic and syntax correction — 24 dicembre 2026

- Dopo i due commit di retry è stata controllata la run GitHub Actions PR #1: run `51675565450`, workflow `Backend security tests`, run #20, conclusione FAILURE.
- Job `backend-tests`: installazione dipendenze completata; step `node --check contact.js` fallito; i test backend sono stati saltati perché il job si è interrotto prima.
- Log preciso: `contact.js:27`, `SyntaxError: Unexpected token ')'`. La causa era una parentesi di chiusura duplicata introdotta nella modifica che azzera la Promise di caricamento Turnstile in caso di errore.
- Correzione applicata esclusivamente su `security/hubspot-intake-hardening`: rimossa la chiusura duplicata.
- Commit correttivo: `3c8e8a72f98c71626808201ef70571360da4efed`.
- Il file aggiornato è stato riletto da GitHub; la funzione `loadTurnstileScript` ora ha una sola chiusura della catena Promise e conserva il reset della Promise rifiutata.
- Verifica CI del commit correttivo: al momento della consultazione non risultavano ancora run associate al nuovo SHA, quindi la correzione sintattica è verificata per ispezione del sorgente, ma non ancora confermata da una nuova esecuzione Node/CI.
- Stato Render env ricontrollato: il backend live espone soltanto la chiave `HUBSPOT_SERVICE_KEY`; `TURNSTILE_SITE_KEY` e `TURNSTILE_SECRET_KEY` non risultano presenti. Il backend live è ancora sul branch `integration/hubspot-intake`; il codice Turnstile del branch hardening non è attivo sul servizio live.
- La run fallita è stata solo diagnosticata; nessun deploy, merge o modifica di variabili Render è stato effettuato.


## 16. CI success after syntax correction — 24 dicembre 2026

- Nuova run GitHub Actions verificata sul commit correttivo `3c8e8a72f98c71626808201ef70571360da4efed`: run #25, ID `51675734136`, workflow `Backend security tests`, evento `push`, conclusione `success`.
- Job `backend-tests`: tutti gli step completati con successo, inclusi installazione dipendenze, `node --check contact.js` e `python -m unittest discover -s tests -v`.
- Log CI: **8 test Python eseguiti, tutti OK**; controllo sintattico JavaScript superato. Questo conferma che la parentesi duplicata è stata corretta e che il codice supera i test automatici esistenti sul commit `3c8e8a72`.
- La PR #1 è stata riletta: resta aperta, draft, non merged; base `integration/hubspot-intake`, head `security/hubspot-intake-hardening`. Il branch tecnico non è stato deployato.
- Revisione statica aggiuntiva: i test esistenti coprono token obbligatorio, secret mancante (fail-closed), hostname non valido, token verificato con hostname/action corrispondenti e limite di 10 richieste. Non coprono ancora in modo esplicito action errata, errore/timeout di Siteverify, limite dimensione body, né retry browser dopo token consumato o fallimento backend.
- Punto da approfondire prima del rollout: nel frontend il widget Turnstile viene resettato soltanto dopo una risposta backend positiva. Se Siteverify ha già consumato il token ma il backend fallisce successivamente, il retry deve ottenere un nuovo token tramite un reset controllato del widget. Verificare il comportamento e aggiungere test mirati prima di dichiarare robusto il retry end-to-end.
- Nessuna chiamata di scrittura CRM, nessun deploy e nessuna modifica alle variabili Render sono stati effettuati.


## 17. Turnstile single-use token retry correction — 24 dicembre 2026

- Documentazione ufficiale Cloudflare consultata: i token Turnstile sono monouso e validi per cinque minuti; se la pagina resta attiva dopo un tentativo, il widget va resettato per ottenere un nuovo token. Riferimenti: `https://developers.cloudflare.com/turnstile/spin/` e `https://developers.cloudflare.com/turnstile/get-started/server-side-validation/`.
- Revisione del frontend aveva rilevato che il widget veniva resettato soltanto dopo una risposta backend positiva. Se Siteverify aveva già consumato il token e il backend falliva successivamente, il retry poteva non ottenere un token nuovo.
- Modifica applicata esclusivamente al branch `security/hubspot-intake-hardening`: reset del widget nel blocco `finally` dopo ogni tentativo inoltrato, sia positivo sia fallito; introdotto `shouldResetTurnstile` per evitare reset su eventi HubSpot non pertinenti o conversioni duplicate.
- Commit: `519cb8efcee7964e6a24d271fb54d967d89ce984` (prima implementazione del reset), seguito dal commit `e4962d9e3d030c8a6c9c602df895f3e88a8a8bc8` (guardia per limitare il reset ai tentativi effettivamente gestiti).
- Il file `contact.js` è stato riletto da GitHub dopo la modifica e mostra il reset condizionato nel `finally`.
- GitHub Actions per il commit finale `e4962d9e`: run #33, ID `51676089081`, stato **queued** al controllo. Non dichiarare ancora superato il controllo Node/CI su questa modifica.
- La PR #1 è stata riletta: aperta, draft, non merged; head aggiornato a `e4962d9e`, base invariata `integration/hubspot-intake`.
- Nessun deploy, merge, modifica delle variabili Render o scrittura HubSpot eseguiti.


## 18. Additional Siteverify regression tests — 24 dicembre 2026

- Aggiunti tre test in `backend/tests/test_security.py`, esclusivamente sul branch tecnico:
  1. rifiuto quando la risposta Siteverify restituisce una action diversa da `lps_enquiry`;
  2. risposta fail-closed 503 quando la chiamata Siteverify genera un errore HTTP/connessione;
  3. risposta fail-closed 503 quando Siteverify restituisce JSON non valido.
- Commit: `91d10ff9b5154bc3c66207f58f59a2b9df299526`.
- File test riletto da GitHub dopo il commit; le tre nuove funzioni di test risultano presenti.
- GitHub Actions run #37, ID `51676247322`, associata al commit: stato **in_progress** al controllo del 24/12/2026. Installazione dipendenze ancora in esecuzione; i passi Node e unittest non erano ancora partiti. Non dichiarare i tre nuovi test superati finché la run non termina.
- Resta confermato il precedente run #33 (ID `51676089081`) sul commit `e4962d9e`: successo, inclusi controllo sintassi JavaScript e 8 test backend.
- Nessuna modifica a Render, HubSpot live o al branch di produzione; nessun merge/deploy.


### Esito CI #37 — 24 dicembre 2026

- Run GitHub Actions #37, ID `51676247322`, commit `91d10ff9b5154bc3c66207f58f59a2b9df299526`: **completed / success**.
- Tutti gli step completati con successo: installazione dipendenze, `node --check contact.js`, test backend unitari.
- I tre nuovi test (action errata, errore di connessione Siteverify, JSON non valido) sono inclusi nella suite che ha superato la CI.
- Il registro è stato aggiornato con questo esito; nessun deploy o merge.


## 19. HTTP body middleware regression coverage and proxy review — 24 dicembre 2026

- Verificato il servizio Render backend tramite configurazione live read-only: start command `uvicorn app:app --host 0.0.0.0 --port $PORT`, una istanza, servizio pubblico (`0.0.0.0/0)), branch live ancora `integration/hubspot-intake`. Nessuna modifica al servizio.
- Uvicorn documenta che i forwarded headers sono accettati solo dai client proxy esplicitamente fidati; il default è loopback. Il servizio non dichiara `--forwarded-allow-ips`. Di conseguenza `request.client.host` potrebbe rappresentare il proxy Render anziché il visitatore, facendo condividere lo stesso bucket a più utenti. Non è stata dimostrata la rete sorgente effettiva del proxy Render. Non aggiungere `--forwarded-allow-ips='*'` né leggere XFF/CF headers senza una catena proxy verificata: il servizio è pubblicamente raggiungibile e l'header può essere falsificato.
- Decisione: mantenere per ora il comportamento conservativo che non si fida di header forniti dal chiamante; prima del rollout ottenere/verificare la configurazione di trusted proxy Render oppure spostare il rate limit su un livello con IP client attestato e storage condiviso. Non cambiare Render.
- Aggiunti due test in `backend/tests/test_security.py` (commit `b959e9e21774b820d27f6bb36f0752d9440e2710`): body oltre 64 KiB deve restituire 413; richiesta valida deve arrivare al parsing Pydantic/route dopo che il middleware ha letto il body (403 atteso per Origin errata). La CI per questo commit non era ancora visibile al primo controllo; non dichiarare questi test superati prima dell'esito.
- Analisi statica body middleware: rifiuta richieste intake prive di Content-Length (411), invalide (400), negative (400), oltre 65536 byte (413), e controlla che i byte letti corrispondano alla lunghezza dichiarata. Il test aggiunto verifica la dimensione massima e la propagazione del body a valle. Restano da coprire esplicitamente assenza di Content-Length, valore non numerico/negativo e mismatch; i server HTTP possono normalizzare o rifiutare alcuni casi prima di ASGI.
- Nessuna modifica a Render, HubSpot live, deploy o merge.


## 20. CI #43 and serialized Turnstile execution — 24 dicembre 2026

- GitHub Actions run #43, ID `51676584364`, commit `b959e9e21774b820d27f6bb36f0752d9440e2710`: **completed / success**. JavaScript syntax check passed; backend suite reports **13 tests, OK**. In particular, both new HTTP middleware tests passed: oversized body returns 413 and downstream route receives/parses the body after middleware consumption.
- Frontend review found a concurrency flaw: `activeTokenHandlers` is a single global resolver, so overlapping successful form events could overwrite the resolver while one Turnstile widget is executing. Added a promise queue in `contact.js` to serialize token requests, preventing concurrent execution from replacing the active resolver.
- Also guarded `turnstile.reset(widgetId)` against synchronous exceptions so a reset failure does not turn an otherwise handled submission into an unhandled rejected listener promise. Reset failure is logged without customer data.
- Commit: `37a99e6f59c11c247479959d3ec3c0949c20230b`. File reread from GitHub; queue, wrapper and reset guard confirmed present. CI for this commit not yet visible at the time of this note; syntax/test result pending.
- Idempotency review: current design serializes search-before-create only within one process/instance. This prevents simultaneous duplicates inside the single Render instance but is not durable across restart and relies on HubSpot search returning the just-created Deal on a retry. A lost response after successful create followed by a search-index delay could still create a duplicate. No safe unique Deal property/idempotency primitive has yet been verified in this portal; do not claim exactly-once semantics. Next step is to verify HubSpot's supported unique-property / idempotency options and add mocked integration tests before changing the implementation.
- No Render/HubSpot live changes, no merge or deploy.


## 21. HubSpot idempotency capability check — 24 dicembre 2026

- GitHub Actions #43 (ID `51676584364`, commit `b959e9e21774b820d27f6bb36f0752d9440e2710)) completata con successo: `node --check contact.js` e **13 test backend** tutti OK.
- HubSpot connector read-only: DEAL risulta leggibile/scrivibile dal connettore; il controllo proprietà per `lps_conversion_id`, `conversion_id`, `website_conversion_id` non ha trovato nessuna delle tre proprietà. Nessuna proprietà è stata creata o modificata.
- Documentazione ufficiale HubSpot: le proprietà CRM possono essere definite con `hasUniqueValue: true`; i record possono essere recuperati usando un identificatore univoco custom. La documentazione del CRM Search API avverte che i record appena creati possono richiedere alcuni momenti prima di comparire nei risultati di ricerca. Questo conferma il rischio già annotato: il search-before-create per `dealname` non garantisce da solo exactly-once dopo una risposta persa.
- Proposta tecnica per una fase futura: definire una proprietà Deal dedicata e univoca per il conversion ID; valorizzarla durante la creazione e recuperare il Deal tramite quell'identificatore in caso di retry. Prima di attuarla serve autorizzazione esplicita a modificare lo schema HubSpot, oltre a verificare la compatibilità delle API/permessi effettivi. Non effettuare questa modifica ora.
- Frontend concurrency fix: commit `37a99e6f59c11c247479959d3ec3c0949c20230b`; GitHub Actions #47, ID `51676705455`, è **in_progress** al controllo. I test e il controllo sintassi per tale commit non sono ancora certificati.
- Nessuna modifica al CRM, Render, produzione, deploy o merge.


### Esito CI #47 — 24 dicembre 2026

- GitHub Actions #47, ID `51676705455`, commit `37a99e6f59c11c247479959d3ec3c0949c20230b`: **completed / success**.
- Controllo sintassi JavaScript e suite backend completati con successo. Questo certifica che la modifica di serializzazione delle richieste Turnstile e la protezione del reset non introducono errori sintattici o regressioni nei test backend esistenti.
- Nota di copertura: la pipeline esegue `node --check contact.js`, non un test browser automatizzato del comportamento concorrente Turnstile. Il fix è quindi verificato sintatticamente e tramite revisione del codice, non ancora con simulazione end-to-end del browser.


## 22. HubSpot unique Deal identifier — API semantics verified — 24 dicembre 2026

- Consultate le pagine ufficiali HubSpot Properties API e Using Object APIs.
- Confermato: una proprietà custom CRM può essere creata con `hasUniqueValue: true`; HubSpot consente fino a 10 proprietà identificative univoche per oggetto. Una volta impostata, la caratteristica `hasUniqueValue` non può essere cambiata (documentazione SDK/API).
- Confermato: un Deal può essere letto direttamente tramite il valore della proprietà univoca, usando l'endpoint object GET con `idProperty=<property_name>`. Questo evita di usare la Search API come fonte di verità per il retry, dato che HubSpot avverte che i record appena creati possono impiegare alcuni momenti a comparire nella ricerca.
- Confermato: HubSpot documenta anche un endpoint batch upsert per proprietà identificative univoche; la pagina consultata descrive l'upsert per batch e gli esempi si concentrano sulle properties. Non si assume ancora che il flusso supporti le associazioni necessarie del Deal senza ulteriore verifica.
- Non verificato dalla documentazione consultata: codice HTTP e payload esatti restituiti quando una creazione standard di Deal viola il vincolo di unicità. Non implementare una gestione che presuma soltanto HTTP 409.
- Disegno raccomandato da testare: creare Deal includendo `lps_conversion_id` in una proprietà custom univoca; in caso di esito ambiguo o errore di creazione, tentare GET diretto per quell'identificatore e trattare come duplicato soltanto se il Deal viene effettivamente recuperato. Se GET restituisce 404, propagare un errore retryable senza dichiarare il salvataggio riuscito. Verificare anche associazione al Contact e retry dopo errore di associazione.
- Proprietà non esistente nel portale al controllo read-only; nessuna creazione effettuata. La definizione della proprietà deve essere approvata ed eseguita in HubSpot prima di abilitare questa logica sul servizio. Nome suggerito: `lps_conversion_id`; tipo string/text; valore univoco.
- Nessuna modifica a HubSpot, Render live, merge o deploy in questa fase.


## 23. Unique Deal upsert implementation and CI — 24 dicembre 2026

- Implementata SOLO sul branch isolato `security/hubspot-intake-hardening` la sostituzione del pattern search-before-create con HubSpot CRM batch upsert su proprietà univoca Deal.
- Il flusso ora: recupera il Contact creato dal form nativo; esegue `POST /crm/objects/2026-09/0-3/batch/upsert` usando `idProperty=lps_conversion_id` e il conversion ID; verifica `status=COMPLETE`, un solo risultato, ID e boolean `new`; poi crea l'associazione default Deal→Contact con PUT. Se l'associazione fallisce, il retry ripete l'upsert sul medesimo identificatore e riprova l'associazione.
- La risposta `duplicate` usa il campo `new` della risposta batch (non inferisce dal timestamp). Rifiuta risposte batch incomplete o non interpretabili con errore retryable 503.
- Test aggiunti: upsert nuovo Deal + associazione; upsert di Deal esistente riconosciuto come duplicato; batch incompleto rifiutato. CI #62 (ID `51677038921`) **success**; log: **16 test eseguiti, OK**, controllo sintassi JS superato. CI #61 (ID `51677034385`) sul commit app precedente anche **success**.
- README backend aggiornato: prima del deploy deve esistere in HubSpot la proprietà Deal text `lps_conversion_id` con `hasUniqueValue: true`. La proprietà non esiste al controllo attuale e non è stata creata. Il servizio su Render live quindi non è compatibile con questo branch finché la proprietà non viene creata e il branch non viene deployato intenzionalmente.
- Documentazione ufficiale HubSpot: batch upsert accetta `id`, `idProperty`, `properties`; risposta risultati contiene `new` (nuovo record vs record aggiornato) e lo status batch; default association PUT supportata per collegare record. Nessun live API call effettuato.

## 24. Render client IP / proxy trust research update — 24 dicembre 2026

- Trovato articolo ufficiale Render aggiornato che dichiara esplicitamente che il servizio vede l'IP del proxy per default perché il traffico passa attraverso Cloudflare e Render load balancers, e raccomanda `X-Forwarded-For` per il vero client IP.
- Questo risolve il dubbio funzionale sul fatto che `request.client.host` non sia un identificatore client attendibile in questa architettura: il rate limit attuale può raggruppare visitatori dietro proxy. Non basta però per una correzione sicura: l'articolo non specifica un trusted-proxy CIDR/numero di hop garantito né come viene sanificato un XFF preesistente. MDN e Cloudflare avvertono che XFF/client-IP headers sono utilizzabili per sicurezza solo dopo aver autenticato il proxy-to-origin e interpretato correttamente la catena; un header client-supplied può essere falsificato.
- Non cambiare Uvicorn `--forwarded-allow-ips='*'` e non fidarsi ciecamente del primo valore XFF. Rimane aperto un test controllato in staging / chiarimento Render sul comportamento di spoofing e sulla catena proxy. Il servizio ha origin pubblico e il piano free non offre le regole inbound per web services (documentazione Render indica Scale/Enterprise per tali regole).
- Nessuna modifica live a Render.


## 25. Full Turnstile transaction serialization and API failure handling — 24 dicembre 2026

- Revisione del fix di concorrenza precedente ha rilevato che serializzare solo l'acquisizione del token non bastava: la richiesta successiva poteva iniziare prima che la prima submission avesse completato la fetch e il reset del widget. Corretto in `contact.js`: ora viene serializzata l'intera transazione (lettura evento → token → POST backend → reset), evitando reset concorrenti del widget. Commit `edbb0777a58a895b0b518c1536741e934e9e4fa2`; CI #68 (ID `51677497123`) completed/success, controllo sintassi JS e backend suite pass. Nota: non è un browser E2E test.
- Verificate sulle docs ufficiali HubSpot la forma dell'endpoint batch upsert, risposta `status=COMPLETE`, risultato `new` e endpoint PUT per associazione default. Gli endpoint implementati sono coerenti con le pagine API consultate.
- Migliorata la gestione errori HubSpot: errori di trasporto/time-out diventano 503 retryable; JSON non valido o tipo inatteso diventa 502 sanitizzato. La verifica Turnstile rifiuta risposte JSON che non siano oggetti. Aggiunti test per questi casi, per errore associazione dopo upsert e per flag `new` mancante.
- CI #70 (ID `51677526329`) success su commit precedente al gruppo di test più recente; 16 test OK. Il commit più recente dei test `2f0623963f57c6c13eccd9ea92753f53fa5443f2` non aveva ancora un run associato al momento dell'ultimo controllo. Non dichiarare i nuovi test come CI-pass finché non si controlla il run relativo.
- Render: la documentazione ufficiale raccomanda `X-Forwarded-For`, ma Cloudflare documenta che XFF può includere valori forniti dal client; Cloudflare raccomanda CF-Connecting-IP e autenticazione del collegamento origin. Il servizio Render usa un origin pubblico e non è stata verificata una modalità di autenticazione origin dedicata per questo servizio. Non applicare XFF o CF-Connecting-IP al rate limit come fonte attendibile finché non è risolta l'autenticazione dell'origine. Nessuna modifica live.
- Nessun cambiamento HubSpot/Render live, nessun merge/deploy.


## 26. Final regression pass — 24 dicembre 2026

- Individuato e corretto un errore introdotto durante la serializzazione completa: il refactor aveva rimosso il wrapper getTurnstileToken() ma il listener continuava a richiamarlo. Ripristinato il wrapper come delega a requestTurnstileToken(). Commit 467a4330d21f9a0c93018e4a318d14a4447341c8.
- Aggiornato README per descrivere la serializzazione dell'intera transazione browser (token, backend, reset). Commit f87a47043b7ae6059fd665ea003197b57e3e84de.
- CI #73 (ID 51677584777) per commit 2f0623963f57c6c13eccd9ea92753f53fa5443f2: success; suite include i test aggiunti per associazione retry, HubSpot transport failure, JSON non valido e risposta Turnstile non-object. Il conteggio preciso va ricavato dal log completo prima di riportarlo. Questo run precede il ripristino del wrapper JS.
- CI #78 (ID 51677641783) per commit 467a4330d21f9a0c93018e4a318d14a4447341c8, evento pull_request: in progress all'ultimo controllo. Deve essere ricontrollata prima di certificare il controllo sintassi del JS aggiornato.
- Fonti API HubSpot verificate: batch upsert 2026-09 con status=COMPLETE, campo risultato new; associazione default via PUT /crm/objects/2026-09/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}. La forma usata dal codice coincide con la documentazione.
- Rate limiting Render: Render dichiara che il servizio vede il proxy IP e consiglia XFF; Cloudflare dichiara che XFF può includere elementi preesistenti forniti dal client e raccomanda CF-Connecting-IP, ma prima di fidarsi di questi header per rate limiting richiede autenticazione del collegamento origin. Non è stata trovata una configurazione mTLS/Authenticated Origin Pull dedicata disponibile sul servizio attuale. Il problema rimane aperto, non correggere con fiducia cieca in header.
- Nessuna modifica a HubSpot live, Render live, merge o deploy. PR resta draft.


### Esito CI #78 — 24 dicembre 2026

- GitHub Actions #78, ID 51677641783, commit 467a4330d21f9a0c93018e4a318d14a4447341c8: completed / success.
- Step "Check browser JavaScript syntax" e "Run backend unit tests": entrambi success.
- Log backend: 21 test eseguiti, OK. Il run include i test di retry associazione, HubSpot transport failure, JSON HubSpot non valido e JSON Turnstile non-object.
- Il controllo CI certifica sintassi JS e test backend, non l'esecuzione reale del widget in un browser né una chiamata API reale a HubSpot.

## 27. Verifica di integrazione e correzione retry — 24 dicembre 2026

- Ricontrollo dinamico PR #1: aperta, draft, non merged; base `integration/hubspot-intake`.
- Render backend: ancora collegato a `integration/hubspot-intake`; deploy live invariato sul commit `7dd338b85d2efff9630fa8d514edf818d6bc2369`. Variabili presenti: solo `HUBSPOT_SERVICE_KEY`; entrambe le variabili Turnstile risultano assenti.
- GitHub Actions run #84, ID `51677718774`, sul precedente head `37cec8c4984f6f9bf78e012b3490f27d84b51b04`: success. Log verificato: 21 test Python OK e step `node --check contact.js` OK. Nessun test browser end-to-end.
- Durante la revisione è stata rilevata una discrepanza reale: il commento nel backend e il README dichiaravano che, in caso di fallimento dell'associazione Deal-Contact, il codice avrebbe ripetuto l'upsert e ritentato l'associazione; l'implementazione invece propagava subito l'errore dopo il primo tentativo. Il test esistente non verificava un retry effettivo.
- Correzione applicata sul branch tecnico: helper ora esegue un secondo upsert sulla stessa chiave univoca e ritenta una volta l'associazione; verifica che l'ID Deal restituito sia coerente e conserva il valore `created_new` del primo upsert. Test aggiornato per verificare la sequenza POST upsert → PUT association fallita → POST upsert → PUT association riuscita.
- Commit codice: `efbe7ed589d3ae85b280c55f377b23dc36ab4ab6`. Commit test: `f0ace86344189c5d20dc10a52920418e1bd336a5`.
- CI sul nuovo head: non ancora restituita al momento dell'aggiornamento; non dichiarare la correzione testata fino al completamento del run.
- Restano da verificare: test JS comportamentali/browser (il controllo attuale è solo sintattico); acquisizione sincrona dei dati dell'evento HubSpot prima della coda asincrona; rate limit dietro proxy Render e crescita della mappa in-memory; proprietà Deal univoca `lps_conversion_id` da creare/verificare in HubSpot prima del rollout; protezione antispam nativa HubSpot effettivamente attiva; configurazione Turnstile su Render solo dopo autorizzazione e in fase di rollout.
- Nessuna modifica a Render live, HubSpot CRM, merge o deploy.

### Aggiornamento verifica CI — 24 dicembre 2026

- Commit frontend: `68afeefa7442ac2c512e072158ab957e348338c3`: acquisizione sincrona dei dati evento HubSpot e avvio immediato della lettura dei campi.
- Aggiunto `contact.test.js` con test Node che verifica che form, conversion ID e lettura dei campi siano acquisiti durante la dispatch dell'evento, prima che l'oggetto evento possa diventare inutilizzabile.
- Workflow aggiornato per eseguire `node --test contact.test.js` oltre al controllo sintattico e ai test backend.
- Commit test/workflow: `25234909bec07c2be04c7f14f846c629ca088264` e `a66aaa4ca9a072bb9625ad498b513461de7b11a1`.
- GitHub Actions PR run #95, ID `51678125175`: **success**. Log verificato: controllo sintattico JS superato; test listener Node **1/1 pass**; test backend **21/21 pass**.
- Run push #94, ID `51678122666`, era ancora in corso nell'ultimo controllo; la run PR #95 sullo stesso commit è completata con successo e costituisce la prova CI rilevante per la PR.
- Il test Node copre la cattura sincrona dei dati evento; non è un test end-to-end del browser, non simula la UI HubSpot reale e non verifica una chiamata API live.
- PR #1 resta draft e non merged. Render resta sul branch di produzione `integration/hubspot-intake`; variabili Turnstile non presenti. Nessuna modifica live.


## 28. Rate limit — revisione e correzione tecnica sul branch — 24 dicembre 2026

### Problemi precedenti confermati
- Il codice precedente usava `request.client.host`. Su Render l'applicazione vede normalmente l'IP del proxy/load balancer, non il visitatore; il limite poteva quindi diventare condiviso tra visitatori diversi.
- Le chiavi dei bucket non venivano eliminate globalmente quando le rispettive finestre scadevano: il dizionario poteva crescere nel tempo con indirizzi distinti.
- L'intestazione `X-Forwarded-For` non è stata adottata perché può contenere valori dichiarati dal client e aggiunti da proxy intermedi; non viene considerata attendibile dal codice.

### Modifica implementata solo su branch tecnico
- Commit codice: `7c59e3663072599d2cd8b1987e892c0c1a7c02bc`.
- Commit test: `a9d3960d2e276ad116f6de7e8a6ecf1b98bcddec`.
- Commit documentazione: `c1612962a88c6a56b74b0521d09d7fda4c5b8556`.
- La funzione `get_rate_limit_client_ip` legge `CF-Connecting-IP`, normalizza l'indirizzo con `ipaddress.ip_address` e rifiuta intestazioni mancanti/malformate con HTTP 503. `X-Forwarded-For` è ignorato.
- I bucket sono ora in `OrderedDict`, con pulizia periodica delle finestre scadute ogni 60 secondi e limite massimo di 4.096 chiavi; al raggiungimento del limite viene espulso il bucket meno recentemente usato.
- Soglia invariata: 10 richieste per indirizzo in 60 secondi.
- Il limite di 4.096 chiavi garantisce un tetto alla memoria, ma l'espulsione LRU rende il rate limit una protezione best-effort contro abuso, non una quota rigida contro attacchi con IP rotanti. Turnstile rimane un controllo separato obbligatorio.
- README aggiornato con il presupposto di fiducia: il codice dipende dal percorso di ingresso gestito da Render/Cloudflare. Se viene introdotto un percorso diretto, un proxy personalizzato o un Worker, l'intestazione IP non deve essere considerata attendibile senza autenticare quel percorso.

### Test e verifica
- PR CI run #100, ID `51678676841`: completata con successo sul commit di codice/test `a9d3960...`; job `backend-tests` success, inclusi sintassi JavaScript, regression test browser e unit test backend.
- Il run push #101, ID `51678728798`, sul commit documentale `c161296...` è stato completato con successo; tutti gli step del job sono success.
- I nuovi test coprono: 11ª richiesta rifiutata, ignorare XFF falsificato, errore fail-closed su IP mancante/malformato, pulizia dei bucket scaduti e limite massimo di bucket.
- Non è stato eseguito un test end-to-end del valore effettivo di `CF-Connecting-IP` attraverso il servizio Render live. Quindi il comportamento in CI è verificato, ma la presenza/affidabilità dell'header sul servizio reale resta da confermare prima del rollout.
- Nessuna modifica a Render live, nessuna modifica HubSpot, nessun merge e nessun deploy.

### Riferimenti documentali consultati
- Render: articolo ufficiale sulla protezione DDoS e rate limiting, che dichiara il passaggio del traffico dei web service attraverso Cloudflare/Load Balancer e raccomanda di usare l'IP inoltrato: https://render.com/articles/how-render-handles-ddos-attacks
- Cloudflare: documentazione degli header HTTP, che descrive `CF-Connecting-IP` e avverte di autenticare il percorso Cloudflare-origin prima di usare header IP per decisioni di sicurezza: https://developers.cloudflare.com/fundamentals/reference/http-headers/
- MDN: guida alla sicurezza e selezione degli IP in `X-Forwarded-For`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For


## 29. Verifica HubSpot CRM schema e requisiti API — 24 dicembre 2026

### Controlli read-only sul portale collegato
- Portale HubSpot restituito dal connettore: account ID `150048872`.
- `discover_hubspot_schema(GET_OBJECT_TYPES)` per CONTACT e DEAL: entrambi `readAccess=AVAILABLE`, `writeAccess=AVAILABLE`; CONTACT object type `0-1`, DEAL object type `0-3`. Questo descrive l'accesso dichiarato dal connettore, non prova gli scope della Service Key usata dal backend Render.
- `get_properties(deals, lps_conversion_id)`: `propertiesNotFound=["lps_conversion_id"]`. La proprietà richiesta dal codice non esiste nel portale al controllo del 24/12.
- La pipeline Deal `default` esiste ed è denominata `Sales Pipeline`; lo stage `appointmentscheduled` esiste ed è denominato `Appointment Scheduled`.
- Le proprietà usate dal codice e lette dal portale esistono: `dealname`, `dealstage`, `pipeline`, `description`, `tipologia_di_intervento`, `frequenza_del_servizio`, `data_prevista_di_avvio_del_servizio`. I valori di enumerazione delle proprietà personalizzate risultano coerenti con le categorie/mappature presenti nel codice al controllo.
- `get_user_details` non ha potuto restituire USER_INFORMATION per mancanza di permessi; la risposta riporta anche `onboarded=false`. Non usare questo dato per inferire che la Service Key backend non funzioni: è un esito del connettore HubSpot e va tenuto distinto dalle credenziali backend.

### Scope per la Service Key backend — da verificare nella UI HubSpot
Il backend attuale usa:
1. GET contatto via email: richiede `crm.objects.contacts.read`.
2. POST batch upsert Deal e PUT associazione Deal-Contact: richiede almeno il permesso di scrittura Deal, `crm.objects.deals.write`.
3. La creazione della proprietà Deal personalizzata tramite API richiederebbe `crm.schemas.deals.write`; non serve al normale runtime dopo che la proprietà è stata creata.
4. Per controlli di lettura della proprietà/schema tramite API è utile `crm.schemas.deals.read`; per verificare record Deal via API sarebbe utile `crm.objects.deals.read`. Questi due scope sono diagnostici/di verifica, non sono usati dalle richieste runtime mostrate nel codice attuale.
5. `crm.objects.contacts.write` non è necessario per questo flusso backend, perché il form HubSpot nativo crea/aggiorna il Contact; il backend legge il Contact e crea/associa il Deal.

La documentazione HubSpot spiega che le Service Keys sono configurate con scope specifici, che gli scope possono essere aggiunti/modificati in seguito e che la chiave viene inviata come Bearer token. La presenza di `HUBSPOT_SERVICE_KEY` in Render non rivela quali scope siano concessi. Non è stata letta, copiata o esposta la chiave e non è stata eseguita alcuna chiamata API live con essa.

### Proprietà univoca richiesta dal codice
Configurazione da predisporre in HubSpot, previa autorizzazione utente:
- Object: Deal
- Label suggerita: `LPS Conversion ID`
- Internal name: `lps_conversion_id`
- Type: `string`
- Field type: `text` (single-line text)
- `hasUniqueValue: true` / opzione UI equivalente “Require unique values”.
- Deve essere un identificatore tecnico univoco; il codice usa il valore HubSpot Forms V4 `conversionId` come chiave idempotente.
- La documentazione indica che la proprietà deve essere configurata come univoca al momento della creazione e che tale scelta non è modificabile dopo. La proprietà non è stata creata.
- Il piano Free può limitare la creazione di nuove proprietà personalizzate se il portale ha raggiunto il limite previsto; questo va verificato nella UI prima di procedere.

### Stato
- Prerequisito proprietà: **mancante, verificato**.
- Pipeline/stage: **presenti, verificati**.
- Proprietà custom di mapping: **presenti, verificate**.
- Scope effettivi Service Key Render: **non verificati**; serve ispezionare solo i nomi scope nella pagina della Service Key, senza condividere il token.
- Nessuna scrittura HubSpot, nessuna modifica Render, nessun deploy o merge.

### Fonti ufficiali consultate
- HubSpot Service Keys: https://hubspot.mintlify.io/docs/apps/developer-platform/build-apps/authentication/account-service-keys
- HubSpot scopes: https://hubspot.mintlify.io/docs/apps/developer-platform/build-apps/authentication/scopes
- HubSpot create property API (scope `crm.schemas.deals.write`, `hasUniqueValue`): https://developers.hubspot.com/docs/api-reference/latest/crm/properties/create-property
- HubSpot unique identifier property example: https://developers.hubspot.com/docs/api-reference/legacy/crm/properties/guide
- HubSpot Deals API / batch upsert: https://developers.hubspot.com/docs/api-reference/latest/crm/objects/deals/guide
- HubSpot associate records: https://developers.hubspot.com/docs/api-reference/latest/crm/associations/associate-records/guide


## 30. Verifica API associazioni e gestione errori di validazione HubSpot — 24 dicembre 2026

### Endpoint associazione Deal-Contact
- Consultata la documentazione ufficiale aggiornata delle Associations API v2026-09.
- Il percorso usato nel codice `PUT /crm/objects/2026-09/deals/{dealId}/associations/default/contacts/{contactId}` corrisponde alla forma documentata `PUT /crm/objects/2026-09/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}`.
- Quindi il metodo HTTP, la direzione Deal → Contact e la forma dell'endpoint sono coerenti con la documentazione.
- Questa verifica documentale non dimostra che la chiamata riesca con la Service Key effettiva; gli scope e la risposta API live restano da verificare.

### Validazione CRM v2026-09
- La nota ufficiale HubSpot del 11 agosto 2026, aggiornata il 27 ottobre 2026, conferma che dalla versione API 2026-09 sono applicate alle scritture API le regole amministrative di creazione e le proprietà condizionalmente obbligatorie.
- HubSpot specifica che le associazioni obbligatorie sono attualmente applicate nella UI e non sui percorsi API pubblici; i permessi “Edit Associations” menzionati nella nota si riferiscono alle app OAuth user-level, non alle Service Key account-level.
- Il backend invia già `dealname`, `dealstage`, `pipeline`, `description` e i campi personalizzati disponibili. Non è però stato possibile ispezionare le impostazioni amministrative “Create Record” e le regole condizionali del portale tramite gli strumenti di sola lettura usati.

### Miglioramento implementato sul branch tecnico
- Individuato un limite nel mapping degli errori: HubSpot HTTP 400 veniva trasformato in un generico HTTP 502, rendendo difficile distinguere un errore di validazione CRM da un errore generico dell'integrazione.
- Aggiornato `hubspot_request` per convertire HTTP 400 in HTTP 422 con messaggio operativo generico che invita a controllare proprietà Deal obbligatorie e regole di validazione del portale.
- La risposta upstream non viene inoltrata né registrata; ciò evita di esporre dati personali o valori inviati nel form.
- Aggiunto test che simula un errore upstream contenente un indirizzo email e il nome di un campo obbligatorio, e verifica che il client riceva solo il messaggio sanificato.
- Commit codice: `c74bc02345eba6d65f90871c5a58d2d13a97c6a0`.
- Commit test: `006651531e4e82d05a143f620d10702a64df5cc8`.
- CI per il nuovo commit: da verificare dopo l'avvio del workflow.

### Stato aggiornato
- Endpoint associazione: **forma verificata sulla documentazione ufficiale; non testato live**.
- Validazione HubSpot 2026-09: **requisito documentale verificato; configurazione specifica del portale non verificata**.
- Gestione HTTP 400: **implementata sul branch tecnico; in attesa CI**.
- Nessuna scrittura HubSpot, nessuna modifica Render, nessun merge o deploy.


## 31. Esito CI gestione errori HubSpot — 24 dicembre 2026

- CI GitHub Actions push run #109, ID `51679224226`, sul commit codice `c74bc02345eba6d65f90871c5a58d2d13a97c6a0`: **success**.
- Job `backend-tests`: tutti gli step completati con esito success, inclusi controllo sintassi JS, test listener Node e unit test backend.
- Il nuovo test di validazione HTTP 400 è incluso nella suite backend; l'esito della suite è positivo.
- La modifica resta esclusivamente sul branch `security/hubspot-intake-hardening`. Nessuna modifica live o deploy.
- Nota documentale: la pagina ufficiale HubSpot Service Keys indica che gli scope sono selezionati nella pagina della chiave e possono essere modificati in seguito; la chiave va usata come Bearer token e non va condivisa. Scope runtime minimi identificati dal codice: `crm.objects.contacts.read` e `crm.objects.deals.write`. Per creare la proprietà via API si aggiunge `crm.schemas.deals.write`; per il runtime, dopo la creazione, non serve.
- La documentazione ufficiale Associations v2026-09 conferma la forma PUT usata dal codice per l'associazione Deal → Contact. La documentazione Properties conferma che una proprietà univoca può essere creata con `hasUniqueValue=true`, tipo `string` e campo testo, e che il flag non è modificabile dopo.
- Fonti aggiornate: https://hubspot.mintlify.io/docs/apps/developer-platform/build-apps/authentication/account-service-keys ; https://hubspot.mintlify.io/docs/apps/developer-platform/build-apps/authentication/scopes ; https://developers.hubspot.com/docs/api-reference/latest/crm/associations/associate-records/guide ; https://developers.hubspot.com/docs/api-reference/legacy/crm/properties/guide ; https://developers.hubspot.com/changelog/crm-api-write-validation-enforcement


## 32. Verifica requisiti obbligatori Deal e API delle regole di validazione — 24 dicembre 2026

### Requisiti standard Deal — confronto codice/documentazione
- La guida ufficiale HubSpot 2026-09 elenca come proprietà standard obbligatorie per creare un Deal: `dealname`, `dealstage`, `pipeline`.
- Il codice `build_deal_properties()` assegna sempre `dealname` (formato `Website enquiry {conversionId}`), `dealstage=appointmentscheduled` e `pipeline=default`.
- Il portale collegato conferma che la pipeline `default` e la fase `appointmentscheduled` esistono.
- Conclusione: il payload copre i tre requisiti standard documentati. Questo non esclude requisiti aggiuntivi configurati dall'amministratore del portale.

### Validazioni personalizzate
- La documentazione API conferma che le regole di validazione delle proprietà sono consultabili tramite:
  - `GET /crm/property-validations/2026-09/0-3` per tutte le proprietà Deal con regole di validazione.
  - `GET /crm/property-validations/2026-09/0-3/{propertyName}` per le regole di una proprietà.
- Queste API riguardano regole di formato/valore delle proprietà (es. lunghezza, caratteri ammessi, intervalli date/numeri). Non sono la stessa cosa delle impostazioni amministrative di creazione record che rendono proprietà obbligatorie.
- La guida Using Object APIs rinvia anche alla pagina Settings → Objects → Deals → Create Record per i campi obbligatori configurati dall'amministratore. Non è emerso uno strumento connesso read-only che esponga queste impostazioni specifiche.
- La documentazione indica inoltre che l'API 2026-09 applica i requisiti di creazione e le proprietà condizionalmente obbligatorie alle scritture API. Le associazioni obbligatorie sono invece attualmente applicate solo nella UI, non nelle API pubbliche.

### Scope e limite operativo
- Confermati nella documentazione scope runtime minimi: `crm.objects.contacts.read` e `crm.objects.deals.write`.
- Per leggere le definizioni/validazioni schema via API: `crm.schemas.deals.read` e, se la documentazione endpoint lo richiede, lo scope specifico della Property Validations API va controllato nella sezione Required Scopes dell'endpoint.
- Il connettore HubSpot non espone un'azione generica per eseguire GET arbitrari verso le API con la Service Key di Render; Render espone solo la presenza del nome variabile, non il contenuto né gli scope.
- Quindi non è possibile verificare in modo non invasivo le validazioni effettive del portale o gli scope della Service Key tramite gli strumenti attualmente collegati. Non inviare il token in chat.

### Verifica codice idempotenza
- Il codice assegna `deal_props[id_property] = payload.conversionId`, poi invia il medesimo valore in `id`, `idProperty` e nella proprietà inclusa nel payload batch upsert. Questo è coerente con il pattern di upsert per proprietà univoca documentato da HubSpot.
- La risposta attesa dal codice richiede `status=COMPLETE`, esattamente un risultato, un `id` e un boolean `new`. La guida narrativa ufficiale consultata documenta status e results, ma non fornisce nel testo aperto uno schema esplicito del campo `new`; il relativo response schema va confrontato con l'OpenAPI ufficiale prima di considerare questo dettaglio definitivamente verificato. Non modificare il controllo finché non è stata verificata la specifica ufficiale.

### Stato aggiornato
- Campi standard obbligatori Deal: **payload copre tutti e tre, verifica statica completata**.
- Campi condizionali e impostazioni Create Record del portale: **non verificabili dal connettore attuale; richiedono UI HubSpot o API con credenziali/scope appropriati**.
- Regole di validazione proprietà: **endpoint GET documentato; non eseguito sul portale**.
- Proprietà idempotente `lps_conversion_id`: **ancora assente**.
- Nessuna modifica HubSpot, Render, merge o deploy.

### Fonti ufficiali
- HubSpot Using Object APIs (richiesti dealname/dealstage/pipeline, validation enforcement e upsert): https://hubspot.mintlify.io/docs/api-reference/latest/crm/using-object-apis
- HubSpot Property Validations API: https://developers.hubspot.com/docs/api-reference/latest/crm/property-validations/guide
- HubSpot API write validation changelog: https://developers.hubspot.com/changelog/crm-api-write-validation-enforcement
- HubSpot Service Keys: https://hubspot.mintlify.io/docs/apps/developer-platform/build-apps/authentication/account-service-keys


## 33. Verifica schema risposta upsert e revisione del flusso frontend — 24 dicembre 2026

### Batch upsert: campo `new` verificato
- Consultata la documentazione ufficiale endpoint Batch Upsert HubSpot.
- La risposta di esempio HTTP 200 include `results[].new` come booleano, oltre a `id`, `properties`, `createdAt` e `updatedAt`.
- Il codice che richiede un booleano `new` è quindi supportato dalla risposta documentata. Il requisito `status=COMPLETE` è coerente con la descrizione dello stato batch; la documentazione mostra anche possibili risposte HTTP 207 per risultati parziali/errori.
- Il body di richiesta contiene `id`, `idProperty` e `properties`, in linea con l'esempio ufficiale. La proprietà indicata da `idProperty` deve essere un identificatore univoco.
- Fonte: https://developers.hubspot.com/docs/api-reference/legacy/crm/objects/objects/batch/upsert-objects

### CI sul commit registro 32
- Push workflow run #116, ID `51679454528`, head SHA `cca96850ef2375c9e9a2e4642d0f2cc835110b37`: **success**.
- Pull request workflow run #117, ID `51679460413`, stesso head SHA: **success**.
- Entrambi i job `backend-tests` hanno completato con successo gli step: installazione dipendenze, sintassi JavaScript browser, test regressione listener Node e unit test backend.
- Nessun errore nei job; nessun test browser E2E né chiamata API HubSpot live.

### Revisione listener frontend
- Il listener HubSpot Forms V4 acquisisce sincronicamente form, conversionId e inizia la lettura dei campi durante l'evento success, quindi accoda la richiesta backend.
- Il flusso conferma che il Contact HubSpot è già stato accettato prima del controllo Turnstile/backend.
- In caso di errore backend o Turnstile, il codice rimuove il conversionId dal set per consentire un retry e resetta il token monouso. Non annulla né modifica l'esito HubSpot del Contact.
- Punto UX da migliorare prima del rilascio: in caso di errore backend, il codice scrive solo un messaggio in console. Il visitatore non riceve una comunicazione visibile distinta. La comunicazione deve chiarire che la richiesta/Contact è stata ricevuta da HubSpot, ma il record Deal o il follow-up interno potrebbe non essere stato completato; non deve mostrare un falso messaggio di fallimento totale.
- Questo miglioramento non è stato implementato; richiede progettazione della UX del form e test browser.

### Problema da correggere nella classificazione HTTP 400
- `hubspot_request()` converte attualmente ogni HTTP 400 in HTTP 422 con un messaggio specifico su proprietà Deal obbligatorie e regole del portale.
- La stessa funzione viene usata anche per la lettura Contact e per l'associazione Deal-Contact; un HTTP 400 su questi endpoint non prova necessariamente una violazione di campi obbligatori Deal.
- La documentazione HubSpot mostra errori di validazione con `category=VALIDATION_ERROR`, ma la funzione non analizza la categoria upstream.
- Rischio: classificazione 422 fuorviante per errori 400 non dovuti a validation. Proposta tecnica: riconoscere in modo sicuro `category=VALIDATION_ERROR` (senza inoltrare messaggi o PII al browser); classificare gli altri 400 come errore generico 502. Aggiungere test distinti per validation 400 e non-validation 400.
- Non implementato in questo checkpoint.

### Scope Property Validations API — correzione del requisito
- La pagina ufficiale Property Validations API elenca come scope ammessi anche `crm.objects.deals.read` e `crm.objects.deals.write`, oltre a molti altri scope alternativi.
- Non è richiesto `crm.schemas.deals.read` solo sulla base della pagina Property Validations: la lista degli scope ammessi include esplicitamente gli scope CRM Deals read/write. L'autorizzazione effettiva dipende dallo scope concesso alla Service Key.
- Non è stata fatta alcuna chiamata API con la Service Key di Render; scope effettivi restano non verificati.
- Fonte: https://hubspot.mintlify.io/docs/api-reference/latest/crm/property-validations/guide

### Stato
- Campo risposta `new`: **documentazione verificata**.
- CI sul commit `cca9685...`: **push e pull_request entrambi success**.
- Listener frontend: **test unit/regressione presenti; UX errori non adeguata per rilascio; E2E non eseguito**.
- HTTP 400: **difetto di classificazione individuato, correzione proposta ma non implementata**.
- Nessuna scrittura HubSpot, nessuna modifica Render, nessun merge o deploy.

## 34. Correzione classificazione errori HubSpot HTTP 400 — 24 dicembre 2026

- Modificato `backend/app.py` sul solo branch `security/hubspot-intake-hardening`.
- Ora HTTP 400 viene classificato come HTTP 422 soltanto se il JSON upstream è un oggetto e `category == VALIDATION_ERROR`, coerentemente con la documentazione ufficiale HubSpot.
- HTTP 400 senza categoria, con categoria differente, JSON non valido o risposta non-oggetto viene classificato come HTTP 502 generico.
- Il body upstream e i dettagli potenzialmente contenenti dati personali non vengono inoltrati al visitatore né inclusi nel messaggio di errore.
- Aggiornato il test di validation 400 per includere `category=VALIDATION_ERROR`; aggiunti test per categoria differente e categoria assente.
- Fonti: https://hubspot.mintlify.io/docs/api-reference/latest/error-handling ; https://developers.hubspot.com/changelog/crm-api-write-validation-enforcement
- I test sono aggiunti ma non ancora eseguiti in CI su questo commit.
- Nessuna modifica a `contact.js`/UX, nessuna scrittura HubSpot, nessuna modifica Render, nessun merge o deploy.

## 35. Diagnosi CI #123 e correzione fixture test — 24 dicembre 2026

- PR workflow #123 (run ID `51679813888`) ha fallito durante i 28 unit test Python; sintassi JS e test listener Node erano passati.
- Log del job ha isolato un singolo test fallito: `test_hubspot_validation_error_is_actionable_and_sanitized`, con atteso 422 ma ottenuto 502.
- Causa verificata: il mock `MagicMock` non aveva configurato `response.json()`; la nuova logica legge intenzionalmente la categoria JSON, quindi il mock restituiva un valore non-dict e il codice correttamente applicava il fallback 502. Era un difetto del test, non una regressione nel parser.
- Corretto il mock per restituire esplicitamente `category=VALIDATION_ERROR` e aggiornata l'asserzione al messaggio generico effettivo. Commit test: `a005bdd22ff8973ff74333c6cd7ee3025925f44d`.
- La CI deve essere rieseguita sul nuovo HEAD; fino all'esito non si dichiara superata la correzione.
- Nessuna modifica live, nessuna scrittura HubSpot, nessun merge o deploy.


## 10. Audit di continuità e compatibilità API — 30 dicembre 2026

### Stato live ricontrollato

- Sito pubblico Render: servizio statico `london-property-services`, branch `main`. Ultimo deploy elencato: commit `bddaa8bc03758796f8b4e544ae7eb6ec129dea76`, messaggio `Remove unverified custom form submission handler`, stato `live`.
- Il `contact.js` su `main` non contiene il listener che inoltra l'evento HubSpot al backend. Quindi il flusso automatico per creare il Deal non è presente nel sito pubblico.
- Backend Render: servizio `lps-hubspot-intake`, branch `integration/hubspot-intake`, una istanza, auto deploy attivo. Variabili elencate: soltanto `HUBSPOT_SERVICE_KEY`; non sono presenti `TURNSTILE_SITE_KEY` e `TURNSTILE_SECRET_KEY`.
- Non risultano deploy del branch di hardening. Nessuna modifica CRM o deploy è stata eseguita in questo audit.
- Metriche Render per `POST /api/hubspot/form-submission` nella finestra 23–30 dicembre: nessun dato restituito. Questo non prova che l'endpoint non sia mai stato chiamato; significa soltanto che la query metrica non ha restituito punti.
- Log Render filtrati per l'endpoint nella finestra disponibile: nessuna riga restituita.

### HubSpot — schema e API

- Nuova verifica delle proprietà Deal: `lps_conversion_id` non è stata trovata; le proprietà standard e custom usate nel mapping sono presenti.
- Il connettore HubSpot disponibile per creare proprietà non espone il parametro `hasUniqueValue`; non usare quel tool per creare una proprietà ordinaria non univoca che non soddisfa il requisito del codice.
- La documentazione ufficiale HubSpot conferma l'endpoint batch upsert `POST /crm/objects/2026-09/{objectTypeId}/batch/upsert`, l'uso di `idProperty` con una proprietà univoca, e l'ID oggetto Deal `0-3`.
- La risposta dell'upsert include `new` nell'oggetto risultato; la verifica del codice che controlla questo booleano è coerente con il modello API.
- La documentazione ufficiale conferma l'endpoint di associazione predefinita `PUT /crm/objects/2026-09/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}`. Il percorso del codice Deal → Contact è coerente con questo schema.
- Le chiamate API non sono state eseguite sul CRM con la Service Key; gli endpoint sono verificati documentalmente, non provati dal backend live.

Fonti API ufficiali consultate:
- https://hubspot.mintlify.io/docs/api-reference/latest/crm/using-object-apis
- https://developers.hubspot.com/docs/api-reference/latest/crm/associations/associate-records/guide

### GitHub Actions e PR

- PR #1 rimane aperta, Draft, non merged. Base `integration/hubspot-intake`; head `security/hubspot-intake-hardening`; head commit `a15f0b6cc5c09b3bb46ca17a555907ad2c957ecc` (aggiornamento documentale del 30/12).
- Run #132 (ID `52804376117`) e run #135 (ID `52804685447`) sono stati ricontrollati: entrambi risultano `queued`, senza job conclusi. Nessun esito PASS/FAIL disponibile.
- Dopo il commit documentale `a15f0b6...`, la ricerca dei run associati al nuovo SHA non ha restituito un nuovo run al momento del controllo; non attribuire i run #132/#135 a questo commit.
- Il workflow previsto esegue `node --check contact.js`, `node --test contact.test.js` e `python -m unittest discover -s tests -v` su Python 3.13.
- La revisione del file `contact.js` e dei test mostra tre test browser-listener: cattura sincrona dei dati evento, avviso accessibile in caso di errore backend, avviso accessibile quando manca il conversion ID. Non sono test end-to-end su un browser reale, Cloudflare, Render o HubSpot.

### Esito tecnico aggiornato

- Il percorso API batch upsert e l'associazione default sono coerenti con la documentazione ufficiale.
- Restano bloccanti: proprietà Deal `lps_conversion_id` con unicità attiva; variabili Turnstile; verifica antispam nativa HubSpot; verifica effettiva del Service Key e dei suoi scope; validazione del trust model IP; esito CI; prova end-to-end.
- La verifica della protezione antispam nativa HubSpot richiede accesso all'editor del form o una prova controllata; non è deducibile dalla sola lettura delle proprietà CRM.
- Il sito pubblico e il backend non sono sincronizzati con il branch di hardening. La promozione al sito `main` deve essere pianificata separatamente dalla PR #1, che ha come base il branch backend di integrazione.
- Non dichiarare l'integrazione completata finché non è verificato un invio reale fino al Deal associato, con gestione duplicati e protezione antispam.


## 11. Verifiche supplementari successive — 30 dicembre 2026

- Test browser JavaScript eseguiti localmente su una copia dei file `contact.js` e `contact.test.js` recuperati dal branch di hardening: `node --check contact.js` PASS; `node --test contact.test.js` PASS, **3 test su 3**, zero fallimenti. Questa verifica copre solo il listener browser simulato, non un browser reale o il backend.
- Ricontrollate le opzioni effettive HubSpot: `tipologia_di_intervento` contiene esattamente `pulizia`, `manutenzione`, `gestione_del_verde`, `gestione_rifiuti`, `servizio_integrato`, `altro`; `frequenza_del_servizio` contiene `una_tantum`, `giornaliera`, `settimanale`, `mensile`, `personalizzata`. I valori prodotti dalle funzioni di mapping corrispondono alle opzioni presenti. La proprietà data è di tipo date. Pipeline `default` e stage `appointmentscheduled` sono presenti.
- `lps_conversion_id` è stata nuovamente cercata con lettura diretta delle definizioni: assente.
- PR #1 resta Draft/non merged, head `12c8e7e734b1273adb5af952fd973d3aff191c53`.
- Run #139 (ID `52805494288`, push) e #140 (ID `52805501420`, pull_request) risultano entrambi `queued`; nessun risultato di test disponibile.
- Il run CI non ha ancora fornito un risultato per il commit corrente. Non attribuire il PASS locale JavaScript alla suite Python/backend.


## 12. Confronto branch e revisione antispam HubSpot — 30 dicembre 2026

### Confronto dei rami

- Il confronto GitHub conferma che `security/hubspot-intake-hardening` è 87 commit avanti e 0 dietro rispetto a `integration/hubspot-intake`; il diff funzionale della PR resta concentrato in 7 file.
- Il modulo `contact.html` su `main` e su `integration/hubspot-intake` usa lo stesso form ID HubSpot `deca9d4f-46b5-4f3c-9c9f-74ec3c34306f`.
- `contact.js` su `main` contiene soltanto la gestione del menu e dell'anno; il listener di inoltro manca.
- `contact.js` su `integration/hubspot-intake` contiene il listener custom ma invia una richiesta senza token Turnstile. Il backend security invece richiede obbligatoriamente `turnstileToken`. Pertanto, anche se si promuovesse solo il frontend integration al backend security, la richiesta sarebbe rifiutata. Il rilascio deve allineare insieme frontend e backend security.
- Il backend integration usa ricerca Deal per nome e poi creazione; il backend security sostituisce questo meccanismo con upsert su proprietà univoca e associazione sempre tentata. È un miglioramento concreto per la gestione duplicati e dei retry, ma dipende dalla proprietà univoca mancante.

### Antispam HubSpot — verifica documentale aggiornata

- La documentazione HubSpot aggiornata il 22 settembre 2026 conferma che il CAPTCHA (reCAPTCHA v2/v3) può essere inserito nelle impostazioni del form e impedisce l'invio ai visitatori che non superano la verifica.
- La stessa documentazione avverte che, se CAPTCHA è attivo, invii attraverso l'API Submit data for a form o altre integrazioni form non vengono accettati.
- Il sito usa un embed HubSpot nativo, poi un listener Forms V4 che inoltra il follow-up al backend. La documentazione consultata non chiarisce in modo sufficiente se questa specifica combinazione embed nativo + listener V4 sia compatibile con CAPTCHA attivo. Non attivare il CAPTCHA in produzione senza un test controllato del flusso nativo e del follow-up.
- Turnstile nel branch security viene verificato dopo l'evento di successo del form HubSpot: protegge il backend e la creazione Deal, ma non impedisce al form nativo di creare/aggiornare prima il Contact. Questo limite è esplicitamente documentato nel README del backend.
- La verifica server-side Turnstile è obbligatoria; token sono monouso e scadono dopo 5 minuti secondo la documentazione Cloudflare.

Fonti:
- HubSpot, Prevent and filter spam in form submissions (22 settembre 2026): https://knowledge.hubspot.com/forms/prevent-spam-form-submissions
- Cloudflare, Validate the token (1 dicembre 2026): https://developers.cloudflare.com/turnstile/get-started/server-side-validation/

### CI — ultimo controllo

- Run #139 push (ID `52805494288`) e #140 pull_request (ID `52805501420`) restano `queued`; i job `backend-tests` non hanno ancora iniziato e non è disponibile alcun esito.
- PR #1 resta Draft, aperta e non merged; head aggiornato `eb8be12a22b8e893a6b487892c8a7111e83e2b92`.
