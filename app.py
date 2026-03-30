from flask import Flask, jsonify
import requests
from bs4 import BeautifulSoup
from datetime import datetime

app = Flask(__name__)

BASE_URL = "https://bidb.itu.edu.tr/ExternalPages/sks/yemek-menu-v2/uzerinde-calisilan/yemek-menu.aspx"

def get_menu(tip: str, tarih: str):
    # Önce GET ile VIEWSTATE al
    params = {"tip": tip, "tarih": tarih}
    session = requests.Session()
    r = session.get(BASE_URL, params=params, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")

    viewstate = soup.find("input", {"id": "__VIEWSTATE"})
    viewstategenerator = soup.find("input", {"id": "__VIEWSTATEGENERATOR"})

    if not viewstate:
        return {"text": "Veri yok."}

    # Tip değerini belirle
    if "aksam" in tip:
        yemek_tipi = "itu-aksam-yemegi-genel"
    else:
        yemek_tipi = "itu-ogle-yemegi-genel"

    # POST isteği gönder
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

    # Menüyü parse et
    rows = soup2.select("#pnlYemekMenu table tbody tr")
    if not rows:
        return {"text": "Veri yok."}

    menu_items = []
    for row in rows:
        cols = row.find_all("td")
        if len(cols) >= 2:
            kategori = cols[0].get_text(strip=True)
            yemek_adi = cols[1].get_text(strip=True).replace("\n", "").strip()
            # info icon metnini temizle
            yemek_adi = yemek_adi.split("\xa0")[0].strip()
            if kategori and yemek_adi:
                menu_items.append(f"{kategori}: {yemek_adi}")

    if not menu_items:
        return {"text": "Veri yok."}

    return {"text": "\n".join(menu_items)}


@app.route("/menu")
def menu():
    now = datetime.now()
    tarih = now.strftime("%-d.%-m.%Y")  # örn: 30.3.2026

    # Öğle: 11:30 - 14:00, Akşam: 17:00 - 19:30
    t = now.hour * 60 + now.minute  # dakika cinsinden
    if 17 * 60 <= t <= 19 * 60 + 30:
        tip = "aksam"
    elif 11 * 60 + 30 <= t <= 14 * 60:
        tip = "ogle"
    else:
        # Yemek saati dışında, bir sonraki öğünü göster
        if t < 11 * 60 + 30:
            tip = "ogle"
        elif t < 17 * 60:
            tip = "aksam"
        else:
            tip = "ogle"  # gece → yarın öğle

    return jsonify(get_menu(tip, tarih))


@app.route("/menu/ogle")
def ogle():
    now = datetime.now()
    tarih = now.strftime("%-d.%-m.%Y")
    return jsonify(get_menu("ogle", tarih))


@app.route("/menu/aksam")
def aksam():
    now = datetime.now()
    tarih = now.strftime("%-d.%-m.%Y")
    return jsonify(get_menu("aksam", tarih))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
