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

1. **Ricerca/decisione antispam HubSpot:** verificare le opzioni native disponibili e scegliere una protezione che agisca prima o durante la creazione del Contact. Non modificare HubSpot senza autorizzazione.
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

## 7. Limiti del registro

Questo registro è un checkpoint operativo versionato, non una sincronizzazione automatica con i servizi. I dati dinamici (deploy, variabili, PR, test, CRM) devono essere ricontrollati prima di ogni azione che dipende dal loro stato. Se il registro e il servizio reale non coincidono, prevale lo stato reale e il registro va corretto.
