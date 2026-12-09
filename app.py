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

st.markdown("""
<style>
    .stApp {
        background-color: #0B0F19;
        color: #F8FAFC;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 3rem;
        max-width: 680px;
    }
    .pro-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 12px;
        border-bottom: 1px solid #1E293B;
        margin-bottom: 16px;
    }
    .pro-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #FFFFFF;
        letter-spacing: -0.02em;
    }
    .pro-badge {
        background: #1E293B;
        color: #38BDF8;
        font-size: 0.78rem;
        padding: 4px 10px;
        border-radius: 999px;
        border: 1px solid #334155;
    }
    .deal-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 14px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .deal-title {
        font-size: 1.05rem;
        font-weight: 600;
        color: #F9FAFB;
        margin-bottom: 4px;
    }
    .deal-sub {
        font-size: 0.82rem;
        color: #9CA3AF;
        margin-bottom: 12px;
    }
    .step-tag {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 6px;
        margin-bottom: 8px;
        text-transform: uppercase;
    }
    .step-new {
        background: rgba(56, 189, 248, 0.15);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.3);
    }
    .step-validated {
        background: rgba(16, 185, 129, 0.15);
        color: #10B981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        background: #0B0F19;
        padding: 10px;
        border-radius: 10px;
        border: 1px solid #1F2937;
        margin-bottom: 12px;
        text-align: center;
    }
    .kpi-label {
        font-size: 0.72rem;
        color: #9CA3AF;
        text-transform: uppercase;
    }
    .kpi-val {
        font-size: 1.05rem;
        font-weight: 700;
        color: #F3F4F6;
    }
    .kpi-green {
        color: #10B981;
    }
    .vigilance-box {
        background: rgba(245, 158, 11, 0.08);
        border-left: 3px solid #F59E0B;
        padding: 8px 12px;
        font-size: 0.82rem;
        color: #FDE68A;
        border-radius: 4px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #111827;
        padding: 6px;
        border-radius: 12px;
        border: 1px solid #1F2937;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        color: #9CA3AF;
        font-weight: 600;
        font-size: 0.85rem;
        padding: 8px 12px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #2563EB !important;
        color: #FFFFFF !important;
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
        f"Envoi rapide et soigné via paiement sécurisé ou remise en main propre possible.\n"
        f"N'hésitez pas si vous avez des questions !"
    )
    return titre, corps


# Chargement des données
opportunites = github_read_json(OPP_FILE, [])
if isinstance(opportunites, dict):
    opportunites = opportunites.get("opportunites", [])
stock = github_read_json(STOCK_FILE, [])

maj_date = opportunites[0].get("date_scan", "Synchronisé") if opportunites else "En attente"

st.markdown(f"""
<div class="pro-header">
    <div class="pro-title">💼 Achat-Revente Pro</div>
    <div class="pro-badge">MàJ {maj_date}</div>
</div>
""", unsafe_allow_html=True)

en_cours = [s for s in stock if s.get("statut") != "Vendu"]
vendus = [s for s in stock if s.get("statut") == "Vendu"]

tab1, tab2, tab3 = st.tabs([
    f"1. Alertes ({len(opportunites)})",
    f"2. Mon Stock ({len(en_cours)})",
    f"3. Bilan ({len(vendus)})"
])

# ==========================================
# ONGLET 1 : ALERTES -> VALIDATION -> NÉGO
# ==========================================
with tab1:
    if st.button("🔄 Actualiser les alertes", use_container_width=True):
        st.rerun()

    if not opportunites:
        st.info("Aucune alerte en attente. Dès que le robot valide une marge >= 50 € net, elle s'affiche ici.")
    else:
        for i, op in enumerate(opportunites):
            produit = op.get("produit", "Article")
            etat = op.get("etat", "Très bon état")
            plateforme = op.get("plateforme_achat", "Leboncoin / Vinted")
            achat = float(op.get("prix_achat", 0))
            revente = float(op.get("prix_revente", 0))
            neuf = float(op.get("prix_neuf_plus_bas", 0))
            marge = float(op.get("marge_nette", 0))
            vigilance = op.get("point_vigilance", "Vérifier facture et numéro de série.")
            nego = op.get("message_negociation", f"Bonjour, je vous prends votre {produit} immédiatement via paiement sécurisé s'il est bien complet.")
            annonce_acceptee = bool(op.get("annonce_acceptee", False))

            q = quote_plus(produit)
            url_annonce = op.get("url_annonce") or f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"

            badge_html = (
                '<span class="step-tag step-validated">Étape 2 : Annonce validée • En négociation</span>'
                if annonce_acceptee else
                '<span class="step-tag step-new">Étape 1 : Nouvelle alerte à valider</span>'
            )

            st.markdown(f"""
            <div class="deal-card">
                {badge_html}
                <div class="deal-title">{produit}</div>
                <div class="deal-sub">{etat} • Source : {plateforme} • Neuf : {neuf:.0f} €</div>
                <div class="kpi-grid">
                    <div>
                        <div class="kpi-label">Achat visé</div>
                        <div class="kpi-val">{achat:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Revente idéale</div>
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

            # ÉTAPE 1 : Accepter ou rejeter l'annonce AVANT de négocier
            if not annonce_acceptee:
                st.link_button("🔎 Aller voir l'annonce d'abord", url_annonce, use_container_width=True)
                v1, v2 = st.columns(2)
                with v1:
                    if st.button("👍 J'accepte l'annonce", key=f"acc_ad_{i}", use_container_width=True):
                        opportunites[i]["annonce_acceptee"] = True
                        github_write_json(OPP_FILE, opportunites, f"Annonce acceptée pour négo : {produit}")
                        st.rerun()
                with v2:
                    if st.button("👎 Non (Supprimer)", key=f"del_ad_{i}", use_container_width=True):
                        opportunites.pop(i)
                        github_write_json(OPP_FILE, opportunites, f"Annonce écartée : {produit}")
                        st.rerun()

            # ÉTAPE 2 : L'annonce est acceptée -> Négociation & mise en stock
            else:
                c1, c2 = st.columns(2)
                with c1:
                    st.link_button("🔎 Voir l'annonce", url_annonce, use_container_width=True)
                with c2:
                    with st.popover("💬 Message négo", use_container_width=True):
                        st.caption("Copie ce message pour négocier :")
                        st.code(nego, language=None)

                d1, d2 = st.columns(2)
                with d1:
                    with st.popover("✅ Négo acceptée", use_container_width=True):
                        with st.form(key=f"buy_form_{i}"):
                            prix_reel_achat = st.number_input("Prix d'achat accepté (€)", value=achat, min_value=0.0, step=5.0)
                            frais_port_achat = st.number_input("Frais livraison achat (€)", value=5.0, min_value=0.0, step=1.0)
                            if st.form_submit_button("📦 Mettre en stock", use_container_width=True):
                                nouvel_item = {
                                    "id": f"STK-{int(datetime.now().timestamp())}",
                                    "produit": produit,
                                    "etat": etat,
                                    "date_achat": datetime.now().strftime("%d/%m/%Y"),
                                    "prix_achat_reel": prix_reel_achat,
                                    "frais_achat": frais_port_achat,
                                    "prix_revente_cible": revente,
                                    "prix_neuf": neuf,
                                    "statut": "En transit",
                                    "recu": False,
                                    "prix_vente_reel": 0.0,
                                    "frais_vente": 0.0
                                }
                                stock.insert(0, nouvel_item)
                                github_write_json(STOCK_FILE, stock, f"Achat ajouté en stock : {produit}")
                                opportunites.pop(i)
                                github_write_json(OPP_FILE, opportunites, f"Alerte transférée en stock : {produit}")
                                st.rerun()

                with d2:
                    if st.button("❌ Non acceptée", key=f"reject_{i}", use_container_width=True):
                        opportunites.pop(i)
                        github_write_json(OPP_FILE, opportunites, f"Négo refusée/supprimée : {produit}")
                        st.rerun()

            st.divider()

# ==========================================
# ONGLET 2 : MON STOCK & GÉNÉRATEUR VENTE
# ==========================================
with tab2:
    with st.expander("➕ Ajouter un achat manuel hors alerte"):
        with st.form("manual_stock_form"):
            m_prod = st.text_input("Nom exact du produit")
            m_etat = st.selectbox("État", ["Neuf sous blister", "Très bon état + boîte/facture", "Comme neuf"])
            mc1, mc2, mc3 = st.columns(3)
            m_achat = mc1.number_input("Achat (€)", min_value=0.0, step=5.0)
            m_frais = mc2.number_input("Port achat (€)", value=0.0, min_value=0.0, step=1.0)
            m_cible = mc3.number_input("Revente idéale (€)", min_value=0.0, step=5.0)
            if st.form_submit_button("Enregistrer en stock", use_container_width=True) and m_prod:
                stock.insert(0, {
                    "id": f"STK-{int(datetime.now().timestamp())}",
                    "produit": m_prod,
                    "etat": m_etat,
                    "date_achat": datetime.now().strftime("%d/%m/%Y"),
                    "prix_achat_reel": m_achat,
                    "frais_achat": m_frais,
                    "prix_revente_cible": m_cible,
                    "prix_neuf": round(m_cible * 1.3),
                    "statut": "En transit",
                    "recu": False,
                    "prix_vente_reel": 0.0,
                    "frais_vente": 0.0
                })
                github_write_json(STOCK_FILE, stock, f"Ajout manuel stock : {m_prod}")
                st.rerun()

    if not en_cours:
        st.info("Ton stock actif est vide. Dès que tu cliques sur 'Négo acceptée' dans les alertes, le produit arrive ici.")
    else:
        for idx, item in enumerate(stock):
            if item.get("statut") == "Vendu":
                continue

            cout_total = float(item.get("prix_achat_reel", 0)) + float(item.get("frais_achat", 0))
            cible = float(item.get("prix_revente_cible", 0))
            est_recu = bool(item.get("recu", False))
            badge_statut = "🟢 Reçu — Prêt à vendre" if est_recu else "🚚 En transit (Attente colis)"

            st.markdown(f"""
            <div class="deal-card">
                <div class="deal-title">{item.get('produit')}</div>
                <div class="deal-sub">{badge_statut} • Acheté le {item.get('date_achat')}</div>
                <div class="kpi-grid">
                    <div>
                        <div class="kpi-label">Coût total</div>
                        <div class="kpi-val">{cout_total:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Prix vente idéal</div>
                        <div class="kpi-val">{cible:.0f} €</div>
                    </div>
                    <div>
                        <div class="kpi-label">Gain estimé</div>
                        <div class="kpi-val kpi-green">+{(cible - cout_total):.0f} €</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            recu_check = st.checkbox(
                "✅ J'ai reçu et contrôlé le produit (Générer l'annonce de vente)",
                value=est_recu,
                key=f"recu_{item['id']}"
            )
            if recu_check != est_recu:
                stock[idx]["recu"] = recu_check
                stock[idx]["statut"] = "Reçu - En vente" if recu_check else "En transit"
                github_write_json(STOCK_FILE, stock, f"Réception mise à jour : {item['produit']}")
                st.rerun()

            if recu_check:
                titre_vente, texte_vente = generer_annonce_vente(item)
                st.success(f"🏷️ **Prix de vente idéal conseillé : {cible:.0f} €**")
                st.caption("Titre de l'annonce à copier :")
                st.code(titre_vente, language=None)
                st.caption("Description / Mail de vente prêt à poster :")
                st.code(texte_vente, language=None)

            with st.expander("💰 Clôturer la vente (Noter prix de vente & frais)"):
                with st.form(key=f"sell_form_{item['id']}"):
                    sc1, sc2 = st.columns(2)
                    prix_vente_final = sc1.number_input("Prix vendu (€)", value=cible, min_value=0.0, step=5.0)
                    frais_livraison_vente = sc2.number_input("Frais livraison / commission (€)", value=0.0, min_value=0.0, step=1.0)
                    if st.form_submit_button("🏁 Enregistrer la vente définitive", use_container_width=True):
                        stock[idx]["statut"] = "Vendu"
                        stock[idx]["date_vente"] = datetime.now().strftime("%d/%m/%Y")
                        stock[idx]["prix_vente_reel"] = prix_vente_final
                        stock[idx]["frais_vente"] = frais_livraison_vente
                        github_write_json(STOCK_FILE, stock, f"Vente clôturée : {item['produit']}")
                        st.rerun()
            st.divider()

# ==========================================
# ONGLET 3 : BILAN FINANCIER & HISTORIQUE
# ==========================================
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
            <div class="kpi-label">Bénéfice net</div>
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
        st.info("Aucune vente clôturée pour le moment.")
    else:
        for v in vendus:
            achat_tot = float(v.get("prix_achat_reel", 0)) + float(v.get("frais_achat", 0))
            vente_brut = float(v.get("prix_vente_reel", 0))
            frais_v = float(v.get("frais_vente", 0))
            net = vente_brut - achat_tot - frais_v
            st.markdown(f"""
            <div class="deal-card">
                <div class="deal-title">{v.get('produit')}</div>
                <div class="deal-sub">Vendu le {v.get('date_vente', '-')} • Achat total : {achat_tot:.0f} € • Vente : {vente_brut:.0f} € • Frais : {frais_v:.0f} €</div>
                <div class="kpi-val kpi-green">Profit net réel : +{net:.0f} €</div>
            </div>
            """, unsafe_allow_html=True)
