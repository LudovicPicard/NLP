import pandas as pd
import json
import os
import matplotlib
matplotlib.use('Agg') # Non-interactive backend
import matplotlib.pyplot as plt
import networkx as nx
import torch
import numpy as np
from collections import Counter
from wordcloud import WordCloud
from sentence_transformers import SentenceTransformer, util
from Levenshtein import ratio

# Setup directories
VISUALS_DIR = "visuals"
if not os.path.exists(VISUALS_DIR):
    os.makedirs(VISUALS_DIR)

print("🚀 Starting data extraction and plot generation...")

# --- 1. Load Data ---
# Prenoms
with open('data/prenoms/final.json', 'r', encoding='utf-8') as f:
    prenoms_data = json.load(f)
df_prenoms = pd.DataFrame(prenoms_data)
with open('data/prenoms/origins.json', 'r', encoding='utf-8') as f:
    prenoms_origins_map = json.load(f)

# Noms
with open('data/noms/final.json', 'r', encoding='utf-8') as f:
    noms_data = json.load(f)
df_noms = pd.DataFrame(noms_data)
with open('data/noms/origins.json', 'r', encoding='utf-8') as f:
    noms_origins_map = json.load(f)

# --- 2. WordClouds ---
def save_wordcloud(df, filename):
    text = " ".join(df['unified_text'].dropna().astype(str).tolist())
    wordcloud = WordCloud(width=800, height=400, background_color='white', 
                          colormap='viridis', max_words=100).generate(text)
    plt.figure(figsize=(10, 5))
    plt.imshow(wordcloud, interpolation='bilinear')
    plt.axis('off')
    plt.tight_layout(pad=0)
    plt.savefig(os.path.join(VISUALS_DIR, filename), dpi=150)
    plt.close()
    print(f"✅ Saved {filename}")

save_wordcloud(df_prenoms, "wordcloud_prenoms.png")
save_wordcloud(df_noms, "wordcloud_noms.png")

# --- 3. Distributions of Origins ---
def save_origins_dist(df, origins_map, filename, color):
    # Resolve origin IDs to names
    all_origin_ids = [oid for oids in df['origin_ids'] for oid in oids]
    origin_names = [origins_map.get(oid, oid) for oid in all_origin_ids if oid in origins_map]
    
    origin_counts = Counter(origin_names)
    top_origins = dict(origin_counts.most_common(12))
    
    plt.figure(figsize=(10, 6))
    plt.bar(top_origins.keys(), top_origins.values(), color=color)
    plt.xticks(rotation=45, ha='right')
    plt.title('Distribution des Origines')
    plt.ylabel('Nombre de noms')
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(VISUALS_DIR, filename), dpi=150)
    plt.close()
    print(f"✅ Saved {filename}")

save_origins_dist(df_prenoms, prenoms_origins_map, "origins_prenoms.png", "skyblue")
save_origins_dist(df_noms, noms_origins_map, "origins_noms.png", "lightcoral")

# --- 4. Similarity Histograms and S-BERT vs Levenshtein ---
# Load Model (using Camembert)
print("🧠 Loading SBERT model (Camembert)...")
model = SentenceTransformer('dangvantuan/sentence-camembert-base')

def process_similarities(df, prefix, sample_size=100):
    texts = df['unified_text'].tolist()
    # Limit sample size to avoid long computation for the plot
    sample_texts = texts[:sample_size]
    embeddings = model.encode(sample_texts, convert_to_tensor=True)
    
    sim_matrix = util.cos_sim(embeddings, embeddings).cpu().numpy()
    scores = sim_matrix[np.triu_indices_from(sim_matrix, k=1)]
    
    # 4a. Histogram
    plt.figure(figsize=(10, 5))
    plt.hist(scores, bins=50, color='indigo', alpha=0.7)
    plt.axvline(x=0.94, color='red', linestyle='--', label='Seuil (0.94)')
    plt.title(f'Distribution des scores S-BERT ({prefix})')
    plt.xlabel('Cosine Similarity')
    plt.ylabel('Fréquence')
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(VISUALS_DIR, f"sbert_hist_{prefix}.png"), dpi=150)
    plt.close()
    
    # 4b. Scatter S-BERT vs Levenshtein
    pairs = []
    for i in range(len(sample_texts)):
        for j in range(i + 1, len(sample_texts)):
            name1 = df['variant_names'].iloc[i][0]
            name2 = df['variant_names'].iloc[j][0]
            sbert_score = sim_matrix[i, j]
            lev_score = ratio(name1.lower(), name2.lower())
            pairs.append((sbert_score, lev_score))
    
    sbert_vals, lev_vals = zip(*pairs)
    # Create a DataFrame for easier plotting and legend management
    res_df = pd.DataFrame({'SBERT_Similarity': sbert_vals, 'Levenshtein_Similarity': lev_vals})

    filename = f"sbert_vs_lev_{prefix}.png"
    plt.figure(figsize=(8, 6))
    plt.scatter(res_df['SBERT_Similarity'], res_df['Levenshtein_Similarity'], alpha=0.5, color='blue', label='Paires de noms')
    plt.title(f'S-BERT vs Levenshtein : {filename.split("_")[-1].split(".")[0].capitalize()}')
    plt.xlabel('Similarité Sémantique (Sens)')
    plt.ylabel('Similarité Lexicale (Orthographe)')
    plt.grid(True, linestyle='--', alpha=0.6)
    
    # Zone d'intérêt : prénoms différents en lettres mais proches en sens
    plt.axvspan(0.8, 1.0, 0, 0.4, color='green', alpha=0.1, label='Zone d\'intérêt (IA)')
    
    plt.legend(loc='lower right')
    plt.tight_layout()
    plt.savefig(os.path.join(VISUALS_DIR, filename), dpi=150)
    plt.close()
    print(f"✅ Saved similarity plots for {prefix}")

process_similarities(df_prenoms, "prenoms")
process_similarities(df_noms, "noms")

# --- 5. Variant Graph Sample ---
def save_variant_graph(df, target_name, filename):
    target_group = next((v for v in df['variant_names'] if target_name.lower() in [x.lower() for x in v]), None)
    if not target_group:
        print(f"⚠️ {target_name} group not found for graph generation.")
        return

    G = nx.Graph()
    pivot = target_name.lower()
    for v in target_group:
        G.add_node(v)
        if v.lower() != pivot:
            G.add_edge(pivot, v.lower())
            
    plt.figure(figsize=(10, 6))
    pos = nx.spring_layout(G)
    nx.draw(G, pos, with_labels=True, node_color='orange', node_size=2000, font_size=10, font_weight='bold')
    plt.title(f"Graphe des variantes : {target_name}")
    plt.tight_layout()
    plt.savefig(os.path.join(VISUALS_DIR, filename), dpi=150)
    plt.close()
    print(f"✅ Saved {filename}")

save_variant_graph(df_noms, "Abdi", "graph_variants_abdi.png")
save_variant_graph(df_prenoms, "Ludovic", "graph_variants_ludovic.png")

print("\n✨ All plots harvested! Check the 'visuals/' folder.")
