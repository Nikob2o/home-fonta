import hashlib
import os
from datetime import date
from functools import lru_cache

import requests as http_client
from flask import Flask, render_template, jsonify, request

app = Flask(__name__, static_url_path='/static', static_folder='static', template_folder='templates')

# --- Contenu des pages (refonte validée par Nicolas le 25/11/2026) -------------
# Les données vivent ici plutôt que dans les gabarits : une photo ou un service
# s'ajoute en une ligne, et les tests peuvent vérifier les listes.

# Galerie : (fichier dans static/images, légende de tirage). Ordre de la maquette.
PHOTOS = [
    ('pointe-du-raz-coie-lactée.jpg', 'Pointe du Raz · Voie lactée'),
    ('aigle.jpg', 'Aigle'),
    ('Bust.jpg', 'Buste'),
    ('Cascade.jpg', 'Cascade'),
    ('Criquet.jpg', 'Criquet'),
    ('Dome.jpg', 'Dôme'),
    ('Eglise_avion.jpg', 'Église et avion'),
    ('Gavarnie3.jpg', 'Gavarnie'),
    ('lune_couple.jpg', 'Lune et couple'),
    ('m31_first_z6.jpg', 'M31 · galaxie d’Andromède'),
    ('Macro_briquet.jpg', 'Macro · briquet et allumette'),
    ('Mountain2.jpg', 'Montagne'),
    ('Mt-St-Michel-nuit.jpg', 'Mont Saint-Michel · nuit'),
    ('Parachute.jpg', 'Parachute'),
    ('Pluie-branche.jpg', 'Pluie sur une branche'),
    ('pyrénées.jpg', 'Pyrénées'),
    ('Seceda3.jpg', 'Seceda'),
    ('turin1.jpg', 'Turin'),
    ('venise_night.jpg', 'Venise · nuit'),
    ('venise_night2.jpg', 'Venise · nuit'),
]


# Logo de chaque service (static/images/logos), par nom. Sans entrée ici, la case garde l'initiale.
LOGOS = {
    'Atnoflix': 'atnoflix.svg', 'Demandes': 'demandes.webp', 'Manga': 'manga.webp', 'Blog': 'ours.webp',
    'Famille': 'famille.webp', 'PremierRang': 'premier-rang.svg', 'ARNrc': 'arnrc.svg', 'ntfy': 'ntfy.webp',
    'Home Assistant': 'home-assistant.webp', 'Fonas': 'fonas.svg', 'Pi-hole': 'pihole.webp', 'ArgoCD': 'argocd.svg',
    'Maison': 'ours.webp', 'Grafana': 'grafana.webp', 'Laneyes': 'laneyes.svg', 'Boîte k3s': 'boite.webp',
    'Radarr': 'radarr.webp', 'Sonarr': 'sonarr.webp', 'Sonarr anime': 'sonarr.webp', 'Suwayomi': 'suwayomi.svg',
    'Passbolt': 'passbolt.svg',
}


def _groupe(titre, services):
    """Un groupe de services ; l'URL se déduit de l'hôte, toujours en https."""
    return {'titre': titre, 'services': [
        {'nom': nom, 'desc': desc, 'hote': hote, 'acces': acces, 'url': f'https://{hote}', 'logo': LOGOS.get(nom)}
        for nom, desc, hote, acces in services
    ]}


# (nom, description, hôte, accès). Plex est retiré : remplacé par Atnoflix.
SERVICES_PUBLICS = [
    _groupe('Regarder et lire', [
        ('Atnoflix', 'Films et séries en streaming', 'atnoflix.home-fonta.fr', 'compte'),
        ('Demandes', 'Demander un film ou une série', 'overseerr.home-fonta.fr', 'compte'),
        ('Manga', 'Bibliothèque de mangas', 'manga.home-fonta.fr', 'compte'),
        ('Blog', 'Les coulisses de la maison', 'blog.home-fonta.fr', 'ouvert'),
    ]),
    _groupe('Famille et amis', [
        ('Famille', 'Arbre et histoire de la famille', 'famille.home-fonta.fr', 'protégé'),
        ('PremierRang', 'Alertes cinéma et trails', 'premier-rang.home-fonta.fr', 'invitation'),
        ('ARNrc', 'Salon de discussion IRC dans le navigateur', 'arnrc.home-fonta.fr', 'ouvert'),
    ]),
    _groupe('Outils', [
        ('ntfy', 'Serveur de notifications, à utiliser depuis l’appli ntfy', 'ntfy.home-fonta.fr', 'appli'),
    ]),
]

