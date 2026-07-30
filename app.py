# -*- coding: utf-8 -*-
"""
RAVEN WEB  —  Google E-Tablo'dan CANLI okuyan sürüm
----------------------------------------------------------------------
Excel'de hesaplanmış hazır bölümleri (Özet Gelir/Bilanço, Karne, Likidite &
Kaldıraç) doğrudan Google E-Tablo'dan çeker. Formül yeniden yazılmaz;
Google'daki sonuçlar aynen yansıtılır.

Excel'de yeni hisse çekip Google'a güncelleyince -> "Yenile" de, burası güncellenir.
"""

import json
import requests
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------
# AYAR: senin tablonun kimliği (linkten alındı)
# ----------------------------------------------------------------------
SHEET_ID = "1n3t0FR_sL9SmiQMLD5xviwiDT4yP-j8gGnvSKcqgp6I"

NAVY, GOLD = "#0B2545", "#C9A227"

st.set_page_config(page_title="RAVEN | Hisse Analiz", page_icon="📊", layout="wide")
st.markdown(f"""
<style>
    html, body, [class*="css"] {{ font-family: Arial, sans-serif; }}
    h1,h2,h3 {{ color:{NAVY}; }}
    thead tr th {{ background:{NAVY} !important; color:#fff !important; }}
    div[data-testid="stMetric"] {{
        background:#fff; border:1px solid #e6e6e6; border-left:5px solid {GOLD};
        border-radius:10px; padding:10px 14px;
    }}
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# Google E-Tablo okuyucu (gviz JSON -> 2B liste, hücrelerin görünen değeri)
# ----------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def gv(sheet: str, rng: str):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    params = {"tqx": "out:json", "sheet": sheet, "range": rng, "headers": "0"}
    r = requests.get(url, params=params, timeout=25)
    r.raise_for_status()
    txt = r.text
    data = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
    out = []
    for row in data["table"]["rows"]:
        vals = []
        for cell in row.get("c", []):
            if cell is None:
                vals.append("")
            else:
                f, v = cell.get("f"), cell.get("v")
                vals.append(f if f is not None else ("" if v is None else v))
        out.append(vals)
    return out


def grid(vals, header=True, pick=None):
    """2B listeyi tabloya çevirip gösterir. pick=[sütun indeksleri] ile seçebilirsin."""
    if not vals:
        st.info("Veri bulunamadı.")
        return
    if pick is not None:
        vals = [[(row[i] if i < len(row) else "") for i in pick] for row in vals]
    if header:
        cols = [str(c) if str(c).strip() else f"S{j+1}" for j, c in enumerate(vals[0])]
        df = pd.DataFrame(vals[1:], columns=cols)
    else:
        df = pd.DataFrame(vals)
    st.dataframe(df, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------
# KENAR ÇUBUĞU
# ----------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"### <span style='color:{GOLD}'>RAVEN</span>", unsafe_allow_html=True)
    st.caption("Google E-Tablo'dan canlı okunuyor.")
    if st.button("🔄 Yenile"):
        gv.clear()
        st.rerun()

# ----------------------------------------------------------------------
# BAŞLIK + KPI
# ----------------------------------------------------------------------
try:
    kpi = gv("Dashboard", "B4:I6")   # üst blok (dönem, kod, fiyat, getiriler)
except Exception as e:
    st.error("Google E-Tablo okunamadı. Tablonun 'Bağlantıya sahip herkes → Görüntüleyen' "
             "olarak paylaşıldığından emin ol.")
    st.stop()

def hucre(r, c):
    try: return kpi[r][c]
    except Exception: return ""

kod = hucre(1, 1)          # C5 = Seçilen Hisse Kodu
donem = hucre(0, 1)        # C4 = Son Bilanço Dönemi
fiyat = hucre(2, 1)        # C6 = Güncel Fiyat

st.markdown(f"# 📊 {kod} — Şirket Panosu")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Hisse", str(kod))
c2.metric("Son Bilanço Dönemi", str(donem))
c3.metric("Güncel Fiyat", str(fiyat))
c4.metric("Günlük / Yıllık", f"{hucre(0,5)}  /  {hucre(1,7)}")

st.divider()

# ----------------------------------------------------------------------
# ÖZET GELİR TABLOSU  +  ÖZET BİLANÇO  (yan yana)
# ----------------------------------------------------------------------
g1, g2 = st.columns(2)
with g1:
    st.subheader("Özet Gelir Tablosu")
    grid(gv("Dashboard", "B8:E13"))
with g2:
    st.subheader("Özet Bilanço")
    grid(gv("Dashboard", "F8:I13"))

# ----------------------------------------------------------------------
# ŞİRKET KARNESİ
# ----------------------------------------------------------------------
st.subheader("Şirket Karnesi")
grid(gv("Dashboard", "B16:H17"), header=False)

st.divider()

# ----------------------------------------------------------------------
# LİKİDİTE & KALDIRAÇ  (bizim eklediğimiz tablo: B181:K186)
#   sütunlar: 0=Kalem, 4=Son Değer, 7=Piyasa Değerine Oran, 9=Toplam Varlığa Oran
# ----------------------------------------------------------------------
st.subheader("Likidite & Kaldıraç")
grid(gv("Dashboard", "B181:K186"), pick=[0, 4, 7, 9])

# ----------------------------------------------------------------------
# OTOMATİK TREND ANALİZİ  (bonus)
# ----------------------------------------------------------------------
st.subheader("Otomatik Trend Analizi")
grid(gv("Dashboard", "B20:H25"))

st.caption("RAVEN Web · Google E-Tablo'dan canlı · güncellemek için Excel'i çekip Google'a yeniden yükle, sonra Yenile.")
