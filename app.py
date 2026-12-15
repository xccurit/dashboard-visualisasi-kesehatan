import streamlit as st
import pandas as pd
import plotly.express as px

# Konfigurasi Halaman
st.set_page_config(
    page_title="Dashboard Analisis Kesehatan & Biaya Pengobatan",
    page_icon="🏥",
    layout="wide"
)

# Memuat Data Bersih
@st.cache_data
def load_data():
    df = pd.read_csv('healthcare_dataset_clean.csv')
    return df

df = load_data()

# ==========================================
# SIDEBAR: FILTER INTERAKTIF
# ==========================================
st.sidebar.header("Filter Eksplorasi Data")

selected_conditions = st.sidebar.multiselect(
    "Pilih Kondisi Medis (Penyakit):",
    options=sorted(df['Medical Condition'].unique()),
    default=sorted(df['Medical Condition'].unique())
)

selected_genders = st.sidebar.multiselect(
    "Pilih Jenis Kelamin:",
    options=sorted(df['Gender'].unique()),
    default=sorted(df['Gender'].unique())
)

selected_admission = st.sidebar.multiselect(
    "Pilih Jenis Admisi:",
    options=sorted(df['Admission Type'].unique()),
    default=sorted(df['Admission Type'].unique())
)

selected_years = st.sidebar.slider(
    "Rentang Tahun Masuk:",
    min_value=int(df['Admission_Year'].min()),
    max_value=int(df['Admission_Year'].max()),
    value=(int(df['Admission_Year'].min()), int(df['Admission_Year'].max()))
)

# Terapkan Filter ke Dataset
df_filtered = df[
    (df['Medical Condition'].isin(selected_conditions)) &
    (df['Gender'].isin(selected_genders)) &
    (df['Admission Type'].isin(selected_admission)) &
    (df['Admission_Year'].between(selected_years[0], selected_years[1]))
]

# ==========================================
# HEADER & KPI CARDS
# ==========================================
st.title("🏥 Dashboard Analisis Profil Pasien & Biaya Pengobatan")
st.markdown("Pemetaan tren penyakit, beban biaya medis, dan distribusi demografis pasien (2019–2024).")

if df_filtered.empty:
    st.warning("Tidak ada data yang sesuai dengan kombinasi filter saat ini. Silakan ubah pilihan di sidebar.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Kasus Pasien", f"{len(df_filtered):,}")
with col2:
    st.metric("Rata-rata Biaya Pengobatan", f"${df_filtered['Billing Amount'].mean():,.2f}")
with col3:
    st.metric("Rata-rata Lama Rawat Inap", f"{df_filtered['Length_of_Stay'].mean():.1f} Hari")
with col4:
    abnormal_pct = (df_filtered['Test Results'] == 'Abnormal').mean() * 100
    st.metric("Proporsi Hasil Tes Abnormal", f"{abnormal_pct:.1f}%")

st.divider()

# ==========================================
# BARIS 1: TREN PENYAKIT (TIME-SERIES)
# ==========================================
st.subheader("1. Tren Bulanan Jumlah Pasien Berdasarkan Kondisi Medis")
trend_df = (
    df_filtered.groupby(['Admission_Month', 'Medical Condition'])
    .size()
    .reset_index(name='Jumlah_Pasien')
    .sort_values('Admission_Month')
)

fig_trend = px.line(
    trend_df,
    x='Admission_Month',
    y='Jumlah_Pasien',
    color='Medical Condition',
    markers=False,
    labels={'Admission_Month': 'Bulan Admisi', 'Jumlah_Pasien': 'Jumlah Pasien', 'Medical Condition': 'Kondisi Medis'},
    color_discrete_sequence=px.colors.qualitative.Set2
)
fig_trend.update_layout(hovermode="x unified", height=380)
st.plotly_chart(fig_trend, use_container_width=True)

# ==========================================
# BARIS 2: BIAYA PENGOBATAN (PENYAKIT & ASURANSI)
# ==========================================
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("2. Sebaran Biaya Pengobatan per Penyakit")
    fig_box = px.box(
        df_filtered,
        x='Medical Condition',
        y='Billing Amount',
        color='Medical Condition',
        labels={'Medical Condition': 'Kondisi Medis', 'Billing Amount': 'Biaya Pengobatan (USD)'},
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig_box.update_layout(showlegend=False, height=380)
    st.plotly_chart(fig_box, use_container_width=True)

with col_right:
    st.subheader("3. Rata-rata Biaya per Penyedia Asuransi")
    ins_df = (
        df_filtered.groupby('Insurance Provider')['Billing Amount']
        .mean()
        .reset_index()
        .sort_values('Billing Amount', ascending=True)
    )
    fig_ins = px.bar(
        ins_df,
        x='Billing Amount',
        y='Insurance Provider',
        orientation='h',
        text_auto='.2s',
        labels={'Billing Amount': 'Rata-rata Biaya (USD)', 'Insurance Provider': 'Penyedia Asuransi'},
        color='Billing Amount',
        color_continuous_scale='Blues'
    )
    fig_ins.update_layout(coloraxis_showscale=False, height=380)
    st.plotly_chart(fig_ins, use_container_width=True)

# ==========================================
# BARIS 3: DEMOGRAFI & HASIL TES MEDIS
# ==========================================
col_demo1, col_demo2 = st.columns(2)

with col_demo1:
    st.subheader("4. Distribusi Pasien Berdasarkan Kelompok Usia & Gender")
    age_order = ['13-25 (Muda)', '26-45 (Dewasa)', '46-60 (Pra-Lansia)', '>60 (Lansia)']
    demo_df = (
        df_filtered.groupby(['Age_Group', 'Gender'])
        .size()
        .reset_index(name='Jumlah_Pasien')
    )
    fig_demo = px.bar(
        demo_df,
        x='Age_Group',
        y='Jumlah_Pasien',
        color='Gender',
        barmode='group',
        category_orders={'Age_Group': age_order},
        labels={'Age_Group': 'Kelompok Usia', 'Jumlah_Pasien': 'Jumlah Pasien', 'Gender': 'Jenis Kelamin'},
        color_discrete_map={'Male': '#3B82F6', 'Female': '#EC4899'}
    )
    fig_demo.update_layout(height=380)
    st.plotly_chart(fig_demo, use_container_width=True)

with col_demo2:
    st.subheader("5. Proporsi Hasil Tes Medis per Jenis Admisi")
    test_df = (
        df_filtered.groupby(['Admission Type', 'Test Results'])
        .size()
        .reset_index(name='Jumlah')
    )
    fig_test = px.bar(
        test_df,
        x='Admission Type',
        y='Jumlah',
        color='Test Results',
        barmode='stack',
        labels={'Admission Type': 'Jenis Admisi', 'Jumlah': 'Jumlah Pasien', 'Test Results': 'Hasil Tes'},
        color_discrete_map={'Normal': '#10B981', 'Inconclusive': '#F59E0B', 'Abnormal': '#EF4444'}
    )
    fig_test.update_layout(height=380)
    st.plotly_chart(fig_test, use_container_width=True)