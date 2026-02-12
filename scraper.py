import time
import re
import random
import os
import shutil
from utility import pulisci_importo
from math import ceil
from urllib.parse import urlparse

class NessunLottoTrovato(Exception):
    pass

def classifica_allegato(documento):
    punteggio = [0, 0]
    nome_completo = (documento['nome'] + " " + documento['estensione'] + " " + documento['descrizione']).lower()
    
    
    keywords_compilativi = [
        "modello", "modulo", "dichiarazione", "dgue", "istanza", 
        "domanda", "offerta", "schema", "editabile", "fac-simile", 
        "allegato a", "allegato b", "partecipazione", "economica","firmata",
        "firmati", '.doc', '.docx', '.xls', '.xlsx', '.xml'
    ]
    
    
    keywords_informativi = [
        "bando", "disciplinare", "capitolato", "avviso", "decreto", 
        "determina", "chiarimento", "verbale", "progetto", "disegni", 
        "computo", "relazione", "guue","chiarimenti", "relazione", "chiarimenti",
        '.pdf', '.p7m'
    ]
    
    
    for k in keywords_compilativi:
        if k in nome_completo:
            punteggio[0] +=1
            
    for k in keywords_informativi:
        if k in nome_completo:
            punteggio[1] +=1
            
    if punteggio[0] > punteggio[1]:
        return "compilativi"
    else:
        return "informativi"
    
    

def scarica_documenti(pagina, istanza, lista, root):
    
     
    try:
        y = istanza['bando'].replace(" ", "_")
        caratteri_validi = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_")
        y = "".join([c for c in y if c in caratteri_validi])
        if len(y) > 60:
            y = y[:60] + "_etc"
        cartella_bando = os.path.join(root, y)
        if os.path.exists(cartella_bando):
            shutil.rmtree(cartella_bando) 
        os.makedirs(cartella_bando)

        b_t="div.card-gara-restyle"
        try:
            pagina.wait_for_selector(b_t, state="visible", timeout=10000)
        except:
            raise NessunLottoTrovato
            
           
        
        
        numero_locators= pagina.locator(b_t).count()
        base=pagina.locator(b_t)

        print(f"  -> Trovati {numero_locators} documenti nel DOM.")
        
        for i in range(numero_locators):
            dati_doc=istanza.copy()
            base_i=base.nth(i)

            try:
                nome_loc = base_i.locator('button[ng-if="obj.descrizione"]')
                if nome_loc.count() > 0:
                    dati_doc['nome'] = nome_loc.inner_text().strip()
            
            except Exception:
                pass
            
            
            try:
                desc_loc = base_i.locator('p.color-font-black.clamp-1.p-document')
                if desc_loc.count() > 0:
                    dati_doc['descrizione'] = desc_loc.inner_text().strip()
            
            except Exception:
                pass
            
            try:
                h=base_i.locator("img").first
                src_url = h.get_attribute("src")
                nome_icona = src_url.split("/")[-1]
                est_loc = nome_icona.split(".")[0]
                dati_doc['estensione']= est_loc
            except Exception:
                pass

            
            try:
                dati_doc['categoria']=classifica_allegato(dati_doc)
            except Exception:
                pass
            
            try:
                
                selettore_click = "a[data-ng-click^='getDocumentazione']" 
                selettore_href  = "a[href*='getDocGara']"                  
                selettrore_im= "a:has(img)"                           
                selettore_bu=  "button:has(img)"
                
                selettore_combinato = f"{selettore_click}, {selettore_href}, {selettrore_im}, {selettore_bu}"

                
                bott_loc = base_i.locator(selettore_combinato).first
                
                with pagina.expect_download(timeout=15000) as download_info:    
                    bott_loc.dispatch_event("click")
                
                download = download_info.value
                
                temp_name= download.suggested_filename
                temp_name= temp_name.replace(" ", "_")
                temp_name = "".join([c for c in temp_name if c in caratteri_validi])
                if len(temp_name) > 60:
                    temp_name = temp_name[:60] + "_etc"

                destination = os.path.join(cartella_bando, temp_name)
                download.save_as(destination)
                
                dati_doc['percorso']=destination

            
            except Exception as e:
                print(f" Errore download: {e}")
            lista.append(dati_doc)   

    except Exception as e:
        print(f"[!] Info: Bando senza documenti: {e}")
        lista.append(istanza)
    


