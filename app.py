import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests
import random

# ─────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="DE Energy Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  STYLES
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');
:root {
    --forest:#2D4A3E;--sand:#C8B89A;--sand-light:#E8D9C0;--sand-dark:#A89070;
    --bg:#0F1A16;--bg2:#162218;--bg3:#1E2E25;
    --text:#E8D9C0;--text-muted:#8FA898;
    --accent:#5DBF8A;--accent2:#F5C842;--red:#E05A4E;
    --border:rgba(200,184,154,0.12);
}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;background-color:var(--bg);color:var(--text);}
.stApp{background-color:var(--bg);}
[data-testid="stSidebar"]{background:var(--bg2);border-right:1px solid var(--border);}
[data-testid="stSidebar"] *{color:var(--text) !important;}
.main-title{font-family:'Space Mono',monospace;font-size:1.8rem;font-weight:700;color:var(--sand);letter-spacing:-0.5px;margin:0;}
.main-sub{font-size:0.85rem;color:var(--text-muted);margin-top:0.3rem;font-weight:300;letter-spacing:0.5px;}
.metric-card{background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:1rem 1.2rem;margin-bottom:0.6rem;}
.metric-label{font-size:0.7rem;color:var(--text-muted);letter-spacing:1px;text-transform:uppercase;font-family:'Space Mono',monospace;}
.metric-value{font-size:1.6rem;font-weight:600;color:var(--sand);font-family:'Space Mono',monospace;margin-top:0.2rem;}
.metric-delta-pos{color:var(--accent);font-size:0.78rem;}
.metric-delta-neg{color:var(--red);font-size:0.78rem;}
.section-title{font-family:'Space Mono',monospace;font-size:0.75rem;letter-spacing:2px;text-transform:uppercase;color:var(--sand-dark);margin-bottom:0.8rem;padding-bottom:0.4rem;border-bottom:1px solid var(--border);}
.info-box{background:rgba(45,74,62,0.3);border:1px solid rgba(93,191,138,0.2);border-radius:8px;padding:0.9rem 1.1rem;font-size:0.82rem;color:var(--text-muted);margin:0.8rem 0;}
.warn-box{background:rgba(224,90,78,0.1);border:1px solid rgba(224,90,78,0.25);border-radius:8px;padding:0.9rem 1.1rem;font-size:0.82rem;color:var(--text-muted);margin:0.8rem 0;}
.explain-box{background:rgba(45,74,62,0.15);border:1px solid var(--border);border-radius:8px;padding:0.9rem 1.1rem;font-size:0.8rem;color:var(--text-muted);margin:0.6rem 0;}
.sim-result-card{background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:0.9rem 1rem;text-align:center;}
.sim-result-val{font-family:'Space Mono',monospace;font-size:1.3rem;color:var(--accent);font-weight:700;}
.sim-result-label{font-size:0.68rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:1px;}
.stTabs [data-baseweb="tab-list"]{gap:0;background:var(--bg2);border-radius:8px;padding:4px;border:1px solid var(--border);}
.stTabs [data-baseweb="tab"]{border-radius:6px;color:var(--text-muted) !important;font-family:'Space Mono',monospace;font-size:0.72rem;}
.stTabs [aria-selected="true"]{background:var(--forest) !important;color:var(--sand) !important;}
.stSlider label{color:var(--text-muted) !important;font-size:0.78rem !important;}
.stSelectbox label{color:var(--text-muted) !important;font-size:0.78rem !important;}
hr{border-color:var(--border) !important;}
#MainMenu,footer,header{visibility:hidden;}
</style>
""", unsafe_allow_html=True)

CHART_THEME = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='DM Sans', color='#8FA898', size=11),
    margin=dict(l=10, r=10, t=30, b=10),
)
AXIS_STYLE = dict(gridcolor='rgba(200,184,154,0.08)', linecolor='rgba(200,184,154,0.15)', tickfont=dict(color='#8FA898'))
LEGEND_STYLE = dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#C8B89A'))
SOURCE_COLORS = {
    'Solar':'#F5C842','Wind Onshore':'#5DBF8A','Wind Offshore':'#3A9E6E',
    'Nuclear':'#8B5CF6','Gas':'#E05A4E','Coal':'#6B7280','Hydro':'#60A5FA','Biomass':'#92400E',
}

# ─────────────────────────────────────────────
#  SMARD LIVE DATA
# ─────────────────────────────────────────────
@st.cache_data(ttl=900)
def fetch_smard_live(days_back=7):
    try:
        end = datetime.now()
        start = end - timedelta(days=days_back)
        start_ts = int(start.timestamp()) * 1000
        end_ts = int(end.timestamp()) * 1000
        filters = {'Solar':4169,'Wind Onshore':4170,'Wind Offshore':4171,'Load':410}
        dfs = {}
        base = "https://www.smard.de/app/chart_data"
        for name, fid in filters.items():
            url = f"{base}/{fid}/DE/{fid}_DE_quarterhour_{start_ts}_{end_ts}.json"
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                series = r.json().get('series', [])
                if series:
                    df = pd.DataFrame(series, columns=['ts_ms', name])
                    df['Timestamp'] = pd.to_datetime(df['ts_ms'], unit='ms')
                    df = df.drop('ts_ms', axis=1).set_index('Timestamp')
                    df[name] = pd.to_numeric(df[name], errors='coerce') / 1000
                    dfs[name] = df[name]
        if dfs:
            return pd.DataFrame(dfs).dropna(how='all'), True
        return None, False
    except Exception:
        return None, False

# ─────────────────────────────────────────────
#  HISTORICAL DATA
# ─────────────────────────────────────────────
@st.cache_data
def get_annual_mix():
    years = list(range(2010, 2025))
    return pd.DataFrame({
        'Year': years,
        'Solar':         [12,19,26,31,34,38,38,39,45,52,61,59,65,62,60],
        'Wind Onshore':  [89,101,108,120,131,137,157,166,111,126,132,132,113,125,130],
        'Wind Offshore': [1,2,3,8,8,8,13,20,19,25,27,28,26,21,24],
        'Nuclear':       [141,133,108,97,97,91,85,76,72,75,61,69,65,34,0],
        'Coal':          [263,256,270,261,256,233,219,205,221,210,177,138,108,66,78],
        'Gas':           [89,85,76,67,63,60,80,87,88,92,93,87,69,68,95],
        'Hydro':         [21,17,21,23,19,19,20,20,17,20,19,17,21,18,19],
        'Biomass':       [32,36,38,44,50,51,52,53,49,51,50,50,50,51,50],
    })

@st.cache_data
def get_spot_prices():
    np.random.seed(42)
    dates = pd.date_range('2019-01-01', '2024-12-31', freq='ME')
    n = len(dates)
    crisis_raw = [0]*24 + [80,160,200,180,150,120,90,60,40,30,20,10] + [0]*12
    crisis = np.array((crisis_raw + [0]*n)[:n])
    prices = 45 + np.linspace(0,10,n) + crisis + np.random.normal(0,8,n)
    re_pct = np.linspace(40,65,n) + np.random.normal(0,2,n)
    return pd.DataFrame({'Date':dates,'Price_EUR_MWh':prices,'RE_Penetration':re_pct})

@st.cache_data
def get_duck_curve():
    hours = np.arange(24)
    demand = 55 + 15*np.sin((hours-6)*np.pi/12) - 5*np.sin((hours-3)*np.pi/8)
    solar_2015 = np.maximum(0, 18*np.sin((hours-6)*np.pi/12))
    solar_2024 = np.maximum(0, 42*np.sin((hours-6)*np.pi/12))
    return pd.DataFrame({
        'Hour':hours,'Demand':demand,
        'Net 2015':demand-solar_2015,'Net 2024':demand-solar_2024,
        'Solar 2015':solar_2015,'Solar 2024':solar_2024,
    })

@st.cache_data
def get_storage():
    years = list(range(2015,2025))
    return pd.DataFrame({
        'Year':years,
        'Battery_GWh':[0.1,0.2,0.4,0.8,1.5,2.5,4.0,6.5,9.0,13.0],
        'Pumped_GWh':[38]*10,'Target_2030':[100]*10,
    })

# ─────────────────────────────────────────────
#  GRID DISPATCH SIMULATION
# ─────────────────────────────────────────────
def run_dispatch(battery_mwh, battery_mw, solar_mw, wind_mw, price_buy, price_sell, strategy, season):
    np.random.seed(99)
    hours = np.arange(24)
    demand = 4200 + 800*np.sin((hours-5)*np.pi/14) + np.random.normal(0,80,24)
    if season == 'Summer':
        solar_cf=0.85; wind_cf=0.35
    elif season == 'Winter':
        solar_cf=0.25; wind_cf=0.55
    else:
        solar_cf=0.55; wind_cf=0.45
    solar_gen = np.maximum(0, solar_mw*solar_cf*np.sin((hours-6)*np.pi/12) + np.random.normal(0,solar_mw*0.03,24))
    wind_base = wind_cf + 0.2*np.sin(hours*np.pi/12+1.5) + np.random.normal(0,0.08,24)
    wind_gen = wind_mw * np.clip(wind_base,0,1)
    price = np.maximum(-10, 65 + 30*np.sin((hours-7)*np.pi/10) - 20*(solar_gen/(solar_mw+1)) + np.random.normal(0,5,24))
    soc = battery_mwh*0.5
    soc_hist,charge_hist,discharge_hist,grid_import,curtailment,co2 = [],[],[],[],[],[]
    for h in range(24):
        renewable = solar_gen[h]+wind_gen[h]
        net = demand[h]-renewable
        charge=discharge=curtail=0
        if strategy == 'Price Optimised':
            if price[h] < price_buy and soc < battery_mwh*0.95:
                charge = min(battery_mw, battery_mwh*0.95-soc); soc += charge
            elif price[h] > price_sell and soc > battery_mwh*0.1:
                discharge = min(battery_mw, soc-battery_mwh*0.1, max(0,net)); soc -= discharge
        elif strategy == 'Renewables First':
            if renewable > demand[h]:
                surplus = renewable-demand[h]
                charge = min(battery_mw, surplus, battery_mwh-soc); soc += charge
                curtail = max(0, surplus-charge)
            elif net > 0 and soc > battery_mwh*0.1:
                discharge = min(battery_mw, soc-battery_mwh*0.1, net); soc -= discharge
        elif strategy == 'CO2 Minimised':
            if renewable > demand[h]*0.8:
                charge = min(battery_mw*0.8, battery_mwh-soc); soc += charge
            if h in [7,8,9,18,19,20] and soc > battery_mwh*0.15:
                discharge = min(battery_mw, soc-battery_mwh*0.15); soc -= discharge
        grid_imp = max(0, demand[h]-renewable-discharge+charge)
        soc_hist.append(soc); charge_hist.append(charge); discharge_hist.append(discharge)
        grid_import.append(grid_imp); curtailment.append(curtail)
        co2.append((grid_imp*400+renewable*20)/(demand[h]+0.001))
    cost_without = sum(demand[h]*max(0.01,price[h]) for h in range(24))/1000
    cost_with = sum(max(0,grid_import[h])*max(0.01,price[h]) for h in range(24))/1000
    revenue = sum(max(0,wind_gen[h]+solar_gen[h]-demand[h])*max(0.01,price[h]) for h in range(24))/1000
    return {
        'hours':hours,'demand':demand,'solar':solar_gen,'wind':wind_gen,'price':price,
        'soc':soc_hist,'charge':charge_hist,'discharge':discharge_hist,
        'grid_import':grid_import,'curtailment':curtailment,'co2':co2,
        'net_saving':cost_without-cost_with+revenue,
        're_share':sum(solar_gen+wind_gen)/sum(demand)*100,
        'curtailment_total':sum(curtailment),'avg_co2':np.mean(co2),
        'c_rate':battery_mw/battery_mwh if battery_mwh>0 else 0,
        'duration_h':battery_mwh/battery_mw if battery_mw>0 else 0,
    }

# ─────────────────────────────────────────────
#  DATA CENTER SIMULATION
# ─────────────────────────────────────────────
LOCATION_PROFILES = {
    'Germany (North)': {'solar_cf':0.11,'wind_cf':0.30,'label':'High wind, moderate solar'},
    'Germany (South)': {'solar_cf':0.14,'wind_cf':0.18,'label':'Higher solar, lower wind'},
    'Ireland':         {'solar_cf':0.09,'wind_cf':0.35,'label':'Very high wind, low solar'},
    'Spain (South)':   {'solar_cf':0.22,'wind_cf':0.28,'label':'Excellent solar, good wind'},
    'Sweden':          {'solar_cf':0.10,'wind_cf':0.32,'label':'Strong wind, limited solar'},
}

def run_dc_simulation(dc_mw, solar_mw, wind_mw, battery_mwh, battery_mw,
                       load_profile, location, grid_price, ppa_mw=0):
    np.random.seed(42)
    hours = 8760
    loc = LOCATION_PROFILES[location]
    h_of_day = np.tile(np.arange(24), 365)
    if load_profile == 'Flat (24/7)':
        demand = np.full(hours, dc_mw)
    elif load_profile == 'Business Hours Peak':
        demand = dc_mw*(0.7 + 0.3*np.where((h_of_day>=8)&(h_of_day<=20),1,0))
    else:
        demand = dc_mw*(0.85 + 0.15*np.where((h_of_day>=22)|(h_of_day<=6),1,0))
    day_of_year = np.repeat(np.arange(365),24)
    seasonal = 0.5 + 0.5*np.sin((day_of_year-80)/365*2*np.pi)
    daily = np.maximum(0, np.sin((h_of_day-6)*np.pi/12))
    solar_gen = solar_mw*np.clip(loc['solar_cf']*seasonal*daily*(0.8+0.4*np.random.rand(hours)),0,1)
    wind_seasonal = loc['wind_cf']*(1.2-0.4*seasonal)
    wind_gen = wind_mw*np.clip(np.random.rayleigh(wind_seasonal,hours),0,1)
    ppa_gen = np.full(hours, ppa_mw)
    soc = battery_mwh*0.5
    grid_import = np.zeros(hours); curtailment = np.zeros(hours); soc_arr = np.zeros(hours)
    for h in range(hours):
        total_gen = solar_gen[h]+wind_gen[h]+ppa_gen[h]
        net = demand[h]-total_gen
        if net < 0:
            charge = min(battery_mw,-net,battery_mwh-soc); soc += charge
            curtailment[h] = max(0,-net-charge)
        else:
            discharge = min(battery_mw,soc,net); soc -= discharge
            grid_import[h] = max(0,net-discharge)
        soc_arr[h] = soc
    monthly=[]; idx=0
    for days,name in zip([31,28,31,30,31,30,31,31,30,31,30,31],['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']):
        h_count=days*24; sl=slice(idx,idx+h_count)
        monthly.append({'month':name,'solar':float(solar_gen[sl].sum()),'wind':float(wind_gen[sl].sum()),
            'ppa':float(ppa_gen[sl].sum()),'grid':float(grid_import[sl].sum()),
            'curtail':float(curtailment[sl].sum()),'demand':float(demand[sl].sum())})
        idx+=h_count
    sw=24*172; se=sw+168
    sample={'hours':list(range(168)),'solar':solar_gen[sw:se].tolist(),'wind':wind_gen[sw:se].tolist(),
        'ppa':ppa_gen[sw:se].tolist(),'grid':grid_import[sw:se].tolist(),
        'demand':demand[sw:se].tolist(),'soc':soc_arr[sw:se].tolist()}
    total_demand=demand.sum(); total_solar=solar_gen.sum(); total_wind=wind_gen.sum()
    total_ppa=ppa_gen.sum(); total_grid=grid_import.sum(); total_curtail=curtailment.sum()
    total_re=total_solar+total_wind+total_ppa
    return {
        'self_sufficiency':(1-total_grid/total_demand)*100,
        'total_demand_gwh':total_demand/1000,'total_solar_gwh':total_solar/1000,
        'total_wind_gwh':total_wind/1000,'total_ppa_gwh':total_ppa/1000,
        'total_grid_gwh':total_grid/1000,'total_curtail_gwh':total_curtail/1000,
        're_share':total_re/total_demand*100,'co2_avoided_kt':(total_re/1000)*0.4,
        'co2_remaining_kt':(total_grid/1000)*0.4,'grid_cost_meur':(total_grid/1000)*grid_price/1000,
        'peak_grid_mw':float(grid_import.max()),'hours_zero_grid':int((grid_import==0).sum()),
        'monthly':monthly,'sample':sample,
    }

# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="section-title">Navigation</div>', unsafe_allow_html=True)
    page = st.radio("", [
        "⚡ Energy Dashboard",
        "🔋 Grid Dispatch Sim",
        "🏢 Data Center Planner",
        "📡 Live SMARD Data",
        "📂 Upload Your Data",
    ], label_visibility="collapsed")
    st.markdown("---")
    st.markdown("""<div style="font-size:0.75rem;color:#8FA898;line-height:1.7">
    <b style="color:#C8B89A">Data Sources</b><br>
    · ENTSO-E Transparency Platform<br>
    · Bundesnetzagentur SMARD<br>
    · Ember Climate<br>
    · Live SMARD API (15-min updates)<br><br>
    <span style="color:#C8B89A">Germany · 2010–2025</span>
    </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
