import json
import re
import os

def expand_db():
    origins_path = 'data/noms/origins.json'
    final_path = 'data/noms/final.json'
    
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

    patterns = [
        r"Variante(?:s)? de ([A-Z][a-zà-ÿ-]+)",
        r"Formes voisines : ([A-Z][a-zà-ÿ-]+(?:, [A-Z][a-zà-ÿ-]+)*)",
        r"Diminutif(?:s)? : ([A-Z][a-zà-ÿ-]+(?:, [A-Z][a-zà-ÿ-]+)*)",
        r"Forme francisée : ([A-Z][a-zà-ÿ-]+)",
        r"variantes (?:par métathèse )?de ([A-Z][a-zà-ÿ-]+) et ([A-Z][a-zà-ÿ-]+)",
        r"Dérivé(?:s)? : ([A-Z][a-zà-ÿ-]+(?:, [A-Z][a-zà-ÿ-]+)*)",
        r"Voir ([A-Z][a-zà-ÿ-]+)", # Simplified "Voir X"
        r"équivalent d’([A-Z][a-zà-ÿ-]+)",
        r"correspond à ([A-Z][a-zà-ÿ-]+)"
    ]

    new_names_count = 0
    links_added_count = 0

    for origin_id, text in origins.items():
        extracted_names = []
        for p in patterns:
            matches = re.findall(p, text)
            for m in matches:
                if isinstance(m, tuple):
                    extracted_names.extend([x for x in m if x])
                else:
                    # Handle comma separated lists
                    parts = [x.strip() for x in m.split(',')]
                    extracted_names.extend(parts)

        # Cleanup extracted names (remove common words, only capitalized proper-looking names)
        # Note: names in desc are Capitalized usually
        for raw_name in extracted_names:
            name = raw_name.strip().lower()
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

    # Cleanup existing entries that might have the prefix
    for group in final_data:
        if "unified_text" in group and group["unified_text"].startswith("Mentionné dans l'origine de"):
            # Try to strip the prefix "Mentionné dans l'origine de Oxxxx: "
            # Usually it looks like "Mentionné dans l'origine de O123: [text]"
            match = re.search(r"Mentionné dans l'origine de O\d+: (.*)", group["unified_text"])
            if match:
                group["unified_text"] = match.group(1)

    # Save expanded data
    with open(final_path, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"Expansion complete.")
    print(f"- New groups created: {new_names_count}")
    print(f"- Links added to existing groups: {links_added_count}")
    print(f"Total groups in final.json: {len(final_data)}")

if __name__ == "__main__":
    expand_db()
