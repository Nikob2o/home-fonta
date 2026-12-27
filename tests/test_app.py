import pytest
from app import app


@pytest.fixture
def client():
    """Create a test client for the Flask app"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_homepage(client):
    """Test that homepage returns 200"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'<!DOCTYPE html>' in response.data


def test_presentation_page(client):
    """Test that presentation page returns 200"""
    response = client.get('/presentation')
    assert response.status_code == 200


def test_galerie_page(client):
    """Test that galerie page returns 200"""
    response = client.get('/galerie')
    assert response.status_code == 200


def test_services_page(client):
    """Test that services page returns 200"""
    response = client.get('/services')
    assert response.status_code == 200


PAGES = ['/', '/presentation', '/galerie', '/services', '/services/prives', '/map']


def test_menu_inclus_sans_fetch(client):
    """La navigation est dans chaque page (include Jinja) : plus de route /menu ni de fetch."""
    assert client.get('/menu').status_code == 404
    for url in PAGES:
        page = client.get(url).get_data(as_text=True)
        assert 'id="nav-principale"' in page, url
        for lien in ('/presentation', '/galerie', '/services', '/map'):
            assert f'href="{lien}"' in page, (url, lien)
        assert 'fetch(' not in page and 'console.log' not in page, url
    script = client.get('/static/script.js').get_data(as_text=True)
    assert 'console.log' not in script and 'fetch(' not in script


def test_map_page(client):
    """Test that map page returns 200"""
    response = client.get('/map')
    assert response.status_code == 200


def test_map_api(client):
    """Test that map API returns valid JSON even without Loki"""
    response = client.get('/api/map-data')
    assert response.status_code == 200
    data = response.get_json()
    assert 'arcs' in data
    assert 'total_ips' in data
    assert 'total_hits' in data
    assert 'top_countries' in data


def test_404_page(client):
    """Test that 404 page is returned for unknown routes"""
    response = client.get('/page-inexistante')
    assert response.status_code == 404

def test_services_liste_premier_rang_et_ntfy(client):
    """Les sites ouverts sur Internet figurent sur la page des services (pas changedetection, resté en LAN)."""
    page = client.get('/services').get_data(as_text=True)
    assert 'https://premier-rang.home-fonta.fr' in page
    assert 'https://ntfy.home-fonta.fr' in page
    assert 'changedetection' not in page


def test_pied_de_page_annee_dynamique(client):
    from datetime import date
    for url in PAGES:
        page = client.get(url).get_data(as_text=True)
        assert f'Hébergé en France — © {date.today().year} Home-Fonta.fr' in page, url
        assert '✠ Deus Vult ✠' in page, url


def test_services_tous_en_https_sans_plex(client):
    import re
    for url in ('/services', '/services/prives'):
        page = client.get(url).get_data(as_text=True)
        # « plex » seul attraperait la police IBM Plex Mono : on vise le service.
        assert 'plex.home-fonta.fr' not in page and '>Plex<' not in page, url
        liens = re.findall(r'class="ligne" href="([^"]+)"', page)
        assert liens and all(l.startswith('https://') for l in liens), url


def test_services_prives_listes(client):
    page = client.get('/services/prives').get_data(as_text=True)
    assert client.get('/services/prives').status_code == 200
    for hote in ('ha.home-fonta.fr', 'argo.home-fonta.fr', 'passbolt.home-fonta.fr', 'scan.home-fonta.fr',
                 'archlinux.tailfe95c7.ts.net', 'home-fonta.fr/maison'):
        assert f'https://{hote}' in page


def test_liste_privee_nulle_part_ailleurs(client):
    """La liste privée ne sort que sur /services/prives (rappel d'ops)."""
    from app import SERVICES_PRIVES
    hotes = [s['hote'] for g in SERVICES_PRIVES for s in g['services']]
    autres = [u for u in PAGES if u != '/services/prives'] + ['/page-inexistante', '/api/map-data',
              '/static/script.js', '/static/style.css', '/static/map.js', '/static/map.css']
    for url in autres:
        contenu = client.get(url).get_data(as_text=True)
        for hote in hotes:
            assert hote not in contenu, (url, hote)