# Page réservée au LAN et à Tailscale (restriction posée côté ingress par ops).
SERVICES_PRIVES = [
    _groupe('Maison', [
        ('Home Assistant', 'Domotique', 'ha.home-fonta.fr', 'LAN'),
        ('Fonas', 'Le NAS', 'fonas.home-fonta.fr', 'LAN'),
        ('Pi-hole', 'DNS et blocage des publicités', 'pihole.home-fonta.fr', 'compte'),
    ]),
    _groupe('Cluster', [
        ('ArgoCD', 'Déploiement GitOps du cluster', 'argo.home-fonta.fr', 'LAN'),
        # Même hôte que le site, servie par le cluster (ingress monitoring/maison) : LAN et Tailscale seuls.
        ('Maison', 'État du cluster et de la maison en un coup d’œil', 'home-fonta.fr/maison', 'LAN'),
        ('Grafana', 'Métriques et tableaux de bord', 'grafana.home-fonta.fr', 'compte'),
        ('Laneyes', 'Inventaire des appareils du réseau', 'laneyes.home-fonta.fr', 'compte'),
        # Servie par le portable (tailscale serve), pas par le cluster : le tailnet seul y mène.
        ('Boîte k3s', 'Questions et actions en attente de la grappe k3s', 'archlinux.tailfe95c7.ts.net', 'Tailscale'),
    ]),
    _groupe('Médias', [
        ('Radarr', 'Films', 'radarr.home-fonta.fr', 'compte'),
        ('Sonarr', 'Séries', 'sonarr.home-fonta.fr', 'compte'),
        ('Sonarr anime', 'Séries d’animation', 'sonarr-anime.home-fonta.fr', 'compte'),
        ('Suwayomi', 'Sources de mangas', 'scan.home-fonta.fr', 'LAN'),
    ]),
    _groupe('Sécurité', [
        ('Passbolt', 'Gestionnaire de mots de passe', 'passbolt.home-fonta.fr', 'compte'),
    ]),
]


@app.before_request
def acces_reserve():
    """Pages d'erreur demandées par l'ingress (custom-http-errors), avant tout routage.

    L'ingress refuse /services/prives hors LAN et Tailscale, puis redemande la page
    d'erreur au service : requête réécrite en « / », avec X-Code (le code à renvoyer au
    client) et X-Original-URI. Dès que X-Code est là, on répond une page d'erreur et
    rien d'autre : la page privée ne doit jamais sortir sur cette requête.
    X-Original-URI n'est JAMAIS lu ici : router dessus reconstituerait la page privée.
    X-Code n'autorise rien : un client qui le pose lui-même n'obtient qu'une page de refus.
    """
    x_code = request.headers.get('X-Code')
    if x_code is None:
        return None
    # Valeur absurde ou hors erreurs HTTP : on refuse quand même, en 403.
    code = int(x_code) if x_code.isdigit() and 400 <= int(x_code) <= 599 else 403
    if code == 403:
        return render_template('acces-reserve.html'), 403
    return render_template('404.html', code=code), code


