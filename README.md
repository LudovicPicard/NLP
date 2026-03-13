# ETHNOS - Analyse Linguistique et Démographique des Noms

**ETHNOS** est une plateforme avancée de Traitement du Langage Naturel (NLP) dédiée à l'exploration étymologique, sémantique et démographique des noms de famille et des prénoms.

## 🚀 Fonctionnalités Clés

- **Pipeline NLP Complet** : Extraction, nettoyage par Regex et normalisation de données volumineuses.
- **IA Sémantique** : Utilisation de **CamemBERT** (`sentence-transformers`) pour regrouper les noms par similarité de sens et d'origine, dépassant la simple ressemblance orthographique.
- **Analyse de Graphes** : Modélisation des relations entre variants via **NetworkX** et détection de communautés (Algorithme de Louvain).
- **Dataviz Interactive** : 
  - Cartographie dynamique des naissances par département (données INSEE).
  - Dashboard interactif avec graphes de forces.
  - Statistiques démographiques détaillées.
- **Presentation Professionnelle** : Générateur de slides PowerPoint automatique intégrant les graphiques du projet.

## 🛠️ Installation

1. Cloner le dépôt :
   ```bash
   git clone https://github.com/LudovicPicard/NLP.git
   cd NLP
   ```

2. Créer un environnement virtuel et installer les dépendances :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Configurer votre token Hugging Face dans `config.py` :
   ```python
   HF_TOKEN = "votre_token_ici"
   ```

## 📈 Utilisation

- **Lancer l'application web** :
  ```bash
  python app.py
  ```
  Accédez ensuite à `http://127.0.0.1:5000`.

- **Mettre à jour les données** :
  Exécutez les scripts dans `noms_pipeline/` et `prenoms_pipeline/` pour régénérer les modèles et les graphes.

## 📂 Structure du Projet

- `app.py` : Serveur Flask et routes API.
- `noms_pipeline/` & `prenoms_pipeline/` : Scripts de traitement des données brutes.
- `data/` : Stockage des fichiers JSON consolidés.
- `templates/` & `static/` : Interface utilisateur (HTML/CSS/JS).
- `RAPPORT_PROJET.md` : Documentation technique détaillée de l'architecture.

---
Projet réalisé dans le cadre du cours NLP - Sup de Vinci.
