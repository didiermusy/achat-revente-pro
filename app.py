import os
import json
import base64
import requests
import streamlit as st
from datetime import datetime
from urllib.parse import quote_plus

st.set_page_config(
    page_title="Achat-Revente Pro",
    page_icon="💼",
    layout="centered",
    initial_sidebar_state="collapsed"
)

REPO = "didiermusy/achat-revente-pro"
OPP_FILE = "achat_revente_pro_db.json"
STOCK_FILE = "stock_inventory_db.json"
GITHUB_TOKEN = os.environ.get("GH_PAT", "") or st.secrets.get("GH_PAT", "")

# =========================================================
# DESIGN PRO MODERNE : BOUTONS COLORÉS & TUNNEL INDUIT
# =========================================================
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #090D16 0%, #0F172A 100%);
        color: #F8FAFC;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 3rem;
        max-width: 680px;
    }
    /* En-tête application */
    .pro-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 16px;
        background: #111827;
        border: 1px solid #1E293B;
        border-radius: 14px;
        margin-bottom: 16px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.35);
    }
    .pro-title {
        font-size: 1.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF, #38BDF8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .pro-badges {
        display: flex;
        gap: 6px;
        align-items: center;
        flex-wrap: wrap;
        justify-content: flex-end;
    }
    .pro-badge {
        background: rgba(16, 185, 129, 0.15);
        color: #34D399;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 5px 10px;
        border-radius: 999px;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    /* Barre de progression d'étapes */
    .stepper {
        display: flex;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 12px;
    }
    .step-pill {
        flex: 1;
        text-align: center;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 5px 4px;
        border-radius: 8px;
        background: #0F172A;
        color: #64748B;
        border: 1px solid #1E293B;
    }
    .step-done {
        background: rgba(16, 185, 129, 0.15);
        color: #10B981;
        border-color: rgba(16, 185, 129, 0.4);
    }
    .step-active {
        background: rgba(37, 99, 235, 0.25);
        color: #60A5FA;
        border-color: #3B82F6;
        box-shadow: 0 0 10px rgba(59, 130, 246, 0.25);
    }
    /* Carte produit */
    .deal-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 12px;
        box-shadow: 0 6px 24px rgba(0,0,0,0.3);
    }
    .deal-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-bottom: 4px;
    }
    .deal-sub {
        font-size: 0.82rem;
        color: #94A3B8;
        margin-bottom: 12px;
    }
    .kpi-grid-4 {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 6px;
        background: #090D16;
        padding: 10px 8px;
        border-radius: 12px;
        border: 1px solid #1E293B;
        margin-bottom: 10px;
        text-align: center;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        background: #090D16;
        padding: 10px;
        border-radius: 12px;
        border: 1px solid #1E293B;
        margin-bottom: 10px;
        text-align: center;
    }
    .kpi-label {
        font-size: 0.68rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .kpi-val {
        font-size: 1.04rem;
        font-weight: 800;
        color: #F8FAFC;
    }
    .kpi-amber {
        color: #FBBF24;
    }
    .kpi-green {
        color: #10B981;
    }
    .vigilance-box {
        background: rgba(245, 158, 11, 0.1);
        border-left: 3px solid #F59E0B;
        padding: 8px 12px;
        font-size: 0.82rem;
        color: #FDE68A;
        border-radius: 6px;
    }
    /* Onglets principaux */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #111827;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #1E293B;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        color: #94A3B8;
        font-weight: 700;
        font-size: 0.85rem;
        padding: 9px 12px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #2563EB, #1D4ED8) !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 10px rgba(37, 99, 235, 0.4);
    }
    /* Boutons Vert Émeraude (Primary) */
    button[kind="primary"], div[data-testid="stFormSubmitButton"] button {
        background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        padding: 0.55rem 1rem !important;
        box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35) !important;
        transition: all 0.2s ease !important;
    }
    button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 18px rgba(16, 185, 129, 0.5) !important;
    }
    /* Boutons Secondaires (Rouge Corail / Neutre) */
    button[kind="secondary"] {
        background: rgba(239, 68, 68, 0.14) !important;
        color: #FCA5A5 !important;
        border: 1px solid rgba(239, 68, 68, 0.45) !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        padding: 0.55rem 1rem !important;
    }
    button[kind="secondary"]:hover {
        background: rgba(239, 68, 68, 0.28) !important;
        color: #FFFFFF !important;
    }
    /* Bouton Lien Externe (Bleu Électrique) */
    a[data-testid="stLinkButton"] {
        background: linear-gradient(135deg, #2563EB 0%, #1E40AF 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35) !important;
    }
    /* Popover (Ambre / Doré) */
    div[data-testid="stPopover"] > button {
        background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        box-shadow: 0 4px 12px rgba(245, 158, 11, 0.3) !important;
    }
</style>
""", unsafe_allow_html=True)


def github_read_json(filename, default_val):
    url = f"https://api.github.com/repos/{REPO}/contents/{filename}"
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            content = base64.b64decode(r.json()["content"]).decode("utf-8")
            return json.loads(content)
    except Exception:
        pass
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_val


def github_write_json(filename, data, commit_msg):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    if not GITHUB_TOKEN:
        return False
    url = f"https://api.github.com/repos/{REPO}/contents/{filename}"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    res = requests.get(url, headers=headers, timeout=10)
    sha = res.json().get("sha") if res.status_code == 200 else None
    content_b64 = base64.b64encode(
        json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")
    ).decode("utf-8")
    payload = {"message": commit_msg, "content": content_b64}
    if sha:
        payload["sha"] = sha
    put_res = requests.put(url, headers=headers, json=payload, timeout=10)
    return put_res.status_code in (200, 201)


def generer_annonce_vente(item):
    produit = item.get("produit", "")
    etat = item.get("etat", "Très bon état")
    prix_vente = item.get("prix_revente_cible", 0)
    neuf = item.get("prix_neuf", 0)
    economie = max(0, int(neuf - prix_vente))

    titre = f"{produit} — {etat} (Complet)"
    corps = (
        f"Bonjour,\n\n"
        f"Je vends mon {produit} en état irréprochable ({etat}).\n"
        f"Matériel authentique, vérifié, complet avec boîte d'origine et accessoires.\n"
        f"Valeur neuve constatée : {neuf:.0f} € (soit {economie} € d'économie).\n\n"
        f"Prix ferme : {prix_vente:.0f} €.\n"
        f"Envoi rapide et soigné via paiement sécurisé (Leboncoin / Vinted) ou remise en main propre possible.\n"
        f"N'hésitez pas si vous avez des questions !"
    )
    return titre, corps


# Chargement des données
opportunites = github_read_json(OPP_FILE, [])
if isinstance(opportunites, dict):
    opportunites = opportunites.get("opportunites", [])
stock = github_read_json(STOCK_FILE, [])

maj_date = opportunites[0].get("date_scan", "À jour") if opportunites else "À jour"

st.markdown(f"""
<div class="pro-header">
    <div class="pro-title">💼 Achat-Revente Pro</div>
    <div class="pro-badges">
        <div class="pro-badge">☁️ GITHUB SYNC</div>
        <div class="pro-badge">● {maj_date}</div>
    </div>
</div>
""", unsafe_allow_html=True)

en_cours = [s for s in stock if s.get("statut") != "Vendu"]
vendus = [s for s in stock if s.get("statut") == "Vendu"]

tab1, tab2, tab3 = st.tabs([
    f"1. Alertes ({len(opportunites)})",
    f"2. Mon Stock ({len(en_cours)})",
    f"3. Bilan ({len(vendus)})"
])

# =========================================================
# ONGLET 1 : SUITE LOGIQUE ALERTE -> ACCEPTATION -> NÉGO
# =========================================================
with tab1:
    if not opportunites:
        st.info("Aucune alerte en cours. Dès que le scanner valide une pépite >= 50 € net (rotation rapide), elle s'affiche ici.")
        if st.button("🔄 Vérifier les nouvelles alertes", type="primary", use_container_width=True):
            st.rerun()
    else:
        for i, op in enumerate(opportunites):
            produit = op.get("produit", "Article")
            etat = op.get("etat", "Très bon état")
            plateforme = op.get("plateforme_achat", "Leboncoin / Vinted")
            achat = float(op.get("prix_achat", 0))
            vendeur = float(op.get("prix_vendeur", achat))
            revente = float(op.get("prix_revente", 0))
            neuf = float(op.get("prix_neuf_plus_bas", 0))
            marge = float(op.get("marge_nette", 0))
            delai = op.get("delai_revente", "< 7 jours")
            vigilance = op.get("point_vigilance", "Vérifier facture et numéro de série.")
            nego = op.get("message_negociation", f"Bonjour, je vous prends votre {produit} immédiatement via paiement sécurisé s'il est bien complet.")
            etape_validee = bool(op.get("annonce_acceptee", False))

            q = quote_plus(produit)
            url_annonce = op.get("url_annonce") or f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"
            url_lowest = op.get("url_lowest") or f"https://www.idealo.fr/prechcat.html?q={q}"

            # Barre de progression visuelle
            s1_cls = "step-pill step-done" if etape_validee else "step-pill step-active"
            s2_cls = "step-pill step-active" if etape_validee else "step-pill"

            st.markdown(f"""
            <div class="deal-card">
                <div class="stepper">
                    <div class="{s1_cls}">1. Valider l'annonce</div>
                    <div class="{s2_cls}">2. Négocier & Acheter</div>
                    <div class="step-pill">3. Stock & Revente</div>
                </div>
                <div class="deal-title">{produit}</div>
                <div class="deal-sub">{etat} • {plateforme} • Neuf : {neuf:.0f} € • ⚡ Revente : {delai}</div>
                <div class="kpi-grid-4">
                    <div>
                        <div class="kpi-label">Prix vendeur</div>
                        <div class="kpi-val kpi-amber">{vendeur:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Achat visé</div>
                        <div class="kpi-val">{achat:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Revente</div>
                        <div class="kpi-val">{revente:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Marge nette</div>
                        <div class="kpi-val kpi-green">+{marge:.0f} €</div>
                    </div>
                </div>
                <div class="vigilance-box">🔍 <b>Contrôle :</b> {vigilance}</div>
            </div>
            """, unsafe_allow_html=True)

            # BOUTONS LIENS EXTERNES : Annonce directe + Vérification prix neuf Idealo
            l1, l2 = st.columns([2, 1])
            with l1:
                st.link_button("🔎 1. VOIR L'ANNONCE EN LIGNE", url_annonce, use_container_width=True)
            with l2:
                st.link_button("🏷️ PRIX NEUF", url_lowest, use_container_width=True)

            # ÉTAPE 1 : Accepter l'annonce déclenche les boutons de négo
            if not etape_validee:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("🟢 J'ACCEPTE L'ANNONCE", key=f"acc_{i}", type="primary", use_container_width=True):
                        opportunites[i]["annonce_acceptee"] = True
                        github_write_json(OPP_FILE, opportunites, f"Annonce acceptée : {produit}")
                        st.rerun()
                with c2:
                    if st.button("🔴 NON (SUPPRIMER)", key=f"rej1_{i}", type="secondary", use_container_width=True):
                        opportunites.pop(i)
                        github_write_json(OPP_FILE, opportunites, f"Annonce supprimée : {produit}")
                        st.rerun()

            # ÉTAPE 2 (DÉBLOQUÉE APRÈS ACCEPTATION) : Message négo + Validation achat en stock
            else:
                with st.popover("💬 2. COPIER LE MESSAGE DE NÉGO", use_container_width=True):
                    st.caption("Copie et envoie ce message au vendeur :")
                    st.code(nego, language=None)

                d1, d2 = st.columns(2)
                with d1:
                    with st.popover("🟢 NÉGO ACCEPTÉE → STOCK", use_container_width=True):
                        with st.form(key=f"buy_form_{i}"):
                            st.markdown("**Saisis ton prix d'achat final :**")
                            prix_reel = st.number_input("Prix payé (€)", value=achat, min_value=0.0, step=5.0)
                            port_achat = st.number_input("Livraison achat (€)", value=5.0, min_value=0.0, step=1.0)
                            if st.form_submit_button("🟢 ENVOYER EN STOCK", use_container_width=True):
                                stock.insert(0, {
                                    "id": f"STK-{int(datetime.now().timestamp())}",
                                    "produit": produit,
                                    "etat": etat,
                                    "date_achat": datetime.now().strftime("%d/%m/%Y"),
                                    "prix_achat_reel": prix_reel,
                                    "frais_achat": port_achat,
                                    "prix_revente_cible": revente,
                                    "prix_neuf": neuf,
                                    "statut": "En transit",
                                    "recu": False,
                                    "prix_vente_reel": 0.0,
                                    "frais_vente": 0.0
                                })
                                github_write_json(STOCK_FILE, stock, f"Achat mis en stock : {produit}")
                                opportunites.pop(i)
                                github_write_json(OPP_FILE, opportunites, f"Alerte transférée en stock : {produit}")
                                st.rerun()
                with d2:
                    if st.button("🔴 NÉGO REFUSÉE", key=f"rej2_{i}", type="secondary", use_container_width=True):
                        opportunites.pop(i)
                        github_write_json(OPP_FILE, opportunites, f"Négo refusée : {produit}")
                        st.rerun()

            st.divider()

# =========================================================
# ONGLET 2 : STOCK -> COLIS REÇU -> ANNONCE VENTE -> VENDU
# =========================================================
with tab2:
    with st.expander("➕ Ajouter un achat manuel hors alerte"):
        with st.form("manual_stock_form"):
            m_prod = st.text_input("Nom exact du produit")
            m_etat = st.selectbox("État", ["Neuf sous blister", "Très bon état + boîte/facture", "Comme neuf"])
            mc1, mc2, mc3 = st.columns(3)
            m_achat = mc1.number_input("Achat (€)", min_value=0.0, step=5.0)
            m_frais = mc2.number_input("Port achat (€)", value=0.0, min_value=0.0, step=1.0)
            m_cible = mc3.number_input("Revente idéale (€)", min_value=0.0, step=5.0)
            if st.form_submit_button("🟢 ENREGISTRER EN STOCK", use_container_width=True) and m_prod:
                stock.insert(0, {
                    "id": f"STK-{int(datetime.now().timestamp())}",
                    "produit": m_prod,
                    "etat": m_etat,
                    "date_achat": datetime.now().strftime("%d/%m/%Y"),
                    "prix_achat_reel": m_achat,
                    "frais_achat": m_frais,
                    "prix_revente_cible": m_cible,
                    "prix_neuf": round(m_cible * 1.35),
                    "statut": "En transit",
                    "recu": False,
                    "prix_vente_reel": 0.0,
                    "frais_vente": 0.0
                })
                github_write_json(STOCK_FILE, stock, f"Ajout manuel stock : {m_prod}")
                st.rerun()

    if not en_cours:
        st.info("Ton stock est vide. Dès que tu valides une négo acceptée dans les alertes, le produit arrive ici.")
    else:
        for idx, item in enumerate(stock):
            if item.get("statut") == "Vendu":
                continue

            cout_total = float(item.get("prix_achat_reel", 0)) + float(item.get("frais_achat", 0))
            cible = float(item.get("prix_revente_cible", 0))
            est_recu = bool(item.get("recu", False))

            st.markdown(f"""
            <div class="deal-card">
                <div class="stepper">
                    <div class="step-pill step-done">1. Acheté ({cout_total:.0f} €)</div>
                    <div class="{'step-pill step-done' if est_recu else 'step-pill step-active'}">2. Réception colis</div>
                    <div class="{'step-pill step-active' if est_recu else 'step-pill'}">3. Revente & Bilan</div>
                </div>
                <div class="deal-title">{item.get('produit')}</div>
                <div class="deal-sub">{'🟢 Colis reçu & contrôlé — Prêt à poster' if est_recu else '🚚 En attente de livraison'} • Acheté le {item.get('date_achat')}</div>
                <div class="kpi-grid">
                    <div>
                        <div class="kpi-label">Coût réel</div>
                        <div class="kpi-val">{cout_total:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Prix idéal</div>
                        <div class="kpi-val">{cible:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Gain visé</div>
                        <div class="kpi-val kpi-green">+{(cible - cout_total):.0f} €</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # ÉTAPE 3 : Bouton vert déclenche la réception et génère l'annonce de vente
            if not est_recu:
                b1, b2 = st.columns([2, 1])
                with b1:
                    if st.button("🟢 COLIS REÇU & CONTRÔLÉ", key=f"btn_recu_{item['id']}", type="primary", use_container_width=True):
                        stock[idx]["recu"] = True
                        stock[idx]["statut"] = "Reçu - En vente"
                        github_write_json(STOCK_FILE, stock, f"Colis reçu : {item['produit']}")
                        st.rerun()
                with b2:
                    if st.button("🔴 Supprimer", key=f"del_stk_{item['id']}", type="secondary", use_container_width=True):
                        stock.pop(idx)
                        github_write_json(STOCK_FILE, stock, f"Article retiré du stock : {item['produit']}")
                        st.rerun()

            # ÉTAPE 4 (DÉBLOQUÉE APRÈS RÉCEPTION) : Annonce prête + Bouton vert Clôturer la vente
            else:
                titre_vente, texte_vente = generer_annonce_vente(item)
                st.success(f"🏷️ **Annonce prête — Prix de vente idéal conseillé : {cible:.0f} €**")
                st.caption("Titre à copier (Leboncoin / Vinted / Marketplace) :")
                st.code(titre_vente, language=None)
                st.caption("Texte complet de l'annonce à copier :")
                st.code(texte_vente, language=None)

                with st.popover("🟢 PRODUIT VENDU → CLÔTURER & BILAN", use_container_width=True):
                    with st.form(key=f"sell_form_{item['id']}"):
                        st.markdown("**Finaliser la vente :**")
                        prix_vendu = st.number_input("Prix vendu (€)", value=cible, min_value=0.0, step=5.0)
                        frais_port_vente = st.number_input("Frais livraison / commission (€)", value=0.0, min_value=0.0, step=1.0)
                        if st.form_submit_button("🟢 VALIDER LA VENTE (VERS BILAN)", use_container_width=True):
                            stock[idx]["statut"] = "Vendu"
                            stock[idx]["date_vente"] = datetime.now().strftime("%d/%m/%Y")
                            stock[idx]["prix_vente_reel"] = prix_vendu
                            stock[idx]["frais_vente"] = frais_port_vente
                            github_write_json(STOCK_FILE, stock, f"Vente clôturée : {item['produit']}")
                            st.rerun()

            st.divider()

# =========================================================
# ONGLET 3 : BILAN COMPTABLE & BÉNÉFICE NET RÉEL
# =========================================================
with tab3:
    capital_stock = sum(float(s.get("prix_achat_reel", 0)) + float(s.get("frais_achat", 0)) for s in en_cours)
    total_ventes = sum(float(s.get("prix_vente_reel", 0)) for s in vendus)
    total_couts_vendus = sum(
        float(s.get("prix_achat_reel", 0)) + float(s.get("frais_achat", 0)) + float(s.get("frais_vente", 0))
        for s in vendus
    )
    benefice_net_total = total_ventes - total_couts_vendus

    st.markdown(f"""
    <div class="kpi-grid">
        <div>
            <div class="kpi-label">Profit net réel</div>
            <div class="kpi-val kpi-green">+{benefice_net_total:.0f} €</div>
        </div>
        <div>
            <div class="kpi-label">Stock en cours</div>
            <div class="kpi-val">{capital_stock:.0f} €</div>
        </div>
        <div>
            <div class="kpi-label">Ventes clôturées</div>
            <div class="kpi-val">{len(vendus)}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not vendus:
        st.info("Aucune vente clôturée pour le moment. Dès que tu valides une vente dans ton stock, ton gain net s'affiche ici.")
    else:
        for v in vendus:
            achat_tot = float(v.get("prix_achat_reel", 0)) + float(v.get("frais_achat", 0))
            vente_brut = float(v.get("prix_vente_reel", 0))
            frais_v = float(v.get("frais_vente", 0))
            net = vente_brut - achat_tot - frais_v
            st.markdown(f"""
            <div class="deal-card">
                <div class="deal-title">{v.get('produit')}</div>
                <div class="deal-sub">Vendu le {v.get('date_vente', '-')} • Achat : {achat_tot:.0f} € • Vente : {vente_brut:.0f} € • Livraison/Frais : {frais_v:.0f} €</div>
                <div class="kpi-val kpi-green">Bénéfice net encaissé : +{net:.0f} €</div>
            </div>
            """, unsafe_allow_html=True)