@lru_cache(maxsize=None)
def _empreinte(fichier):
    """8 caractères du sha256 d'un fichier statique (None s'il n'existe pas)."""
    chemin = os.path.join(app.static_folder, fichier)
    if not os.path.isfile(chemin):
        return None
    with open(chemin, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


@app.url_defaults
def version_statique(endpoint, values):
    # Le nginx de l'image sert /static/ en « immutable » pendant 7 jours : sans ce
    # ?v=, un navigateur garderait l'ancien style.css après un déploiement.
    if endpoint == 'static' and 'filename' in values:
        empreinte = _empreinte(values['filename'])
        if empreinte:
            values['v'] = empreinte


@app.context_processor
def contexte_commun():
    # L'année du pied de page suit l'horloge : plus de « © 2025 » figé.
    return {'annee': date.today().year}


# URL interne de Loki dans le cluster K8s (configurable via variable d'env)
LOKI_URL = os.environ.get('LOKI_URL', 'http://loki.loki.svc.cluster.local:3100')

# Coordonnées du serveur (destination des arcs sur le globe)
SERVER_LAT = 43.6
SERVER_LON = 1.44


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/presentation')
def presentation():
    return render_template('presentation.html')


@app.route('/galerie')
def galerie():
    return render_template('galerie.html', photos=[(f, f.rsplit('.', 1)[0], legende) for f, legende in PHOTOS])


@app.route('/services')
def services():
    return render_template('services.html', groupes=SERVICES_PUBLICS, onglet='publics')


@app.route('/services/prives')
def services_prives():
    return render_template('services.html', groupes=SERVICES_PRIVES, onglet='prives')


@app.route('/map')
def attack_map():
    return render_template('map.html')


@app.route('/api/map-data')
def map_data():
    """Interroge Loki pour récupérer les connexions géolocalisées récentes.

    Paramètre GET optionnel :
      - range : durée LogQL (ex: "1h", "6h", "24h"). Défaut "1h".

    Retourne un JSON avec :
      - arcs : liste de {lat, lon, country, city, count}
      - total_ips : nombre d'IPs uniques
      - total_hits : nombre total de requêtes
      - top_countries : top 5 des pays par nombre de hits
    """
    time_range = request.args.get('range', '1h')
    # Sécurité : on n'accepte que des valeurs connues pour éviter l'injection LogQL
    allowed = {'5m', '15m', '30m', '1h', '6h', '12h', '24h'}
    if time_range not in allowed:
        time_range = '1h'

    # Requête LogQL : agrège les hits par coordonnées + pays + ville
    query = (
        'sum by (geoip_location_latitude, geoip_location_longitude, '
        'geoip_country_name, geoip_city_name) '
        '(count_over_time({namespace="ingress-nginx", '
        f'geoip_location_latitude=~".+"}} [{time_range}]))'
    )

    try:
        resp = http_client.get(
            f'{LOKI_URL}/loki/api/v1/query',
            params={'query': query},
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return jsonify({'arcs': [], 'total_ips': 0, 'total_hits': 0,
                        'top_countries': []}), 200

    # Extraire les résultats du format Loki (type "vector")
    results = data.get('data', {}).get('result', [])

    arcs = []
    country_counts = {}
    total_hits = 0

    for entry in results:
        metric = entry.get('metric', {})
        # value est [timestamp, "count_string"]
        value = entry.get('value', [0, '0'])
        count = int(float(value[1]))

        lat = metric.get('geoip_location_latitude', '')
        lon = metric.get('geoip_location_longitude', '')
        country = metric.get('geoip_country_name', 'Inconnu')
        city = metric.get('geoip_city_name', '')

        if not lat or not lon:
            continue

        arcs.append({
            'lat': float(lat),
            'lon': float(lon),
            'country': country,
            'city': city,
            'count': count
        })

        total_hits += count
        country_counts[country] = country_counts.get(country, 0) + count

    # Top 5 pays triés par nombre de hits (décroissant)
    top_countries = sorted(country_counts.items(), key=lambda x: x[1],
                           reverse=True)[:5]

    return jsonify({
        'arcs': arcs,
        'total_ips': len(arcs),
        'total_hits': total_hits,
        'top_countries': [{'country': c, 'hits': h} for c, h in top_countries],
        'server': {'lat': SERVER_LAT, 'lon': SERVER_LON}
    })


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
