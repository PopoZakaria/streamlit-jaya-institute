import json
from pathlib import Path

import pandas as pd
import streamlit as st

from scoring import score

ROOT = Path(__file__).parent
st.set_page_config(page_title="Jaya Jaya Institut | Pendampingan", layout="centered")
st.markdown("""
<style>
.stMainBlockContainer {padding-top:3.5rem;max-width:960px}
[data-testid="stMetricValue"] {color:#086357;font-weight:700}
[data-testid="stBaseButton-primary"] {background:#086357;border-color:#086357;color:white}
[data-testid="stBaseButton-primary"]:hover {background:#05483f}
@media(prefers-color-scheme:dark){[data-testid="stMetricValue"]{color:inherit}}
</style>
""", unsafe_allow_html=True)
st.badge("Jaya Jaya Institut   /   Layanan akademik", color="green")
st.title("Pendampingan mahasiswa")
individual, overview = st.tabs(["Skrining semester 1", "Dashboard program studi"])

with individual:
    model = json.loads((ROOT / "model.json").read_text())
    st.subheader("Hasil studi semester pertama")
    st.write("Gunakan data akhir semester tanpa memasukkan identitas mahasiswa.")
    a, b = st.columns(2, gap="medium")
    enrolled = a.number_input("Mata kuliah diambil", 0, 26, 6)
    approved = b.number_input("Mata kuliah lulus", 0, 26, 5)
    evaluations = a.number_input("Jumlah evaluasi", 0, 45, 8, help="Jumlah seluruh evaluasi yang diikuti selama semester pertama.")
    grade = b.number_input("Nilai rata-rata (0–20)", 0.0, 20.0, 12.0, 0.1)
    if enrolled == 0 and approved == 0:
        st.info("Periksa status registrasi dengan dosen wali sebelum melakukan skrining tanpa beban studi.")
    elif approved > enrolled:
        st.error("Jumlah mata kuliah lulus melebihi jumlah yang diambil.")
    elif st.button("Hitung skor", type="primary", width="stretch"):
        values = dict(zip(["enrolled", "approved", "evaluations", "grade"],
                          [enrolled, approved, evaluations, grade]))
        risk = score(model, {"Curricular_units_1st_sem_" + k: v for k, v in values.items()})
        st.metric("Skor risiko dropout", f"{risk:.1%}")
        st.progress(float(risk))
        if risk >= model["threshold"]:
            st.warning("Prioritaskan percakapan dengan dosen wali untuk memahami kendala studi.")
        else:
            st.info("Lanjutkan pemantauan rutin. Mahasiswa tetap dapat meminta bantuan.")
    st.divider()
    st.caption(f"Ambang prioritas {model['threshold']:.2%}. Model dilatih pada status Graduate dan Dropout. "
               "Skor pada mahasiswa aktif belum divalidasi. Gunakan hanya untuk membantu konseling.")

    with st.expander("Bagaimana membaca hasil skrining?"):
        st.write("Skor yang mencapai ambang menjadi prioritas untuk ditinjau dosen wali. "
                 "Periksa kendala belajar bersama mahasiswa sebelum menawarkan rencana bantuan.")
        st.write("Pada 726 data uji, model mendeteksi 256 dari 284 kasus dropout. "
                 "Sebanyak 156 dari 412 peringatan berasal dari mahasiswa yang akhirnya lulus.")
        st.write("Jika jumlah mata kuliah yang diambil nol, verifikasi registrasi terlebih dahulu.")

with overview:
    table = pd.read_csv(ROOT / "programs.csv", index_col="program")
    table.index.name = "Program studi"
    st.subheader("Perbandingan program studi")
    selected = st.multiselect("Program studi", sorted(table.index), placeholder="Semua program studi")
    if selected:
        table = table.loc[selected].copy()
    total = int(table.to_numpy().sum())
    dropout = int(table.Dropout.sum())
    a, b, c = st.columns(3)
    a.metric("Mahasiswa", total)
    b.metric("Dropout", dropout)
    c.metric("Proporsi dropout", f"{dropout / total:.2%}")
    table["Total"] = table.sum(axis=1)
    table["Dropout (%)"] = (100 * table.Dropout / table.Total).round(2)
    table = table.sort_values("Dropout (%)", ascending=False)
    st.subheader("Proporsi dropout per program studi")
    st.caption("Persentase dihitung dari seluruh mahasiswa di setiap program, termasuk mahasiswa aktif.")
    st.bar_chart(table.reset_index(), x="Program studi", y="Dropout (%)",
                 horizontal=True, sort=False, height=max(160, 33 * len(table) + 55),
                 color="#11796d")
    st.subheader("Rincian status mahasiswa")
    st.dataframe(table.rename(columns={"Enrolled": "Aktif", "Graduate": "Lulus"}),
                 column_config={"Dropout (%)": st.column_config.NumberColumn(format="%.2f%%")},
                 width="stretch")
    st.caption("Periksa ukuran kelompok sebelum membandingkan persentase. Kelompok kecil lebih sensitif terhadap satu kasus.")
