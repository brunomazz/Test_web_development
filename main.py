from scraper import trova_bandi
from database import popola_database, setup_database, pulisci_database
from playwright.sync_api import sync_playwright
from utility import inizia_connessione, trova, setup_cartelle
import time


if __name__ == "__main__":
    while(True):

        connection = setup_database()
        print("Database connesso.")
        root=setup_cartelle()
        with sync_playwright() as p:
            contesto, web=inizia_connessione(p)

            categorie=trova()
            
            for categoria in categorie:
                
                start_time = time.time()
                dati, documenti = trova_bandi(p,categoria, contesto, root)
                
                if dati:
                    popola_database(connection, dati, documenti)
                else:
                    print("Nessun dato trovato o errore nel sito.")
                print("--- %s seconds ---" % (time.time() - start_time))
            
            start_time = time.time()
            dati, documenti= trova_bandi(p, None, contesto, root)
            web.close()
            if dati:
                popola_database(connection, dati, documenti)
                    
            else:
                print("Nessun dato trovato o errore nel sito.")
            pulisci_database(connection)
            connection.close()
            print("--- %s seconds ---" % (time.time() - start_time))
        time.sleep(21000)
    