import os
import json
import requests
import streamlit as st
from urllib.parse import quote_plus

# Icône personnalisée verte & or dédiée à Achat-Revente Pro (différente de Buteur-Quant)
CUSTOM_ICON_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'%3E"
    "%3Crect width='512' height='512' rx='110' fill='%23064e3b'/%3E"
    "%3Ccircle cx='256' cy='256' r='190' fill='%2310b981' opacity='0.25'/%3E"
    "%3Ctext x='50%25' y='54%25' font-size='250' text-anchor='middle' dominant-baseline='middle'%3E%F0%9F%92%B0%3C/text%3E"
    "%3C/svg%3E"
)

st.set_page_config(
    page_title="Achat-Revente Pro",
    page_icon="💰",
    layout="wide"
)

REPO = "didiermusy/achat-revente-pro"
DATA_FILE = "achat_revente_pro_db.json"

st.markdown(f"""
<script>
(function() {{
    const iconUrl = "{CUSTOM_ICON_DATA_URI}";
    const oldIcons = document.querySelectorAll("link[rel*='icon']");
    oldIcons.forEach(el => el.remove());

    ['icon', 'shortcut icon', 'apple-touch-icon'].forEach(rel => {{
        const link = document.createElement('link');
        link.rel = rel;
        link.type = 'image/svg+xml';
        link.href = iconUrl;
        document.head.appendChild(link);
    }});
}})();
</script>
<style>
.status-pill {{
    display: inline-block;
    background-color: #1e293b;
    color: #38bdf8;
    padding: 6px 14px;
    border-radius: 20px;
    font-size: 0.9rem;
    font-weight: 600;
    margin-bottom: 16px;
}}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60)
def load_opportunities():
    url = f"https://raw.githubusercontent.com/{REPO}/main/{DATA_FILE}"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                return data.get("opportunites", [])
    except Exception:
        pass
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else data.get("opportunites", [])
    return []


st.title("💰 Achat-Revente Pro — Grosses Marges")

col_top1, col_top2 = st.columns([3, 1])
with col_top2:
    if st.button("🔄 Actualiser", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

opps = load_opportunities()

maj_str = "En attente du prochain scan"
if opps and isinstance(opps[0], dict):
    maj_str = opps[0].get("date_scan", "Synchronisé")

with col_top1:
    st.markdown(f'<span class="status-pill">🕒 MàJ : {maj_str}</span>', unsafe_allow_html=True)

if not opps:
    st.info("Aucune pépite enregistrée pour le moment. Dès que le robot valide une marge >= 50 € net en état irréprochable, elle apparaît ici.")
else:
    for idx, op in enumerate(opps, 1):
        if not isinstance(op, dict):
            continue
        produit = op.get("produit", "Produit sans nom")
        etat = op.get("etat", "Très bon état")
        plateforme = op.get("plateforme_achat", "Vinted / Leboncoin")
        achat = float(op.get("prix_achat", 0))
        neuf = float(op.get("prix_neuf_plus_bas", 0))
        revente = float(op.get("prix_revente", 0))
        frais = float(op.get("frais_estimes", 0))
        marge = float(op.get("marge_nette", revente - achat - frais))
        renta = float(op.get("rentabilite_pct", (marge / achat * 100) if achat > 0 else 0))
        delai = op.get("delai_revente", "3 à 7 jours")
        vigilance = op.get("point_vigilance", "Vérifier facture, boîte d'origine et numéro de série.")
        nego = op.get("message_negociation", f"Bonjour, je vous prends votre {produit} immédiatement via paiement sécurisé s'il est bien complet avec boîte et facture.")

        q = quote_plus(produit)
        url_annonce = op.get("url_annonce") or f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"
        url_lowest = op.get("url_lowest") or f"https://www.idealo.fr/prechcat.html?q={q}"

        with st.container():
            st.markdown(f"### #{idx} — {produit}")
            st.caption(f"✅ **État :** {etat}  |  🛒 **Source :** {plateforme}  |  ⏱️ **Revente estimée :** {delai}")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Achat visé", f"{achat:.0f} €")
            m2.metric("Revente rapide", f"{revente:.0f} €", f"Neuf : {neuf:.0f} €")
            m3.metric("Marge nette", f"+{marge:.0f} €", f"{renta:.0f} %")
            m4.metric("Frais estimés", f"{frais:.0f} €")

            st.warning(f"🔍 **Contrôle avant achat :** {vigilance}")

            b1, b2 = st.columns(2)
            with b1:
                st.link_button("🔎 Voir les annonces au meilleur prix", url_annonce, use_container_width=True)
            with b2:
                st.link_button("🏷️ Vérifier le prix neuf (Idealo)", url_lowest, use_container_width=True)

            with st.expander("💬 Copier le message de négociation"):
                st.code(nego, language=None)

            st.divider()
