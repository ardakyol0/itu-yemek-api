from flask import Flask, jsonify, request
import requests
from bs4 import BeautifulSoup
from datetime import datetime

app = Flask(__name__)

BASE_URL = "https://bidb.itu.edu.tr/ExternalPages/sks/yemek-menu-v2/uzerinde-calisilan/yemek-menu.aspx"

VEGAN_KEYWORDS = ["salata", "meyve", "ayran", "yoğurt", "cacık", "pilav", "makarna", "çorba", "mercimek", "fasulye", "nohut", "bulgur"]

def get_menu(tip: str, tarih: str, vegan: bool = False):
    session = requests.Session()
    r = session.get(BASE_URL, params={"tip": tip, "tarih": tarih}, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")

    viewstate = soup.find("input", {"id": "__VIEWSTATE"})
    viewstategenerator = soup.find("input", {"id": "__VIEWSTATEGENERATOR"})

    if not viewstate:
        return {"text": "Veri yok."}

    yemek_tipi = "itu-aksam-yemegi-genel" if "aksam" in tip else "itu-ogle-yemegi-genel"

    payload = {
        "__VIEWSTATE": viewstate["value"],
        "__VIEWSTATEGENERATOR": viewstategenerator["value"] if viewstategenerator else "",
        "ddlYemekTipi": yemek_tipi,
        "hfYemekTipi": yemek_tipi,
        "hfDate": tarih,
        "datepicker": tarih,
        "btnGoster": "Göster",
    }

    r2 = session.post(BASE_URL, data=payload, timeout=10)
    soup2 = BeautifulSoup(r2.text, "html.parser")

    rows = soup2.select("#pnlYemekMenu table tbody tr")
    if not rows:
        return {"text": "Veri yok."}

    menu_items = []
    for row in rows:
        cols = row.find_all("td")
        if len(cols) >= 2:
            kategori = cols[0].get_text(strip=True)
            kategori = kategori.replace("Tatlı-Salata-Meyve-İçecek Çeşitleri", "Seçmeli")
            yemek_adi = cols[1].get_text(strip=True).replace("\n", "").strip()
            yemek_adi = yemek_adi.split("\xa0")[0].strip()

            if vegan:
                if not any(k in yemek_adi.lower() for k in VEGAN_KEYWORDS):
                    continue

            if kategori and yemek_adi:
                menu_items.append(f"{kategori}: {yemek_adi}")

    if not menu_items:
        return {"text": "Veri yok."}

    return {"text": "\n".join(menu_items)}


@app.route("/menu")
def menu():
    now = datetime.now()
    tarih = now.strftime("%-d.%-m.%Y")
    vegan = request.args.get("vegan", "false").lower() == "true"

    t = now.hour * 60 + now.minute
    if 17 * 60 <= t <= 19 * 60 + 30:
        tip = "aksam"
    elif 11 * 60 + 30 <= t <= 14 * 60:
        tip = "ogle"
    else:
        tip = "ogle" if t < 11 * 60 + 30 else "aksam" if t < 17 * 60 else "ogle"

    return jsonify(get_menu(tip, tarih, vegan))


@app.route("/menu/ogle")
def ogle():
    now = datetime.now()
    vegan = request.args.get("vegan", "false").lower() == "true"
    return jsonify(get_menu("ogle", now.strftime("%-d.%-m.%Y"), vegan))


@app.route("/menu/aksam")
def aksam():
    now = datetime.now()
    vegan = request.args.get("vegan", "false").lower() == "true"
    return jsonify(get_menu("aksam", now.strftime("%-d.%-m.%Y"), vegan))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)