def ottieni_bottoni(p, bottoni, flag):

    if flag==1:
        lista = p.locator('li.page-item:not(.disabled)[ng-repeat^="page in pagesLotti"]').all()
    else:
        lista = p.locator('li.page-item:not(.disabled)[ng-repeat^="page in pagine"]').all()
    
    
    tuple = []
    for b in lista:
        txt = b.locator('a').text_content().strip()
        if txt.isdigit():
            tuple.append((int(txt), b))

    tuple.sort(key=lambda x: x[0])

    lista_ord = [x[1] for x in tuple]
    bottoni[:]= lista_ord[1:]
       

def estrai_campi_header(pagina, istanza):

    try:
                
        def estrai(label_text):
            
            el = pagina.locator("span.initiave-item__text", has_text=label_text).first
            if el.count() > 0:
                txt = el.locator("xpath=..").inner_text()
                
                return txt.replace(label_text, "").strip()
            return None

        

        
        val = estrai("Tipologia contratto")
        if val: istanza['categoria'] = val
        
        val = estrai("Lotti")
        if val: istanza['n_lotti'] = pulisci_importo(val)


        try:
            sa_loc = pagina.locator('div.scheda-bando-header-info__item-key:has(div[aria-label="Stazione appaltante"]) .scheda-bando-header-info__item-value')
            
            if sa_loc.count() > 0:
                istanza['sa'] = sa_loc.inner_text().strip()
        except:
            pass
        
        try:
            last_date_loc = pagina.locator("div.timeline-container time").last

            if last_date_loc.count() > 0:
                istanza['data_ultimo_update']= last_date_loc.inner_text().strip()
        except:
            pass

    except Exception as e:
        print(f"      [!] Errore header: {e}")
    return

def estrai_campi_lotti(pagina, istanza, lista):
    lotti_trovati = False
    try:
        bottoni=[]
        ottieni_bottoni(pagina, bottoni,1)
        
        print(f"Numero di pagine effettive: {len(bottoni)+1}")
        for j in range(len(bottoni)+1):

            lotti_locators = pagina.locator("div.boxLotti.boder-acordion-lotti").all()
            if lotti_locators==[]:
                raise NessunLottoTrovato
            print(f"  -> Trovati {len(lotti_locators)} lotti nel DOM.")

            for i, lotto in enumerate(lotti_locators):
                dati_lotto = istanza.copy()
        
                try:
                    cig_loc = lotto.locator('div[aria-label="CIG"] .info-table-lotti span')
                    if cig_loc.count() > 0:
                        dati_lotto['cig'] = cig_loc.inner_text().strip()
            
                except Exception:
                    pass

                
                try:
                    importo_loc = lotto.locator('div[aria-label="Base d\'Asta"] .info-table-lotti')
                    if importo_loc.count() > 0:
                        raw_text = importo_loc.inner_text().strip()
                        dati_lotto['importo'] = pulisci_importo(raw_text)
                    
                except Exception:
                    pass

                #controlla
                try:
                    crit_loc = lotto.locator('div[aria-label="Criterio di Aggiudicazione"] .info-table-lotti')
                    if crit_loc.count() > 0:
                        dati_lotto['aggiudicazione'] = crit_loc.inner_text().strip()
                
                except Exception:
                    pass
                
                

                dati_lotto['stato'] = 'Attivo'
                lista.append(dati_lotto)

            if(j<len(bottoni)):
                bottoni[j].locator("a.page-link").click()
            

    except Exception as e:
        print(f"      [!] Info: Bando senza lotti: {e}")
        lista.append(istanza)

    return


def estrai_dettagli(page, url, bando_incompleto, lista_accumulo, doc_incompleto, lista_documenti, root):
    print(f"   [>>] Analisi dettaglio: {url}...")
    record_corrente = bando_incompleto.copy()
    default_fields = {
        'cig': 'N/D', 'cpv': 'N/D', 'rup': 'N/D', 'luogo': 'N/D',
        'importo': 0.0, 'numero_bando': 'N/D', 'settore':'N/D',
        'categoria': 'N/D', 'sa':'N/D', 'piattaforma': 'N/D', 'data_ultimo_update': 'N/D',
        'd_valutazione': 'N/D', 'aggiudicazione': 'N/D', 'durata_contratto': 0.0, 'n_lotti':0.0, 'mail':'N/D',
    }

    doc_corrente= doc_incompleto.copy()
    doc_fields={
        'nome': 'N/D', 'estensione':'N/D', 'percorso': 'N/D', 'descrizione': 'N/D', 'categoria':'N/D'
    }


    for k, v in default_fields.items():
        if k not in record_corrente:
            record_corrente[k] = v

    for k, v in doc_fields.items():
        if k not in doc_corrente:
            doc_corrente[k] = v

    try:
        page.goto(url)
        
        page.wait_for_selector("h2.scheda-bando-header__title", timeout=15000)
                
        estrai_campi_header(page, record_corrente)

        estrai_campi_lotti(page, record_corrente, lista_accumulo)

        scarica_documenti(page, doc_corrente, lista_documenti, root)

    except Exception as e:
        print(f"   [!] Errore pagina dettaglio: {e}")
        lista_accumulo.append(bando_incompleto)
        lista_documenti.append(doc_incompleto)
    return 




