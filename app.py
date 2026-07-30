# -*- coding: utf-8 -*-
"""
RAVEN WEB  —  Google E-Tablo'dan CANLI okuyan surum
Excel'de hesaplanmis hazir bolumleri dogrudan Google E-Tablo'dan ceker.
Excel'de yeni hisse cekip Google'a guncelleyince -> "Yenile" de.
"""

import json
import requests
import pandas as pd
import streamlit as st

SHEET_ID = "1n3t0FR_sL9SmiQMLD5xviwiDT4yP-j8gGnvSKcqgp6I"
NAVY, GOLD = "#0B2545", "#C9A227"

st.set_page_config(page_title="RAVEN | Hisse Analiz", page_icon="📊", layout="wide")
st.markdown(f"""
<style>
    html, body, [class*="css"] {{ font-family: Arial, sans-serif; }}
    h1,h2,h3 {{ color:{GOLD}; }}
    thead tr th {{ background:{NAVY} !important; color:#fff !important; }}
</style>
""", unsafe_allow_html=True)


# ---------------- Google E-Tablo okuyucu ----------------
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


def _uniq(cols):
    seen, out = {}, []
    for c in cols:
        c = str(c).strip() or "-"
        if c in seen:
            seen[c] += 1
            c = f"{c} {seen[c]}"
        else:
            seen[c] = 0
        out.append(c)
    return out


def grid(vals, header=True, pick=None, cols=None):
    if not vals:
        st.caption("Veri yok."); return
    if pick is not None:
        vals = [[(r[i] if i < len(r) else "") for i in pick] for r in vals]
    if cols is not None:
        df = pd.DataFrame(vals, columns=_uniq(cols))
    elif header:
        df = pd.DataFrame(vals[1:], columns=_uniq(vals[0]))
    else:
        df = pd.DataFrame(vals)
    st.dataframe(df, use_container_width=True, hide_index=True)


def section(title, fn):
    st.subheader(title)
    try:
        fn()
    except Exception as e:
        st.caption(f"(Bu bolum okunamadi — aralik senin dosyanda kaymis olabilir: {e})")


# ---------------- Kenar cubugu ----------------
with st.sidebar:
    st.markdown(f"### <span style='color:{GOLD}'>RAVEN</span>", unsafe_allow_html=True)
    st.caption("Google E-Tablo'dan canli okunuyor.")
    if st.button("🔄 Yenile"):
        gv.clear()
        st.rerun()

# ---------------- Baslik + KPI ----------------
try:
    kpi = gv("Dashboard", "B4:I6")
except Exception:
    st.error("Google E-Tablo okunamadi. Tablonun 'Baglantiya sahip herkes -> Goruntuleyen' "
             "olarak paylasildigindan emin ol.")
    st.stop()

def hucre(r, c):
    try: return kpi[r][c]
    except Exception: return ""

kod = hucre(1, 1)
st.markdown(f"# 📊 {kod} — Sirket Panosu")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Hisse", str(kod))
c2.metric("Son Bilanco Donemi", str(hucre(0, 1)))
c3.metric("Guncel Fiyat", str(hucre(2, 1)))
c4.metric("Gunluk / 1Y Getiri", f"{hucre(0,5)} / {hucre(1,7)}")

st.divider()

# ---------------- Ozet Gelir + Ozet Bilanco ----------------
g1, g2 = st.columns(2)
with g1:
    section("Ozet Gelir Tablosu", lambda: grid(
        gv("Dashboard", "B9:E13"),
        cols=["Metrik", "Guncel Donem", "Onceki Donem", "%"]))
with g2:
    section("Ozet Bilanco", lambda: grid(
        gv("Dashboard", "F9:I13"),
        cols=["Metrik", "Guncel Donem", "Onceki Donem", "%"]))

# ---------------- Sirket Karnesi ----------------
st.subheader("Sirket Karnesi")
try:
    kar = gv("Dashboard", "B16:H17")
    skorlar = [x for x in (kar[0] if kar else []) if str(x).strip()]
    etiketler = [x for x in (kar[1] if len(kar) > 1 else []) if str(x).strip()]
    if skorlar:
        kcols = st.columns(len(skorlar))
        for i, s in enumerate(skorlar):
            lbl = etiketler[i] if i < len(etiketler) else ""
            kcols[i].metric(str(lbl), str(s))
    else:
        st.caption("Karne verisi bulunamadi.")
except Exception as e:
    st.caption(f"(Karne okunamadi: {e})")

st.divider()

# ---------------- Likidite & Kaldirac ----------------
section("Likidite & Kaldirac", lambda: grid(
    gv("Dashboard", "B181:K186"), pick=[0, 4, 7, 9]))

# ---------------- Otomatik Trend Analizi ----------------
section("Otomatik Trend Analizi", lambda: grid(gv("Dashboard", "B20:H25")))

st.caption("RAVEN Web · Google E-Tablo'dan canli · guncellemek icin Excel'i cekip Google'a "
           "yeniden yukle, sonra soldan Yenile.")
