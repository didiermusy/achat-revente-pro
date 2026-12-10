# auto_scan.py — Version Pro Complète (10 décembre 2026)
# Intègre :
# 1. Modèle IA actif : gemini-3.5-flash-lite
# 2. Prix vendeur affiché distinct de l'achat visé (négociation)
# 3. Extraction des vrais liens directs des annonces via grounding_chunks
# 4. Marges réalistes : décote obligatoire de 25 % minimum sous le vrai prix neuf (Idealo)
# 5. Rotation rapide (anti-stock) : uniquement des produits liquides vendus en moins de 7 jours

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


def nettoyer_prix(val):
    if isinstance(val, (int, float)):
        return float(val)
    if not val:
        return 0.0
    chiffres = re.findall(r"[\d]+[.,]?[\d]*", str(val).replace(" ", ""))
    return float(chiffres[0].replace(",", ".")) if chiffres else 0.0


def extraire_liens_grounding(response):
    """Récupère les vraies URLs des pages trouvées par Google Search."""
    liens = []
    try:
        candidates = getattr(response, "candidates", []) or []
        for cand in candidates:
            gm = getattr(cand, "grounding_metadata", None)
            chunks = getattr(gm, "grounding_chunks", []) or []
            for ch in chunks:
                web = getattr(ch, "web", None)
                uri = getattr(web, "uri", "") if web else ""
                title = getattr(web, "title", "") if web else ""
                if uri and uri.startswith("http"):
                    liens.append({"uri": uri, "title": title})
    except Exception:
        pass
    return liens


def trouver_vrai_lien(nom_produit, plateforme_achat, url_ia, liens_grounding):
    """Associe en priorité la vraie URL de l'annonce issue de Google Search."""
    domaines_plateformes = {
        "leboncoin": "leboncoin.fr",
        "vinted": "vinted.fr",
        "ebay": "ebay.fr",
        "rakuten": "rakuten.com",
        "vestiaire": "vestiairecollective.com",
    }
    plat = (plateforme_achat or "").lower()
    domaine_cible = next(
        (dom for key, dom in domaines_plateformes.items() if key in plat), ""
    )
    mots_produit = [
        m for m in re.findall(r"[a-z0-9]{3,}", nom_produit.lower())
        if m not in {"pour", "avec", "sans", "neuf", "bon", "etat", "boite", "facture"}
    ]

    meilleur_lien = ""
    meilleur_score = 0

    for item in liens_grounding:
        uri = item["uri"]
        texte_ref = f"{uri} {item['title']}".lower()
        # Ignorer les pages d'accueil ou de recherche génériques
        if any(bad in uri.lower() for bad in ["/recherche?", "/catalog?", "/sch/i.html", "google.com"]):
            continue
        score = 0
        if domaine_cible and domaine_cible in uri.lower():
            score += 5
        for mot in mots_produit:
            if mot in texte_ref:
                score += 2
        if score > meilleur_score and score >= 4:
            meilleur_score = score
            meilleur_lien = uri

    if meilleur_lien:
        url_annonce = meilleur_lien
    elif url_ia and str(url_ia).startswith("http") and "google.com" not in str(url_ia):
        url_annonce = str(url_ia).strip()
    else:
        q = quote_plus(nom_produit)
        if "leboncoin" in plat:
            url_annonce = f"https://www.leboncoin.fr/recherche?text={q}&sort=price&order=asc"
        elif "ebay" in plat:
            url_annonce = f"https://www.ebay.fr/sch/i.html?_nkw={q}&_sop=15&LH_BIN=1"
        elif "rakuten" in plat:
            url_annonce = f"https://fr.shopping.rakuten.com/s/{q}?sort=price_asc"
        else:
            url_annonce = f"https://www.vinted.fr/catalog?search_text={q}&order=price_low_to_high"

    q = quote_plus(nom_produit)
    url_lowest = f"https://www.idealo.fr/prechcat.html?q={q}"
    return url_annonce, url_lowest


def push_to_github(data):
    if not GITHUB_TOKEN:
        return
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_FILE}"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
    }
    res = requests.get(url, headers=headers)
    sha = res.json().get("sha") if res.status_code == 200 else None
    content_b64 = base64.b64encode(
        json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")
    ).decode("utf-8")
    payload = {
        "message": "Scan Auto : Prix Vendeur + Vrais Liens + Marges Realistes + Rotation Rapide",
        "content": content_b64,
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
            f"#{idx} {op['produit']} ({op['etat']}) : +{op['marge_nette']:.0f}€ net | "
            f"Vendeur {op['prix_vendeur']:.0f}€ -> Achat visé {op['prix_achat']:.0f}€ -> "
            f"Revente {op['prix_revente']:.0f}€ (Neuf {op['prix_neuf_plus_bas']:.0f}€) | {op['delai_revente']}"
        )
    corps = "\n".join(lignes)
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=corps.encode("utf-8"),
        headers={
            "Title": f"{len(opps)} PEPITE(S) ROTATION RAPIDE VALIDEE(S) !",
            "Priority": "high",
            "Tags": "moneybag,gem,fire",
        },
    )


