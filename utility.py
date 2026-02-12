import re
import os
import shutil

def pulisci_importo(testo):
    if not testo: return 0.0
    try:
        clean = re.sub(r'[^\d,]', '', testo)
        clean = clean.replace(',', '.')
        return float(clean)
    except:
        return 0.0
    

def inizia_connessione(p):
    
    print("Avvio il browser...")
       
    browser = p.chromium.launch(headless=True) #fa apparire il browser
    context = browser.new_context() 
    page = context.new_page()
    #print(f"Mi collego a: {url_mef}")
    #page.goto(url_mef)
    #il sito usa Angular
    try:
        #page.wait_for_selector('a.text-bandi-title', timeout=20000) 
        return context,browser
    except:
        print("Il sito ci sta mettendo troppo.")
        browser.close()
        return []
    
def trova():
    #apre 2 nuove pagine  
    return "RDO APERTE","ALTRI BANDI"


def setup_cartelle():
    base_path = os.getcwd()
    root_folder = os.path.join(base_path, "Documenti_Scaricati")
    if os.path.exists(root_folder):
        shutil.rmtree(root_folder)
    os.makedirs(root_folder)
    return root_folder