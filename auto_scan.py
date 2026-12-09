import os
import re
import json
import base64
import requests
from urllib.parse import quote_plus
from datetime import datetime
from google import genai
from google.genai import types

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GITHUB_TOKEN = os.environ.get("GH_PAT", "").strip()
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
REPO = "didiermusy/achat-revente-pro"
DATA_FILE = "achat_revente_pro_db.json"
MODELE_IA = "gemini-3.5-flash-lite"


def build_direct_links(nom_produit, plateforme_achat=""):
    q = quote_plus(nom_produit)
    plat = plateforme_achat.lower()
    if "leboncoin" in plat:
        url_annonce = f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"
    elif "ebay" in plat:
        url_annonce = f"https://www.ebay.fr/sch/i.html?_nkw={q}&_sop=15&LH_BIN=1"
    elif "rakuten" in plat:
        url_annonce = f"https://fr.shopping.rakuten.com/s/{q}?sort=price_asc"
    else:
        url_annonce = f"https://www.vinted.fr/catalog?search_text={q}&order=price_low_to_high"
    url_lowest = f"https://www.idealo.fr/prechcat.html?q={q}"
    return url_annonce, url_lowest


def nettoyer_prix(val):
    if isinstance(val, (int, float)):
        return float(val)
    if not val:
        return 0.0
    chiffres = re.findall(r"[\d]+[.,]?[\d]*", str(val).replace(" ", ""))
    return float(chiffres[0].replace(",", ".")) if chiffres else 0.0


def push_to_github(data):
    if not GITHUB_TOKEN:
        return
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_FILE}"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    res = requests.get(url, headers=headers)
    sha = res.json().get("sha") if res.status_code == 200 else None
    content_b64 = base64.b64encode(
        json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")
    ).decode("utf-8")
    payload = {
        "message": "🤖 Scan Auto Grosses Marges + État Irréprochable",
        "content": content_b64
    }
    if sha:
        payload["sha"] = sha
    requests.put(url, headers=headers, json=payload)


def send_ntfy_alert(opps):
    if not NTFY_TOPIC or not opps:
        return
    lignes = []
    for idx, op in enumerate(opps, 1):
        lignes.append(
            f"#{idx} {op['produit']} ({op['etat']}) : +{op['marge_nette']:.0f}€ net "
            f"(Achat {op['prix_achat']:.0f}€ → Revente {op['prix_revente']:.0f}€ | Neuf {op['prix_neuf_plus_bas']:.0f}€)"
        )
    corps = "\n".join(lignes)
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=corps.encode("utf-8"),
        headers={
            "Title": f"💎🔥 {len(opps)} GROSSE(S) MARGE(S) VALIDÉE(S) !",
            "Priority": "high",
            "Tags": "moneybag,gem,fire"
        }
    )


