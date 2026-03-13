import json
import re
import os

def extract_departments():
    import os
    print(f"Current Working Directory: {os.getcwd()}")
    
    # Try multiple common possible paths
    possible_paths = [
        'data/noms/origins.json',
        'c:/Users/ludop/OneDrive/Documents/Cours/Sup de Vinci/NLP/Projet/data/noms/origins.json',
        '../data/noms/origins.json'
    ]
    
    origins_path = None
    for p in possible_paths:
        if os.path.exists(p):
            origins_path = p
            print(f"Found origins at: {p}")
            break
            
    if not origins_path:
        print("COULD NOT FIND origins.json anywhere!")
        return

    output_path = origins_path.replace('origins.json', 'origin_departments.json')

    with open(origins_path, 'r', encoding='utf-8') as f:
        origins = json.load(f)

    # Comprehensive Department Mapping
    DPT_MAP = {
        "Ain": "01", "Aisne": "02", "Allier": "03", "Alpes-de-Haute-Provence": "04", "Hautes-Alpes": "05",
        "Alpes-Maritimes": "06", "Ardèche": "07", "Ardennes": "08", "Ariège": "09", "Aube": "10",
        "Aude": "11", "Aveyron": "12", "Bouches-du-Rhône": "13", "Calvados": "14", "Cantal": "15",
        "Charente": "16", "Charente-Maritime": "17", "Cher": "18", "Corrèze": "19", "Corse-du-Sud": "2A",
        "Haute-Corse": "2B", "Côte-d'Or": "21", "Côtes-d'Armor": "22", "Creuse": "23", "Dordogne": "24",
        "Doubs": "25", "Drôme": "26", "Eure": "27", "Eure-et-Loir": "28", "Finistère": "29",
        "Gard": "30", "Haute-Garonne": "31", "Gers": "32", "Gironde": "33", "Hérault": "34",
        "Ille-et-Vilaine": "35", "Indre": "36", "Indre-et-Loire": "37", "Isère": "38", "Jura": "39",
        "Landes": "40", "Loir-et-Cher": "41", "Loire": "42", "Haute-Loire": "43", "Loire-Atlantique": "44",
        "Loiret": "45", "Lot": "46", "Lot-et-Garonne": "47", "Lozère": "48", "Maine-et-Loire": "49",
        "Manche": "50", "Marne": "51", "Haute-Marne": "52", "Mayenne": "53", "Meurthe-et-Moselle": "54",
        "Meuse": "55", "Morbihan": "56", "Moselle": "57", "Nièvre": "58", "Nord": "59",
        "Oise": "60", "Orne": "61", "Pas-de-Calais": "62", "Puy-de-Dôme": "63", "Pyrénées-Atlantiques": "64",
        "Hautes-Pyrénées": "65", "Pyrénées-Orientales": "66", "Bas-Rhin": "67", "Haut-Rhin": "68", "Rhône": "69",
        "Haute-Saône": "70", "Saône-et-Loire": "71", "Sarthe": "72", "Savoie": "73", "Haute-Savoie": "74",
        "Paris": "75", "Seine-Maritime": "76", "Seine-et-Marne": "77", "Yvelines": "78", "Deux-Sèvres": "79",
        "Somme": "80", "Tarn": "81", "Tarn-et-Garonne": "82", "Var": "83", "Vaucluse": "84",
        "Vendée": "85", "Vienne": "86", "Haute-Vienne": "87", "Vosges": "88", "Yonne": "89",
        "Territoire de Belfort": "90", "Essonne": "91", "Hauts-de-Seine": "92", "Seine-Saint-Denis": "93",
        "Val-de-Marne": "94", "Val-d'Oise": "95", "Guadeloupe": "971", "Martinique": "972",
        "Guyane": "973", "La Réunion": "974", "Mayotte": "976"
    }

    # Region to Departments Mapping
    REGION_MAP = {
        "Bretagne": ["22", "29", "35", "56"],
        "Picardie": ["02", "60", "80"],
        "Massif Central": ["03", "12", "15", "19", "23", "43", "48", "63"],
        "Alsace": ["67", "68"],
        "Lorraine": ["54", "55", "57", "88"],
        "Normandie": ["14", "27", "50", "61", "76"],
        "Auvergne": ["03", "15", "43", "63"],
        "Limousin": ["19", "23", "87"],
        "Savoie": ["73", "74"],
        "Champagne": ["08", "10", "51", "52"],
        "Bourgogne": ["21", "58", "71", "89"],
        "Languedoc": ["11", "30", "34", "48", "66"],
        "Roussillon": ["66"],
        "Provence": ["04", "05", "06", "13", "83", "84"],
        "Gascon": ["32", "40", "64", "65"], # Gascogne
        "Béarn": ["64"],
        "Pays de Caux": ["76"],
        "Vendée": ["85"], # already in DPT_MAP, but just in case
        "Rouergue": ["12"]
    }

    # International Country Mapping (Lat/Lon)
    COUNTRY_MAP = {
        "Italie": [41.8719, 12.5674],
        "Espagne": [40.4637, -3.7492],
        "Allemagne": [51.1657, 10.4515],
        "Belgique": [50.5039, 4.4699],
        "Suisse": [46.8182, 8.2275],
        "Portugal": [39.3999, -8.2245],
        "Angleterre": [52.3555, -1.1743],
        "Écosse": [56.4907, -4.2026],
        "Irlande": [53.4129, -8.2439],
        "Maroc": [31.7917, -7.0926],
        "Algérie": [28.0339, 1.6596],
        "Tunisie": [33.8869, 9.5375],
        "Pologne": [51.9194, 19.1444],
        "Russie": [61.5240, 105.3188],
        "Canada": [56.1304, -106.3468],
        "Québec": [52.9399, -73.5491],
        "Sicile": [37.5990, 14.0154],
        "Lazio": [41.8919, 12.5113],
        "Lombardie": [45.4791, 9.8453]
    }

    output_path = origins_path.replace('origins.json', 'origin_departments.json')

    with open(origins_path, 'r', encoding='utf-8') as f:
        origins = json.load(f)

    mapping = {}
    
    for origin_id, text in origins.items():
        depts = []
        countries = []
        
        # 1. Look for numbers in parentheses
        matches = re.findall(r'\(([^)]+)\)', text)
        for match in matches:
            numbers = re.findall(r'\b(\d{2,3}|2A|2B)\b', match)
            for d in numbers:
                if len(d) == 1: depts.append(f"0{d}")
                else: depts.append(d)
        
        # 2. Look for explicit department names (with word boundaries)
        for dpt_name, code in DPT_MAP.items():
            pattern = r'\b' + re.escape(dpt_name) + r'\b'
            if re.search(pattern, text, re.I):
                depts.append(code)
                
        # 3. Look for region names (with word boundaries)
        for region_name, region_codes in REGION_MAP.items():
            pattern = r'\b' + re.escape(region_name) + r'\b'
            if re.search(pattern, text, re.I):
                depts.extend(region_codes)

        # 4. Look for international countries/regions
        for country_name, coords in COUNTRY_MAP.items():
            pattern = r'\b' + re.escape(country_name) + r'\b'
            if re.search(pattern, text, re.I):
                countries.append({"name": country_name, "lat": coords[0], "lon": coords[1]})

        if depts or countries:
            mapping[origin_id] = {
                "dpts": list(set(depts)),
                "countries": countries
            }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    
    print(f"Successfully processed {len(mapping)} origins and saved to {output_path}")

if __name__ == "__main__":
    extract_departments()