def trova_bandi(p,testo, contesto, root):
    url = "https://www.acquistinretepa.it/opencms/opencms/vetrina_bandi.html"
    base_url = "https://www.acquistinretepa.it"
    page=contesto.new_page()
    page.goto(url)
    time.sleep(random.uniform(8, 15))
    if testo!=None:
        
        page.locator("button.btn-default", has_text=testo).click()
        
        try:
            bottone_modale = page.wait_for_selector("button.btn-primary:has-text('CONFERMA E PROSEGUI')", state="visible", timeout=5000)
            bottone_modale.click()
            time.sleep(random.uniform(8, 15))
        
        except TimeoutError:
            print("--- [INFO] Il modale non è apparso")
            
            
    
    print("Pagina caricata. Inizio estrazione dati...") 
    
    
    
    dati_finali=[]
    docs_finali=[]
    
    testo1 = page.locator("p.results-range").inner_text()
    match = re.search(r"di\s+(\d+)", testo1)
    numero = int(match.group(1))
    iterazioni=ceil(numero/20)-1
    print(f"Numero di pagine effettive: {iterazioni+1} con {numero} bandi")

    for j in range(iterazioni+1):
        #page.wait_for_selector("a.text-bandi-title", state="visible", timeout=20000)
        items = page.locator("a.text-bandi-title").all()  
        print(f"Trovati {len(items)} bandi nella pagina.")
        dati_estratti = []
        docs_list=[]
        for item in items:
            try:
                
                titolo = item.inner_text().strip()
                
                
                relative_link = item.get_attribute("href")
                
                
                if relative_link:
                    link_completo = base_url + relative_link if relative_link.startswith("/") else relative_link
                else:
                    link_completo = "N/D"

                

                riga_contenitore = item.locator("xpath=ancestor::div[contains(@class, 'row')][1]")
                
                
                data_pubb = None
                try:
                    el_pubb = riga_contenitore.locator("p", has_text="Attivo dal").locator("span.font-bold").first
                    if el_pubb.count() > 0:
                        data_pubb = el_pubb.inner_text().strip()
                except:
                    pass

                
                data_scad = None
                try:
                    
                    el_scad = riga_contenitore.locator("p", has_text="al").filter(has_not_text="Attivo").locator("span.font-bold").first
                    if el_scad.count() > 0:
                        data_scad = el_scad.inner_text().strip()
                except:
                    pass
                el_tip= None
                try:
                    
                    el_tip = riga_contenitore.locator("div[data-ng-class] span.ng-binding").first
                    if el_tip.count() > 0:
                        el_tip = el_tip.inner_text().strip()
                except:
                    pass
                dominio = urlparse(base_url).netloc
                el_piatt=dominio.split('.')[1]

                record = {
                    'titolo': titolo,         
                    'scadenza': data_scad,        
                    'link': link_completo,
                    'stato': 'Attivo',
                    'pubblicazione': data_pubb,
                    'tipo_appalto': el_tip,
                    'piattaforma': el_piatt
                }

                docs_record={
                    'bando': titolo,
                    'linkB': link_completo
                }
                
                dati_estratti.append(record)
                docs_list.append(docs_record)

                p_date = data_pubb if data_pubb else "??"
                s_date = data_scad if data_scad else "??"
                print(f"-> {titolo[:40]}... | Pub: {p_date} | Scad: {s_date}")
                
            except Exception as e:
                print(f"Errore su una riga: {e}")
                continue

        
        
        
        print(f"Inizio estrazione dettaglio per {len(dati_estratti)} gare...")
        for i, (bando, doc) in enumerate(zip(dati_estratti, docs_list)):
            print(f"Processing {i+1}/{len(dati_estratti)}: {bando['titolo'][:30]}...")
            nuova_pagina = page.context.new_page()
            estrai_dettagli(nuova_pagina, bando['link'], bando, dati_finali, doc,docs_finali, root)
            nuova_pagina.close()
            
            time.sleep(random.uniform(1.0, 2.0)) 
        
        #controlla
        #if j==0:
        #    break

        if(j<iterazioni):
            page.locator('li.page-item:not(.disabled)[ng-repeat^="page in pagine"] a.page-link', has_text=str(j+2)).click()
        
        time.sleep(random.uniform(8, 15))    
                
    page.close()
    return dati_finali, docs_finali