def run_filtered_scan():
    if not GEMINI_API_KEY:
        print("ERREUR : GEMINI_API_KEY manquante.")
        return

    client = genai.Client(api_key=GEMINI_API_KEY)
    date_str = datetime.now().strftime("%d/%m/%Y")

    prompt = f"""
    Tu es un analyste expert français en achat-revente e-commerce spécialisé dans les GROSSES MARGES sur du matériel irréprochable. Nous sommes le {date_str}.
    Recherche sur le web 6 opportunités réelles et actuelles d'achat-revente en France (tech haut de gamme, audio, photo, outillage pro, montres, maroquinerie authentifiée, électroménager premium) sur des plateformes sécurisées (Vinted, Leboncoin, eBay, Rakuten, Vestiaire Collective).

    RÈGLES STRICTEMENT OBLIGATOIRES :
    1. QUALITÉ IRRÉPROCHABLE : Sélectionne UNIQUEMENT du matériel en état "Neuf sous blister" ou "Très bon état / Comme neuf" avec boîte d'origine et facture. Écarte d'office tout article rayé, abîmé, sans boîte, reconditionné grade B/C ou pour pièces.
    2. GROSSE MARGE : Vise des produits à forte valeur ajoutée (achat entre 80 € et 600 €) permettant de dégager au minimum 50 € à 150 € de marge nette réelle après frais de plateforme et d'envoi.
    3. LIQUIDITÉ : Choisis des références très demandées qui se revendent en moins de 10 jours sur le marché français de l'occasion.

    Pour chaque opportunité, vérifie le prix neuf le plus bas en France (Idealo, Amazon, Fnac, Darty), le prix d'achat constaté, le prix de revente rapide et les frais.
    Réponds UNIQUEMENT par un tableau JSON strict (sans texte avant ni après) avec ces clés exactes :
    [
      {{
        "produit": "Nom exact du modèle + capacité/couleur",
        "etat": "Neuf sous blister ou Très bon état + boîte/facture",
        "plateforme_achat": "Vinted ou Leboncoin ou eBay ou Rakuten",
        "prix_achat": 150,
        "prix_neuf_plus_bas": 329,
        "prix_revente": 240,
        "frais_estimes": 15,
        "marge_nette": 75,
        "rentabilite_pct": 50,
        "delai_revente": "3 à 7 jours",
        "point_vigilance": "Contrôle précis à demander au vendeur (facture, numéro de série, scellé)",
        "message_negociation": "Bonjour, votre article m'intéresse. Si l'état est bien irréprochable avec boîte et facture, je vous le prends immédiatement via paiement sécurisé à 135 €. Cordialement."
      }}
    ]
    """

    try:
        response = client.models.generate_content(
            model=MODELE_IA,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}],
                temperature=0.2
            )
        )
        texte = response.text.strip()
        if "```json" in texte:
            texte = texte.split("```json")[1].split("```")[0].strip()
        elif "```" in texte:
            texte = texte.split("```")[1].split("```")[0].strip()

        candidats = json.loads(texte)
    except Exception as e:
        print(f"Erreur lors de l'analyse IA : {e}")
        return

    mots_interdits = ["rayé", "rayure", "abîmé", "pour pièces", "hs", "sans boîte", "sans boite", "fissuré", "cassé", "correct", "satisfaisant"]
    valides = []

    for item in candidats:
        etat_str = str(item.get("etat", "")).lower()
        if any(mot in etat_str for mot in mots_interdits):
            continue

        achat = nettoyer_prix(item.get("prix_achat"))
        neuf = nettoyer_prix(item.get("prix_neuf_plus_bas"))
        revente = nettoyer_prix(item.get("prix_revente"))
        frais = nettoyer_prix(item.get("frais_estimes"))

        if achat <= 0 or neuf <= 0 or revente <= 0:
            continue

        marge_nette = revente - achat - frais
        rentabilite = (marge_nette / achat) * 100
        ecart_neuf_pct = ((neuf - revente) / neuf) * 100

        # 3 verrous financiers stricts : revente >= 20% sous le neuf, marge >= 50€, rentabilité >= 25%
        if ecart_neuf_pct >= 20.0 and marge_nette >= 50.0 and rentabilite >= 25.0:
            url_annonce, url_lowest = build_direct_links(
                item.get("produit", ""), item.get("plateforme_achat", "")
            )
            item["prix_achat"] = achat
            item["prix_neuf_plus_bas"] = neuf
            item["prix_revente"] = revente
            item["frais_estimes"] = frais
            item["marge_nette"] = round(marge_nette, 2)
            item["rentabilite_pct"] = round(rentabilite, 1)
            item["url_annonce"] = url_annonce
            item["url_lowest"] = url_lowest
            item["date_scan"] = datetime.now().strftime("%d/%m/%Y %H:%M")
            valides.append(item)

    valides.sort(key=lambda x: x["marge_nette"], reverse=True)
    top_opps = valides[:3]

    if top_opps:
        push_to_github(top_opps)
        send_ntfy_alert(top_opps)
        print(f"{len(top_opps)} grosse(s) marge(s) irréprochable(s) validée(s) et notification envoyée.")
    else:
        print("Aucune opportunité >= 50€ net en état irréprochable n'a passé les verrous sur ce scan.")


if __name__ == "__main__":
    run_filtered_scan()
