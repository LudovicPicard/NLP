from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR

def create_presentation():
    prs = Presentation()

    # Define Theme Colors (Matching the website)
    COLOR_BG = RGBColor(251, 252, 254) # --bg-color
    COLOR_ACCENT = RGBColor(14, 165, 233) # --accent
    COLOR_TEXT = RGBColor(30, 41, 59) # --text
    COLOR_MUTED = RGBColor(148, 163, 184) # --text-muted

    def apply_style(slide, is_title=False):
        # Set background color
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = COLOR_BG

        # Add a sleek vertical or horizontal bar for "classy" look
        if not is_title:
            shape = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.2), Inches(7.5)
            )
            shape.fill.solid()
            shape.fill.fore_color.rgb = COLOR_ACCENT
            shape.line.visible = False

    def add_slide_custom(title_text, subtitle_text=None, content_list=None, image_path=None):
        slide_layout = prs.slide_layouts[1] # Title and Content
        slide = prs.slides.add_slide(slide_layout)
        apply_style(slide)

        title = slide.shapes.title
        title.text = title_text
        title.text_frame.paragraphs[0].font.color.rgb = COLOR_TEXT
        title.text_frame.paragraphs[0].font.bold = True
        title.text_frame.paragraphs[0].font.size = Pt(36)

        if content_list:
            # Adjust body shape width if there is an image
            body_shape = slide.placeholders[1]
            if image_path:
                body_shape.width = Inches(4.5)
            
            tf = body_shape.text_frame
            tf.clear()
            for i, point in enumerate(content_list):
                p = tf.add_paragraph()
                p.text = point
                p.level = 0
                p.font.size = Pt(18) if image_path else Pt(20)
                p.font.color.rgb = COLOR_TEXT
                p.space_after = Pt(10)

        if image_path and os.path.exists(image_path):
            # Place image on the right
            left = Inches(5)
            top = Inches(1.5)
            width = Inches(4.5)
            slide.shapes.add_picture(image_path, left, top, width=width)

    # 1. Title Slide
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    apply_style(slide, is_title=True)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    
    title.text = "PROJET ETHNOS"
    title.text_frame.paragraphs[0].font.color.rgb = COLOR_ACCENT
    title.text_frame.paragraphs[0].font.size = Pt(60)
    title.text_frame.paragraphs[0].font.bold = True
    
    subtitle.text = "Analyse Intelligente des Patronymes & Prénoms\nExpertise NLP et Deep Learning"
    subtitle.text_frame.paragraphs[0].font.color.rgb = COLOR_TEXT

    # 2. Meaning Slide
    add_slide_custom(
        "L'Identité : Pourquoi ETHNOS ?", 
        content_list=[
            "Étymologie : Du grec ancien 'ἔθνος' (éthnos).",
            "Signification : Un groupe d'êtres humains partageant une culture commune.",
            "Concept : Replacer l'origine des noms dans leur contexte humain et historique.",
            "IA Sémantique : Comprendre le lien entre les peuples via le langage."
        ]
    )

    # 3. Key Figures Slide
    add_slide_custom(
        "Chiffres Clés du Projet", 
        content_list=[
            "114 482 : Nombre total de variantes (noms et prénoms) indexées.",
            "52 735 : Familles étymologiques (clusters) uniques traitées.",
            "230+ : Origines géographiques et historiques distinctes.",
            "30% : Gain de pertinence via CamemBERT (vs Levenshtein).",
            "94% (0.94) : Seuil de validation sémantique optimal."
        ]
    )

    # 4. Technical Pipeline
    add_slide_custom(
        "Pipeline Technologique", 
        content_list=[
            "Web Scraping : BeautifulSoup & Selenium (Données Nominis/Geneanet).",
            "Traitement NLP : SpaCy (Lemmatisation, Détection d'entités).",
            "Intelligence Artificielle : Modèle CamemBERT (Transformers).",
            "Base de Données : Stockage JSON optimisé pour la rapidité."
        ]
    )

    # 5. Visualisation : Prénoms
    add_slide_custom(
        "Exploration des Prénoms", 
        content_list=[
            "Nuage de mots : Analyse des thématiques étymologiques.",
            "Diversité : Des racines latines, celtes, germaniques et arabes.",
            "Fréquence : Mise en évidence des termes récurrents (Saint, Vie, Dieu)."
        ],
        image_path="visuals/wordcloud_prenoms.png"
    )

    # 6. Visualisation : Origines (Prénoms)
    add_slide_custom(
        "Distribution des Origines", 
        content_list=[
            "Répartition géographique et historique.",
            "Prédominance des racines latines et germaniques.",
            "Richesse des apports régionaux et internationaux."
        ],
        image_path="visuals/origins_prenoms.png"
    )

    # 7. Graph & Communities
    add_slide_custom(
        "Algorithmes : Graphes & Communautés", 
        content_list=[
            "NetworkX : Modélisation des liens entre variantes.",
            "Algorithme de Louvain : Détection automatique des familles d'origine.",
            "Similarité Sémantique : Calcul de distance cosinus.",
            "Visualisation : Graphe de variantes (Ex: Ludovic)."
        ],
        image_path="visuals/graph_variants_ludovic.png"
    )

    # 8. Visualisation : Noms de Famille
    add_slide_custom(
        "Analyse des Surnoms", 
        content_list=[
            "Étymologies : Focus sur les origines topographiques et métiers.",
            "Corpus : Analyse sémantique des descriptions Geneanet.",
            "Clusters : Regroupement par proximité IA."
        ],
        image_path="visuals/wordcloud_noms.png"
    )

    # 9. Interface (The Design)
    add_slide_custom(
        "Une Interface Moderne & Accessible", 
        content_list=[
            "Design Premium : Inspirations Glassmorphism et Dark Mode.",
            "Cartographie : Leaflet.js pour une immersion géographique.",
            "Graphiques Web : D3.js et Chart.js pour l'analyse temporelle.",
            "UX Responsive : Accès fluide sur tous les supports."
        ]
    )

    # 10. Evaluation Sémantique
    add_slide_custom(
        "IA : S-BERT vs Levenshtein", 
        content_list=[
            "Levenshtein : Limité à l'orthographe.",
            "S-BERT : Détection sémantique fine (Threshold 0.94).",
            "Performance : F1 Score optimisé pour les variantes complexes.",
            "Validation : Distribution des scores de similarité."
        ],
        image_path="visuals/sbert_vs_lev_prenoms.png"
    )

    # 11. Distribution des Scores
    add_slide_custom(
        "Validation Mathématique", 
        content_list=[
            "Analyse du seuil de décision à 0.94.",
            "Séparation nette des clusters sémantiques.",
            "Réduction des faux positifs par rapport aux méthodes classiques."
        ],
        image_path="visuals/sbert_hist_prenoms.png"
    )

    # 12. Conclusion
    add_slide_custom(
        "Conclusion & Futur", 
        content_list=[
            "Succès : Un pont réussi entre Data Science et Sciences Humaines.",
            "Stabilité : Codebase propre, documenté et performant.",
            "Vision : Intégration de LLMs pour un conseiller interactif."
        ]
    )

    prs.save('PRESENTATION_ETHNOS.pptx')
    print("Présentation premium générée : PRESENTATION_ETHNOS.pptx")

if __name__ == "__main__":
    import os
    create_presentation()
