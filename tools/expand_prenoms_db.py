import json
import re
import os

def expand_db():
    origins_path = 'data/prenoms/origins.json'
    final_path = 'data/prenoms/final.json'
    
    if not os.path.exists(origins_path) or not os.path.exists(final_path):
        print("Error: Missing data files.")
        return

    with open(origins_path, 'r', encoding='utf-8') as f:
        origins = json.load(f)
        
    with open(final_path, 'r', encoding='utf-8') as f:
        final_data = json.load(f)

    # 1. Map existing names to their group index for fast lookup
    name_to_group = {}
    for idx, group in enumerate(final_data):
        for name in group['variant_names']:
            name_to_group[name.lower()] = idx

    # Patterns adapted from step1.py for broader extraction
    patterns = [
        r"(?:variante[s]?|forme[s]? voisine[s]?|également écrit|rencontré[s]? sous|voir|diminutif[s]?|dérivé[s]?|autre[s]? forme[s]?|francisé[s]?|équivalent[s]?)[\s\w]*[:]\s*([A-Z][a-zà-ÿA-Z\-]+(?:\s*(?:,|et|ou)\s*[A-Z][a-zà-ÿA-Z\-]+)*)",
        r"(?:variante[s]? de|est la forme [\w\s]+ du prénom|est un dérivé du prénom|voir|cf\.?|également|épelé|écrit|ou)\s+([A-Z][a-zà-ÿA-Z\-]+(?:\s*(?:,|et|ou)\s*[A-Z][a-zà-ÿA-Z\-]+)*)",
        r"\(\s*(?:voir|cf\.?|variante de)\s*([A-Z][a-zà-ÿA-Z\-]+)\s*\)"
    ]

    new_names_count = 0
    links_added_count = 0

    for origin_id, text in origins.items():
        extracted_names = []
        for p in patterns:
            matches = re.findall(p, text, flags=re.IGNORECASE)
            for m in matches:
                # Handle comma/et/ou separated lists
                parts = re.split(r'\s*(?:,|et|ou)\s*', m)
                extracted_names.extend([x.strip('.,;() ') for x in parts if x])

        # Cleanup extracted names
        for raw_name in extracted_names:
            name = raw_name.lower()
            if len(name) < 2: continue
            
            # If name is in a group, add this origin_id to the group
            if name in name_to_group:
                group_idx = name_to_group[name]
                if origin_id not in final_data[group_idx]['origin_ids']:
                    final_data[group_idx]['origin_ids'].append(origin_id)
                    links_added_count += 1
            else:
                # Create a new group for this name
                final_data.append({
                    "variant_names": [name],
                    "origin_ids": [origin_id],
                    "unified_text": text
                })
                name_to_group[name] = len(final_data) - 1
                new_names_count += 1

    # Save expanded data
    with open(final_path, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"Expansion complete for Prenoms.")
    print(f"- New names/groups created: {new_names_count}")
    print(f"- Links added to existing groups: {links_added_count}")
    print(f"Total entries in final.json: {len(final_data)}")

if __name__ == "__main__":
    expand_db()
