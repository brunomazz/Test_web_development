import sqlite3
from datetime import datetime

def setup_database():
    conn = sqlite3.connect('gare_appalto.db')
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS bandi ( 
        titolo TEXT , 
        tipo TEXT,
        categoria TEXT, 
        luogo TEXT,
        SA TEXT,
        piattaforma TEXT,
        CPV TEXT, 
        data_pubblicazione DATE, 
        data_ultimo_update DATE,
        data_scadenza DATE, 
        tipologia_settore TEXT,
        link_bando TEXT PRIMARY KEY,
        stato TEXT,
        data_aggiornamento TIMESTAMP,
        data_valutazione DATE,
        durata_contratto REAL,
        numero_lotti REAL,
        mail TEXT,
        RUP TEXT
        
    )
    ''')


    cursor.execute('''
    CREATE TABLE IF NOT EXISTS lotti (
        CIG TEXT,
        Criterio_aggiudicazione TEXT,
        link_bando TEXT,
        importo REAL,
        PRIMARY KEY (link_bando, CIG),
        FOREIGN KEY(link_bando) REFERENCES bandi(link_bando) ON DELETE CASCADE
    )
    ''')


    cursor.execute('''
    CREATE TABLE IF NOT EXISTS documenti (
        link_bando TEXT,
        File TEXT,
        Estensione TEXT,
        Percorso_PC TEXT,
        Testo TEXT,
        Categoria TEXT,
        PRIMARY KEY (link_bando, File),
        FOREIGN KEY(link_bando) REFERENCES bandi(link_bando) ON DELETE CASCADE
    )
    ''')


    cursor.execute("CREATE TEMP TABLE IF NOT EXISTS link_attivi (link TEXT PRIMARY KEY)")
    cursor.execute("DELETE FROM link_attivi") # Per sicurezza, se stiamo riusando la connessione
        
    conn.commit()
    return conn




def popola_database(conn, dati, documenti):
    cursor = conn.cursor()
    conta_bandi_aggiornati = 0
    
    print(f"DEBUG: La funzione ha ricevuto {len(dati)} elementi.")
    
    print("Salvataggio nel DB...")
    try:
        with conn:
            #cursor.execute("CREATE TABLE IF NOT EXISTS link_attivi (link TEXT PRIMARY KEY)")
            #cursor.execute("DELETE FROM link_attivi") era anche TEMP
            lista_link = [(d['link'],) for d in dati]
            cursor.executemany("INSERT OR IGNORE INTO link_attivi (link) VALUES (?)", lista_link)
            for elemento in dati:
                    
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute('''
                INSERT INTO bandi (titolo, tipo, categoria, luogo, SA, piattaforma, CPV, data_pubblicazione, data_ultimo_update, data_scadenza, tipologia_settore, link_bando, stato, data_aggiornamento, data_valutazione, durata_contratto, numero_lotti, mail, RUP)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(link_bando) DO UPDATE SET
                    -- Aggiorniamo i campi che potrebbero cambiare nel tempo
                    titolo = excluded.titolo,
                    tipo = excluded.tipo,
                    categoria= excluded.categoria,
                    luogo= excluded.luogo,
                    SA=excluded.SA,
                    piattaforma=excluded.piattaforma,
                    CPV=excluded.CPV,
                    data_pubblicazione= excluded.data_pubblicazione,
                    data_ultimo_update= excluded.data_ultimo_update,
                    data_scadenza = excluded.data_scadenza,
                    tipologia_settore= excluded.tipologia_settore,
                    stato = excluded.stato,
                    data_valutazione= excluded.data_valutazione,
                    durata_contratto= excluded.durata_contratto,
                    numero_lotti= excluded.numero_lotti,
                    mail=excluded.mail,
                    RUP = excluded.RUP
                            
                ''', (
                    elemento['titolo'], 
                    elemento.get('tipo_appalto','N/D'),      
                    elemento.get('categoria','N/D'),
                    elemento.get('luogo', 'N/D'),
                    elemento.get('sa', 'N/D'),                
                    elemento.get('piattaforma', 'N/D'),       
                    elemento.get('cpv', 'N/D'),
                    elemento.get('pubblicazione','N/D'),    
                    elemento.get('data_ultimo_update', None), 
                    elemento.get('scadenza','N/D'),           
                    elemento.get('settore', 'N/D'),           
                    elemento['link'], 
                    elemento.get('stato','N/D'),
                    elemento.get('data_aggiornamento', now),              
                    elemento.get('d_valutazione', None),              
                    elemento.get('durata_contratto', 0.0),
                    elemento.get('n_lotti',0.0),               
                    elemento.get('mail', 'N/D'),
                    elemento.get('rup', 'N/D')
                ))
                conta_bandi_aggiornati += 1

                cig = elemento.get('cig')
                

                if cig and cig != 'N/D':
                    cursor.execute('''
                    INSERT INTO lotti (CIG, link_bando, importo, Criterio_aggiudicazione)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(link_bando, CIG) DO UPDATE SET 
                        importo = excluded.importo,
                        Criterio_aggiudicazione= excluded.Criterio_aggiudicazione
                    ''', (
                        cig,
                        elemento['link'],
                        elemento.get('importo', 0.0),
                        elemento.get('aggiudicazione', 'N/D')

                    ))
                

            for elemento in documenti:

                cursor.execute('''
                INSERT INTO documenti (link_bando, File, Estensione, Percorso_PC, Testo, Categoria)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(link_bando, File ) DO UPDATE SET
                    -- Aggiorniamo i campi che potrebbero cambiare nel tempo
                    Estensione=excluded.Estensione,
                    Percorso_PC=excluded.Percorso_PC,
                    Testo=excluded.Testo,
                    Categoria=excluded.Categoria
                            
                ''', (
                    elemento['linkB'],
                    elemento.get('nome','N/D'),
                    elemento.get('estensione','N/D'),
                    elemento.get('percorso','N/D'),
                    elemento.get('descrizione','N/D'),
                    elemento.get('categoria','N/D')
                ))

           
            print(f"Inseriti/Aggiornati: {conta_bandi_aggiornati}")
            
            print(f"--- FINITO ---")
            
                
    except sqlite3.Error as e:
        conn.rollback()
        print(f"Errore SQL: {e}")

    
    
def pulisci_database(conn):
    cursor = conn.cursor()
    with conn:
            cursor.execute('''
            DELETE FROM bandi 
            WHERE link_bando NOT IN (SELECT link FROM link_attivi)
            ''')
            
            deleted_count = cursor.rowcount
            print(f"--- PULIZIA COMPLETATA ---")
            print(f"Cancellati (non più sul sito): {deleted_count}")
            print(f"--- FINITO ---")
            cursor.execute("DROP TABLE link_attivi")
            
            