import json
import os
import re
import pandas as pd
from collections import defaultdict

class DataLoader:
    def __init__(self, prenoms_path='data/prenoms/final.json', noms_path='data/noms/final.json', stats_path='prenoms-2024-dpt.csv'):
        self.prenoms_path = prenoms_path
        self.noms_path = noms_path
        self.stats_path = stats_path
        
        self.prenoms_data = []
        self.noms_data = []
        self.stats_df = None
        
        # Internal indexing for search
        self.prenoms_index = {} # name -> cluster_data
        self.noms_index = {}    # name -> cluster_data
        self.origin_dept_mapping = {} # origin_id -> [dept_codes]
        
        self.load_data()

    def load_data(self):
        # Load First Names
        if os.path.exists(self.prenoms_path):
            with open(self.prenoms_path, 'r', encoding='utf-8') as f:
                self.prenoms_data = json.load(f)
                for cluster in self.prenoms_data:
                    for name in cluster.get('variant_names', []):
                        self.prenoms_index[name.lower()] = cluster
        
        # Load Surnames
        if os.path.exists(self.noms_path):
            with open(self.noms_path, 'r', encoding='utf-8') as f:
                self.noms_data = json.load(f)
                for cluster in self.noms_data:
                    for name in cluster.get('variant_names', []):
                        self.noms_index[name.lower()] = cluster
                        
        # Load Origin -> Department Mapping
        origin_mapping_path = 'data/noms/origin_departments.json'
        if os.path.exists(origin_mapping_path):
            with open(origin_mapping_path, 'r', encoding='utf-8') as f:
                self.origin_dept_mapping = json.load(f)
                        
        # Load Stats (First names geographical data)
        if os.path.exists(self.stats_path):
            # Using chunking or specifying dtypes to speed up large CSV load if necessary
            # For now, standard load as it's ~80MB
            try:
                self.stats_df = pd.read_csv(self.stats_path, sep=';', dtype={'dpt': str})
            except Exception as e:
                print(f"Error loading stats: {e}")

    def search_prenom(self, query):
        query = query.lower().strip()
        
        # Helper to find if a query is the "main subject" of a section
        def get_priority(section_text, q):
            text = section_text.lower().strip()
            q = q.lower()
            
            def is_subject(cand, query):
                pattern = r'^' + re.escape(query) + r'(?:\s|:|$)'
                return bool(re.match(pattern, cand))

            q_pattern = r'\b' + re.escape(q) + r'\b'
            
            if is_subject(text, q): return 15
            
            markers = {"signification": 10, "personnalité": 9, "personnalitú": 9, 
                       "histoire": 8, "étymologie": 5, "útymologie": 5}
            
            best_marker_score = 0
            for m, m_weight in markers.items():
                if f"{m} :" in text:
                    after_marker = text.split(f"{m} :", 1)[-1].strip()
                    if is_subject(after_marker, q) or \
                       after_marker.startswith("le prénom " + q + " ") or \
                       after_marker.startswith("le prÚnom " + q + " ") or \
                       after_marker == "le prÚnom " + q or \
                       after_marker == "le prénom " + q:
                        best_marker_score = max(best_marker_score, m_weight + 5)
                    elif re.search(q_pattern, after_marker[:60]):
                        best_marker_score = max(best_marker_score, m_weight + 2)
                        
            if best_marker_score > 0: return best_marker_score
            if re.search(q_pattern, text):
                if text.find(q) < 50: return 5
                return 2
            return 0

        cluster = self.prenoms_index.get(query)
        
        # 1. Fallback for hyphenated names (e.g. Jean-Corentin)
        if not cluster and '-' in query:
            parts = [p.strip() for p in query.split('-') if p.strip()]
            if len(parts) >= 2:
                query_upper = query.upper()
                has_stats = self.stats_df is not None and not self.stats_df[self.stats_df['prenom'] == query_upper].empty
                
                combined_cluster = {
                    "variant_names": [query.title()],
                    "origin_ids": [],
                    "unified_text": ""
                }
                
                if not has_stats:
                    combined_cluster["unified_text"] = "*(Note : Ce prénom composé n'a pas été trouvé dans les registres de naissance officiels, voici l'étymologie de ses composants)*\n\n"
                
                found_any = False
                for p in parts:
                    comp_cluster = self.prenoms_index.get(p.lower())
                    if comp_cluster:
                        found_any = True
                        combined_cluster["variant_names"].extend(comp_cluster.get("variant_names", []))
                        combined_cluster["origin_ids"].extend(comp_cluster.get("origin_ids", []))
                        
                        # Use priority to pick ONLY sections about the specific component
                        all_secs = comp_cluster.get('unified_text', '').split('|')
                        scored_secs = []
                        for s in all_secs:
                            score = get_priority(s, p)
                            if score >= 10: # Only very high priority (Subject/Marker subject)
                                # Filter further for only Signification/Etymologie within those subjects
                                if any(m in s.lower() for m in ["signification", "étymologie", "útymologie"]):
                                    scored_secs.append((score, s.strip()))
                        
                        scored_secs.sort(key=lambda x: x[0], reverse=True)
                        final_secs = [x[1] for x in scored_secs[:1]] # Take only the BEST one
                        
                        header = f"### {p.title()}"
                        desc = "\n".join(final_secs) if final_secs else "Origine non détaillée."
                        combined_cluster["unified_text"] += f"{header}\n{desc}\n\n"
                
                if found_any:
                    combined_cluster["variant_names"] = list(dict.fromkeys(combined_cluster["variant_names"]))
                    combined_cluster["origin_ids"] = list(dict.fromkeys(combined_cluster["origin_ids"]))
                    cluster = combined_cluster

        # 2. Fallback for names in stats but without etymology (e.g. modern rare names)
        if not cluster:
            if self.stats_df is not None:
                query_upper = query.upper()
                if not self.stats_df[self.stats_df['prenom'] == query_upper].empty:
                    cluster = {
                        "variant_names": [query.title()],
                        "origin_ids": [],
                        "unified_text": "Ce prénom est présent dans les registres de naissance officiels (INSEE), mais son étymologie détaillée n'est pas encore indexée dans notre base historique."
                    }

        if cluster:
            sections = cluster.get('unified_text', '').split('|')
            best_section = ""
            
            matches = []
            for i, section in enumerate(sections):
                score = get_priority(section, query)
                if score > 0:
                    matches.append((score, section.strip(), i))
            
            matches.sort(key=lambda x: x[0], reverse=True)
            
            if matches:
                score, best_section, index_of_best = matches[0]
                if index_of_best + 1 < len(sections):
                    next_sec = sections[index_of_best + 1].strip()
                    if next_sec.lower().startswith("personnalité") or next_sec.lower().startswith("histoire"):
                        best_section += " | " + next_sec

            variants = cluster.get('variant_names', [])
            
            def similarity(s1, s2):
                if s1 == s2: return 0
                import Levenshtein
                return Levenshtein.distance(s1, s2)

            try:
                sorted_variants = sorted(variants, key=lambda x: similarity(x.lower(), query))
                display_variants = sorted_variants[:5]
                if query.capitalize() not in display_variants and query.upper() not in display_variants:
                    display_variants = [v for v in variants if v.lower() == query] + [v for v in display_variants if v.lower() != query]
                    display_variants = display_variants[:5]
            except ImportError:
                display_variants = variants[:5]

            return {
                "cluster": cluster,
                "display_variants": display_variants,
                "matched_name": query,
                "highlight_section": best_section if best_section else cluster.get('unified_text', '').split('|')[0]
            }
        return None
        return None

    def search_nom(self, query):
        query = query.lower().strip()
        cluster = self.noms_index.get(query)
        if cluster:
            variants = cluster.get('variant_names', [])
            return {
                "cluster": cluster,
                "display_variants": variants[:5],
                "matched_name": query,
                "highlight_section": cluster.get('unified_text', '')
            }
        return None

    def get_prenom_stats(self, prenom, year_start=None, year_end=None):
        if self.stats_df is None:
            return []
        
        prenom = prenom.upper().strip()
        subset = self.stats_df[self.stats_df['prenom'] == prenom]
        
        if year_start is not None and year_end is not None:
            try:
                ys = int(year_start)
                ye = int(year_end)
                subset = subset[(subset['periode'] >= ys) & (subset['periode'] <= ye)]
            except (ValueError, TypeError):
                pass

        if subset.empty:
            return []
            
        # Group by department and sum values
        dpt_stats = subset.groupby('dpt')['valeur'].sum().reset_index()
        return dpt_stats.to_dict(orient='records')

    def get_nom_stats(self, nom):
        nom = nom.lower().strip()
        cluster = self.noms_index.get(nom)
        if not cluster:
            return {"dpts": [], "countries": []}
            
        origin_ids = cluster.get('origin_ids', [])
        dpt_counts = defaultdict(int)
        countries = []
        seen_countries = set()
        
        for oid in origin_ids:
            geo_data = self.origin_dept_mapping.get(oid, {})
            # Handle new dictionary format
            if isinstance(geo_data, dict):
                depts = geo_data.get('dpts', [])
                country_list = geo_data.get('countries', [])
                for c in country_list:
                    c_key = c['name']
                    if c_key not in seen_countries:
                        countries.append(c)
                        seen_countries.add(c_key)
            else:
                # Fallback for old list format if needed
                depts = geo_data
                
            for dpt in depts:
                dpt_counts[dpt] += 1
                
        return {
            "dpts": [{'dpt': k, 'valeur': v} for k, v in dpt_counts.items()],
            "countries": countries
        }

    def get_unique_years(self):
        if self.stats_df is None:
            return []
        try:
            years = sorted(self.stats_df['periode'].unique().tolist(), reverse=True)
            return [int(y) for y in years]
        except Exception:
            return []

    def get_related_nodes(self, cluster, name_type='prenom', matched_name=None):
        """Formulate a star graph with the searched name as pivot"""
        nodes = []
        edges = []
        
        if not cluster:
            return {"nodes": nodes, "edges": edges}
            
        variants = cluster.get('variant_names', [])
        pivot = matched_name.capitalize() if matched_name else "Pivot"
        
        # Center node
        nodes.append({"data": {"id": "pivot", "label": pivot, "type": "root"}})
        
        for name in variants:
            c_name = name.capitalize()
            if c_name == pivot: continue
            
            nodes.append({"data": {"id": name, "label": c_name, "type": name_type}})
            edges.append({"data": {"source": "pivot", "target": name}})
            
        return {"nodes": nodes, "edges": edges}