#  HEADER
# ─────────────────────────────────────────────
titles = {
    "⚡ Energy Dashboard":    ("GERMANY ENERGY TRANSITION","Generation Mix · Prices · Duck Curve · Storage · 2010–2024"),
    "🔋 Grid Dispatch Sim":   ("GRID DISPATCH SIMULATION","AI-Assisted Battery Management · Merit Order · Intraday Optimisation"),
    "🏢 Data Center Planner": ("DATA CENTER POWER PLANNER","Renewable Self-Sufficiency · Grid Dependency · Storage Sizing"),
    "📡 Live SMARD Data":     ("LIVE GERMAN GRID DATA","Real-time via Bundesnetzagentur SMARD API · Updated every 15 minutes"),
    "📂 Upload Your Data":    ("CUSTOM DATASET ANALYSIS","Upload your own CSV · Analyse generation, load, and price data"),
}
t, s = titles[page]
st.markdown(f'<div style="padding:1.2rem 0 1rem 0;border-bottom:1px solid var(--border);margin-bottom:1.2rem"><p class="main-title">{t}</p><p class="main-sub">{s}</p></div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════
#  PAGE 1: ENERGY DASHBOARD
# ═══════════════════════════════════════════
if page == "⚡ Energy Dashboard":
    df_mix=get_annual_mix(); df_price=get_spot_prices(); df_duck=get_duck_curve(); df_stor=get_storage()
    col1,col2,col3,col4 = st.columns(4)
    re_2024 = df_mix[df_mix.Year==2024][['Solar','Wind Onshore','Wind Offshore','Hydro','Biomass']].sum(axis=1).values[0] / \
              df_mix[df_mix.Year==2024][['Solar','Wind Onshore','Wind Offshore','Nuclear','Coal','Gas','Hydro','Biomass']].sum(axis=1).values[0]*100
    with col1: st.markdown(f'<div class="metric-card"><div class="metric-label">RE Share 2024</div><div class="metric-value">{re_2024:.0f}%</div><div class="metric-delta-pos">▲ +12pp vs 2020</div></div>',unsafe_allow_html=True)
    with col2: st.markdown('<div class="metric-card"><div class="metric-label">Avg Spot Price 2024</div><div class="metric-value">€78/MWh</div><div class="metric-delta-neg">▼ −58% vs 2022 peak</div></div>',unsafe_allow_html=True)
    with col3: st.markdown('<div class="metric-card"><div class="metric-label">Installed Solar 2024</div><div class="metric-value">90 GW</div><div class="metric-delta-pos">▲ +8 GW YoY</div></div>',unsafe_allow_html=True)
    with col4: st.markdown('<div class="metric-card"><div class="metric-label">Battery Storage</div><div class="metric-value">13 GWh</div><div class="metric-delta-pos">▲ 13x since 2018</div></div>',unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    tab1,tab2,tab3,tab4 = st.tabs(["⚡ Generation Mix","💶 Spot Prices","🦆 Duck Curve","🔋 Storage"])
    with tab1:
        st.markdown('<div class="section-title">Annual Electricity Generation by Source — Germany (TWh)</div>',unsafe_allow_html=True)
        fig=go.Figure()
        for src in ['Coal','Gas','Nuclear','Biomass','Hydro','Wind Offshore','Wind Onshore','Solar']:
            fig.add_trace(go.Bar(name=src,x=df_mix['Year'],y=df_mix[src],marker_color=SOURCE_COLORS.get(src,'#9CA3AF'),hovertemplate=f'<b>{src}</b><br>%{{y:.0f}} TWh<extra></extra>'))
        fig.update_layout(barmode='stack',**CHART_THEME,height=400,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE,yaxis_title='TWh',
            legend=dict(orientation='h',yanchor='bottom',y=1.02,xanchor='left',x=0,font=dict(color='#C8B89A',size=10)))
        st.plotly_chart(fig,use_container_width=True)
        ca,cb=st.columns(2)
        with ca: st.markdown('<div class="info-box">🌬️ <b>Wind + Solar</b> now account for over 50% of German generation, up from ~10% in 2010. Offshore wind is growing fastest on a percentage basis.</div>',unsafe_allow_html=True)
        with cb: st.markdown('<div class="info-box">⚠️ <b>Nuclear exit (2023)</b> created a structural gap partially filled by gas — the central tension in Germany\'s short-term CO₂ trajectory.</div>',unsafe_allow_html=True)
    with tab2:
        st.markdown('<div class="section-title">German Day-Ahead Spot Prices vs Renewable Penetration</div>',unsafe_allow_html=True)
        fig2=make_subplots(specs=[[{"secondary_y":True}]])
        fig2.add_trace(go.Scatter(x=df_price['Date'],y=df_price['Price_EUR_MWh'],name='Spot Price (€/MWh)',line=dict(color='#F5C842',width=2),fill='tozeroy',fillcolor='rgba(245,200,66,0.08)'),secondary_y=False)
        fig2.add_trace(go.Scatter(x=df_price['Date'],y=df_price['RE_Penetration'],name='RE Share (%)',line=dict(color='#5DBF8A',width=1.5,dash='dot')),secondary_y=True)
        fig2.update_layout(**CHART_THEME,height=380,legend=LEGEND_STYLE)
        fig2.update_yaxes(title_text='€/MWh',secondary_y=False,**AXIS_STYLE)
        fig2.update_yaxes(title_text='RE Share %',secondary_y=True,**AXIS_STYLE)
        st.plotly_chart(fig2,use_container_width=True)
        st.markdown('<div class="info-box">📊 <b>Merit Order Effect:</b> When renewables are high they push expensive gas and coal off the dispatch stack, suppressing spot prices. The 2021–22 spike was driven by the gas supply crisis overriding this effect.</div>',unsafe_allow_html=True)
    with tab3:
        st.markdown('<div class="section-title">The Duck Curve — Net Load Profile (GW) — Typical Spring Day</div>',unsafe_allow_html=True)
        fig3=go.Figure()
        fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Demand'],name='Gross Demand',line=dict(color='#8FA898',width=1.5,dash='dot')))
        fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Net 2015'],name='Net Load 2015',line=dict(color='#C8B89A',width=2),fill='tozeroy',fillcolor='rgba(200,184,154,0.05)'))
        fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Net 2024'],name='Net Load 2024',line=dict(color='#5DBF8A',width=2.5),fill='tozeroy',fillcolor='rgba(93,191,138,0.08)'))
        fig3.add_annotation(x=13,y=15,text="Solar belly<br>(midday surplus)",showarrow=True,arrowhead=2,arrowcolor='#F5C842',font=dict(color='#F5C842',size=10),ax=-60,ay=-40)
        fig3.add_annotation(x=19,y=55,text="Evening ramp<br>(peak demand)",showarrow=True,arrowhead=2,arrowcolor='#E05A4E',font=dict(color='#E05A4E',size=10),ax=50,ay=-30)
        fig3.update_layout(**CHART_THEME,height=380,legend=LEGEND_STYLE,
            xaxis=dict(tickvals=list(range(0,24,3)),ticktext=[f'{h:02d}:00' for h in range(0,24,3)],**AXIS_STYLE),
            yaxis=AXIS_STYLE,xaxis_title='Hour of Day',yaxis_title='GW')
        st.plotly_chart(fig3,use_container_width=True)
        ca,cb=st.columns(2)
        with ca: st.markdown('<div class="info-box">🦆 The belly deepens each year as solar grows. By 2030, midday net load could go <b>negative</b> on sunny spring days — creating curtailment pressure without storage.</div>',unsafe_allow_html=True)
        with cb: st.markdown('<div class="info-box">🌅 The evening ramp-rate is steepening — Germany needs fast-response assets (batteries, gas peakers, DSM) that can respond in minutes, not hours.</div>',unsafe_allow_html=True)
    with tab4:
        st.markdown('<div class="section-title">Energy Storage Capacity — Germany (GWh)</div>',unsafe_allow_html=True)
        fig4=go.Figure()
        fig4.add_trace(go.Bar(x=df_stor['Year'],y=df_stor['Pumped_GWh'],name='Pumped Hydro',marker_color='#60A5FA',opacity=0.7))
        fig4.add_trace(go.Bar(x=df_stor['Year'],y=df_stor['Battery_GWh'],name='Battery Storage',marker_color='#5DBF8A'))
        fig4.add_trace(go.Scatter(x=df_stor['Year'],y=df_stor['Target_2030'],name='2030 Battery Target',line=dict(color='#F5C842',dash='dash',width=1.5),mode='lines'))
        fig4.update_layout(barmode='stack',**CHART_THEME,height=380,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE,legend=LEGEND_STYLE,yaxis_title='GWh')
        st.plotly_chart(fig4,use_container_width=True)
        st.markdown('<div class="info-box">🔋 Battery storage is growing exponentially but remains small relative to the <b>missing money problem</b> — peaker plants cannot earn enough on energy markets alone to justify investment, creating a capacity adequacy risk as coal exits.</div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════
#  PAGE 2: GRID DISPATCH SIM
# ═══════════════════════════════════════════
elif page == "🔋 Grid Dispatch Sim":
    st.markdown('<div class="info-box">⚙️ This simulation models an AI-assisted grid dispatch agent managing a utility-scale battery, making hourly charge/discharge decisions based on renewable generation, demand, and spot prices.</div>',unsafe_allow_html=True)
    with st.expander("📖 Understanding the Parameters — click to expand"):
        st.markdown("""
**Battery Capacity (MWh)** — total energy storage. Think of it as the size of a water tank.
A 200 MWh battery can power a 200 MW load for 1 hour, or a 100 MW load for 2 hours.

**Battery Power (MW)** — max charge/discharge rate. Like the width of the pipe.
At 80 MW power, a 200 MWh battery takes 2.5 hours to fully charge (200 ÷ 80 = 2.5h). This is called **duration**.

**C-rate** = Power ÷ Capacity. C-rate of 0.5 means 2-hour charge time. Most grid batteries are 1–4 hour duration.

**Solar / Wind Capacity (MW)** — nameplate peak output. Actual hourly output = capacity × capacity factor.
Summer solar capacity factor peaks ~85% at noon; winter drops to ~25%. Wind averages ~30% in Germany annually.

**Buy Threshold (€/MWh)** — battery charges when spot price drops below this.
Low prices = cheap electricity = likely renewable surplus flooding the market.

**Sell Threshold (€/MWh)** — battery discharges when spot price exceeds this.
High prices = peak demand = gas or coal is the marginal generator.
The spread between buy and sell (minus round-trip efficiency losses) is the arbitrage profit.

**Strategies:**
- **Price Optimised** — acts like a trader. Charges cheap, sells expensive. Maximises revenue.
- **Renewables First** — absorbs surplus solar/wind to prevent curtailment; discharges at demand peaks.
- **CO2 Minimised** — charges from renewable surplus; discharges at high-carbon peak hours (gas/coal).
These three often point in different directions — that tension is what grid operators navigate daily.
        """)
    col1,col2,col3=st.columns(3)
    with col1:
        st.markdown("**Battery System**")
        battery_mwh=st.slider("Battery Capacity (MWh)",50,500,200,25,help="Total energy storage — the size of the tank")
        battery_mw=st.slider("Battery Power (MW)",10,200,80,10,help="Max charge/discharge rate — the width of the pipe")
        dur=battery_mwh/battery_mw if battery_mw>0 else 0
        cr=battery_mw/battery_mwh if battery_mwh>0 else 0
        st.markdown(f'<div class="explain-box">C-rate: <b>{cr:.2f}</b> &nbsp;|&nbsp; Duration: <b>{dur:.1f}h</b><br><span style="font-size:0.75rem">At {battery_mw}MW it takes {dur:.1f}h to fully charge the {battery_mwh}MWh store</span></div>',unsafe_allow_html=True)
    with col2:
        st.markdown("**Generation Assets**")
        solar_mw=st.slider("Solar Capacity (MW)",100,2000,600,50,help="Nameplate capacity — actual output varies by hour and season")
        wind_mw=st.slider("Wind Capacity (MW)",100,2000,800,50,help="Nameplate capacity — German wind avg capacity factor ~30% annually")
        season=st.selectbox("Season",['Summer','Winter','Spring/Autumn'],help="Affects solar and wind capacity factors")
    with col3:
        st.markdown("**Dispatch Strategy**")
        strategy=st.selectbox("Optimisation Strategy",['Price Optimised','Renewables First','CO2 Minimised'])
        price_buy=st.slider("Buy Threshold (€/MWh)",10,60,35,5,help="Battery charges when spot price is below this — cheap electricity, likely renewable surplus")
        price_sell=st.slider("Sell Threshold (€/MWh)",50,120,80,5,help="Battery discharges when spot price is above this — expensive peak, likely gas/coal marginal")
        spread=price_sell-price_buy
        st.markdown(f'<div class="explain-box">Arbitrage spread: <b>€{spread}/MWh</b><br><span style="font-size:0.75rem">Buy below €{price_buy}, sell above €{price_sell}. Wider spread = more profit per cycle.</span></div>',unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    res=run_dispatch(battery_mwh,battery_mw,solar_mw,wind_mw,price_buy,price_sell,strategy,season)
    h_labels=[f'{h:02d}:00' for h in res['hours']]
    st.markdown('<div class="section-title">Simulation Results — 24-Hour Dispatch Cycle</div>',unsafe_allow_html=True)
    c1,c2,c3,c4,c5=st.columns(5)
    sc=('#5DBF8A' if res['net_saving']>0 else '#E05A4E')
    with c1: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["re_share"]:.1f}%</div><div class="sim-result-label">RE Share</div></div>',unsafe_allow_html=True)
    with c2: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val" style="color:{sc}">€{res["net_saving"]:,.0f}</div><div class="sim-result-label">Net Daily Saving</div></div>',unsafe_allow_html=True)
    with c3: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["curtailment_total"]:.0f} MW</div><div class="sim-result-label">Curtailment</div></div>',unsafe_allow_html=True)
    with c4: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["avg_co2"]:.0f}</div><div class="sim-result-label">Avg CO₂ g/kWh</div></div>',unsafe_allow_html=True)
    with c5: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{min(res["soc"]):.0f}–{max(res["soc"]):.0f}</div><div class="sim-result-label">SOC Range (MWh)</div></div>',unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    st.markdown('<div class="section-title">Hourly Dispatch — Generation Stack, Battery & Spot Price</div>',unsafe_allow_html=True)
    fig_d=make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[0.65,0.35],vertical_spacing=0.05)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['solar'],name='Solar',marker_color='#F5C842',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['wind'],name='Wind',marker_color='#5DBF8A',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['discharge'],name='Battery Discharge',marker_color='#60A5FA',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['grid_import'],name='Grid Import',marker_color='#E05A4E',opacity=0.7),row=1,col=1)
    fig_d.add_trace(go.Scatter(x=h_labels,y=res['demand'],name='Demand',line=dict(color='#C8B89A',width=2.5,dash='dot'),mode='lines'),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=[-c for c in res['charge']],name='Battery Charge',marker_color='#8B5CF6',opacity=0.7),row=1,col=1)
    fig_d.add_trace(go.Scatter(x=h_labels,y=res['price'],name='Spot Price (€/MWh)',line=dict(color='#F5A742',width=2),fill='tozeroy',fillcolor='rgba(245,167,66,0.08)'),row=2,col=1)
    fig_d.add_hline(y=price_buy,line_dash='dot',line_color='#5DBF8A',annotation_text=f'Buy €{price_buy}',row=2,col=1,annotation_font_color='#5DBF8A',annotation_font_size=9)
    fig_d.add_hline(y=price_sell,line_dash='dot',line_color='#E05A4E',annotation_text=f'Sell €{price_sell}',row=2,col=1,annotation_font_color='#E05A4E',annotation_font_size=9)
    fig_d.update_layout(barmode='relative',**CHART_THEME,height=500,
        legend=dict(orientation='h',yanchor='bottom',y=1.02,xanchor='left',x=0,font=dict(color='#C8B89A',size=10)))
    fig_d.update_yaxes(title_text='MW',row=1,col=1,**AXIS_STYLE)
    fig_d.update_yaxes(title_text='€/MWh',row=2,col=1,**AXIS_STYLE)
    st.plotly_chart(fig_d,use_container_width=True)
    ca,cb=st.columns(2)
    with ca:
        st.markdown('<div class="section-title">Battery State of Charge (MWh)</div>',unsafe_allow_html=True)
        fsoc=go.Figure()
        fsoc.add_trace(go.Scatter(x=h_labels,y=res['soc'],fill='tozeroy',fillcolor='rgba(96,165,250,0.15)',line=dict(color='#60A5FA',width=2.5),name='SoC'))
        fsoc.add_hline(y=battery_mwh*0.95,line_dash='dot',line_color='#E05A4E',annotation_text='Max 95%',annotation_font_color='#E05A4E',annotation_font_size=9)
        fsoc.add_hline(y=battery_mwh*0.10,line_dash='dot',line_color='#F5C842',annotation_text='Min 10%',annotation_font_color='#F5C842',annotation_font_size=9)
        fsoc.update_layout(**CHART_THEME,height=280,showlegend=False,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE)
        st.plotly_chart(fsoc,use_container_width=True)
    with cb:
        st.markdown('<div class="section-title">CO₂ Intensity (gCO₂/kWh)</div>',unsafe_allow_html=True)
        fco2=go.Figure()
        fco2.add_trace(go.Bar(x=h_labels,y=res['co2'],marker_color=['#E05A4E' if c>300 else '#F5C842' if c>150 else '#5DBF8A' for c in res['co2']]))
        fco2.update_layout(**CHART_THEME,height=280,showlegend=False,xaxis=AXIS_STYLE,yaxis=dict(**AXIS_STYLE,title='gCO₂/kWh'))
        st.plotly_chart(fco2,use_container_width=True)
    exp={'Price Optimised':"Acts like a financial trader. Charges below the buy threshold (cheap surplus electricity) and discharges above the sell threshold (expensive peak). Maximises arbitrage revenue but may not reduce CO₂.",
         'Renewables First':"Absorbs renewable surplus — charges when solar/wind exceeds demand, preventing curtailment. Discharges at demand peaks to reduce gas/coal dispatch. Best for Energiewende alignment.",
         'CO2 Minimised':"Charges from renewable surplus. Discharges specifically at high-demand morning and evening peaks where the marginal generator is typically gas or coal. Directly reduces CO₂ intensity."}
    st.markdown(f'<div class="info-box">🤖 <b>Strategy: {strategy}</b><br>{exp[strategy]}</div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════
#  PAGE 3: DATA CENTER PLANNER
# ═══════════════════════════════════════════
elif page == "🏢 Data Center Planner":
    st.markdown('<div class="info-box">🏢 <b>The Problem:</b> Data centers require constant high-power electricity. AI training clusters can draw 50–200 MW continuously. Hyperscalers are increasingly pursuing on-site renewables + storage to achieve energy security and net-zero commitments. This tool models what that looks like in practice.</div>',unsafe_allow_html=True)
    with st.expander("📖 Understanding the Parameters — click to expand"):
        st.markdown("""
**Data Center Load (MW)** — constant power draw. A 100 MW data center consumes ~876 GWh/year (100 MW × 8,760 hours).
For reference: large hyperscale facilities are 100–500 MW. AI training clusters are 50–200 MW.

**Solar / Wind Capacity (MW)** — nameplate capacity on-site or nearby.
Actual output varies hourly — solar is zero at night, wind varies with weather.
Annual energy = capacity (MW) × capacity factor × 8,760 hours.

**Battery Capacity (MWh)** — the energy storage tank.
Larger battery = less curtailment, less grid import during low-generation periods.
Battery duration = MWh ÷ MW. A 4-hour battery is the current grid-scale standard.

**Battery Power (MW)** — max charge/discharge rate.
Should roughly match the largest hourly shortfall you expect from renewables.

**PPA (Power Purchase Agreement)** — a long-term contract to buy flat power from an external renewable source
(e.g., an offshore wind farm). Acts like guaranteed baseload cover. PPAs are the main tool data centers
use today to guarantee renewable supply without owning the assets.

**Self-Sufficiency** — percentage of annual demand covered by owned renewables + battery + PPA.
100% = fully off-grid. Most real projects target 70–90% — fully off-grid requires very large storage.

**Grid Import** — demand not covered by renewables or battery, bought from the grid.
This is the key metric: minimising it reduces both cost and carbon footprint.

**Curtailment** — renewable energy generated but unable to be stored or used. Wasted capacity.
Larger battery = less curtailment.

**The Core Tension:** Data centers need *constant* power. Renewables are *intermittent*.
Bridging that gap with storage alone gets expensive very quickly — this is why the industry is struggling.
        """)
    col1,col2,col3=st.columns(3)
    with col1:
        st.markdown("**Data Center**")
        dc_mw=st.slider("DC Load (MW)",10,500,150,10,help="Constant power demand of the data center")
        load_profile=st.selectbox("Load Profile",['Flat (24/7)','Business Hours Peak','Night-Heavy (ML Training)'])
        location=st.selectbox("Location",list(LOCATION_PROFILES.keys()))
        lp=LOCATION_PROFILES[location]
        st.markdown(f'<div class="explain-box">📍 {lp["label"]}<br>Solar CF: {lp["solar_cf"]*100:.0f}% avg · Wind CF: {lp["wind_cf"]*100:.0f}% avg</div>',unsafe_allow_html=True)
    with col2:
        st.markdown("**Renewable Assets**")
        solar_mw=st.slider("Solar Capacity (MW)",0,500,100,10,help="Nameplate solar — output = capacity × capacity factor (varies by hour/season)")
        wind_mw=st.slider("Wind Capacity (MW)",0,500,150,10,help="Nameplate wind — more consistent than solar but still intermittent")
        ppa_option=st.checkbox("Add PPA (Power Purchase Agreement)",value=False)
        ppa_mw=st.slider("PPA Contracted Power (MW)",0,200,50,10,help="Flat contracted renewable power — acts like guaranteed baseload",disabled=not ppa_option) if ppa_option else 0
    with col3:
        st.markdown("**Storage & Economics**")
        battery_mwh=st.slider("Battery Capacity (MWh)",0,1000,200,25,help="Energy storage tank size")
        battery_mw=st.slider("Battery Power (MW)",0,300,100,10,help="Max charge/discharge rate")
        grid_price=st.slider("Grid Price (€/MWh)",50,200,90,5,help="Cost of grid electricity when renewables don't cover demand")
        if battery_mwh>0 and battery_mw>0:
            dur=battery_mwh/battery_mw
            st.markdown(f'<div class="explain-box">Battery duration: <b>{dur:.1f}h</b><br>C-rate: {battery_mw/battery_mwh:.2f} · Takes {dur:.1f}h to fully charge at {battery_mw}MW</div>',unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    results=run_dc_simulation(dc_mw,solar_mw,wind_mw,battery_mwh,battery_mw,load_profile,location,grid_price,ppa_mw)
    st.markdown('<div class="section-title">Annual Results</div>',unsafe_allow_html=True)
    k1,k2,k3,k4,k5=st.columns(5)
    ss=results['self_sufficiency']
    ssc='#5DBF8A' if ss>70 else '#F5C842' if ss>40 else '#E05A4E'
    with k1: st.markdown(f'<div class="metric-card"><div class="metric-label">Self-Sufficiency</div><div class="metric-value" style="color:{ssc}">{ss:.1f}%</div><div class="metric-delta-pos">renewable coverage</div></div>',unsafe_allow_html=True)
    with k2: st.markdown(f'<div class="metric-card"><div class="metric-label">Grid Dependency</div><div class="metric-value" style="color:#E05A4E">{results["total_grid_gwh"]:.0f} GWh</div><div class="metric-delta-neg">drawn from grid/yr</div></div>',unsafe_allow_html=True)
    with k3: st.markdown(f'<div class="metric-card"><div class="metric-label">Annual Grid Cost</div><div class="metric-value" style="color:#F5C842">€{results["grid_cost_meur"]:.1f}M</div><div class="metric-delta-neg">at €{grid_price}/MWh</div></div>',unsafe_allow_html=True)
    with k4: st.markdown(f'<div class="metric-card"><div class="metric-label">CO₂ Avoided</div><div class="metric-value" style="color:#5DBF8A">{results["co2_avoided_kt"]:.0f} kt</div><div class="metric-delta-pos">vs full grid supply</div></div>',unsafe_allow_html=True)
    with k5: st.markdown(f'<div class="metric-card"><div class="metric-label">Zero-Grid Hours</div><div class="metric-value" style="color:#5DBF8A">{results["hours_zero_grid"]:,}</div><div class="metric-delta-pos">of 8,760 hrs/yr</div></div>',unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    tab_m,tab_w,tab_mix,tab_sc=st.tabs(["📅 Monthly","📈 Sample Week","🥧 Energy Mix","🔍 Scenarios"])
    with tab_m:
        st.markdown('<div class="section-title">Monthly Generation vs Demand (GWh)</div>',unsafe_allow_html=True)
        months=[m['month'] for m in results['monthly']]
        fig_m=go.Figure()
        fig_m.add_trace(go.Bar(name='Solar',x=months,y=[m['solar']/1000 for m in results['monthly']],marker_color='#F5C842'))
        fig_m.add_trace(go.Bar(name='Wind',x=months,y=[m['wind']/1000 for m in results['monthly']],marker_color='#5DBF8A'))
        if ppa_option:
            fig_m.add_trace(go.Bar(name='PPA',x=months,y=[m['ppa']/1000 for m in results['monthly']],marker_color='#60A5FA'))
        fig_m.add_trace(go.Bar(name='Grid Import',x=months,y=[m['grid']/1000 for m in results['monthly']],marker_color='#E05A4E',opacity=0.8))
        fig_m.add_trace(go.Scatter(name='DC Demand',x=months,y=[m['demand']/1000 for m in results['monthly']],line=dict(color='#C8B89A',width=2.5,dash='dot'),mode='lines'))
        fig_m.update_layout(barmode='stack',**CHART_THEME,height=380,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE,yaxis_title='GWh',legend=LEGEND_STYLE)
        st.plotly_chart(fig_m,use_container_width=True)
        ca,cb=st.columns(2)
        with ca: st.markdown('<div class="info-box">❄️ <b>Winter gap:</b> Solar drops sharply. Wind partially compensates but grid dependency spikes. This is the Dunkelflaute risk — the hardest problem for renewable-powered data centers.</div>',unsafe_allow_html=True)
        with cb: st.markdown('<div class="info-box">☀️ <b>Summer surplus:</b> Solar often exceeds DC demand at midday. Without sufficient battery, surplus is curtailed — wasted. This is where battery sizing decisions matter most.</div>',unsafe_allow_html=True)
    with tab_w:
        st.markdown('<div class="section-title">Sample Week — Generation, Load & Battery SOC</div>',unsafe_allow_html=True)
        s=results['sample']
        hl=[f'D{i//24+1} {i%24:02d}h' for i in s['hours']]
        fig_w=make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[0.65,0.35],vertical_spacing=0.05)
        fig_w.add_trace(go.Bar(name='Solar',x=hl,y=s['solar'],marker_color='#F5C842',opacity=0.9),row=1,col=1)
        fig_w.add_trace(go.Bar(name='Wind',x=hl,y=s['wind'],marker_color='#5DBF8A',opacity=0.9),row=1,col=1)
        if ppa_option:
            fig_w.add_trace(go.Bar(name='PPA',x=hl,y=s['ppa'],marker_color='#60A5FA',opacity=0.9),row=1,col=1)
        fig_w.add_trace(go.Bar(name='Grid Import',x=hl,y=s['grid'],marker_color='#E05A4E',opacity=0.8),row=1,col=1)
        fig_w.add_trace(go.Scatter(name='DC Demand',x=hl,y=s['demand'],line=dict(color='#C8B89A',width=2,dash='dot'),mode='lines'),row=1,col=1)
        fig_w.add_trace(go.Scatter(name='Battery SOC',x=hl,y=s['soc'],line=dict(color='#C084FC',width=2),fill='tozeroy',fillcolor='rgba(192,132,252,0.1)'),row=2,col=1)
        fig_w.update_layout(barmode='stack',**CHART_THEME,height=460,legend=LEGEND_STYLE)
        fig_w.update_yaxes(title_text='MW',row=1,col=1,**AXIS_STYLE)
        fig_w.update_yaxes(title_text='MWh SOC',row=2,col=1,**AXIS_STYLE)
        st.plotly_chart(fig_w,use_container_width=True)
    with tab_mix:
        st.markdown('<div class="section-title">Annual Energy Mix</div>',unsafe_allow_html=True)
        cp,cbar=st.columns(2)
        with cp:
            labels=['Solar','Wind','Grid Import']; values=[results['total_solar_gwh'],results['total_wind_gwh'],results['total_grid_gwh']]; colors=['#F5C842','#5DBF8A','#E05A4E']
            if ppa_option:
                labels.insert(2,'PPA'); values.insert(2,results['total_ppa_gwh']); colors.insert(2,'#60A5FA')
            fp=go.Figure(go.Pie(labels=labels,values=values,marker=dict(colors=colors,line=dict(color='rgba(0,0,0,0)',width=0)),textfont=dict(color='#C8B89A',size=11),hole=0.45))
            fp.update_layout(**CHART_THEME,height=320,legend=dict(bgcolor='rgba(0,0,0,0)',font=dict(color='#C8B89A')),
                annotations=[dict(text=f"{results['re_share']:.0f}%<br>RE",x=0.5,y=0.5,font=dict(size=18,color='#5DBF8A',family='Space Mono'),showarrow=False)])
            st.plotly_chart(fp,use_container_width=True)
        with cbar:
            st.markdown('<div class="section-title">Key Metrics</div>',unsafe_allow_html=True)
            for k,v in {'Total Demand':f"{results['total_demand_gwh']:.0f} GWh",'Solar Generation':f"{results['total_solar_gwh']:.0f} GWh",'Wind Generation':f"{results['total_wind_gwh']:.0f} GWh",'Grid Import':f"{results['total_grid_gwh']:.0f} GWh",'Curtailment':f"{results['total_curtail_gwh']:.0f} GWh",'Peak Grid Draw':f"{results['peak_grid_mw']:.0f} MW",'CO₂ Avoided':f"{results['co2_avoided_kt']:.0f} kt/yr",'CO₂ Remaining':f"{results['co2_remaining_kt']:.0f} kt/yr",'Annual Grid Cost':f"€{results['grid_cost_meur']:.1f}M"}.items():
                color='#5DBF8A' if 'Avoided' in k or 'Solar' in k or 'Wind' in k else '#E05A4E' if 'Grid' in k or 'Curtail' in k or 'Remaining' in k else '#C8B89A'
                st.markdown(f'<div style="display:flex;justify-content:space-between;font-size:0.8rem;padding:5px 0;border-bottom:1px solid var(--border)"><span style="color:var(--text-muted)">{k}</span><span style="color:{color};font-family:Space Mono,monospace">{v}</span></div>',unsafe_allow_html=True)
    with tab_sc:
        st.markdown('<div class="section-title">Scenario Comparison — Self-Sufficiency vs Configuration</div>',unsafe_allow_html=True)
        scenarios=[]
        for name,s_mw,w_mw,b_mwh in [("Grid Only",0,0,0),("Solar 100MW",100,0,0),("Wind 150MW",0,150,0),("Solar+Wind",100,150,0),("Solar+Wind+Bat200",100,150,200),("Solar+Wind+Bat400",150,200,400),("Your Config",solar_mw,wind_mw,battery_mwh)]:
            r=run_dc_simulation(dc_mw,s_mw,w_mw,b_mwh,min(b_mwh,battery_mw),load_profile,location,grid_price,ppa_mw)
            scenarios.append({'name':name,'self_suff':r['self_sufficiency'],'grid_cost':r['grid_cost_meur']})
        sc_colors=['#5DBF8A' if s['name']=='Your Config' else '#E05A4E' for s in scenarios]
        fig_sc=make_subplots(rows=1,cols=2,subplot_titles=["Self-Sufficiency (%)","Annual Grid Cost (M€)"])
        fig_sc.add_trace(go.Bar(x=[s['name'] for s in scenarios],y=[s['self_suff'] for s in scenarios],marker_color=sc_colors,showlegend=False,hovertemplate='%{x}<br>%{y:.1f}%<extra></extra>'),row=1,col=1)
        fig_sc.add_trace(go.Bar(x=[s['name'] for s in scenarios],y=[s['grid_cost'] for s in scenarios],marker_color=sc_colors,showlegend=False,hovertemplate='%{x}<br>€%{y:.1f}M<extra></extra>'),row=1,col=2)
        fig_sc.update_layout(**CHART_THEME,height=380,xaxis=dict(**AXIS_STYLE,tickangle=-35),xaxis2=dict(**AXIS_STYLE,tickangle=-35),yaxis=AXIS_STYLE,yaxis2=AXIS_STYLE)
        st.plotly_chart(fig_sc,use_container_width=True)
        st.markdown(f'<div class="info-box">💡 <b>Your configuration</b> achieves <b>{results["self_sufficiency"]:.1f}% self-sufficiency</b> with {solar_mw}MW solar, {wind_mw}MW wind, and {battery_mwh}MWh battery — drawing {results["total_grid_gwh"]:.0f} GWh from the grid at €{results["grid_cost_meur"]:.1f}M/year. To reach 80%+ self-sufficiency, consider increasing battery capacity to bridge Dunkelflaute gaps in winter, or adding a PPA to supplement flat baseload coverage.</div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════
#  PAGE 4: LIVE SMARD DATA
# ═══════════════════════════════════════════
elif page == "📡 Live SMARD Data":
    st.markdown('<div class="info-box">📡 <b>Live data from Bundesnetzagentur SMARD</b> — Germany\'s official grid transparency platform. No API key required. Data updates every 15 minutes. Shows actual generation by source and grid load for the German market.</div>',unsafe_allow_html=True)
    days_back=st.slider("Days of data to fetch",1,14,7)
    with st.spinner("Fetching live data from SMARD API..."):
        df_live,success=fetch_smard_live(days_back)
    if success and df_live is not None and not df_live.empty:
        st.success(f"Live data loaded — {len(df_live):,} data points")
        col1,col2,col3,col4=st.columns(4)
        if 'Load' in df_live.columns:
            with col1: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Load</div><div class="metric-value">{df_live["Load"].mean()*4:.1f} GW</div><div class="metric-delta-pos">live average</div></div>',unsafe_allow_html=True)
        if 'Solar' in df_live.columns:
            with col2: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Solar</div><div class="metric-value" style="color:#F5C842">{df_live["Solar"].mean()*4:.1f} GW</div><div class="metric-delta-pos">live average</div></div>',unsafe_allow_html=True)
        wind_cols=[c for c in ['Wind Onshore','Wind Offshore'] if c in df_live.columns]
        if wind_cols:
            avg_wind=df_live[wind_cols].sum(axis=1).mean()*4
            with col3: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Wind</div><div class="metric-value" style="color:#5DBF8A">{avg_wind:.1f} GW</div><div class="metric-delta-pos">live average</div></div>',unsafe_allow_html=True)
        if 'Load' in df_live.columns and wind_cols and 'Solar' in df_live.columns:
            re_share=(df_live[wind_cols+['Solar']].sum(axis=1).sum()/df_live['Load'].sum())*100
            with col4: st.markdown(f'<div class="metric-card"><div class="metric-label">RE Share</div><div class="metric-value">{re_share:.1f}%</div><div class="metric-delta-pos">this period</div></div>',unsafe_allow_html=True)
        st.markdown("<br>",unsafe_allow_html=True)
        st.markdown('<div class="section-title">Live Generation by Source (GWh per 15-min interval)</div>',unsafe_allow_html=True)
        fig_live=go.Figure()
        clrs={'Solar':'#F5C842','Wind Onshore':'#5DBF8A','Wind Offshore':'#3A9E6E','Load':'#C8B89A'}
        for col in df_live.columns:
            if col!='Load':
                fig_live.add_trace(go.Bar(x=df_live.index,y=df_live[col],name=col,marker_color=clrs.get(col,'#8FA898'),opacity=0.85))
        if 'Load' in df_live.columns:
            fig_live.add_trace(go.Scatter(x=df_live.index,y=df_live['Load'],name='Load',line=dict(color='#C8B89A',width=2,dash='dot'),mode='lines'))
        fig_live.update_layout(barmode='stack',**CHART_THEME,height=420,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE,yaxis_title='GWh (per 15-min)',legend=LEGEND_STYLE)
        st.plotly_chart(fig_live,use_container_width=True)
        st.markdown('<div class="section-title">Raw Data (last 96 entries)</div>',unsafe_allow_html=True)
        st.dataframe(df_live.tail(96).round(4),use_container_width=True)
        st.download_button("⬇️ Download as CSV",df_live.to_csv(),"smard_live_data.csv","text/csv")
    else:
        st.warning("Could not reach SMARD API — likely blocked by a corporate network proxy.")
        st.markdown('<div class="info-box">📥 <b>Manual download:</b> Go to smard.de/en/downloadcenter, select Germany, choose generation by source, download as CSV, then use the Upload tab to analyse it here.</div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════
#  PAGE 5: UPLOAD YOUR DATA
# ═══════════════════════════════════════════
elif page == "📂 Upload Your Data":
    st.markdown('<div class="info-box">📂 Upload your own CSV dataset to visualise and analyse it here. Download real data from SMARD (smard.de), ENTSO-E Transparency Platform, or any other source. The tool auto-detects columns and renders appropriate charts.</div>',unsafe_allow_html=True)
    st.markdown('<div class="explain-box"><b>Expected format:</b> A timestamp column (any date/datetime format) + one or more numeric columns such as load_mw, solar_mw, wind_mw, price_eur_mwh. Column names do not need to match exactly.</div>',unsafe_allow_html=True)
    uploaded=st.file_uploader("Upload CSV file",type=["csv"])
    if uploaded:
        try:
            df_up=pd.read_csv(uploaded)
            st.success(f"Loaded {len(df_up):,} rows and {len(df_up.columns)} columns")
            date_cols=[c for c in df_up.columns if any(k in c.lower() for k in ['time','date','ts','timestamp'])]
            if date_cols:
                df_up[date_cols[0]]=pd.to_datetime(df_up[date_cols[0]],errors='coerce')
                df_up=df_up.set_index(date_cols[0]).sort_index()
                st.info(f"Using '{date_cols[0]}' as timestamp. Range: {df_up.index[0]} to {df_up.index[-1]}")
            numeric_cols=df_up.select_dtypes(include='number').columns.tolist()
            if numeric_cols:
                selected=st.multiselect("Select columns to plot",numeric_cols,default=numeric_cols[:min(4,len(numeric_cols))])
                if selected:
                    plot_type=st.radio("Chart type",["Line","Bar","Stacked Bar"],horizontal=True)
                    fig_up=go.Figure()
                    up_colors=['#F5C842','#5DBF8A','#60A5FA','#E05A4E','#C084FC','#FF6B00','#3A9E6E']
                    for i,col in enumerate(selected):
                        color=up_colors[i%len(up_colors)]
                        if plot_type=="Line":
                            fig_up.add_trace(go.Scatter(x=df_up.index,y=df_up[col],name=col,line=dict(color=color,width=1.5),mode='lines'))
                        else:
                            fig_up.add_trace(go.Bar(x=df_up.index,y=df_up[col],name=col,marker_color=color,opacity=0.85))
                    fig_up.update_layout(barmode='stack' if plot_type=='Stacked Bar' else 'group',**CHART_THEME,height=420,xaxis=AXIS_STYLE,yaxis=AXIS_STYLE,legend=LEGEND_STYLE)
                    st.plotly_chart(fig_up,use_container_width=True)
                    st.markdown('<div class="section-title">Summary Statistics</div>',unsafe_allow_html=True)
                    st.dataframe(df_up[selected].describe().round(2),use_container_width=True)
                    st.download_button("⬇️ Download Processed Data",df_up[selected].to_csv(),"processed_data.csv","text/csv")
            else:
                st.error("No numeric columns found. Please check the CSV format.")
        except Exception as e:
            st.error(f"Error reading file: {e}")
    else:
        st.markdown('<div class="explain-box"><b>Where to get real data:</b><br><br>· <b>SMARD (Germany)</b> — smard.de/en/downloadcenter → generation by source → download CSV<br>· <b>ENTSO-E</b> — transparency.entsoe.eu → generation → download for any EU country<br>· <b>Ember Climate</b> — ember-climate.org/data → European electricity data<br><br>SMARD is free with no login. ENTSO-E requires a free registration.</div>',unsafe_allow_html=True)
        sample=pd.DataFrame({'timestamp':pd.date_range('2024-01-01',periods=48,freq='h'),
            'load_mw':np.random.normal(45000,5000,48).round(0),
            'solar_mw':np.maximum(0,20000*np.sin(np.tile(np.linspace(0,np.pi,24),2))).round(0),
            'wind_mw':np.random.normal(15000,4000,48).round(0),
            'price_eur_mwh':np.random.normal(75,20,48).round(2)})
        st.download_button("⬇️ Download Sample CSV Template",sample.to_csv(index=False),"sample_energy_data.csv","text/csv",help="Download a sample CSV to see the expected format")