import streamlit as st
import pandas as pd
import json
import os
import requests
import base64
from urllib.parse import quote_plus
from datetime import datetime, timedelta
import google.generativeai as genai

# ==============================================================================
# CONFIGURATION DE LA PAGE (OPTIMISÉE ANDROID & DESKTOP)
# ==============================================================================
st.set_page_config(
    page_title="Didier — Achat-Revente Pro",
    page_icon="💎",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# DESIGN FINTECH / DARK MODE PROFESSIONNEL
# ==============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #064e3b 100%);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 18px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
    }
    .hero-title {
        font-size: 1.55rem;
        font-weight: 800;
        color: #f8fafc;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .hero-sub {
        font-size: 0.85rem;
        color: #94a3b8;
        margin-top: 4px;
    }
    .status-pill {
        display: inline-block;
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(52, 211, 153, 0.4);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-top: 8px;
        margin-right: 6px;
    }

    .deal-card {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-left: 5px solid #10b981;
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.25);
    }
    .deal-rank {
        background: #10b981;
        color: #022c22;
        font-weight: 800;
        font-size: 0.78rem;
        padding: 3px 10px;
        border-radius: 6px;
        text-transform: uppercase;
    }
    .deal-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 10px 0 6px 0;
    }
    .deal-meta {
        font-size: 0.85rem;
        color: #94a3b8;
        margin-bottom: 12px;
    }
    .market-benchmark {
        background: rgba(56, 189, 248, 0.10);
        border: 1px solid rgba(56, 189, 248, 0.35);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 12px;
        font-size: 0.85rem;
        color: #e0f2fe;
    }
    .price-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        background: rgba(15, 23, 42, 0.7);
        padding: 12px;
        border-radius: 10px;
        border: 1px solid #1e293b;
        margin-bottom: 12px;
    }
    .price-box {
        font-size: 0.82rem;
        color: #cbd5e1;
    }
    .price-val {
        font-size: 1.05rem;
        font-weight: 700;
        display: block;
        margin-top: 2px;
    }
    .margin-banner {
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-radius: 10px;
        padding: 10px 14px;
        color: #34d399;
        font-weight: 700;
        font-size: 0.95rem;
        margin-bottom: 10px;
        text-align: center;
    }
    .info-line {
        font-size: 0.86rem;
        color: #e2e8f0;
        margin: 6px 0;
        line-height: 1.45;
    }

    .stock-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 14px;
        margin-bottom: 10px;
    }
    .stock-slow-warn { border-left: 5px solid #f59e0b; }
    .stock-slow-danger { border-left: 5px solid #ef4444; }
    .stock-ok { border-left: 5px solid #3b82f6; }
    .alert-relance {
        background: rgba(245, 158, 11, 0.15);
        border: 1px solid #f59e0b;
        color: #fde68a;
        padding: 12px;
        border-radius: 10px;
        margin-bottom: 12px;
        font-size: 0.88rem;
    }

    .stButton > button, .stLinkButton > a {
        width: 100%;
        border-radius: 10px;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)

DATA_FILE = "achat_revente_pro_db.json"

PLATFORM_FEES = {
    "Vinted (0 % frais vendeur)": 0.00,
    "Leboncoin (0 % frais vendeur)": 0.00,
    "Facebook Marketplace (0 % remise main propre)": 0.00,
    "eBay (~10 % commission)": 0.10,
    "Rakuten (~12 % commission)": 0.12,
    "Vestiaire Collective (~12 % commission)": 0.12,
    "StockX (~9.5 % frais vendeur)": 0.095,
    "Chrono24 (~6.5 % commission)": 0.065,
    "Catawiki (~12.5 % commission)": 0.125,
    "Back Market (~10 % commission)": 0.10
}

# ==============================================================================
# GÉNÉRATION DE LIENS DIRECTS (ANNONCES TRIÉES + COMPARATEUR PRIX LE PLUS BAS)
# ==============================================================================
def build_direct_links(nom_produit, plateforme_achat="", lien_ai=""):
    q = quote_plus(nom_produit)
    plat = plateforme_achat.lower()
    if "leboncoin" in plat:
        url_annonce = f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"
    elif "ebay" in plat:
        url_annonce = f"https://www.ebay.fr/sch/i.html?_nkw={q}&_sop=15&LH_BIN=1"
    elif "rakuten" in plat:
        url_annonce = f"https://fr.shopping.rakuten.com/s/{q}?sort=price_asc"
    elif "vestiaire" in plat:
        url_annonce = f"https://fr.vestiairecollective.com/search/?q={q}#sortBy=price_asc"
    elif "back market" in plat or "backmarket" in plat:
        url_annonce = f"https://www.backmarket.fr/fr-fr/search?q={q}"
    elif lien_ai and lien_ai.startswith("http"):
        url_annonce = lien_ai
    else:
        url_annonce = f"https://www.vinted.fr/catalog?search_text={q}&order=price_low_to_high"

    # Lien vers le prix le plus bas constaté sur le net (comparateur Idealo + ventes réussies eBay)
    url_lowest_net = f"https://www.idealo.fr/prechcat.html?q={q}"
    url_sold_market = f"https://www.ebay.fr/sch/i.html?_nkw={q}&LH_Complete=1&LH_Sold=1&_sop=13"
    return url_annonce, url_lowest_net, url_sold_market

DEFAULT_OPPORTUNITIES = [
    {
        "rang": 1,
        "nom": "Coffret Pokémon ETB Flammes Obsidiennes / 151 Scellé",
        "etat": "Neuf sous blister scellé",
        "site_achat": "Vinted",
        "site_revente": "eBay / Leboncoin",
        "lien": "https://www.vinted.fr/catalog?search_text=ETB%20Pokemon%20scelle&order=price_low_to_high",
        "lien_prix_bas": "https://www.idealo.fr/prechcat.html?q=ETB+Pokemon",
        "prix_reel_marche": "175 € – 195 € (ventes réussies récentes)",
        "prix_plus_bas_net": 159.0,
        "source_prix_bas": "Boutiques spécialisées / Rakuten",
        "prix_affiche": 135.0,
        "prix_negocier": 115.0,
        "frais_achat_port": 6.5,
        "prix_revente": 185.0,
        "frais_revente_estimes": 12.0,
        "marge_euros": 51.5,
        "marge_pct": 42,
        "msg_nego": "Bonjour, votre coffret m'intéresse beaucoup. Seriez-vous d'accord pour 115 € avec achat immédiat via le paiement sécurisé ? Merci !",
        "pourquoi": "Forte tension sur les coffrets scellés en décembre pour les cadeaux de Noël des collectionneurs, avec ruptures en magasin.",
        "verif": "Cellophane d'origine intact sans recollage, coins non enfoncés, vendeur avec minimum 10 avis positifs, paiement intégré uniquement."
    },
    {
        "rang": 2,
        "nom": "Console Nintendo Switch OLED Blanche Complète",
        "etat": "Très bon état complet avec boîte",
        "site_achat": "Leboncoin",
        "site_revente": "Leboncoin / eBay",
        "lien": "https://www.leboncoin.fr/recherche?text=Nintendo%20Switch%20OLED%20boite&sort=price&order=asc",
        "lien_prix_bas": "https://www.idealo.fr/prechcat.html?q=Nintendo+Switch+OLED",
        "prix_reel_marche": "240 € – 260 € (occasion complète)",
        "prix_plus_bas_net": 289.0,
        "source_prix_bas": "Neuf promo (Idealo / Cdiscount)",
        "prix_affiche": 205.0,
        "prix_negocier": 180.0,
        "frais_achat_port": 7.5,
        "prix_revente": 248.0,
        "frais_revente_estimes": 12.5,
        "marge_euros": 48.0,
        "marge_pct": 26,
        "msg_nego": "Bonjour, votre Switch OLED est-elle toujours disponible ? Si l'écran est sans rayure et complète avec boîte, je vous la prends aujourd'hui à 180 €. Cordialement.",
        "pourquoi": "Cadeau familial très recherché jusqu'à Noël par les acheteurs cherchant un pack complet prêt à offrir.",
        "verif": "Photo écran allumé sans rayure, Joy-Con sans drift, dock + câbles officiels, vendeur noté 4,5/5 min."
    },
    {
        "rang": 3,
        "nom": "Doudoune The North Face 1996 Retro Nuptse Noire",
        "etat": "Très bon état",
        "site_achat": "Vinted",
        "site_revente": "Vinted / Vestiaire Collective",
        "lien": "https://www.vinted.fr/catalog?search_text=The%20North%20Face%20Nuptse%201996&order=price_low_to_high",
        "lien_prix_bas": "https://www.idealo.fr/prechcat.html?q=The+North+Face+1996+Retro+Nuptse",
        "prix_reel_marche": "180 € – 205 € (seconde main vérifiée)",
        "prix_plus_bas_net": 265.0,
        "source_prix_bas": "Neuf soldé (Idealo / Zalando)",
        "prix_affiche": 145.0,
        "prix_negocier": 120.0,
        "frais_achat_port": 8.5,
        "prix_revente": 185.0,
        "frais_revente_estimes": 11.5,
        "marge_euros": 45.0,
        "marge_pct": 35,
        "msg_nego": "Bonjour, superbe doudoune ! Auriez-vous une photo de l'étiquette holographique intérieure ? Si tout est ok, je vous fais une offre immédiate à 120 €.",
        "pourquoi": "Pic saisonnier hivernal maximal en décembre sur cette pièce iconique très demandée.",
        "verif": "Photo nette de l'étiquette holographique intérieure, broderie régulière, fermetures YKK, vendeur avec historique d'avis vérifiés."
    }
]

# ==============================================================================
# PERSISTANCE CLOUD (GITHUB SYNC) & NOTIFICATIONS ANDROID (NTFY)
# ==============================================================================
def load_data():
    token = st.secrets.get("GITHUB_TOKEN", "")
    repo = st.secrets.get("GITHUB_REPO", "")
    if token and repo:
        url = f"https://api.github.com/repos/{repo}/contents/{DATA_FILE}"
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200:
                content = base64.b64decode(r.json()["content"]).decode("utf-8")
                data = json.loads(content)
                with open(DATA_FILE, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                return data
        except Exception:
            pass

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    return {
        "opportunites": DEFAULT_OPPORTUNITIES,
        "derniere_maj": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "offres": [],
        "stock": [],
        "ventes": []
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    token = st.secrets.get("GITHUB_TOKEN", "")
    repo = st.secrets.get("GITHUB_REPO", "")
    if not token or not repo:
        return False

    url = f"https://api.github.com/repos/{repo}/contents/{DATA_FILE}"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
    try:
        r = requests.get(url, headers=headers, timeout=8)
        sha = r.json().get("sha") if r.status_code == 200 else None
        content_b64 = base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8")
        payload = {
            "message": f"Sync Achat-Revente {datetime.now().strftime('%d/%m %H:%M')}",
            "content": content_b64
        }
        if sha:
            payload["sha"] = sha
        res = requests.put(url, headers=headers, json=payload, timeout=10)
        return res.status_code in [200, 201]
    except Exception:
        return False

def send_ntfy_alert(title, message, priority="default"):
    topic = st.secrets.get("NTFY_TOPIC", "")
    if not topic:
        return False
    try:
        requests.post(
            f"https://ntfy.sh/{topic}",
            data=message.encode("utf-8"),
            headers={"Title": title.encode("utf-8"), "Priority": priority, "Tags": "moneybag,chart_with_upwards_trend"},
            timeout=6
        )
        return True
    except Exception:
        return False

# ==============================================================================
# MOTEUR IA : RECHERCHE PRIX RÉEL MARCHÉ + PRIX LE PLUS BAS SUR LE NET
# ==============================================================================
def scan_market_ai():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.error("⚠️ Ajoute ta clé `GEMINI_API_KEY` dans les Secrets Streamlit.")
        return None
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
    date_str = datetime.now().strftime("%d %B %Y")
    prompt = f"""
    Tu es un analyste expert français en achat-revente e-commerce. Nous sommes le {date_str}.
    Identifie les 3 MEILLEURES opportunités d'achat-revente du moment en tenant compte de la saison ({date_str}).
    Règles impératives :
    1. Uniquement sur des plateformes sécurisées avec protection acheteur : Vinted, Leboncoin, Vestiaire Collective, StockX, Easycash, eBay, Rakuten, Back Market, Catawiki, Chrono24, Facebook Marketplace.
    2. Produits précis (Marque + Modèle exact) à très forte demande et rotation rapide.
    3. Pour chaque produit, donne :
       - `prix_reel_marche` : la fourchette réelle constatée des ventes réussies en France (ex: "175 € – 195 €").
       - `prix_plus_bas_net` : le prix le plus bas actuellement constaté sur le net en France (nombre float, ex: 159.0).
       - `source_prix_bas` : où ce prix le plus bas est constaté (ex: "Idealo / Rakuten" ou "Vinted prix bas").
    4. Inclus `frais_achat_port` et `frais_revente_estimes` réalistes.
    5. `marge_euros` = `prix_revente` - `prix_negocier` - `frais_achat_port` - `frais_revente_estimes`.
    6. Classe les 3 produits du plus gros gain net (`marge_euros`) au plus petit.
    7. Rédige un `msg_nego` court, poli et prêt à envoyer au vendeur pour obtenir `prix_negocier`.

    Réponds UNIQUEMENT en JSON valide (une liste de 3 objets) avec exactement ces clés :
    rang (1, 2, 3), nom, etat, site_achat, site_revente, prix_reel_marche, prix_plus_bas_net (float), source_prix_bas, prix_affiche (float), prix_negocier (float), frais_achat_port (float), prix_revente (float), frais_revente_estimes (float), marge_euros (float), marge_pct (int), msg_nego, pourquoi (1 phrase), verif (1 phrase précise de contrôle authenticité/état).
    """
    resp = model.generate_content(prompt)
    clean_json = resp.text.strip().replace("```json", "").replace("```", "").strip()
    items = json.loads(clean_json)
    for it in items:
        u_ann, u_low, _ = build_direct_links(it["nom"], it.get("site_achat", ""))
        it["lien"] = u_ann
        it["lien_prix_bas"] = u_low
    return items

def generate_ai_listing(produit, etat, prix_achat_total, plateforme):
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if api_key:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.5-flash")
            prompt = f"""
            Tu es un vendeur pro sur Vinted, Leboncoin et Facebook Marketplace.
            Produit acheté : {produit} (État : {etat}). Coût total d'achat : {prix_achat_total:.2f} €. Plateforme cible : {plateforme}.
            Donne-moi en JSON strict :
            - "prix_marche_conseille" : prix de vente optimal actuel sur le marché français (nombre entier)
            - "prix_plancher" : prix minimum ferme sous lequel ne pas descendre (nombre entier)
            - "titre" : titre court, clair et accrocheur (Marque + Modèle + Détail clé + État)
            - "annonce_courte" : texte de 4 lignes percutantes prêt à copier pour Facebook Marketplace
            - "annonce_complete" : texte de 5 à 6 lignes rassurantes et vendeuses pour Vinted / Leboncoin
            - "photos" : liste précise des 5 photos à prendre avant de publier.
            """
            resp = model.generate_content(prompt)
            clean_json = resp.text.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(clean_json)
        except Exception:
            pass

    prix_conseille = int(round(prix_achat_total * 1.42))
    prix_plancher = int(round(prix_achat_total * 1.25))
    return {
        "prix_marche_conseille": prix_conseille,
        "prix_plancher": prix_plancher,
        "titre": f"{produit} — {etat}",
        "annonce_courte": f"{produit} ({etat}).\nArticle vérifié, prêt à être expédié ou remis en main propre.\nEnvoi rapide et soigné.\nPaiement sécurisé uniquement.",
        "annonce_complete": f"{produit}, {etat}.\nModèle très recherché en ce moment, idéal pour se faire plaisir ou offrir.\nVérifié avec soin, conforme aux photos.\nEnvoi rapide et protégé sous 24/48h, ou remise en main propre.\nPaiement sécurisé via la plateforme uniquement.",
        "photos": "1. Face avant | 2. Dos | 3. Détails (logo, coutures ou blister) | 4. Étiquette / numéro de série / boîte | 5. Gros plan sur tout défaut éventuel."
    }

# ==============================================================================
# INITIALISATION
# ==============================================================================
if "db" not in st.session_state:
    st.session_state.db = load_data()

db = st.session_state.db
github_connected = bool(st.secrets.get("GITHUB_TOKEN", "") and st.secrets.get("GITHUB_REPO", ""))

# ==============================================================================
# EN-TÊTE HERO
# ==============================================================================
st.markdown(f"""
<div class="hero-banner">
    <div class="hero-title">💎 Didier — Achat-Revente Pro</div>
    <div class="hero-sub">Radar prix réel marché, comparateur prix bas & gestion des marges nettes</div>
    <div>
        <span class="status-pill">🕒 MàJ : {db['derniere_maj']}</span>
        <span class="status-pill">{'☁️ GITHUB SYNC ACTIF' if github_connected else '💾 MODE LOCAL'}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ==============================================================================
# ALERTES RELANCE 24H
# ==============================================================================
for o in db.get("offres", []):
    if o.get("statut") == "En attente":
        try:
            dt_offre = datetime.strptime(o["date"], "%d/%m/%Y %H:%M")
            if datetime.now() - dt_offre >= timedelta(hours=24):
                st.markdown(f"""
                <div class="alert-relance">
                    ⏰ <b>Relance vendeur (+24h) :</b> Aucune réponse pour <b>{o['produit']}</b> (offre à {o['prix_propose']} €). Pense à le relancer !
                </div>
                """, unsafe_allow_html=True)
        except Exception:
            pass

# ==============================================================================
# NAVIGATION PRINCIPALE
# ==============================================================================
tab_radar, tab_gestion, tab_annonce = st.tabs([
    "🔥 Top 3 Opportunités",
    "📊 Gestion Stock & Gains",
    "✍️ Annonce & Prix Marché"
])

# ------------------------------------------------------------------------------
# ONGLET 1 : TOP 3 OPPORTUNITÉS + PRIX RÉEL + PRIX PLUS BAS NET
# ------------------------------------------------------------------------------
with tab_radar:
    col_scan, col_notif = st.columns([3, 1])
    with col_scan:
        if st.button("🚀 Scanner 3 nouvelles pépites maintenant", type="primary"):
            with st.spinner("Analyse des ventes réelles, prix le plus bas sur le net et marges nettes..."):
                try:
                    new_ops = scan_market_ai()
                    if new_ops:
                        db["opportunites"] = new_ops
                        db["derniere_maj"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                        save_data(db)
                        msg = "\n".join([f"#{x['rang']} {x['nom']} (+{x['marge_euros']}€ net)" for x in new_ops])
                        send_ntfy_alert("💎 Top 3 Achat-Revente prêt !", msg)
                        st.success("Top 3 actualisé avec les prix marché et liens directs !")
                        st.rerun()
                except Exception as e:
                    st.error(f"Erreur d'analyse : {e}")
    with col_notif:
        if st.button("🔔 Test"):
            if send_ntfy_alert("Test Achat-Revente Pro", "Ton alerte mobile fonctionne parfaitement !"):
                st.toast("Notification envoyée sur ton Android !")
            else:
                st.toast("Configure NTFY_TOPIC dans les secrets.")

    # Outil rapide de vérification manuelle sur n'importe quel produit repéré
    with st.expander("🔎 Vérifier le prix réel & le prix le plus bas d'un produit repéré"):
        q_custom = st.text_input("Tape le nom exact d'un article (ex: AirPods Pro 2, Lego Star Wars 75355...)")
        if q_custom:
            u_vinted = f"https://www.vinted.fr/catalog?search_text={quote_plus(q_custom)}&order=price_low_to_high"
            u_lbc = f"https://www.leboncoin.fr/recherche?text={quote_plus(q_custom)}&sort=price&order=asc"
            u_low = f"https://www.idealo.fr/prechcat.html?q={quote_plus(q_custom)}"
            u_sold = f"https://www.ebay.fr/sch/i.html?_nkw={quote_plus(q_custom)}&LH_Complete=1&LH_Sold=1&_sop=13"
            lk1, lk2 = st.columns(2)
            lk1.link_button("🟢 Annonces Vinted (Prix ↑)", u_vinted)
            lk2.link_button("🟠 Annonces Leboncoin (Prix ↑)", u_lbc)
            lk3, lk4 = st.columns(2)
            lk3.link_button("📉 Prix le plus bas Net (Idealo)", u_low)
            lk4.link_button("✅ Ventes réelles réussies (eBay)", u_sold)

    st.caption("🛡️ Sécurité : Aucun achat automatique. Les marges incluent les frais de port/plateforme estimés et restent indicatives.")

    for item in db.get("opportunites", []):
        u_annonce, u_lowest, u_sold = build_direct_links(
            item["nom"],
            item.get("site_achat", item.get("site", "")),
            item.get("lien", "")
        )
        prix_reel_str = item.get("prix_reel_marche", f"{item['prix_revente']:.0f} € (moyenne constatée)")
        prix_bas_val = item.get("prix_plus_bas_net", item["prix_revente"])
        source_bas_str = item.get("source_prix_bas", "Comparateur Net")

        st.markdown(f"""
        <div class="deal-card">
            <span class="deal-rank">Pépite #{item['rang']} • Achat : {item.get('site_achat', item.get('site', 'Plateforme sécurisée'))}</span>
            <div class="deal-title">{item['nom']}</div>
            <div class="deal-meta">📦 État : <b>{item['etat']}</b> &nbsp;|&nbsp; 🎯 Revente : <b>{item.get('site_revente', 'Vinted / Leboncoin')}</b></div>
            <div class="market-benchmark">
                📊 <b>Prix réel du marché :</b> {prix_reel_str}<br>
                🏷️ <b>Prix le plus bas sur le net :</b> <span style="color:#38bdf8; font-weight:700;">{prix_bas_val:.0f} €</span> ({source_bas_str})
            </div>
            <div class="price-grid">
                <div class="price-box">🏷️ Prix annonce<span class="price-val">{item['prix_affiche']:.0f} €</span></div>
                <div class="price-box">🤝 À négocier<span class="price-val" style="color:#fbbf24;">{item['prix_negocier']:.0f} € (+{item.get('frais_achat_port', 6):.1f}€ port)</span></div>
                <div class="price-box">💰 Revente visée<span class="price-val" style="color:#38bdf8;">{item['prix_revente']:.0f} €</span></div>
                <div class="price-box">🧾 Frais revente/envoi<span class="price-val" style="color:#f87171;">-{item.get('frais_revente_estimes', 10):.1f} €</span></div>
            </div>
            <div class="margin-banner">
                📈 Marge nette estimée : +{item['marge_euros']:.2f} € (+{item['marge_pct']} %)
            </div>
            <div class="info-line">⚡ <b>Pourquoi ça part vite :</b> {item['pourquoi']}</div>
            <div class="info-line">🔍 <b>Vérifications avant paiement :</b> {item['verif']}</div>
        </div>
        """, unsafe_allow_html=True)

        # Ligne 1 de boutons : Liens directs Annonce / Prix le plus bas / Ventes réelles
        l1, l2, l3 = st.columns(3)
        with l1:
            st.link_button("🎯 Lien Annonce", u_annonce)
        with l2:
            st.link_button("📉 Prix bas Net", item.get("lien_prix_bas", u_lowest))
        with l3:
            st.link_button("📊 Ventes réelles", u_sold)

        # Simulateur de marge rapide + Message de négociation prêt à copier
        with st.expander("🧮 Simulateur marge & Message de négociation"):
            sc1, sc2, sc3 = st.columns(3)
            sim_achat = sc1.number_input("Ton prix négocié (€)", value=float(item["prix_negocier"]), step=1.0, key=f"sim_a_{item['rang']}")
            sim_port = sc2.number_input("Port achat (€)", value=float(item.get("frais_achat_port", 6.0)), step=0.5, key=f"sim_p_{item['rang']}")
            sim_vente = sc3.number_input("Ta revente (€)", value=float(item["prix_revente"]), step=1.0, key=f"sim_v_{item['rang']}")
            frais_rev = float(item.get("frais_revente_estimes", 10.0))
            marge_sim = sim_vente - sim_achat - sim_port - frais_rev
            pct_sim = int(round((marge_sim / (sim_achat + sim_port)) * 100)) if (sim_achat + sim_port) > 0 else 0
            st.info(f"💶 **Marge nette recalculée :** **{marge_sim:+.2f} €** ({pct_sim} %) après {frais_rev:.1f} € de frais de revente.")
            st.text_input(
                "💬 Message prêt à copier au vendeur :",
                value=item.get("msg_nego", f"Bonjour, votre article m'intéresse. Seriez-vous d'accord pour {int(sim_achat)} € avec paiement sécurisé immédiat ? Merci !"),
                key=f"msg_{item['rang']}"
            )

        # Ligne 2 de boutons : Suivi offre / Achat effectué
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🤝 Noter offre envoyée", key=f"off_{item['rang']}"):
                db["offres"].append({
                    "produit": item["nom"],
                    "prix_propose": float(item["prix_negocier"]),
                    "prix_revente_cible": float(item["prix_revente"]),
                    "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "statut": "En attente"
                })
                save_data(db)
                st.toast("Offre ajoutée au suivi !")
                st.rerun()
        with c2:
            if st.button("✅ J'ai acheté !", key=f"buy_{item['rang']}"):
                st.session_state[f"show_buy_{item['rang']}"] = True

        if st.session_state.get(f"show_buy_{item['rang']}", False):
            with st.form(key=f"form_quick_buy_{item['rang']}"):
                st.write(f"**Entrer en stock : {item['nom']}**")
                qb_prix = st.number_input("Prix d'achat payé (€)", value=float(item["prix_negocier"]), min_value=0.0, step=1.0)
                qb_port = st.number_input("Frais livraison + protection acheteur payés (€)", value=float(item.get("frais_achat_port", 6.5)), min_value=0.0, step=0.5)
                qb_plat = st.selectbox("Où vas-tu le revendre ?", list(PLATFORM_FEES.keys()))
                if st.form_submit_button("📦 Valider l'achat et préparer l'annonce"):
                    cout_total = qb_prix + qb_port
                    ai_pack = generate_ai_listing(item["nom"], item["etat"], cout_total, qb_plat)
                    db["stock"].append({
                        "id": f"STK-{int(datetime.now().timestamp())}",
                        "produit": item["nom"],
                        "etat": item["etat"],
                        "prix_achat": qb_prix,
                        "frais_achat": qb_port,
                        "cout_total": cout_total,
                        "plateforme_revente": qb_plat,
                        "prix_vente_affiche": ai_pack["prix_marche_conseille"],
                        "prix_plancher": ai_pack["prix_plancher"],
                        "titre_annonce": ai_pack["titre"],
                        "annonce_courte": ai_pack["annonce_courte"],
                        "annonce_complete": ai_pack["annonce_complete"],
                        "photos": ai_pack["photos"],
                        "date_achat": datetime.now().strftime("%d/%m/%Y"),
                        "statut": "En vente"
                    })
                    save_data(db)
                    st.session_state[f"show_buy_{item['rang']}"] = False
                    st.success("Ajouté à ton stock avec annonce prête à copier !")
                    st.rerun()

# ------------------------------------------------------------------------------
# ONGLET 2 : GESTION STOCK, OFFRES, VENTES & FISC (DAC7)
# ------------------------------------------------------------------------------
with tab_gestion:
    st.subheader("📈 Tableau de Bord Financier & DAC7")
    ventes_list = db.get("ventes", [])
    stock_list = db.get("stock", [])

    nb_ventes = len(ventes_list)
    ca_cumule = sum(v.get("prix_vente_final", 0) for v in ventes_list)
    benefice_net = sum(v.get("marge_nette", 0) for v in ventes_list)
    valeur_stock = sum(s.get("cout_total", 0) for s in stock_list if s.get("statut") == "En vente")

    m1, m2 = st.columns(2)
    m1.metric("💰 Bénéfice Net Cumulé", f"+{benefice_net:.2f} €")
    m2.metric("📦 Stock Immobilisé", f"{valeur_stock:.2f} €")

    m3, m4 = st.columns(2)
    m3.metric("🧾 Ventes DAC7 (Seuil : 30)", f"{nb_ventes} / 30")
    m4.metric("💶 Recettes DAC7 (Seuil : 2 000 €)", f"{ca_cumule:.0f} € / 2 000 €")

    prog_ventes = min(nb_ventes / 30.0, 1.0)
    prog_ca = min(ca_cumule / 2000.0, 1.0)
    st.progress(max(prog_ventes, prog_ca), text=f"Progression seuil fiscal DAC7 : {int(max(prog_ventes, prog_ca)*100)} %")

    if nb_ventes >= 24 or ca_cumule >= 1600:
        st.warning("🚨 Alerte DAC7 : Tu approches des 30 ventes ou 2 000 € annuels (seuil de déclaration automatique des plateformes au fisc).")
    st.caption("ℹ️ Rappel fiscal : Vendre occasionnellement tes propres biens personnels n'est pas imposable ; l'achat régulier en vue de la revente est une activité commerciale.")

    st.divider()

    st.subheader("📦 Mon Stock en Vente & Rotation")
    with st.expander("➕ Ajouter manuellement un produit acheté"):
        with st.form("form_manual_stock"):
            ms_nom = st.text_input("Nom exact du produit (Marque, modèle, taille/couleur)")
            ms_etat = st.selectbox("État", ["Neuf sous blister / étiquette", "Comme neuf", "Très bon état", "Bon état"])
            col_s1, col_s2 = st.columns(2)
            ms_prix = col_s1.number_input("Prix d'achat article (€)", min_value=0.0, value=50.0, step=1.0)
            ms_port = col_s2.number_input("Frais port + protection achat (€)", min_value=0.0, value=5.0, step=0.5)
            ms_plat = st.selectbox("Plateforme de revente prévue", list(PLATFORM_FEES.keys()))
            if st.form_submit_button("Enregistrer dans mon stock"):
                if ms_nom:
                    cout_tot = ms_prix + ms_port
                    ai_pack = generate_ai_listing(ms_nom, ms_etat, cout_tot, ms_plat)
                    db["stock"].append({
                        "id": f"STK-{int(datetime.now().timestamp())}",
                        "produit": ms_nom,
                        "etat": ms_etat,
                        "prix_achat": ms_prix,
                        "frais_achat": ms_port,
                        "cout_total": cout_tot,
                        "plateforme_revente": ms_plat,
                        "prix_vente_affiche": ai_pack["prix_marche_conseille"],
                        "prix_plancher": ai_pack["prix_plancher"],
                        "titre_annonce": ai_pack["titre"],
                        "annonce_courte": ai_pack["annonce_courte"],
                        "annonce_complete": ai_pack["annonce_complete"],
                        "photos": ai_pack["photos"],
                        "date_achat": datetime.now().strftime("%d/%m/%Y"),
                        "statut": "En vente"
                    })
                    save_data(db)
                    st.success("Article ajouté au stock !")
                    st.rerun()

    en_vente = [s for s in stock_list if s.get("statut") == "En vente"]
    if not en_vente:
        st.info("Ton stock en vente est vide pour le moment. Coche '✅ J'ai acheté !' sur une pépite pour démarrer.")
    else:
        for idx, stk in enumerate(stock_list):
            if stk.get("statut") != "En vente":
                continue
            try:
                jours_stock = (datetime.now() - datetime.strptime(stk["date_achat"], "%d/%m/%Y")).days
            except Exception:
                jours_stock = 0

            css_class = "stock-ok"
            alerte_lenteur = ""
            if jours_stock >= 21:
                css_class = "stock-slow-danger"
                alerte_lenteur = f"🔴 <b>Stock dormant ({jours_stock} jours) :</b> Baisse le prix vers {stk.get('prix_plancher', stk['cout_total']*1.2):.0f} € et republie l'annonce !"
            elif jours_stock >= 14:
                css_class = "stock-slow-warn"
                alerte_lenteur = f"🟠 <b>Rotation lente ({jours_stock} jours) :</b> Pense à rafraîchir les photos ou publier sur une 2e plateforme."

            st.markdown(f"""
            <div class="stock-card {css_class}">
                <b>{stk['produit']}</b> ({stk['etat']})<br>
                <span style="font-size:0.84rem; color:#94a3b8;">
                    Acheté le {stk['date_achat']} ({jours_stock} j) • Coût total (port inclus) : <b>{stk['cout_total']:.2f} €</b> • Prix affiché : <b>{stk.get('prix_vente_affiche', 0)} €</b>
                </span>
                {f'<div style="margin-top:6px; font-size:0.84rem; color:#fbbf24;">{alerte_lenteur}</div>' if alerte_lenteur else ''}
            </div>
            """, unsafe_allow_html=True)

            b1, b2 = st.columns(2)
            with b1:
                if st.button("💶 Marquer comme VENDU", key=f"sell_btn_{idx}"):
                    st.session_state[f"sell_form_{idx}"] = True
            with b2:
                if st.button("🗑️ Retirer du stock", key=f"del_stk_{idx}"):
                    db["stock"].pop(idx)
                    save_data(db)
                    st.rerun()

            if st.session_state.get(f"sell_form_{idx}", False):
                with st.form(key=f"confirm_sell_{idx}"):
                    st.write(f"**Validation de la vente : {stk['produit']}**")
                    v_prix = st.number_input("Prix de vente encaissé (€)", value=float(stk.get("prix_vente_affiche", stk["cout_total"]*1.3)), min_value=0.0, step=1.0)
                    v_frais = st.number_input("Frais totaux revente (commission + port/emballage en €)", value=5.0, min_value=0.0, step=0.5)
                    if st.form_submit_button("✅ Confirmer la vente et calculer mon gain"):
                        marge_reelle = v_prix - stk["cout_total"] - v_frais
                        marge_pct_reelle = int(round((marge_reelle / stk["cout_total"]) * 100)) if stk["cout_total"] > 0 else 0
                        db["ventes"].append({
                            "produit": stk["produit"],
                            "date_achat": stk["date_achat"],
                            "date_vente": datetime.now().strftime("%d/%m/%Y"),
                            "delai_jours": jours_stock,
                            "cout_achat_total": stk["cout_total"],
                            "prix_vente_final": v_prix,
                            "frais_revente": v_frais,
                            "marge_nette": marge_reelle,
                            "marge_pct": marge_pct_reelle
                        })
                        db["stock"][idx]["statut"] = "Vendu"
                        save_data(db)
                        st.session_state[f"sell_form_{idx}"] = False
                        st.success(f"Bravo ! Gain net enregistré : +{marge_reelle:.2f} € (+{marge_pct_reelle} %)")
                        st.rerun()

    st.divider()

    st.subheader("🤝 Mes Offres en Cours")
    with st.expander("➕ Noter une nouvelle offre"):
        o_prod = st.text_input("Produit visé")
        o_prix = st.number_input("Prix proposé (€)", min_value=1.0, value=60.0)
        if st.button("Enregistrer l'offre"):
            if o_prod:
                db["offres"].append({
                    "produit": o_prod,
                    "prix_propose": o_prix,
                    "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "statut": "En attente"
                })
                save_data(db)
                st.rerun()

    for idx, off in enumerate(db.get("offres", [])):
        st.write(f"**{off['produit']}** — Offre : **{off['prix_propose']} €** ({off['date']}) • Statut : **{off['statut']}**")
        oc1, oc2, oc3 = st.columns(3)
        if oc1.button("✅ Acceptée", key=f"o_acc_{idx}"):
            db["offres"][idx]["statut"] = "Acceptée"
            save_data(db)
            st.rerun()
        if oc2.button("❌ Refusée", key=f"o_ref_{idx}"):
            db["offres"][idx]["statut"] = "Refusée"
            save_data(db)
            st.rerun()
        if oc3.button("🗑️ Suppr.", key=f"o_del_{idx}"):
            db["offres"].pop(idx)
            save_data(db)
            st.rerun()

    if ventes_list:
        st.divider()
        st.subheader("🏆 Historique des Ventes & Marges Réelles")
        df_v = pd.DataFrame(ventes_list)
        st.dataframe(df_v, use_container_width=True)

# ------------------------------------------------------------------------------
# ONGLET 3 : GÉNÉRATEUR D'ANNONCES & PRIX MARCHÉ
# ------------------------------------------------------------------------------
with tab_annonce:
    st.subheader("✍️ Générateur d'Annonce & Calibrage Prix Marché")
    stock_dispo = [s for s in db.get("stock", []) if s.get("statut") == "En vente"]

    choix = st.selectbox(
        "Sélectionne un produit de ton stock (ou saisie libre) :",
        ["Saisie libre"] + [f"{s['produit']} (Coût total : {s['cout_total']:.2f} €)" for s in stock_dispo]
    )

    if choix != "Saisie libre":
        sel_idx = [f"{s['produit']} (Coût total : {s['cout_total']:.2f} €)" for s in stock_dispo].index(choix)
        item_sel = stock_dispo[sel_idx]
        st.success(f"💰 Prix de marché conseillé : **{item_sel.get('prix_vente_affiche')} €** | Prix plancher minimum : **{item_sel.get('prix_plancher')} €**")
        st.text_input("📌 Titre prêt à copier :", value=item_sel.get("titre_annonce", ""))
        st.text_area("📱 Version courte (Facebook Marketplace) :", value=item_sel.get("annonce_courte", ""), height=130)
        st.text_area("📝 Version complète (Vinted / Leboncoin / eBay) :", value=item_sel.get("annonce_complete", ""), height=170)
        st.info(f"📸 **Checklist photos :** {item_sel.get('photos', '')}")
    else:
        g_nom = st.text_input("Nom exact du produit (Marque, modèle, taille/couleur)", value="ETB Pokémon 30th Celebration scellée")
        g_etat = st.selectbox("État de l'article", ["Neuf sous blister scellé", "Neuf avec étiquette", "Très bon état", "Bon état"])
        g_cout = st.number_input("Ton coût d'achat total (article + livraison en €)", value=130.0, min_value=1.0)
        g_plat = st.selectbox("Plateforme principale de revente", list(PLATFORM_FEES.keys()))
        if st.button("✨ Générer le prix marché et les textes d'annonce", type="primary"):
            with st.spinner("Analyse du prix marché et rédaction des annonces..."):
                pack = generate_ai_listing(g_nom, g_etat, g_cout, g_plat)
                st.success(f"💰 Prix à afficher : **{pack['prix_marche_conseille']} €** | Prix minimum ferme : **{pack['prix_plancher']} €**")
                st.text_input("📌 Titre prêt à copier :", value=pack["titre"])
                st.text_area("📱 Version courte (Facebook Marketplace) :", value=pack["annonce_courte"], height=130)
                st.text_area("📝 Version complète (Vinted / Leboncoin / eBay) :", value=pack["annonce_complete"], height=170)
                st.info(f"📸 **Checklist photos :** {pack['photos']}")
