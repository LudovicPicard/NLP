"""
Étape 3 – Scraping des prénoms depuis prenoms.com
Utilise aiohttp + asyncio pour des requêtes HTTP concurrentes rapides.
Supporte le mode "Resume" et la sauvegarde périodique.
"""
import os
import re
import json
import hashlib
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from tqdm import tqdm


HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'fr-FR,fr;q=0.9',
}

SECTION_IDS = ['signification', 'caractere', 'provenance', 'histoire', 'etymologie']
SECTION_LABELS = {
    'signification': 'Signification',
    'caractere': 'Personnalité',
    'provenance': 'Origine',
    'histoire': 'Histoire',
    'etymologie': 'Étymologie',
}


def get_origin_id(text):
    return "P" + hashlib.md5(text.encode('utf-8')).hexdigest()[:8]


def load_prenoms_from_csv(csv_path):
    """
    Lit prenoms-2024-dpt.csv et retourne la liste unique des prénoms triés par popularité.
    """
    from collections import defaultdict
    name_counts = defaultdict(int)
    name_sexe = {}

    if not os.path.exists(csv_path):
        return []

    with open(csv_path, 'r', encoding='utf-8') as f:
        header_done = False
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(';')
            if not header_done:
                header_done = True
                continue
            if len(parts) < 5:
                continue
            sexe_code, prenom_raw, valeur_str = parts[0], parts[1], parts[4]

            if prenom_raw in ('_PRENOMS_RARES', 'XXXX', '') or '_' in prenom_raw:
                continue
            try:
                valeur = int(valeur_str)
            except ValueError:
                continue

            prenom = prenom_raw.strip().lower()
            prenom = re.sub(r'[^a-zàâäéèêëîïôùûüç\-]', '', prenom)
            if not prenom or len(prenom) < 2:
                continue

            name_counts[prenom] += valeur
            if prenom not in name_sexe:
                name_sexe[prenom] = 'F' if sexe_code == '2' else 'M'

    sorted_names = sorted(name_counts.items(), key=lambda x: x[1], reverse=True)
    return [(n, name_sexe.get(n, '?')) for n, _ in sorted_names]


def parse_prenom_page(html, prenom):
    soup = BeautifulSoup(html, 'html.parser')
    parts = []
    for sid in SECTION_IDS:
        h2 = soup.find('h2', id=sid)
        if not h2: continue
        parent_div = h2.find_parent('div')
        if not parent_div: continue
        p_tag = parent_div.find('p')
        if not p_tag: continue
        text = re.sub(r'\s+', ' ', p_tag.get_text(separator=' ')).strip()
        if len(text) > 30:
            parts.append(f"{SECTION_LABELS[sid]} : {text}")
    return ' | '.join(parts) if parts else None


async def fetch_prenom(session, semaphore, prenom, sexe):
    url = f'https://www.prenoms.com/prenom/{prenom}.html'
    async with semaphore:
        try:
            async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status != 200:
                    return None
                html = await resp.text()
                text = parse_prenom_page(html, prenom)
                if text and len(text) > 50:
                    return {'name': prenom, 'sexe': sexe, 'text': text}
        except:
            pass
    return None


async def scrape_all(prenoms_to_scrap, scraped_names, scraped_origins, limit, concurrency=10):
    semaphore = asyncio.Semaphore(concurrency)
    connector = aiohttp.TCPConnector(limit=concurrency)
    
    count_new = 0
    save_interval = 200 # Sauvegarder tous les 200 prénoms réussis
    
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [fetch_prenom(session, semaphore, p, s) for p, s in prenoms_to_scrap]
        
        pbar = tqdm(total=len(tasks), desc="Scraping progress", unit="name")
        for coro in asyncio.as_completed(tasks):
            result = await coro
            if result:
                origin_id = get_origin_id(result['text'])
                if origin_id not in scraped_origins:
                    scraped_origins[origin_id] = result['text']
                
                scraped_names.append({
                    'name': result['name'],
                    'sexe': result['sexe'],
                    'origins': [origin_id]
                })
                count_new += 1
                
                if count_new % save_interval == 0:
                    save_data(scraped_names, scraped_origins)
            
            pbar.update(1)
            if limit > 0 and len(scraped_names) >= limit:
                break
        pbar.close()

    return scraped_names, scraped_origins


def save_data(names, origins):
    os.makedirs('data/prenoms', exist_ok=True)
    with open('data/prenoms/raw.json', 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, indent=2)
    with open('data/prenoms/origins.json', 'w', encoding='utf-8') as f:
        json.dump(origins, f, ensure_ascii=False, indent=2)


def build_offline_db(limit=500, csv_path='prenoms-2024-dpt.csv'):
    # 1. Charger l'existant pour le mode Resume
    scraped_names = []
    scraped_origins = {}
    if os.path.exists('data/prenoms/raw.json'):
        with open('data/prenoms/raw.json', 'r', encoding='utf-8') as f:
            scraped_names = json.load(f)
    if os.path.exists('data/prenoms/origins.json'):
        with open('data/prenoms/origins.json', 'r', encoding='utf-8') as f:
            scraped_origins = json.load(f)

    already_done = {n['name'] for n in scraped_names}
    print(f"📊 État initial : {len(already_done)} prénoms déjà scrapés.")

    # 2. Charger les candidats depuis le CSV
    print(f"📂 Lecture du CSV : {csv_path}")
    all_candidates = load_prenoms_from_csv(csv_path)
    
    # Filtrer ceux déjà faits
    prenoms_to_scrap = [(n, s) for n, s in all_candidates if n not in already_done]
    
    # Appliquer la limite globale si spécifiée et > 0
    if limit > 0:
        target_total = limit
        needed = target_total - len(already_done)
        if needed <= 0:
            print("✅ Objectif déjà atteint ou dépassé. Rien à scrapper.")
            return
        prenoms_to_scrap = prenoms_to_scrap[:needed]
    
    if not prenoms_to_scrap:
        print("✅ Tous les prénoms du CSV sont déjà scrapés.")
        return

    print(f"🚀 Scraping de {len(prenoms_to_scrap)} nouveaux prénoms (Total visé : {'tout' if limit==0 else limit})...")

    # 3. Lancer asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        scraped_names, scraped_origins = loop.run_until_complete(
            scrape_all(prenoms_to_scrap, scraped_names, scraped_origins, limit)
        )
    finally:
        loop.close()

    # Sauvegarde finale
    save_data(scraped_names, scraped_origins)
    print(f"\n✅ Terminé : {len(scraped_names)} prénoms au total dans la base.")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=500, help="0 pour tout scrapper")
    parser.add_argument('--csv', type=str, default='prenoms-2024-dpt.csv')
    args = parser.parse_args()
    build_offline_db(limit=args.limit, csv_path=args.csv)
