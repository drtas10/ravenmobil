# -*- coding: utf-8 -*-
"""
RAVEN WEB  —  Excel dashboard'un Streamlit sürümü (başlangıç iskeleti)
----------------------------------------------------------------------
Çalıştırma:   streamlit run app.py
Mantık:       Kenar çubuğundaki hisse seçici (Excel'deki C5) değişince
              fetch_hisse() tekrar çalışır -> "veri çekme on change".
              @st.cache_data sayesinde aynı hisse tekrar seçilince
              internete gitmez, cache'ten gelir.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# ----------------------------------------------------------------------
# 1) TEMA  (senin standardın: NAVY #0B2545 + gold #C9A227 + Arial)
# ----------------------------------------------------------------------
NAVY = "#0B2545"
GOLD = "#C9A227"
GREEN = "#1B7A3D"
RED = "#B00020"

st.set_page_config(page_title="RAVEN | Hisse Analiz", page_icon="📊", layout="wide")

st.markdown(f"""
<style>
    html, body, [class*="css"] {{ font-family: Arial, sans-serif; }}
    .block-container {{ padding-top: 1.2rem; }}
    h1, h2, h3 {{ color: {NAVY}; }}
    div[data-testid="stMetric"] {{
        background: #ffffff; border: 1px solid #e6e6e6; border-left: 5px solid {GOLD};
        border-radius: 10px; padding: 12px 14px; box-shadow: 0 1px 3px rgba(0,0,0,.06);
    }}
    div[data-testid="stMetricLabel"] p {{ color: {NAVY}; font-weight: 700; }}
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------
# 2) VERİ KATMANI
#    Şimdilik DEMO veri döndürüyor. Gerçek sürümde bu fonksiyonun içini
#    kendi Fintables/raven_live çekme kodunla doldur (aşağıdaki TODO).
# ----------------------------------------------------------------------
HISSELER = ["HTTBT", "ASELS", "THYAO", "SISE", "EREGL", "TUPRS", "BIMAS"]

@st.cache_data(ttl=3600, show_spinner="Veri çekiliyor...")
def fetch_hisse(kod: str) -> dict:
    """
    Bir hissenin verisini döndürür.
    ------------------------------------------------------------------
    GERÇEK SÜRÜM (TODO):
      import requests
      token = st.secrets["FINTABLES_TOKEN"]           # secrets'tan
      r = requests.get(
            "https://api.fintables.com/... / veya kendi endpoint'in",
            headers={"Authorization": f"Bearer {token}"},
            params={"symbol": kod}, timeout=30)
      r.raise_for_status()
      j = r.json()
      # -> j içinden bilanço/çarpan alanlarını aşağıdaki sözlüğe eşle
    ------------------------------------------------------------------
    Alternatif: mevcut raven_live.py fonksiyonlarını buraya import edip
    çağırabilirsin (canlı bilanço + çarpan indirme mantığın aynen çalışır).
    """
    # --- DEMO (HTTBT'nin bizim Excel'deki değerleri) ---
    demo = {
        "kod": kod,
        "piyasa_degeri": 10_800_000_000,
        "fk": 24.8, "pd_dd": 3.4, "fd_favok": 12.1,
        "nakit": 254_378_820,
        "net_ypp": 310_146_719,
        "kv_fin_borc": 17_485_227,
        "uv_fin_borc": 41_271_059,
        "toplam_varlik": 3_717_623_884,
        "gelir_tablosu": pd.DataFrame({
            "Donem": ["24/3","24/6","24/9","24/12","25/3","25/6","25/9","25/12"],
            "Satis": [280, 300, 330, 360, 390, 420, 460, 495],
            "FAVOK": [70, 78, 85, 92, 100, 110, 120, 128],
            "NetKar": [40, 45, 50, 55, 60, 68, 75, 83],
        }),
    }
    return demo

# ----------------------------------------------------------------------
# 3) KENAR ÇUBUĞU  (Excel'deki C5 = hisse seçici)
# ----------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"### <span style='color:{GOLD}'>RAVEN</span>", unsafe_allow_html=True)
    kod = st.selectbox("Hisse seç (C5)", HISSELER, index=0)
    st.caption("Seçim değişince veriler otomatik yenilenir.")
    if st.button("🔄 Cache temizle / yeniden çek"):
        fetch_hisse.clear()
        st.rerun()

