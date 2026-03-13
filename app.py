from flask import Flask, render_template, request, jsonify
from data_loader import DataLoader
import os

app = Flask(__name__)

# Initialize Data Loader
# We assume the paths are relative to the project root
dl = DataLoader(
    prenoms_path='data/prenoms/final.json',
    noms_path='data/noms/final.json',
    stats_path='prenoms-2024-dpt.csv'
)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    data = request.json
    prenom_query = data.get('prenom', '')
    nom_query = data.get('nom', '')
    
    results = {
        'prenom': None,
        'nom': None
    }
    
    if prenom_query:
        prenom_res = dl.search_prenom(prenom_query)
        if prenom_res:
            cluster = prenom_res['cluster']
            matched_name = prenom_res['matched_name']
            year_start = data.get('year_start')
            year_end = data.get('year_end')
            results['prenom'] = {
                'data': {**cluster, 'variant_names': prenom_res['display_variants']},
                'matched_name': matched_name,
                'highlight_section': prenom_res['highlight_section'],
                'stats': dl.get_prenom_stats(matched_name, year_start=year_start, year_end=year_end),
                'graph': dl.get_related_nodes(cluster, 'prenom', matched_name)
            }
            
    if nom_query:
        nom_res = dl.search_nom(nom_query)
        if nom_res:
            cluster = nom_res['cluster']
            matched_name = nom_res['matched_name']
            results['nom'] = {
                'data': {**cluster, 'variant_names': nom_res['display_variants']},
                'matched_name': matched_name,
                'highlight_section': nom_res['highlight_section'],
                'stats': dl.get_nom_stats(matched_name),
                'graph': dl.get_related_nodes(cluster, 'nom', matched_name)
            }
            
    return jsonify(results)

@app.route('/years')
def get_years():
    years = dl.get_unique_years()
    print(f"DEBUG: Returning {len(years)} years")
    return jsonify(years)

@app.route('/stats')
def get_stats():
    return jsonify({
        'total_prenoms': len(dl.prenoms_index),
        'total_noms': len(dl.noms_index)
    })

if __name__ == '__main__':
    # Ensure templates and static folders exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    app.run(debug=True, port=5000)
