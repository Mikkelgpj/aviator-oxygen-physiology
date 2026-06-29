
import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title='Aviator Oxygen Calculator', layout='wide')

MI_ANGEL = ['#05164D','#FFAD00','#2C4D8A','#FFD24D',
            '#7896C9','#C17900','#A5B3D4','#3F3F3F']

# ---- physiology core (self-contained copy of the notebook functions) ----
def atm_pressure_hPa(alt_ft):
    h = np.asarray(alt_ft, float) * 0.3048
    P0, L, T0 = 1013.25, 0.0065, 288.15
    g, M, R = 9.80665, 0.028964, 8.31447
    h_trop, scale_H = 11000.0, 6342.0
    exp = g * M / (R * L)
    P_trop = P0 * (1 - L * h_trop / T0) ** exp
    below = P0 * (1 - L * np.minimum(h, h_trop) / T0) ** exp
    above = P_trop * np.exp(-(h - h_trop) / scale_H)
    return np.where(h <= h_trop, below, above)

def adjusted_P50(pH=7.4, T_C=37, BPG_mM=5.0):
    return 26.6 - 20.0*(pH-7.4) + 1.5*(T_C-37.0) + 2.0*(BPG_mM-5.0)

def hill(P, P50=26.0, n=2.7):
    P = np.asarray(P, float)
    return P**n / (P50**n + P**n)

def alveolar_pO2(alt_ft, FiO2=0.21, PaCO2=40, RQ=0.8):
    P_atm = atm_pressure_hPa(alt_ft) * 0.75006
    return FiO2*(P_atm - 47.0) - PaCO2/RQ

def required_FiO2(alt_ft, target=100):
    P_atm = atm_pressure_hPa(alt_ft) * 0.75006
    return (target + 40/0.8) / (P_atm - 47.0)

def tuc_min(alt_ft):           # exponential fit from Week 5 (sitting)
    return 25.0 * np.exp(-2.0e-4 * (np.asarray(alt_ft, float) - 18000))

st.title('🫁 Aviator Oxygen Physiology Calculator')
st.markdown("""
For educational purposes only. Don\'t use this to make actual aviation safety
decisions — read the regulations and use certified medical/operational guidance.
""")

with st.sidebar:
    st.header('Conditions')
    altitude = st.slider('Altitude (ft)', 0, 50000, 35000, step=500)
    cabin_alt = st.slider('Cabin altitude (ft)', 0, 50000, 8000, step=500)
    FiO2 = st.slider('Inspired O2 fraction', 0.21, 1.0, 0.21, step=0.01)
    pH = st.slider('Blood pH', 7.0, 7.6, 7.4, step=0.01)
    bpg = st.slider('2,3-BPG (mM)', 3.0, 10.0, 5.0, step=0.1)

# derived quantities at the CABIN altitude
pA   = max(float(alveolar_pO2(cabin_alt, FiO2=FiO2)), 0.0)
P50  = adjusted_P50(pH=pH, BPG_mM=bpg)
spo2 = float(hill(pA, P50=P50)) * 100
fio2_need = float(required_FiO2(cabin_alt))
tuc_rapid = float(tuc_min(altitude)) * 0.5      # rapid decompression to cruise alt

col1, col2, col3 = st.columns(3)
col1.metric('Alveolar P_O2 (cabin)', f'{pA:.0f} mmHg')
col2.metric('Predicted SpO2', f'{spo2:.0f}%',
            delta='OK' if spo2 >= 90 else 'HYPOXIA', delta_color='normal')
col3.metric('TUC if rapid decompression', f'{tuc_rapid*60:.0f} s')

if FiO2 + 1e-9 >= fio2_need:
    st.success(f'Current FiO2 {FiO2:.2f} is sufficient (need ≥ {min(fio2_need,1.0):.2f}).')
elif fio2_need <= 1.0:
    st.warning(f'Need FiO2 ≥ {fio2_need:.2f} to restore sea-level-equivalent O2.')
else:
    st.error('Even 100% O2 is insufficient — pressure-demand breathing required.')

# main figure: SpO2 vs altitude with current operating point
grid = np.linspace(0, 50000, 300)
pA_g = np.clip(alveolar_pO2(grid, FiO2=FiO2), 0, None)
spo2_g = hill(pA_g, P50=P50) * 100

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(grid, spo2_g, color=MI_ANGEL[0], lw=2.5, label=f'SpO2 (FiO2={FiO2:.2f})')
ax.axhline(90, color=MI_ANGEL[1], ls='--', lw=1, alpha=0.8)
ax.scatter([cabin_alt], [spo2], color=MI_ANGEL[5], s=90, zorder=5,
           label='Operating point (cabin)')
ax.set_xlabel('Altitude (ft)'); ax.set_ylabel('SpO2 (%)')
ax.set_xlim(0, 50000); ax.set_ylim(0, 100)
ax.legend(loc='lower left')
st.pyplot(fig)