data = fetch_hisse(kod)

# ----------------------------------------------------------------------
# 4) BAŞLIK + KPI KARTLARI
# ----------------------------------------------------------------------
st.markdown(f"# 📊 {data['kod']} — Şirket Panosu")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Piyasa Değeri (TL)", f"{data['piyasa_degeri']:,.0f}")
k2.metric("F/K", f"{data['fk']:.1f}")
k3.metric("PD/DD", f"{data['pd_dd']:.1f}")
k4.metric("FD/FAVÖK", f"{data['fd_favok']:.1f}")

st.divider()

# ----------------------------------------------------------------------
# 5) LİKİDİTE & KALDIRAÇ TABLOSU
#    (Excel'de yaptığımız tablo: Son Değer + Piyasa Değerine Oran
#     + Toplam Varlığa Oran, Net Finansal Borç dahil)
# ----------------------------------------------------------------------
pd_deger = data["piyasa_degeri"]
tv = data["toplam_varlik"]
nakit = data["nakit"]
net_ypp = data["net_ypp"]
net_likidite = nakit + net_ypp
net_borc = data["kv_fin_borc"] + data["uv_fin_borc"] - nakit  # negatif = net nakit

tablo = pd.DataFrame([
    ["Nakit ve Nakit Benzerleri", nakit,        nakit/pd_deger,        nakit/tv],
    ["Net Yabancı Para Pozisyonu", net_ypp,      net_ypp/pd_deger,      net_ypp/tv],
    ["Net Likidite (Nakit+YPP)",   net_likidite, net_likidite/pd_deger, net_likidite/tv],
    ["Piyasa Değeri (PD)",         pd_deger,     None,                  None],
    ["Net Finansal Borç",          net_borc,     net_borc/pd_deger,     net_borc/tv],
], columns=["Kalem", "Son Değer (TL)", "Piyasa Değerine Oran", "Toplam Varlığa Oran"])

def renk_oran(v):
    if v is None or pd.isna(v):
        return ""
    # Net nakit (negatif oran) yeşil, net borç (pozitif) kırmızı — sadece kaldıraç mantığı
    return ""

styler = (tablo.style
    .format({"Son Değer (TL)": "{:,.0f}",
             "Piyasa Değerine Oran": lambda v: "" if v is None or pd.isna(v) else f"{v*100:.2f}%",
             "Toplam Varlığa Oran": lambda v: "" if v is None or pd.isna(v) else f"{v*100:.2f}%"})
    .set_properties(**{"font-family": "Arial"})
    .set_table_styles([{"selector": "th",
                        "props": [("background-color", NAVY), ("color", "white"),
                                  ("font-weight", "700"), ("text-align", "center")]}]))

st.subheader("Likidite & Kaldıraç")
st.dataframe(styler, use_container_width=True, hide_index=True)

oran = net_borc / tv
if oran < 0:
    st.success(f"Net Borç / Toplam Varlık = {oran*100:.2f}%  →  Şirket **net nakit** pozisyonunda.")
else:
    st.warning(f"Net Borç / Toplam Varlık = {oran*100:.2f}%  →  net borç var.")

st.divider()

# ----------------------------------------------------------------------
# 6) GELİR TABLOSU TRENDİ (8 çeyrek)  — Excel'deki bar grafiklerin karşılığı
# ----------------------------------------------------------------------
st.subheader("Gelir Tablosu Trendi (çeyreklik)")
g = data["gelir_tablosu"]
fig = go.Figure()
fig.add_bar(x=g["Donem"], y=g["Satis"],  name="Satış",   marker_color=NAVY)
fig.add_bar(x=g["Donem"], y=g["FAVOK"],  name="FAVÖK",   marker_color=GOLD)
fig.add_bar(x=g["Donem"], y=g["NetKar"], name="Net Kâr", marker_color=GREEN)
fig.update_layout(barmode="group", font_family="Arial",
                  plot_bgcolor="white", legend_orientation="h",
                  margin=dict(t=10, b=10), height=380)
st.plotly_chart(fig, use_container_width=True)

st.caption("RAVEN Web · demo veri ile · gerçek veri için fetch_hisse() içini Fintables'a bağla.")