def run_filtered_scan():
    if not GEMINI_API_KEY:
        print("ERREUR : GEMINI_API_KEY manquante.")
        raise SystemExit(1)

    client = genai.Client(api_key=GEMINI_API_KEY)
    date_str = datetime.now().strftime("%d/%m/%Y")

    prompt = f"""
    Tu es un analyste expert français en achat-revente e-commerce spécialisé dans les GROSSES MARGES à ROTATION ULTRA-RAPIDE (zéro stock dormant). Nous sommes le {date_str}.
    Recherche sur le web 6 annonces réelles et actives en France sur Leboncoin, Vinted, eBay France ou Rakuten.

    RÈGLES STRICTEMENT OBLIGATOIRES :
    1. ZÉRO STOCK DORMANT (ROTATION < 7 JOURS) : Sélectionne UNIQUEMENT des références grand public à très forte demande qui partent généralement en moins de 7 jours (consoles PS5/Switch OLED/Steam Deck, iPhone/Samsung Galaxy récents, casques/enceintes Bose/Sony/JBL/AirPods, outillage électroportatif Bosch Pro/Makita/DeWalt, machines café Delonghi, LEGO récents, caméras GoPro/DJI). EXCLUS strictement les objets encombrants (meubles, gros électroménager, vélos), les vêtements/chaussures et les produits de niche lents à vendre.
    2. ÉTAT IRRÉPROCHABLE : Uniquement "Neuf sous blister" ou "Comme neuf / Très bon état" avec boîte d'origine et facture. Écarte tout produit rayé, sans boîte, reconditionné grade B/C ou pour pièces.
    3. PRIX NEUF RÉEL & MARGE RÉALISTE : Vérifie d'abord le prix neuf le plus bas actuellement constaté en ligne en France (Idealo, Amazon, Fnac, Boulanger, Darty). Fixe ton prix de revente occasion au minimum 25 % à 35 % EN DESSOUS de ce vrai prix neuf (jamais au prix du neuf).
    4. PRIX VENDEUR vs ACHAT VISÉ : Indique le prix exact affiché par le vendeur sur l'annonce ("prix_vendeur") et le prix d'achat négocié visé ("prix_achat", inférieur ou égal au prix vendeur) permettant de dégager au moins 50 € de marge nette réelle après frais.
    5. LIEN DIRECT : Fournis l'URL exacte de l'annonce trouvée dans tes résultats de recherche dans "url_annonce".

    Réponds UNIQUEMENT par un tableau JSON strict (sans texte avant ni après) avec ces clés exactes :
    [
      {{
        "produit": "Nom exact du modèle + capacité/couleur",
        "etat": "Neuf sous blister ou Comme neuf + boîte/facture",
        "plateforme_achat": "Leboncoin ou Vinted ou eBay ou Rakuten",
        "url_annonce": "https://...",
        "prix_vendeur": 165,
        "prix_achat": 145,
        "prix_neuf_plus_bas": 329,
        "prix_revente": 230,
        "frais_estimes": 15,
        "marge_nette": 70,
        "rentabilite_pct": 48.3,
        "delai_revente": "2 à 5 jours",
        "point_vigilance": "Contrôle précis à demander au vendeur (facture, numéro de série, scellé)",
        "message_negociation": "Bonjour, votre article m'intéresse. Si l'état est bien irréprochable avec boîte et facture, je vous le prends immédiatement via paiement sécurisé à 145 €. Cordialement."
      }}
    ]
    """

    try:
        response = client.models.generate_content(
            model=MODELE_IA,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}],
                temperature=0.2,
            ),
        )
        liens_grounding = extraire_liens_grounding(response)
        texte = response.text.strip()
        if "```json" in texte:
            texte = texte.split("```json")[1].split("```")[0].strip()
        elif "```" in texte:
            texte = texte.split("```")[1].split("```")[0].strip()

        candidats = json.loads(texte)
    except Exception as e:
        print(f"Erreur lors de l'analyse IA : {e}")
        raise SystemExit(1)

    mots_interdits = [
        "rayé", "rayure", "abîmé", "pour pièces", "hs",
        "sans boîte", "sans boite", "fissuré", "cassé",
        "correct", "satisfaisant", "encombrant", "canapé", "frigo"
    ]
    valides = []

    for item in candidats:
        etat_str = str(item.get("etat", "")).lower()
        prod_str = str(item.get("produit", "")).lower()
        if any(mot in etat_str or mot in prod_str for mot in mots_interdits):
            continue

        vendeur = nettoyer_prix(item.get("prix_vendeur"))
        achat = nettoyer_prix(item.get("prix_achat"))
        neuf = nettoyer_prix(item.get("prix_neuf_plus_bas"))
        revente = nettoyer_prix(item.get("prix_revente"))
        frais = nettoyer_prix(item.get("frais_estimes"))

        if vendeur <= 0 and achat > 0:
            vendeur = achat
        if achat <= 0 or neuf <= 0 or revente <= 0:
            continue
        if achat > vendeur:
            achat = vendeur

        marge_nette = revente - achat - frais
        rentabilite = (marge_nette / achat) * 100
        ecart_neuf_pct = ((neuf - revente) / neuf) * 100

        # Verrous stricts :
        # - Revente au moins 25 % sous le vrai prix neuf (marge réaliste)
        # - Marge nette >= 50 €
        # - Rentabilité >= 25 %
        if ecart_neuf_pct >= 25.0 and marge_nette >= 50.0 and rentabilite >= 25.0:
            url_annonce, url_lowest = trouver_vrai_lien(
                item.get("produit", ""),
                item.get("plateforme_achat", ""),
                item.get("url_annonce", ""),
                liens_grounding,
            )
            item["prix_vendeur"] = vendeur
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
        print(f"{len(top_opps)} pépite(s) à rotation rapide validée(s) et notification envoyée.")
    else:
        print("Aucune opportunité >= 50€ net à rotation rapide n'a passé les verrous sur ce scan.")


if __name__ == "__main__":
    run_filtered_scan()
