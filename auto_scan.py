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


def load_github_db():
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_FILE}"
    headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}
    r = requests.get(url, headers=headers, timeout=10)
    if r.status_code == 200:
        content = base64.b64decode(r.json()["content"]).decode("utf-8")
        return json.loads(content), r.json().get("sha")
    return {"opportunites": [], "derniere_maj": "", "offres": [], "stock": [], "ventes": []}, None


def save_github_db(data, sha=None):
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_FILE}"
    headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}
    content_b64 = base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8")
    payload = {
        "message": f"Auto-Scan Validé 3 Clics ({datetime.now().strftime('%d/%m %H:%M')})",
        "content": content_b64,
    }
    if sha:
        payload["sha"] = sha
    requests.put(url, headers=headers, json=payload, timeout=12)


def send_ntfy(title, message):
    if not NTFY_TOPIC:
        return
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title.encode("utf-8"), "Priority": "high", "Tags": "white_check_mark,moneybag"},
        timeout=8,
    )


def run_filtered_scan():
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY manquante dans les secrets GitHub.")

    # Force l'endpoint Gemini Developer (generativelanguage.googleapis.com) et non Vertex AI
    client = genai.Client(api_key=GEMINI_API_KEY, vertexai=False)
    date_str = datetime.now().strftime("%d %B %Y")

    prompt = f"""
    Tu es un analyste expert français en achat-revente e-commerce. Nous sommes le {date_str}.
    Recherche sur le web 5 candidats réels d'achat-revente du moment sur des plateformes sécurisées (Vinted, Leboncoin, eBay, Rakuten, Vestiaire Collective, Back Market).
    Pour chaque produit, estime avec rigueur :
    - `prix_plus_bas_net` : le prix neuf le plus bas constaté actuellement sur le net en France (Idealo / boutiques en promo).
    - `prix_revente` : ton prix de revente réaliste d'occasion (nettement inférieur au prix du neuf).
    - `prix_negocier` : prix d'achat cible après négociation.
    - `frais_achat_port` et `frais_revente_estimes`.
    - `marge_euros` = `prix_revente` - `prix_negocier` - `frais_achat_port` - `frais_revente_estimes`.

    Réponds UNIQUEMENT en JSON valide (liste de 5 objets) avec exactement ces clés :
    nom, etat, site_achat, site_revente, prix_reel_marche, prix_plus_bas_net (float), source_prix_bas, prix_affiche (float), prix_negocier (float), frais_achat_port (float), prix_revente (float), frais_revente_estimes (float), marge_euros (float), marge_pct (int), msg_nego, pourquoi, verif.
    """

    resp = client.models.generate_content(
        model=MODELE_IA,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.1,
        ),
    )
    brut = resp.text.strip().replace("```json", "").replace("```", "").strip()
    d, f = brut.find("["), brut.rfind("]")
    if d != -1 and f != -1:
        brut = brut[d : f + 1]
    brut = re.sub(r",\s*([\]}])", r"\1", brut)
    candidats = json.loads(brut)

    valides = []
    for c in candidats:
        prix_neuf_bas = float(c.get("prix_plus_bas_net", 0))
        prix_rev = float(c.get("prix_revente", 0))
        prix_ach = float(c.get("prix_negocier", 0))
        port_ach = float(c.get("frais_achat_port", 6.0))
        frais_rev = float(c.get("frais_revente_estimes", 10.0))

        marge_nette = round(prix_rev - prix_ach - port_ach - frais_rev, 2)
        cout_total = prix_ach + port_ach
        marge_pct = int(round((marge_nette / cout_total) * 100)) if cout_total > 0 else 0

        ecart_neuf_ok = prix_rev <= (prix_neuf_bas * 0.85)
        marge_ok = (marge_nette >= 30.0) and (marge_pct >= 20)

        if ecart_neuf_ok and marge_ok:
            u_ann, u_low = build_direct_links(c["nom"], c.get("site_achat", ""))
            c["marge_euros"] = marge_nette
            c["marge_pct"] = marge_pct
            c["lien"] = u_ann
            c["lien_prix_bas"] = u_low
            c["pourquoi"] = f"✅ [VALIDÉ 3 CLICS : Revente {int(prix_rev)}€ vs Neuf bas {int(prix_neuf_bas)}€] " + c.get("pourquoi", "")
            valides.append(c)

    valides.sort(key=lambda x: x["marge_euros"], reverse=True)
    top_valides = valides[:3]

    if not top_valides:
        print("Aucune opportunité n'a passé les 3 verrous de sécurité aujourd'hui. Pas d'alerte envoyée.")
        return

    for idx, item in enumerate(top_valides, start=1):
        item["rang"] = idx

    db, sha = load_github_db()
    db["opportunites"] = top_valides
    db["derniere_maj"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    save_github_db(db, sha)

    lignes_notif = [
        f"#{it['rang']} {it['nom']} : +{it['marge_euros']:.0f}€ net (Revente {it['prix_revente']:.0f}€ vs Neuf {it['prix_plus_bas_net']:.0f}€)"
        for it in top_valides
    ]
    send_ntfy(
        f"💎 {len(top_valides)} Pépite(s) Validée(s) 3 Clics !",
        "\n".join(lignes_notif),
    )
    print(f"{len(top_valides)} opportunité(s) validée(s) et notification envoyée.")


if __name__ == "__main__":
    run_filtered_scan()
