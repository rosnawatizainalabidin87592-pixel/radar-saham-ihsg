
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="Radar Saham IHSG",
    page_icon="📈",
    layout="wide"
)

st.title("📈 RADAR SAHAM IHSG")
st.subheader("Indonesia Stock Market Scanner")

SAHAM = [
    "BBCA.JK", "BBRI.JK", "BMRI.JK",
    "BBNI.JK", "TLKM.JK", "ANTM.JK",
    "ASII.JK", "ADRO.JK", "BRIS.JK",
    "INCO.JK", "GOTO.JK", "PTBA.JK",
    "PGAS.JK", "MDKA.JK", "ICBP.JK",
    "INDF.JK", "AMRT.JK", "TINS.JK"
]

def scan(ticker):
    df = yf.download(
        ticker,
        period="6mo",
        interval="1d",
        auto_adjust=True,
        progress=False
    )

    if df.empty or len(df) < 55:
        return None

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    close = df["Close"].squeeze()
    volume = df["Volume"].squeeze()

    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    ag = gain.ewm(alpha=1/14, adjust=False).mean()
    al = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = ag / al.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    macd = (
        close.ewm(span=12, adjust=False).mean()
        - close.ewm(span=26, adjust=False).mean()
    )
    signal = macd.ewm(span=9, adjust=False).mean()

    avg_vol = volume.rolling(20).mean()
    resistance = close.shift(1).rolling(20).max()

    price = float(close.iloc[-1])
    r = float(rsi.iloc[-1])
    e20 = float(ema20.iloc[-1])
    e50 = float(ema50.iloc[-1])
    m = float(macd.iloc[-1])
    s = float(signal.iloc[-1])
    av = float(avg_vol.iloc[-1])
    res = float(resistance.iloc[-1])

    if not np.isfinite([price, r, e20, e50, m, s, av, res]).all() or av <= 0:
        return None

    ratio = float(volume.iloc[-1]) / av

    skor = 0
    skor += 20 if price > e20 else 0
    skor += 20 if e20 > e50 else 0
    skor += 15 if 50 <= r <= 70 else 0
    skor += 20 if m > s else 0
    skor += 15 if ratio >= 1.5 else 0
    skor += 10 if price > res else 0

    sinyal = (
        "BUY" if skor >= 70
        else "WATCH" if skor >= 45
        else "AVOID"
    )

    return {
        "Saham": ticker.replace(".JK", ""),
        "Harga": round(price, 2),
        "RSI": round(r, 2),
        "Volume Ratio": round(ratio, 2),
        "Skor": skor,
        "Sinyal": sinyal
    }


if st.button("🔍 MULAI SCAN SAHAM", type="primary"):

    hasil = []
    progress = st.progress(0)

    for i, ticker in enumerate(SAHAM):
        st.write("Memindai:", ticker)

        try:
            data = scan(ticker)
            if data:
                hasil.append(data)
        except Exception as e:
            st.warning(f"Gagal {ticker}: {e}")

        progress.progress((i + 1) / len(SAHAM))

    if hasil:
        radar = pd.DataFrame(hasil)
        radar = radar.sort_values("Skor", ascending=False)

        st.session_state["radar"] = radar
    else:
        st.error("Data saham tidak berhasil diambil.")


if "radar" in st.session_state:

    radar = st.session_state["radar"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Saham", len(radar))
    c2.metric("BUY", len(radar[radar["Sinyal"] == "BUY"]))
    c3.metric("WATCH", len(radar[radar["Sinyal"] == "WATCH"]))
    c4.metric("AVOID", len(radar[radar["Sinyal"] == "AVOID"]))

    st.subheader("🏆 RANKING SAHAM")
    st.dataframe(radar, use_container_width=True)

    st.subheader("📊 Grafik Kekuatan Saham")
    st.bar_chart(radar.set_index("Saham")["Skor"])

    st.download_button(
        "DOWNLOAD HASIL RADAR",
        radar.to_csv(index=False),
        "radar_ihsg.csv",
        "text/csv"
    )

st.caption("Data indikatif dari Yahoo Finance. Bukan rekomendasi investasi.")
