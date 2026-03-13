"""
Étape 4 – Similarité Sémantique (Embeddings)
Calcule la proximité entre les prénoms basée sur le sens de leurs descriptions.
"""
import json
import os
import torch
import numpy as np
from sentence_transformers import SentenceTransformer, util
from sklearn.metrics.pairwise import cosine_similarity

# Modèle recommandé pour le français et le multilingue (léger et efficace)
MODEL_NAME = 'dangvantuan/sentence-camembert-base'

def compute_similarity(input_path='data/prenoms_final.json'):
    if not os.path.exists(input_path):
        print(f"Erreur : fichier {input_path} introuvable. Lancez d'abord l'étape 2.")
        return

    print(f"📂 Chargement des données : {input_path}")
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Récupérer les textes et les noms (on prend le premier nom de chaque groupe comme label)
    texts = [item['unified_text'] for item in data]
    names = [item['variant_names'][0] for item in data]

    print(f"🚀 Chargement du modèle Transformer : {MODEL_NAME}...")
    # Utilise le GPU si disponible
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = SentenceTransformer(MODEL_NAME, device=device)

    print(f"🧠 Encodage de {len(texts)} descriptions (cela peut prendre un moment)...")
    embeddings = model.encode(texts, convert_to_tensor=True, show_progress_bar=True)

    # Fonction pour trouver les plus proches
    def find_nearest(target_name, top_k=5):
        target_name = target_name.lower()
        try:
            idx = names.index(target_name)
        except ValueError:
            # Si pas exact, chercher dans les variantes
            idx = -1
            for i, item in enumerate(data):
                if target_name in [v.lower() for v in item['variant_names']]:
                    idx = i
                    break
            if idx == -1:
                print(f"❌ Prénom '{target_name}' non trouvé.")
                return

        # Calculer la similarité cosinus du target avec tous les autres
        target_embedding = embeddings[idx].unsqueeze(0)
        cos_scores = util.cos_sim(target_embedding, embeddings)[0]
        
        # Récupérer les top_k (excluant lui-même)
        top_results = torch.topk(cos_scores, k=top_k+1)
        
        print(f"\n🔍 Prénoms sémantiquement proches de '{target_name.upper()}' :")
        for score, i in zip(top_results[0][1:], top_results[1][1:]):
            near_name = names[i]
            print(f"   ⭐ {near_name.upper():<15} (Score: {score:.3f})")

    # Démo rapide si lancé directement
    find_nearest("guillaume")
    find_nearest("marie")

    # On pourrait sauvegarder les embeddings ici, mais on va plutôt les réutiliser dans le notebook.
    return model, embeddings, names

if __name__ == "__main__":
    compute_similarity()