def test_acces_reserve_avant_routage(client):
    """X-Code: 403 (renvoi d'erreur de l'ingress) : la page d'accès réservé, jamais la page privée."""
    for url in ('/services/prives', '/', '/page-inexistante'):
        r = client.get(url, headers={'X-Code': '403'})
        page = r.get_data(as_text=True)
        assert r.status_code == 403, url
        assert 'Accès réservé' in page, url
        assert 'ha.home-fonta.fr' not in page and 'passbolt' not in page, url
        assert 'href="/services"' in page, url
    # Sans l'en-tête, la page privée reste servie normalement (le filtrage est à l'ingress).
    assert client.get('/services/prives').status_code == 200


def test_renvoi_ingress_sur_racine_sans_service_prive(client):
    """Cas réel d'ops : requête réécrite en « / », X-Code: 403 et X-Original-URI."""
    from app import SERVICES_PRIVES
    r = client.get('/?a=1', headers={'X-Code': '403', 'X-Original-URI': '/services/prives'})
    page = r.get_data(as_text=True)
    assert r.status_code == 403
    assert 'Accès réservé' in page and 'réseau de la maison ou par Tailscale' in page
    for g in SERVICES_PRIVES:
        for s in g['services']:
            assert s['hote'] not in page and f'>{s["nom"]}<' not in page, s['nom']


def test_x_code_ne_route_jamais(client):
    """X-Original-URI est ignoré ; un X-Code autre que 403 donne sa page d'erreur, jamais du contenu."""
    r = client.get('/services/prives', headers={'X-Code': '404', 'X-Original-URI': '/services/prives'})
    assert r.status_code == 404 and 'ha.home-fonta.fr' not in r.get_data(as_text=True)
    r = client.get('/', headers={'X-Code': '503'})
    assert r.status_code == 503 and 'Page indisponible' in r.get_data(as_text=True)
    for absurde in ('200', 'abc', '', '9999'):
        r = client.get('/services/prives', headers={'X-Code': absurde})
        assert r.status_code == 403 and 'ha.home-fonta.fr' not in r.get_data(as_text=True), absurde


def test_galerie_et_accueil(client):
    from app import PHOTOS
    page = client.get('/galerie').get_data(as_text=True)
    assert page.count('class="tirage-ouvrir"') == len(PHOTOS) == 20
    assert 'id="lightbox"' in page
    accueil = client.get('/').get_data(as_text=True)
    # L'accueil est une entrée vers les pages, sans photo (choix de Nicolas, 27/12).
    assert 'images/apercus' not in accueil and '.jpg" alt="' not in accueil
    for adresse in ('/galerie', '/services', '/presentation', '/map', 'https://blog.home-fonta.fr'):
        assert f'href="{adresse}"' in accueil, adresse


def test_statiques_versionnes(client):
    """style.css et script.js portent ?v=<empreinte> : le cache « immutable » de nginx suit les déploiements."""
    import re
    page = client.get('/').get_data(as_text=True)
    assert re.search(r'/static/style\.css\?v=[0-9a-f]{8}"', page)
    assert re.search(r'/static/script\.js\?v=[0-9a-f]{8}"', page)


def test_images_existent(client):
    from app import PHOTOS
    for fichier, _ in PHOTOS + [('ours.jpg', '')]:
        assert client.get(f'/static/images/{fichier}').status_code == 200, fichier
    # Chaque photo de la galerie a son aperçu : une photo ajoutée sans aperçu s'afficherait cassée.
    for fichier, _ in PHOTOS:
        apercu = f'/static/images/apercus/{fichier.rsplit(".", 1)[0]}.webp'
        assert client.get(apercu).status_code == 200, apercu


def test_carte_2d_sans_fournisseur(client):
    """Le fond 2D est servi par le site : plus de tuiles qui réclament une clé."""
    import re
    page = client.get('/map').get_data(as_text=True)
    assert re.search(r'data-pays="/static/pays\.geojson\?v=', page)
    assert 'cartocdn' not in client.get('/static/map.js').get_data(as_text=True)
    assert len(client.get('/static/pays.geojson').get_json(force=True)['features']) > 150


def test_chaque_service_a_son_logo(client):
    """Un service ajouté sans logo, ou un fichier oublié, se voit ici."""
    from app import LOGOS, SERVICES_PRIVES, SERVICES_PUBLICS
    for groupe in SERVICES_PUBLICS + SERVICES_PRIVES:
        for service in groupe['services']:
            assert service['logo'], service['nom']
    for fichier in LOGOS.values():
        assert client.get(f'/static/images/logos/{fichier}').status_code == 200, fichier
