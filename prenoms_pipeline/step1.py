import json
import re
import networkx as nx
from collections import defaultdict
from tqdm import tqdm
from Levenshtein import distance as lev_dist
from sentence_transformers import SentenceTransformer, util
import torch

def load_data(names_path, origins_path):
    with open(names_path, 'r', encoding='utf-8') as f:
        names_data = json.load(f)
    with open(origins_path, 'r', encoding='utf-8') as f:
        origins_data = json.load(f)
    return names_data, origins_data

def get_etym(text):
    # Regex designed for prenoms.com format
    match = re.search(r"Étymologie\s*:\s*(.*)", text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    # Fallback for surnames (noms de famille) where the whole text is relevant
    return text.strip() if text else ""

def get_signification(text):
    match = re.search(r"Signification\s*[:]\s*([^.]*)", text, re.IGNORECASE)
    if match:
        sig = match.group(1).strip(' "«»').lower()
        if len(sig) > 4: # Avoid too short meanings like "lune"
            return sig
    return ""

def extract_variants_from_text(text, known_names):
    variants = set()
    # Indicators improved to catch "est la forme [langue] de", "est un dérivé de", etc.
    indicators = [
        r"(?:variante[s]?|forme[s]? voisine[s]?|également écrit|rencontré[s]? sous|voir|diminutif[s]?|dérivé[s]?|autre[s]? forme[s]?|francisé[s]?|équivalent[s]?)[\s\w]*[:]\s*",
        r"(?:variante[s]? de|est la forme [\w\s]+ du prénom|est un dérivé du prénom|voir|cf\.?|également|épelé|écrit|ou)\s+"
    ]
    
    for indicator in indicators:
        pattern = indicator + r"([A-Z][a-zà-ÿA-Z\-]+(?:\s*(?:,|et|ou)\s*[A-Z][a-zà-ÿA-Z\-]+)*)"
        matches = re.finditer(pattern, text, flags=re.IGNORECASE)
        for match in matches:
            found_str = match.group(1)
            found_names = re.split(r'\s*(?:,|et|ou)\s*', found_str)
            for fn in found_names:
                clean_name = fn.strip('.,;() ').lower()
                if clean_name in known_names:
                    variants.add(clean_name)
                    
    # Fallback: catch (voir Name) OR (variante de Name)
    paren_matches = re.finditer(r"\(\s*(?:voir|cf\.?|variante de)\s*([A-Z][a-zà-ÿA-Z\-]+)\s*\)", text, flags=re.IGNORECASE)
    for match in paren_matches:
        clean_name = match.group(1).strip().lower()
        if clean_name in known_names:
            variants.add(clean_name)

    return variants

def build_variant_graph(names_data, origins_data):
    """
    Build a graph where nodes are Names.
    Edges are created if:
    1. Names share an Origin.
    2. An Origin text of Name A explicitly mentions Name B.
    """
    G = nx.Graph()
    known_names = set(d['name'].lower() for d in names_data)
    
    # Map origin to list of names
    origin_to_names = defaultdict(list)
    for item in names_data:
        name = item['name'].lower()
        G.add_node(name)
        for org in item['origins']:
            origin_to_names[org].append(name)

    print("Building edges based on shared origins ...")
    for org, names_list in origin_to_names.items():
        for i in range(len(names_list)):
            for j in range(i + 1, len(names_list)):
                G.add_edge(names_list[i], names_list[j])

    print("Building edges based on text mining ...")
    for item in tqdm(names_data, desc="Text mining"):
        name = item['name'].lower()
        for org in item['origins']:
            if org in origins_data:
                text = origins_data[org]
                extracted_variants = extract_variants_from_text(text, known_names)
                for var in extracted_variants:
                    if var != name:
                        G.add_edge(name, var)

    # Levenshtein distance is too risky with 6,000+ names as it creates 
    # giant chain-reaction components (e.g. Marie -> Maria -> Mario -> Dario).
    # We rely instead on text mining and semantic similarity for variants.
    pass

    print("Building edges based on Semantic Similarity (AI) ...")
    name_to_etym = {}
    name_to_sig = {}
    for item in names_data:
        name = item['name'].lower()
        full_text = " ".join([origins_data[o] for o in item['origins'] if o in origins_data])
        
        etym = get_etym(full_text)
        if etym: name_to_etym[name] = etym
            
        sig = get_signification(full_text)
        if sig: name_to_sig[name] = sig

    # Link names with EXACT same signification (cleaned)
    print("Linking names with identical signification ...")
    sig_to_names = defaultdict(list)
    for name, sig in name_to_sig.items():
        sig_to_names[sig].append(name)
    for sig, names_list in sig_to_names.items():
        if len(names_list) > 1:
            for i in range(len(names_list)):
                for j in range(i + 1, len(names_list)):
                    G.add_edge(names_list[i], names_list[j])

    if name_to_etym:
        model = SentenceTransformer('dangvantuan/sentence-camembert-base')
        relevant_names = list(name_to_etym.keys())
        etym_texts = [name_to_etym[n] for n in relevant_names]
        
        print(f"Encoding {len(etym_texts)} etymologies ...")
        embeddings = model.encode(etym_texts, convert_to_tensor=True, show_progress_bar=True)
        
        # Use vectorized filtering to find high similarity pairs quickly
        # This is MUCH faster than nested loops for 21,000+ names
        cos_sim_matrix = util.cos_sim(embeddings, embeddings)
        # Increase threshold to 0.94 to avoid weak semantic links
        indices = torch.nonzero(cos_sim_matrix > 0.94)
        indices = indices[indices[:, 0] < indices[:, 1]]

        print(f"Filtering {len(indices)} pairs for keyword overlap...")
        
        # Stricter roots for semantic overlap
        roots = ['hébreu', 'hébraïque', 'latin', 'grec', 'germanique', 'arabe', 'breton', 'slave', 'celtique', 'normand']
        
        for idx in tqdm(range(len(indices)), desc="Semantic Matching"):
            i, j = indices[idx].tolist()
            n1 = relevant_names[i]
            n2 = relevant_names[j]
            t1 = name_to_etym[n1].lower()
            t2 = name_to_etym[n2].lower()
            
            overlap = any(r in t1 and r in t2 for r in roots)
            if overlap:
                G.add_edge(n1, n2)

    return G, origin_to_names

def group_variants(names_data, origins_data, G):
    """
    Find connected components and use community detection to split giant ones.
    """
    initial_components = list(nx.connected_components(G))
    refined_components = []
    
    print(f"Initial components found: {len(initial_components)}")
    
    for comp in initial_components:
        if len(comp) > 50:
            print(f"Large component found ({len(comp)} names). Applying community detection...")
            subgraph = G.subgraph(comp)
            # Use Louvain to split the giant component into communities
            communities = nx.community.louvain_communities(subgraph, weight=None, seed=42)
            print(f"Split giant component into {len(communities)} sub-clusters.")
            refined_components.extend(communities)
        else:
            refined_components.append(comp)
            
    name_to_origins = {item['name'].lower(): set(item['origins']) for item in names_data}
    
    grouped_results = []
    print(f"Grouping origins for each of the {len(refined_components)} variant groups ...")
    for comp in refined_components:
        comp_origins = set()
        for name in comp:
            comp_origins.update(name_to_origins.get(name, []))
        
        combined_texts = {org: origins_data[org] for org in comp_origins if org in origins_data}
        
        grouped_results.append({
            "variant_names": list(comp),
            "origin_ids": list(comp_origins),
            "combined_texts": combined_texts
        })
        
    return grouped_results

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Group name variants based on text and shared origins.")
    parser.add_argument("--names", type=str, default="data/prenoms/raw.json", help="Path to names JSON file")
    parser.add_argument("--origins", type=str, default="data/prenoms/origins.json", help="Path to origins JSON file")
    parser.add_argument("--output", type=str, default="data/prenoms/grouped.json", help="Path to save output")
    args = parser.parse_args()

    names_path = args.names
    origins_path = args.origins
    output_path = args.output
    
    print(f"Loading data from {names_path} and {origins_path}...")
    names_data, origins_data = load_data(names_path, origins_path)
    
    print("Building graph...")
    G, origin_to_names = build_variant_graph(names_data, origins_data)
    
    print(f"Graph created with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.")
    
    grouped_results = group_variants(names_data, origins_data, G)
    print(f"Total separate variant groups found: {len(grouped_results)}")
    
    # Save the grouped results
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(grouped_results, f, ensure_ascii=False, indent=2)
    print(f"Grouped results saved to {output_path}")

if __name__ == "__main__":
    main()
