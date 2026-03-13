document.addEventListener('DOMContentLoaded', () => {
    const searchBtn = document.getElementById('search-btn');
    const prenomInput = document.getElementById('prenom-input');
    const nomInput = document.getElementById('nom-input');
    const resultsArea = document.getElementById('results-area');
    const welcomeMessage = document.getElementById('welcome-message');
    const logo = document.querySelector('.logo');
    const yearStart = document.getElementById('year-start');
    const yearEnd = document.getElementById('year-end');

    // Name Nebula Background Animation
    function initBackground() {
        const canvas = document.getElementById('bg-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        let particles = [];
        const sampleNames = ['Marie', 'Jean', 'Héloïse', 'Arthur', 'Léa', 'Lucas', 'Eva', 'Hugo', 'Jade', 'Adam'];

        function resize() {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
        }
        window.addEventListener('resize', resize);
        resize();

        class Particle {
            constructor() {
                this.reset();
            }
            reset() {
                this.x = Math.random() * canvas.width;
                this.y = Math.random() * canvas.height;
                this.size = Math.random() * 1.5 + 0.3;
                this.speedX = (Math.random() - 0.5) * 0.15;
                this.speedY = (Math.random() - 0.5) * 0.15;
                this.name = sampleNames[Math.floor(Math.random() * sampleNames.length)];
                this.opacity = Math.random() * 0.4;
            }
            update() {
                this.x += this.speedX;
                this.y += this.speedY;
                if (this.x < 0 || this.x > canvas.width || this.y < 0 || this.y > canvas.height) this.reset();
            }
            draw() {
                ctx.fillStyle = `rgba(14, 165, 233, ${this.opacity})`;
                ctx.font = `300 ${this.size * 6}px Outfit`;
                ctx.fillText(this.name, this.x, this.y);
            }
        }

        for (let i = 0; i < 70; i++) particles.push(new Particle());

        function animate() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            particles.forEach(p => {
                p.update();
                p.draw();
            });
            requestAnimationFrame(animate);
        }
        animate();
    }
    initBackground();

    // Reset UI via Logo
    logo.addEventListener('click', () => {
        welcomeMessage.classList.remove('minimized');
        resultsArea.classList.add('hidden');
        prenomInput.value = '';
        nomInput.value = '';
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    // Enter Key Support
    [prenomInput, nomInput].forEach(input => {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                searchBtn.click();
            }
        });
    });

    // Fetch available years on load
    function populateYears() {
        fetch('/years')
            .then(res => res.json())
            .then(years => {
                yearStart.innerHTML = '';
                yearEnd.innerHTML = '';
                years.forEach(year => {
                    const optStart = document.createElement('option');
                    optStart.value = year;
                    optStart.textContent = year;
                    yearStart.appendChild(optStart);
                    
                    const optEnd = document.createElement('option');
                    optEnd.value = year;
                    optEnd.textContent = year;
                    yearEnd.appendChild(optEnd);
                });
                
                // Set default values
                yearStart.value = 1900;
                yearEnd.value = 2024;
            })
            .catch(err => console.error('Failed to load years:', err));
    }

    function loadStats() {
        fetch('/stats')
            .then(res => res.json())
            .then(stats => {
                const container = document.getElementById('hero-stats');
                if (!container) return;
                
                const fmt = num => new Intl.NumberFormat('fr-FR').format(num);
                
                container.innerHTML = `
                    <div class="stat-item">
                        <span class="stat-value">${fmt(stats.total_prenoms)}</span>
                        <span class="stat-label">Prénoms uniques</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-value">${fmt(stats.total_noms)}</span>
                        <span class="stat-label">Noms uniques</span>
                    </div>
                `;
            })
            .catch(err => console.error('Failed to load stats:', err));
    }

    populateYears();
    loadStats();
    let cyPrenom = null;
    let cyNom = null;
    let mapPrenom = null;
    let mapNom = null;

    searchBtn.addEventListener('click', async () => {
        const query = {
            prenom: prenomInput.value,
            nom: nomInput.value,
            year_start: yearStart.value,
            year_end: yearEnd.value
        };

        if (!query.prenom && !query.nom) return;

        try {
            const response = await fetch('/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(query)
            });
            const results = await response.json();

            displayResults(results, true); // true = scroll to results
        } catch (error) {
            console.error('Search failed:', error);
        }
    });

    [yearStart, yearEnd].forEach(select => {
        select.addEventListener('change', async () => {
            if (prenomInput.value || nomInput.value) {
                const query = {
                    prenom: prenomInput.value,
                    nom: nomInput.value,
                    year_start: yearStart.value,
                    year_end: yearEnd.value
                };
                try {
                    const response = await fetch('/search', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(query)
                    });
                    const results = await response.json();
                    displayResults(results, false); 
                } catch (e) {
                    console.error('Filter update failed:', e);
                }
            }
        });
    });

    function displayResults(results, shouldScroll = true) {
        welcomeMessage.classList.add('minimized');
        resultsArea.classList.remove('hidden');
        
        // Reset staggered entries for new search
        const entries = document.querySelectorAll('.staggered-entry');
        if (shouldScroll) {
            entries.forEach(e => e.classList.remove('reveal'));
        }

        // VISUALIZATION SEPARATION LOGIC
        const cyPrenomCard = document.getElementById('cy-prenom-card');
        const cyNomCard = document.getElementById('cy-nom-card');
        const mapPrenomCard = document.getElementById('map-prenom-card');
        const mapNomCard = document.getElementById('map-nom-card');
        const rangeContainer = document.querySelector('.range-container');

        if (results.prenom) {
            cyPrenomCard.classList.remove('hidden');
            mapPrenomCard.classList.remove('hidden');
            initGraph(results.prenom.graph, 'cy-prenom-container', 'prenom');
            initMap(results.prenom.stats, 'map-prenom-container', 'prenom');
            if (rangeContainer) rangeContainer.style.display = 'flex';
        } else {
            cyPrenomCard.classList.add('hidden');
            mapPrenomCard.classList.add('hidden');
        }

        if (results.nom) {
            cyNomCard.classList.remove('hidden');
            mapNomCard.classList.remove('hidden');
            initGraph(results.nom.graph, 'cy-nom-container', 'nom');
            initMap(results.nom.stats, 'map-nom-container', 'nom');
        } else {
            cyNomCard.classList.add('hidden');
            mapNomCard.classList.add('hidden');
        }
        
        // Display Info Cards
        const pCard = document.getElementById('prenom-card');
        const nCard = document.getElementById('nom-card');

        if (results.prenom) {
            pCard.classList.remove('hidden');
            document.getElementById('res-prenom-title').textContent = results.prenom.matched_name;
            document.getElementById('res-prenom-text').innerHTML = formatText(results.prenom.highlight_section);
            renderChips(results.prenom.data.variant_names, 'prenom-variants');
        } else {
            pCard.classList.add('hidden');
        }

        if (results.nom) {
            nCard.classList.remove('hidden');
            document.getElementById('res-nom-title').textContent = results.nom.matched_name;
            document.getElementById('res-nom-text').innerHTML = formatText(results.nom.highlight_section, true);
            renderChips(results.nom.data.variant_names, 'nom-variants');

        } else {
            nCard.classList.add('hidden');
        }

        // Sequential Reveal Animation
        if (shouldScroll) {
            let delay = 300;
            const toReveal = document.querySelectorAll('.staggered-entry:not(.hidden)');
            toReveal.forEach((el, i) => {
                setTimeout(() => el.classList.add('reveal'), i * 150 + delay);
            });

            setTimeout(() => {
                const firstCard = results.prenom ? pCard : nCard;
                if (firstCard && !firstCard.classList.contains('hidden')) {
                    firstCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }, 500);
        } else {
            document.querySelectorAll('.staggered-entry:not(.hidden)').forEach(el => el.classList.add('reveal'));
        }
    }

    function renderChips(variants, containerId) {
        const container = document.getElementById(containerId);
        container.innerHTML = '';
        variants.forEach(v => {
            const chip = document.createElement('div');
            chip.className = 'chip';
            chip.textContent = v;
            container.appendChild(chip);
        });
    }

    function formatText(text, cleanDepts = false) {
        let formatted = text.replace(/\|/g, '<br><br>');
        if (cleanDepts) {
            // Remove parentheses containing department numbers (e.g., "(29, 56)", "(22 surtout)")
            formatted = formatted.replace(/\s*\(([^)]*\d{2,3}[^)]*)\)/g, '');
        }
        return formatted;
    }

    function initGraph(data, containerId, type = 'prenom') {
        const container = document.getElementById(containerId);
        // Destroy existing instance if it exists
        if (type === 'prenom' && cyPrenom) {
            cyPrenom.destroy();
            cyPrenom = null;
        } else if (type === 'nom' && cyNom) {
            cyNom.destroy();
            cyNom = null;
        }

        const cyInstance = cytoscape({
            container: container,
            elements: [...data.nodes, ...data.edges],
            style: [
                {
                    selector: 'node',
                    style: {
                        'background-color': '#e2e8f0',
                        'label': 'data(label)',
                        'color': '#64748b',
                        'font-size': '10px',
                        'text-valign': 'bottom',
                        'text-margin-y': '5px'
                    }
                },
                {
                    selector: 'node[type="root"]',
                    style: {
                        'background-color': '#0ea5e9',
                        'color': '#fff',
                        'shape': 'ellipse',
                        'width': '60px',
                        'height': '60px',
                        'font-weight': 'bold',
                        'font-size': '12px',
                        'text-valign': 'center',
                        'text-margin-y': '0'
                    }
                },
                {
                    selector: 'edge',
                    style: {
                        'width': 1.5,
                        'line-color': '#cbd5e1',
                        'curve-style': 'haystack'
                    }
                }
            ],
            layout: { name: 'cose', animate: true, padding: 30 }
        });

        if (type === 'prenom') cyPrenom = cyInstance;
        else cyNom = cyInstance;
    }

    function getColor(d, maxVal) {
        if (!d) return '#f8fafc';
        const ratio = d / maxVal;
        // More vibrant gradient for light theme
        return ratio > 0.8 ? '#0369a1' :
               ratio > 0.6 ? '#0284c7' :
               ratio > 0.4 ? '#0ea5e9' :
               ratio > 0.2 ? '#38bdf8' :
                             '#7dd3fc';
    }

    function initMap(stats, containerId, nameType = 'prenom') {
        const GEOJSON_URL = 'https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson';

        // Clear existing map if any
        let existingMap = nameType === 'prenom' ? mapPrenom : mapNom;
        if (existingMap) {
            existingMap.remove();
        }

        // Detect if its a world map (only for names with international origins)
        let isWorld = false;
        let actualStats = stats;
        let countries = [];

        if (nameType === 'nom' && stats && !Array.isArray(stats)) {
            actualStats = stats.dpts || [];
            countries = stats.countries || [];
            if (countries.length > 0) isWorld = true;
        }

        const newMap = L.map(containerId, {
            zoomControl: false,
            attributionControl: false
        });

        if (isWorld) {
            newMap.setView([30, 0], 2);
        } else {
            newMap.setView([46.5, 2.5], 5);
        }

        if (nameType === 'prenom') mapPrenom = newMap;
        else mapNom = newMap;

        L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
            maxZoom: 19
        }).addTo(newMap);

        // Render Departments
        const statsMap = {};
        let maxVal = 1;
        actualStats.forEach(s => {
            const dpt = s.dpt.toString().padStart(2, '0');
            statsMap[dpt] = s.valeur;
            if (s.valeur > maxVal) maxVal = s.valeur;
        });

        function style(feature) {
            const code = feature.properties.code;
            const val = statsMap[code] || 0;
            return {
                fillColor: getColor(val, maxVal),
                weight: 1,
                opacity: 1,
                color: 'white',
                fillOpacity: isWorld ? 0.3 : 0.8 // Lower opacity in world view
            };
        }

        // Only load France GeoJSON if we have departmental stats
        if (actualStats.length > 0) {
            fetch(GEOJSON_URL)
                .then(res => res.json())
                .then(geoData => {
                    L.geoJson(geoData, {
                        style: style,
                        onEachFeature: (feature, layer) => {
                            const code = feature.properties.code;
                            const name = feature.properties.nom;
                            const val = statsMap[code] || 0;
                            const label = nameType === 'prenom' ? 'naissances' : 'mentions origine';
                            layer.bindTooltip(`<b>${name} (${code})</b><br>${val} ${label}`, { sticky: true });
                        }
                    }).addTo(newMap);
                });
        }

        // Render Country Markers
        if (isWorld) {
            countries.forEach(c => {
                const marker = L.circleMarker([c.lat, c.lon], {
                    radius: 8,
                    fillColor: '#0369a1',
                    color: '#fff',
                    weight: 2,
                    opacity: 1,
                    fillOpacity: 0.8
                }).addTo(newMap);
                marker.bindTooltip(`<b>${c.name}</b><br>Origine citée`, { permanent: false, direction: 'top' });
            });
        }
    }
});
