import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests

# ─────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="DE Energy Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  STYLES
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');
:root{
    --forest:#2D4A3E;--sand:#C8B89A;--sand-dark:#A89070;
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
.explain-box{background:rgba(45,74,62,0.15);border:1px solid var(--border);border-radius:8px;padding:0.9rem 1.1rem;font-size:0.8rem;color:var(--text-muted);margin:0.6rem 0;}
.upload-bar{background:rgba(45,74,62,0.2);border:1px solid rgba(93,191,138,0.25);border-radius:8px;padding:0.8rem 1.1rem;margin-bottom:1rem;}
.sim-result-card{background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:0.9rem 1rem;text-align:center;}
.sim-result-val{font-family:'Space Mono',monospace;font-size:1.3rem;color:var(--accent);font-weight:700;}
.sim-result-label{font-size:0.68rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:1px;}
.script-block{background:var(--bg3);border-left:3px solid var(--accent);border-radius:0 8px 8px 0;padding:1rem 1.2rem;margin:0.8rem 0;font-size:0.85rem;line-height:1.7;color:var(--text);}
.script-tag{font-family:'Space Mono',monospace;font-size:0.65rem;letter-spacing:2px;text-transform:uppercase;color:var(--accent);margin-bottom:0.4rem;}
.code-block{background:#0A1208;border:1px solid var(--border);border-radius:6px;padding:0.8rem 1rem;font-family:'Space Mono',monospace;font-size:0.75rem;color:#A8D8A8;margin:0.6rem 0;line-height:1.6;}
.stTabs [data-baseweb="tab-list"]{gap:0;background:var(--bg2);border-radius:8px;padding:4px;border:1px solid var(--border);}
.stTabs [data-baseweb="tab"]{border-radius:6px;color:var(--text-muted) !important;font-family:'Space Mono',monospace;font-size:0.72rem;}
.stTabs [aria-selected="true"]{background:var(--forest) !important;color:var(--sand) !important;}
.stSlider label{color:var(--text-muted) !important;font-size:0.78rem !important;}
.stSelectbox label{color:var(--text-muted) !important;font-size:0.78rem !important;}
hr{border-color:var(--border) !important;}
#MainMenu,footer,header{visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
#  CHART THEME
# ─────────────────────────────────────────────
CT = dict(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
          font=dict(family='DM Sans',color='#8FA898',size=11),margin=dict(l=10,r=10,t=30,b=10))
AX = dict(gridcolor='rgba(200,184,154,0.08)',linecolor='rgba(200,184,154,0.15)',tickfont=dict(color='#8FA898'))
LG = dict(bgcolor='rgba(0,0,0,0)',font=dict(color='#C8B89A'))
SC = {'Solar':'#F5C842','Wind Onshore':'#5DBF8A','Wind Offshore':'#3A9E6E',
      'Nuclear':'#8B5CF6','Gas':'#E05A4E','Coal':'#6B7280','Hydro':'#60A5FA','Biomass':'#92400E'}

# ─────────────────────────────────────────────
#  DATA UPLOAD HELPER — used on every page
# ─────────────────────────────────────────────
def upload_panel(page_key, expected_cols_hint="timestamp, value columns"):
    """
    Renders a collapsible upload bar at the top of each page.
    Returns (df, is_custom) — df is the uploaded data or None, is_custom is True if user uploaded.
    """
    with st.expander("Use your own data — upload a CSV to override defaults", expanded=False):
        st.markdown(f"""
        <div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:8px">
        Upload a CSV with columns like: <code>{expected_cols_hint}</code><br>
        If you skip this, the page uses built-in synthetic data modelled on real German grid sources.
        Download real data free from <b>smard.de/en/downloadcenter</b> or <b>transparency.entsoe.eu</b>
        </div>""", unsafe_allow_html=True)
        uploaded = st.file_uploader("", type=["csv"], key=f"upload_{page_key}", label_visibility="collapsed")
        if uploaded:
            try:
                df = pd.read_csv(uploaded)
                date_cols = [c for c in df.columns if any(k in c.lower() for k in ['time','date','ts','timestamp'])]
                if date_cols:
                    df[date_cols[0]] = pd.to_datetime(df[date_cols[0]], errors='coerce')
                    df = df.set_index(date_cols[0]).sort_index()
                st.success(f"Custom data loaded — {len(df):,} rows, {len(df.columns)} columns: {list(df.columns)}")
                return df, True
            except Exception as e:
                st.error(f"Could not read file: {e}")
                return None, False
    return None, False

# ─────────────────────────────────────────────
#  SMARD LIVE FETCH
# ─────────────────────────────────────────────
@st.cache_data(ttl=900)
def fetch_smard(days_back=7):
    try:
        end = datetime.now()
        start = end - timedelta(days=days_back)
        s_ts = int(start.timestamp())*1000
        e_ts = int(end.timestamp())*1000
        filters = {'Solar':4169,'Wind Onshore':4170,'Wind Offshore':4171,'Load':410}
        dfs = {}
        for name,fid in filters.items():
            url = f"https://www.smard.de/app/chart_data/{fid}/DE/{fid}_DE_quarterhour_{s_ts}_{e_ts}.json"
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                series = r.json().get('series',[])
                if series:
                    df = pd.DataFrame(series, columns=['ts','val'])
                    df['Timestamp'] = pd.to_datetime(df['ts'],unit='ms')
                    df = df.set_index('Timestamp')[['val']].rename(columns={'val':name})
                    df[name] = pd.to_numeric(df[name],errors='coerce')/1000
                    dfs[name] = df[name]
        if dfs:
            return pd.DataFrame(dfs).dropna(how='all'), True
        return None, False
    except Exception:
        return None, False

# ─────────────────────────────────────────────
#  SYNTHETIC DATA
# ─────────────────────────────────────────────
@st.cache_data
def synth_mix():
    years=list(range(2010,2025))
    return pd.DataFrame({'Year':years,
        'Solar':       [12,19,26,31,34,38,38,39,45,52,61,59,65,62,60],
        'Wind Onshore':[89,101,108,120,131,137,157,166,111,126,132,132,113,125,130],
        'Wind Offshore':[1,2,3,8,8,8,13,20,19,25,27,28,26,21,24],
        'Nuclear':     [141,133,108,97,97,91,85,76,72,75,61,69,65,34,0],
        'Coal':        [263,256,270,261,256,233,219,205,221,210,177,138,108,66,78],
        'Gas':         [89,85,76,67,63,60,80,87,88,92,93,87,69,68,95],
        'Hydro':       [21,17,21,23,19,19,20,20,17,20,19,17,21,18,19],
        'Biomass':     [32,36,38,44,50,51,52,53,49,51,50,50,50,51,50]})

@st.cache_data
def synth_prices():
    np.random.seed(42)
    dates=pd.date_range('2019-01-01','2024-12-31',freq='ME')
    n=len(dates)
    crisis_raw=[0]*24+[80,160,200,180,150,120,90,60,40,30,20,10]+[0]*12
    crisis=np.array((crisis_raw+[0]*n)[:n])
    prices=45+np.linspace(0,10,n)+crisis+np.random.normal(0,8,n)
    re_pct=np.linspace(40,65,n)+np.random.normal(0,2,n)
    return pd.DataFrame({'Date':dates,'Price_EUR_MWh':prices,'RE_Penetration':re_pct})

@st.cache_data
def synth_duck():
    h=np.arange(24)
    demand=55+15*np.sin((h-6)*np.pi/12)-5*np.sin((h-3)*np.pi/8)
    s15=np.maximum(0,18*np.sin((h-6)*np.pi/12))
    s24=np.maximum(0,42*np.sin((h-6)*np.pi/12))
    return pd.DataFrame({'Hour':h,'Demand':demand,'Net 2015':demand-s15,'Net 2024':demand-s24})

@st.cache_data
def synth_storage():
    return pd.DataFrame({'Year':list(range(2015,2025)),
        'Battery_GWh':[0.1,0.2,0.4,0.8,1.5,2.5,4.0,6.5,9.0,13.0],
        'Pumped_GWh':[38]*10,'Target_2030':[100]*10})

# ─────────────────────────────────────────────
#  DISPATCH SIMULATION
# ─────────────────────────────────────────────
def run_dispatch(bat_mwh, bat_mw, sol_mw, wind_mw, p_buy, p_sell, strategy, season,
                 custom_demand=None, custom_price=None, custom_solar=None, custom_wind=None):
    """
    24-hour grid dispatch simulation.
    If custom arrays are provided (from uploaded data), they override synthetic generation.

    bat_mwh   : Battery energy capacity (MWh) — how much energy it stores total
    bat_mw    : Battery power rating (MW) — how fast it charges/discharges
    sol_mw    : Solar nameplate capacity (MW) — actual output = sol_mw x capacity_factor
    wind_mw   : Wind nameplate capacity (MW) — actual output = wind_mw x capacity_factor
    p_buy     : Charge battery when spot price < p_buy (cheap electricity = renewable surplus)
    p_sell    : Discharge battery when spot price > p_sell (expensive electricity = peak demand)
    strategy  : Decision logic — Price Optimised, Renewables First, or CO2 Minimised
    """
    np.random.seed(99)
    hours = np.arange(24)

    # Use custom data if provided, else generate synthetic
    if custom_demand is not None and len(custom_demand) >= 24:
        demand = np.array(custom_demand[:24], dtype=float)
    else:
        demand = 4200 + 800*np.sin((hours-5)*np.pi/14) + np.random.normal(0,80,24)

    if custom_price is not None and len(custom_price) >= 24:
        price = np.array(custom_price[:24], dtype=float)
    else:
        cf_sol = 0.85 if season=='Summer' else 0.25 if season=='Winter' else 0.55
        sol_gen_tmp = sol_mw*cf_sol*np.maximum(0,np.sin((hours-6)*np.pi/12))
        price = np.maximum(-10, 65+30*np.sin((hours-7)*np.pi/10)-20*(sol_gen_tmp/(sol_mw+1))+np.random.normal(0,5,24))

    if custom_solar is not None and len(custom_solar) >= 24:
        sol_gen = np.array(custom_solar[:24], dtype=float)
    else:
        cf_sol = 0.85 if season=='Summer' else 0.25 if season=='Winter' else 0.55
        sol_gen = np.maximum(0, sol_mw*cf_sol*np.sin((hours-6)*np.pi/12)+np.random.normal(0,sol_mw*0.03,24))

    if custom_wind is not None and len(custom_wind) >= 24:
        wind_gen = np.array(custom_wind[:24], dtype=float)
    else:
        cf_wind = 0.35 if season=='Summer' else 0.55 if season=='Winter' else 0.45
        wind_base = cf_wind+0.2*np.sin(hours*np.pi/12+1.5)+np.random.normal(0,0.08,24)
        wind_gen = wind_mw*np.clip(wind_base,0,1)

    soc = bat_mwh*0.5
    soc_h,chg_h,dis_h,grid_h,curt_h,co2_h = [],[],[],[],[],[]

    for h in range(24):
        ren = sol_gen[h]+wind_gen[h]
        net = demand[h]-ren
        chg=dis=curt=0

        if strategy == 'Price Optimised':
            # Buy cheap (price < threshold) — charge; sell expensive (price > threshold) — discharge
            if price[h] < p_buy and soc < bat_mwh*0.95:
                chg = min(bat_mw, bat_mwh*0.95-soc); soc+=chg
            elif price[h] > p_sell and soc > bat_mwh*0.1:
                dis = min(bat_mw, soc-bat_mwh*0.1, max(0,net)); soc-=dis
        elif strategy == 'Renewables First':
            # Absorb surplus renewables; discharge when renewables fall short
            if ren > demand[h]:
                surplus=ren-demand[h]; chg=min(bat_mw,surplus,bat_mwh-soc); soc+=chg
                curt=max(0,surplus-chg)
            elif net>0 and soc>bat_mwh*0.1:
                dis=min(bat_mw,soc-bat_mwh*0.1,net); soc-=dis
        elif strategy == 'CO2 Minimised':
            # Charge from renewable surplus; discharge at morning/evening peak (coal/gas hours)
            if ren > demand[h]*0.8:
                chg=min(bat_mw*0.8,bat_mwh-soc); soc+=chg
            if h in [7,8,9,18,19,20] and soc>bat_mwh*0.15:
                dis=min(bat_mw,soc-bat_mwh*0.15); soc-=dis

        grid_imp=max(0,demand[h]-ren-dis+chg)
        soc_h.append(soc); chg_h.append(chg); dis_h.append(dis)
        grid_h.append(grid_imp); curt_h.append(curt)
        co2_h.append((grid_imp*400+ren*20)/(demand[h]+0.001))

    cost_without=sum(demand[h]*max(0.01,price[h]) for h in range(24))/1000
    cost_with=sum(max(0,grid_h[h])*max(0.01,price[h]) for h in range(24))/1000
    return {
        'hours':hours,'demand':demand,'solar':sol_gen,'wind':wind_gen,'price':price,
        'soc':soc_h,'charge':chg_h,'discharge':dis_h,'grid_import':grid_h,'curtailment':curt_h,'co2':co2_h,
        'net_saving':cost_without-cost_with,
        're_share':sum(sol_gen+wind_gen)/sum(demand)*100,
        'curtailment_total':sum(curt_h),'avg_co2':np.mean(co2_h),
        'duration_h':bat_mwh/bat_mw if bat_mw>0 else 0,
        'c_rate':bat_mw/bat_mwh if bat_mwh>0 else 0,
        'using_real_data': any(x is not None for x in [custom_demand,custom_price,custom_solar,custom_wind]),
    }

# ─────────────────────────────────────────────
#  DATA CENTER SIMULATION
# ─────────────────────────────────────────────
LOC = {
    'Germany (North)':{'solar_cf':0.11,'wind_cf':0.30,'label':'High wind, moderate solar'},
    'Germany (South)':{'solar_cf':0.14,'wind_cf':0.18,'label':'Higher solar, lower wind'},
    'Ireland':        {'solar_cf':0.09,'wind_cf':0.35,'label':'Very high wind, low solar'},
    'Spain (South)':  {'solar_cf':0.22,'wind_cf':0.28,'label':'Excellent solar, good wind'},
    'Sweden':         {'solar_cf':0.10,'wind_cf':0.32,'label':'Strong wind, limited solar'},
}

def run_dc(dc_mw, sol_mw, wind_mw, bat_mwh, bat_mw, load_profile, location, grid_price, ppa_mw=0,
           custom_solar_cf=None, custom_wind_cf=None, custom_demand_profile=None):
    """
    8,760-hour annual simulation of a data center's energy supply.

    dc_mw      : Data center constant power demand (MW)
    sol_mw     : Solar capacity (MW) — nameplate, actual output = sol_mw x capacity_factor x hours
    wind_mw    : Wind capacity (MW) — nameplate, actual output = wind_mw x capacity_factor x hours
    bat_mwh    : Battery energy capacity (MWh) — storage tank
    bat_mw     : Battery power rating (MW) — max charge/discharge rate
    ppa_mw     : Power Purchase Agreement — flat contracted renewable power (MW), acts as baseload
    grid_price : Cost of grid electricity (€/MWh) — what you pay when renewables don't cover demand
    custom_*   : If real data uploaded, these override the synthetic capacity factor profiles
    """
    np.random.seed(42)
    hrs=8760; loc=LOC[location]
    h_of_day=np.tile(np.arange(24),365)
    day_of_year=np.repeat(np.arange(365),24)

    if custom_demand_profile is not None and len(custom_demand_profile)>=hrs:
        demand=np.array(custom_demand_profile[:hrs],dtype=float)
    else:
        if load_profile=='Flat (24/7)': demand=np.full(hrs,dc_mw)
        elif load_profile=='Business Hours Peak': demand=dc_mw*(0.7+0.3*np.where((h_of_day>=8)&(h_of_day<=20),1,0))
        else: demand=dc_mw*(0.85+0.15*np.where((h_of_day>=22)|(h_of_day<=6),1,0))

    seasonal=0.5+0.5*np.sin((day_of_year-80)/365*2*np.pi)
    daily=np.maximum(0,np.sin((h_of_day-6)*np.pi/12))

    if custom_solar_cf is not None and len(custom_solar_cf)>=hrs:
        sol_cf=np.array(custom_solar_cf[:hrs],dtype=float)
    else:
        sol_cf=loc['solar_cf']*seasonal*daily*(0.8+0.4*np.random.rand(hrs))

    if custom_wind_cf is not None and len(custom_wind_cf)>=hrs:
        wind_cf=np.array(custom_wind_cf[:hrs],dtype=float)
    else:
        wind_seasonal=loc['wind_cf']*(1.2-0.4*seasonal)
        wind_cf=np.clip(np.random.rayleigh(wind_seasonal,hrs),0,1)

    sol_gen=sol_mw*np.clip(sol_cf,0,1)
    wind_gen=wind_mw*wind_cf
    ppa_gen=np.full(hrs,ppa_mw)

    soc=bat_mwh*0.5
    grid_imp=np.zeros(hrs); curt=np.zeros(hrs); soc_arr=np.zeros(hrs)
    for h in range(hrs):
        total=sol_gen[h]+wind_gen[h]+ppa_gen[h]; net=demand[h]-total
        if net<0:
            chg=min(bat_mw,-net,bat_mwh-soc); soc+=chg; curt[h]=max(0,-net-chg)
        else:
            dis=min(bat_mw,soc,net); soc-=dis; grid_imp[h]=max(0,net-dis)
        soc_arr[h]=soc

    monthly=[]; idx=0
    for days,name in zip([31,28,31,30,31,30,31,31,30,31,30,31],
                          ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']):
        hc=days*24; sl=slice(idx,idx+hc)
        monthly.append({'month':name,'solar':float(sol_gen[sl].sum()),'wind':float(wind_gen[sl].sum()),
            'ppa':float(ppa_gen[sl].sum()),'grid':float(grid_imp[sl].sum()),'demand':float(demand[sl].sum())})
        idx+=hc

    sw=24*172; se=sw+168
    sample={'hours':list(range(168)),'solar':sol_gen[sw:se].tolist(),'wind':wind_gen[sw:se].tolist(),
        'ppa':ppa_gen[sw:se].tolist(),'grid':grid_imp[sw:se].tolist(),
        'demand':demand[sw:se].tolist(),'soc':soc_arr[sw:se].tolist()}

    td=demand.sum(); ts=sol_gen.sum(); tw=wind_gen.sum(); tp=ppa_gen.sum()
    tg=grid_imp.sum(); tc=curt.sum(); tre=ts+tw+tp
    return {
        'self_sufficiency':(1-tg/td)*100,'total_demand_gwh':td/1000,
        'total_solar_gwh':ts/1000,'total_wind_gwh':tw/1000,'total_ppa_gwh':tp/1000,
        'total_grid_gwh':tg/1000,'total_curtail_gwh':tc/1000,
        're_share':tre/td*100,'co2_avoided_kt':(tre/1000)*0.4,
        'co2_remaining_kt':(tg/1000)*0.4,'grid_cost_meur':(tg/1000)*grid_price/1000,
        'peak_grid_mw':float(grid_imp.max()),'hours_zero_grid':int((grid_imp==0).sum()),
        'monthly':monthly,'sample':sample,
        'using_real_data': any(x is not None for x in [custom_solar_cf,custom_wind_cf,custom_demand_profile]),
    }

# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="font-family:Space Mono,monospace;font-size:0.65rem;letter-spacing:2px;color:#8FA898;text-transform:uppercase;border-bottom:1px solid rgba(200,184,154,0.12);padding-bottom:4px;margin-bottom:8px">Navigation</div>', unsafe_allow_html=True)
    page = st.radio("", [
        "Energy Dashboard",
        "Grid Dispatch Sim",
        "Data Center Planner",
        "Live SMARD Data",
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
TITLES = {
    "Energy Dashboard":    ("GERMANY ENERGY TRANSITION","Generation Mix · Prices · Duck Curve · Storage · 2010–2024"),
    "Grid Dispatch Sim":   ("GRID DISPATCH SIMULATION","Battery Management · Merit Order · Intraday Optimisation · Upload Real Data"),
    "Data Center Planner": ("DATA CENTER POWER PLANNER","Renewable Self-Sufficiency · Grid Dependency · Storage Sizing · Upload Real Data"),
    "Live SMARD Data":     ("LIVE GERMAN GRID DATA","Real-time via Bundesnetzagentur SMARD API · Updated every 15 minutes"),
}
t,s=TITLES[page]
st.markdown(f'<div style="padding:1.2rem 0 1rem 0;border-bottom:1px solid var(--border);margin-bottom:1.2rem"><p class="main-title">{t}</p><p class="main-sub">{s}</p></div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════
#  PAGE 1: ENERGY DASHBOARD
# ═══════════════════════════════════════════════════════
if page == "Energy Dashboard":

    # ── DATA UPLOAD ──
    custom_df, has_custom = upload_panel("dashboard",
        "timestamp/date, Solar, Wind Onshore, Wind Offshore, Coal, Gas, Nuclear, Price_EUR_MWh")

    if has_custom and custom_df is not None:
        st.markdown('<div class="info-box"><b>Using your uploaded data.</b> Charts below reflect your CSV. Columns detected: ' + ', '.join(custom_df.columns.tolist()) + '</div>', unsafe_allow_html=True)
        numeric = custom_df.select_dtypes(include='number')
        fig_c = go.Figure()
        colors = ['#F5C842','#5DBF8A','#3A9E6E','#6B7280','#E05A4E','#8B5CF6','#60A5FA','#92400E']
        for i,col in enumerate(numeric.columns):
            fig_c.add_trace(go.Scatter(x=custom_df.index,y=numeric[col],name=col,
                line=dict(color=colors[i%len(colors)],width=1.5),mode='lines'))
        fig_c.update_layout(**CT,height=400,xaxis=AX,yaxis=AX,legend=LG)
        st.plotly_chart(fig_c,use_container_width=True)
        st.dataframe(custom_df.tail(20).round(2),use_container_width=True)
    else:
        # Default synthetic data
        df_mix=synth_mix(); df_price=synth_prices(); df_duck=synth_duck(); df_stor=synth_storage()
        col1,col2,col3,col4=st.columns(4)
        re_2024=df_mix[df_mix.Year==2024][['Solar','Wind Onshore','Wind Offshore','Hydro','Biomass']].sum(axis=1).values[0]/\
                df_mix[df_mix.Year==2024][['Solar','Wind Onshore','Wind Offshore','Nuclear','Coal','Gas','Hydro','Biomass']].sum(axis=1).values[0]*100
        with col1: st.markdown(f'<div class="metric-card"><div class="metric-label">RE Share 2024</div><div class="metric-value">{re_2024:.0f}%</div><div class="metric-delta-pos">+12pp vs 2020</div></div>',unsafe_allow_html=True)
        with col2: st.markdown('<div class="metric-card"><div class="metric-label">Avg Spot Price 2024</div><div class="metric-value">€78/MWh</div><div class="metric-delta-neg">-58% vs 2022 peak</div></div>',unsafe_allow_html=True)
        with col3: st.markdown('<div class="metric-card"><div class="metric-label">Installed Solar 2024</div><div class="metric-value">90 GW</div><div class="metric-delta-pos">+8 GW YoY</div></div>',unsafe_allow_html=True)
        with col4: st.markdown('<div class="metric-card"><div class="metric-label">Battery Storage</div><div class="metric-value">13 GWh</div><div class="metric-delta-pos">13x since 2018</div></div>',unsafe_allow_html=True)
        st.markdown("<br>",unsafe_allow_html=True)
        tab1,tab2,tab3,tab4=st.tabs(["Generation Mix","Spot Prices","Duck Curve","Storage"])
        with tab1:
            st.markdown('<div class="section-title">Annual Electricity Generation by Source — Germany (TWh)</div>',unsafe_allow_html=True)
            fig=go.Figure()
            for src in ['Coal','Gas','Nuclear','Biomass','Hydro','Wind Offshore','Wind Onshore','Solar']:
                fig.add_trace(go.Bar(name=src,x=df_mix['Year'],y=df_mix[src],marker_color=SC.get(src,'#9CA3AF')))
            fig.update_layout(barmode='stack',**CT,height=400,xaxis=AX,yaxis=AX,yaxis_title='TWh',
                legend=dict(orientation='h',yanchor='bottom',y=1.02,xanchor='left',x=0,font=dict(color='#C8B89A',size=10)))
            st.plotly_chart(fig,use_container_width=True)
            ca,cb=st.columns(2)
            with ca: st.markdown('<div class="info-box"><b>Wind + Solar</b> now exceed 50% of German generation, up from ~10% in 2010.</div>',unsafe_allow_html=True)
            with cb: st.markdown('<div class="info-box"><b>Nuclear exit (2023)</b> created a gap partially filled by gas — the central tension in Germany\'s CO₂ trajectory.</div>',unsafe_allow_html=True)
        with tab2:
            st.markdown('<div class="section-title">German Day-Ahead Spot Prices vs Renewable Penetration</div>',unsafe_allow_html=True)
            fig2=make_subplots(specs=[[{"secondary_y":True}]])
            fig2.add_trace(go.Scatter(x=df_price['Date'],y=df_price['Price_EUR_MWh'],name='Spot Price (€/MWh)',
                line=dict(color='#F5C842',width=2),fill='tozeroy',fillcolor='rgba(245,200,66,0.08)'),secondary_y=False)
            fig2.add_trace(go.Scatter(x=df_price['Date'],y=df_price['RE_Penetration'],name='RE Share (%)',
                line=dict(color='#5DBF8A',width=1.5,dash='dot')),secondary_y=True)
            fig2.update_layout(**CT,height=380,legend=LG)
            fig2.update_yaxes(title_text='€/MWh',secondary_y=False,**AX)
            fig2.update_yaxes(title_text='RE Share %',secondary_y=True,**AX)
            st.plotly_chart(fig2,use_container_width=True)
            st.markdown('<div class="info-box"><b>Merit Order Effect:</b> High renewable penetration pushes expensive gas and coal off the dispatch stack, suppressing spot prices. The 2021–22 spike was the gas supply crisis overriding this.</div>',unsafe_allow_html=True)
        with tab3:
            st.markdown('<div class="section-title">The Duck Curve — Net Load Profile (GW) — Typical Spring Day</div>',unsafe_allow_html=True)
            fig3=go.Figure()
            fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Demand'],name='Gross Demand',line=dict(color='#8FA898',width=1.5,dash='dot')))
            fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Net 2015'],name='Net Load 2015',line=dict(color='#C8B89A',width=2),fill='tozeroy',fillcolor='rgba(200,184,154,0.05)'))
            fig3.add_trace(go.Scatter(x=df_duck['Hour'],y=df_duck['Net 2024'],name='Net Load 2024',line=dict(color='#5DBF8A',width=2.5),fill='tozeroy',fillcolor='rgba(93,191,138,0.08)'))
            fig3.add_annotation(x=13,y=15,text="Solar belly",showarrow=True,arrowhead=2,arrowcolor='#F5C842',font=dict(color='#F5C842',size=10),ax=-50,ay=-35)
            fig3.add_annotation(x=19,y=55,text="Evening ramp",showarrow=True,arrowhead=2,arrowcolor='#E05A4E',font=dict(color='#E05A4E',size=10),ax=40,ay=-30)
            fig3.update_layout(**CT,height=380,legend=LG,
                xaxis=dict(tickvals=list(range(0,24,3)),ticktext=[f'{h:02d}:00' for h in range(0,24,3)],**AX),
                yaxis=AX,xaxis_title='Hour of Day',yaxis_title='GW')
            st.plotly_chart(fig3,use_container_width=True)
        with tab4:
            st.markdown('<div class="section-title">Energy Storage Capacity — Germany (GWh)</div>',unsafe_allow_html=True)
            fig4=go.Figure()
            fig4.add_trace(go.Bar(x=df_stor['Year'],y=df_stor['Pumped_GWh'],name='Pumped Hydro',marker_color='#60A5FA',opacity=0.7))
            fig4.add_trace(go.Bar(x=df_stor['Year'],y=df_stor['Battery_GWh'],name='Battery Storage',marker_color='#5DBF8A'))
            fig4.add_trace(go.Scatter(x=df_stor['Year'],y=df_stor['Target_2030'],name='2030 Target',line=dict(color='#F5C842',dash='dash',width=1.5),mode='lines'))
            fig4.update_layout(barmode='stack',**CT,height=380,xaxis=AX,yaxis=AX,legend=LG,yaxis_title='GWh')
            st.plotly_chart(fig4,use_container_width=True)


# ═══════════════════════════════════════════════════════
#  PAGE 2: GRID DISPATCH SIM
# ═══════════════════════════════════════════════════════
elif page == "Grid Dispatch Sim":

    # ── DATA UPLOAD ──
    custom_df, has_custom = upload_panel("dispatch",
        "timestamp, demand_mw, price_eur_mwh, solar_mw, wind_mw  (hourly, at least 24 rows)")

    # Parse custom columns if uploaded
    c_demand=c_price=c_solar=c_wind=None
    if has_custom and custom_df is not None:
        num = custom_df.select_dtypes(include='number')
        for col in num.columns:
            cl=col.lower()
            if any(k in cl for k in ['demand','load']) and c_demand is None: c_demand=num[col].values
            if any(k in cl for k in ['price','eur','cost']) and c_price is None: c_price=num[col].values
            if 'solar' in cl and c_solar is None: c_solar=num[col].values
            if 'wind' in cl and c_wind is None: c_wind=num[col].values
        st.markdown(f'<div class="info-box"><b>Using real data</b> for: {", ".join([n for n,v in [("demand",c_demand),("price",c_price),("solar",c_solar),("wind",c_wind)] if v is not None])}. Other inputs use synthetic defaults.</div>',unsafe_allow_html=True)

    with st.expander("Parameter Explanations — click to expand"):
        st.markdown("""
**Battery Capacity (MWh)** — total energy storage. Like the size of a water tank.
200 MWh can power a 200 MW load for 1 hour, or 100 MW for 2 hours.

**Battery Power (MW)** — max charge/discharge rate. Like the width of the pipe.
Duration = Capacity ÷ Power. A 200 MWh / 80 MW battery has a 2.5-hour duration.

**C-rate** = Power ÷ Capacity. C-rate of 0.5 = 2-hour charge time. Most grid batteries are 1–4 hour duration.

**Solar / Wind (MW)** — nameplate capacity. Actual output = capacity × capacity factor (0–1).
Summer solar capacity factor peaks ~85% at noon. German wind averages ~30% annually.

**Buy Threshold (€/MWh)** — charge when spot price is below this. Cheap electricity = renewable surplus flooding the market.

**Sell Threshold (€/MWh)** — discharge when spot price is above this. Expensive electricity = peak demand, gas/coal marginal.
The spread between buy and sell minus round-trip efficiency losses is the arbitrage profit.

**Strategies:**
Price Optimised — acts like a trader. Maximises arbitrage revenue.
Renewables First — absorbs surplus to prevent curtailment. Best for Energiewende goals.
CO2 Minimised — charges from renewable surplus, discharges at coal/gas peak hours.
        """)

    col1,col2,col3=st.columns(3)
    with col1:
        st.markdown("**Battery System**")
        bat_mwh=st.slider("Battery Capacity (MWh)",50,500,200,25)
        bat_mw=st.slider("Battery Power (MW)",10,200,80,10)
        dur=bat_mwh/bat_mw if bat_mw>0 else 0
        st.markdown(f'<div class="explain-box">C-rate: <b>{bat_mw/bat_mwh:.2f}</b> · Duration: <b>{dur:.1f}h</b><br><span style="font-size:0.75rem">At {bat_mw}MW it takes {dur:.1f}h to fully charge</span></div>',unsafe_allow_html=True)
    with col2:
        st.markdown("**Generation Assets**")
        sol_mw=st.slider("Solar Capacity (MW)",100,2000,600,50)
        wind_mw=st.slider("Wind Capacity (MW)",100,2000,800,50)
        season=st.selectbox("Season",['Summer','Winter','Spring/Autumn'])
    with col3:
        st.markdown("**Dispatch Strategy**")
        strategy=st.selectbox("Strategy",['Price Optimised','Renewables First','CO2 Minimised'])
        p_buy=st.slider("Buy Threshold (€/MWh)",10,60,35,5)
        p_sell=st.slider("Sell Threshold (€/MWh)",50,120,80,5)
        st.markdown(f'<div class="explain-box">Spread: <b>€{p_sell-p_buy}/MWh</b><br><span style="font-size:0.75rem">Buy below €{p_buy}, sell above €{p_sell}</span></div>',unsafe_allow_html=True)

    res=run_dispatch(bat_mwh,bat_mw,sol_mw,wind_mw,p_buy,p_sell,strategy,season,c_demand,c_price,c_solar,c_wind)
    h_labels=[f'{h:02d}:00' for h in res['hours']]

    if res['using_real_data']:
        st.markdown('<div class="info-box">This simulation is running on <b>your uploaded real data</b>. Grid import is calculated as: demand minus renewable generation minus battery discharge. The price curve drives the battery decisions in Price Optimised mode.</div>',unsafe_allow_html=True)
    else:
        st.markdown('<div class="info-box">Running on <b>synthetic data</b> modelled on realistic German grid patterns. Upload a CSV above to use real SMARD data instead.</div>',unsafe_allow_html=True)

    st.markdown("<br>",unsafe_allow_html=True)
    c1,c2,c3,c4,c5=st.columns(5)
    sc='#5DBF8A' if res['net_saving']>0 else '#E05A4E'
    with c1: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["re_share"]:.1f}%</div><div class="sim-result-label">RE Share</div></div>',unsafe_allow_html=True)
    with c2: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val" style="color:{sc}">€{res["net_saving"]:,.0f}</div><div class="sim-result-label">Daily Saving</div></div>',unsafe_allow_html=True)
    with c3: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["curtailment_total"]:.0f} MW</div><div class="sim-result-label">Curtailment</div></div>',unsafe_allow_html=True)
    with c4: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{res["avg_co2"]:.0f}</div><div class="sim-result-label">Avg CO₂ g/kWh</div></div>',unsafe_allow_html=True)
    with c5: st.markdown(f'<div class="sim-result-card"><div class="sim-result-val">{min(res["soc"]):.0f}–{max(res["soc"]):.0f}</div><div class="sim-result-label">SOC Range MWh</div></div>',unsafe_allow_html=True)

    st.markdown("<br>",unsafe_allow_html=True)
    fig_d=make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[0.65,0.35],vertical_spacing=0.05)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['solar'],name='Solar',marker_color='#F5C842',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['wind'],name='Wind',marker_color='#5DBF8A',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['discharge'],name='Battery Discharge',marker_color='#60A5FA',opacity=0.85),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=res['grid_import'],name='Grid Import',marker_color='#E05A4E',opacity=0.7),row=1,col=1)
    fig_d.add_trace(go.Scatter(x=h_labels,y=res['demand'],name='Demand',line=dict(color='#C8B89A',width=2.5,dash='dot'),mode='lines'),row=1,col=1)
    fig_d.add_trace(go.Bar(x=h_labels,y=[-c for c in res['charge']],name='Battery Charge',marker_color='#8B5CF6',opacity=0.7),row=1,col=1)
    fig_d.add_trace(go.Scatter(x=h_labels,y=res['price'],name='Spot Price',line=dict(color='#F5A742',width=2),fill='tozeroy',fillcolor='rgba(245,167,66,0.08)'),row=2,col=1)
    fig_d.add_hline(y=p_buy,line_dash='dot',line_color='#5DBF8A',annotation_text=f'Buy €{p_buy}',row=2,col=1,annotation_font_color='#5DBF8A',annotation_font_size=9)
    fig_d.add_hline(y=p_sell,line_dash='dot',line_color='#E05A4E',annotation_text=f'Sell €{p_sell}',row=2,col=1,annotation_font_color='#E05A4E',annotation_font_size=9)
    fig_d.update_layout(barmode='relative',**CT,height=500,
        legend=dict(orientation='h',yanchor='bottom',y=1.02,xanchor='left',x=0,font=dict(color='#C8B89A',size=10)))
    fig_d.update_yaxes(title_text='MW',row=1,col=1,**AX)
    fig_d.update_yaxes(title_text='€/MWh',row=2,col=1,**AX)
    st.plotly_chart(fig_d,use_container_width=True)

    ca,cb=st.columns(2)
    with ca:
        st.markdown('<div class="section-title">Battery State of Charge (MWh)</div>',unsafe_allow_html=True)
        fsoc=go.Figure()
        fsoc.add_trace(go.Scatter(x=h_labels,y=res['soc'],fill='tozeroy',fillcolor='rgba(96,165,250,0.15)',line=dict(color='#60A5FA',width=2.5)))
        fsoc.add_hline(y=bat_mwh*0.95,line_dash='dot',line_color='#E05A4E',annotation_text='Max 95%',annotation_font_color='#E05A4E',annotation_font_size=9)
        fsoc.add_hline(y=bat_mwh*0.10,line_dash='dot',line_color='#F5C842',annotation_text='Min 10%',annotation_font_color='#F5C842',annotation_font_size=9)
        fsoc.update_layout(**CT,height=260,showlegend=False,xaxis=AX,yaxis=AX)
        st.plotly_chart(fsoc,use_container_width=True)
    with cb:
        st.markdown('<div class="section-title">CO₂ Intensity (gCO₂/kWh)</div>',unsafe_allow_html=True)
        fco2=go.Figure()
        fco2.add_trace(go.Bar(x=h_labels,y=res['co2'],marker_color=['#E05A4E' if c>300 else '#F5C842' if c>150 else '#5DBF8A' for c in res['co2']]))
        fco2.update_layout(**CT,height=260,showlegend=False,xaxis=AX,yaxis=dict(**AX,title='gCO₂/kWh'))
        st.plotly_chart(fco2,use_container_width=True)


# ═══════════════════════════════════════════════════════
#  PAGE 3: DATA CENTER PLANNER
# ═══════════════════════════════════════════════════════
elif page == "Data Center Planner":

    st.markdown('<div class="info-box"><b>The Problem:</b> Data centers require constant high-power electricity. AI training clusters draw 50–200 MW continuously. Hyperscalers are pursuing on-site renewables and storage to achieve energy security and net-zero. This models what that looks like numerically.</div>',unsafe_allow_html=True)

    # ── DATA UPLOAD ──
    custom_df, has_custom = upload_panel("dc",
        "timestamp, load_mw (or demand_mw), solar_mw, wind_mw  (hourly, ideally 8760 rows for a full year)")

    c_sol_cf=c_wind_cf=c_demand_profile=None
    if has_custom and custom_df is not None:
        num=custom_df.select_dtypes(include='number')
        for col in num.columns:
            cl=col.lower()
            if any(k in cl for k in ['load','demand']) and c_demand_profile is None:
                c_demand_profile=num[col].values
            if 'solar' in cl and c_sol_cf is None:
                vals=num[col].values
                c_sol_cf=vals/vals.max() if vals.max()>0 else vals
            if 'wind' in cl and c_wind_cf is None:
                vals=num[col].values
                c_wind_cf=vals/vals.max() if vals.max()>0 else vals
        found=[n for n,v in [("demand profile",c_demand_profile),("solar CF",c_sol_cf),("wind CF",c_wind_cf)] if v is not None]
        st.markdown(f'<div class="info-box"><b>Using real data</b> for: {", ".join(found) if found else "nothing detected — check column names"}.<br>Grid import is calculated hourly: demand minus renewable generation minus battery discharge = grid import.</div>',unsafe_allow_html=True)

    with st.expander("Parameter Explanations — click to expand"):
        st.markdown("""
**Data Center Load (MW)** — constant power draw. 100 MW = ~876 GWh/year. Large hyperscale facilities are 100–500 MW.

**Solar / Wind Capacity (MW)** — nameplate capacity. Actual output varies hourly via capacity factor.
Annual energy = capacity x capacity_factor x 8,760 hours.

**Battery Capacity (MWh)** — storage tank. Larger battery = less curtailment, less grid import at night or during low-wind periods.
Battery Duration = MWh ÷ MW. 4-hour duration is the current grid-scale standard.

**Battery Power (MW)** — max charge/discharge rate. Should roughly match the largest expected hourly shortfall.

**PPA (Power Purchase Agreement)** — long-term contract to buy flat power from an external renewable source.
Acts like guaranteed baseload. Data centers use PPAs because intermittent on-site renewables alone cannot cover constant load.

**Self-Sufficiency** — % of annual demand covered by renewables + battery + PPA.
Most real projects target 70–90%. 100% requires very large, expensive storage.

**Grid Import** — what the model calculates each hour: if renewables and battery cannot cover demand, the gap is drawn from the grid.
This is the key output — it represents both cost and carbon exposure.

**Curtailment** — renewable energy generated but unable to be stored or used.
Wasted renewable capacity. Bigger battery = less curtailment.

**The Core Tension:** Data centers need constant power. Renewables are intermittent.
Bridging that gap with storage alone gets very expensive — this is exactly the industry problem right now.
        """)

    col1,col2,col3=st.columns(3)
    with col1:
        st.markdown("**Data Center**")
        dc_mw=st.slider("DC Load (MW)",10,500,150,10)
        load_profile=st.selectbox("Load Profile",['Flat (24/7)','Business Hours Peak','Night-Heavy (ML Training)'])
        location=st.selectbox("Location",list(LOC.keys()))
        lp=LOC[location]
        st.markdown(f'<div class="explain-box">{lp["label"]}<br>Solar CF: {lp["solar_cf"]*100:.0f}% avg · Wind CF: {lp["wind_cf"]*100:.0f}% avg</div>',unsafe_allow_html=True)
    with col2:
        st.markdown("**Renewable Assets**")
        sol_mw=st.slider("Solar Capacity (MW)",0,500,100,10)
        wind_mw=st.slider("Wind Capacity (MW)",0,500,150,10)
        ppa_opt=st.checkbox("Add PPA",value=False)
        ppa_mw=st.slider("PPA Contracted Power (MW)",0,200,50,10,disabled=not ppa_opt) if ppa_opt else 0
    with col3:
        st.markdown("**Storage & Economics**")
        bat_mwh=st.slider("Battery Capacity (MWh)",0,1000,200,25)
        bat_mw=st.slider("Battery Power (MW)",0,300,100,10)
        grid_price=st.slider("Grid Price (€/MWh)",50,200,90,5)
        if bat_mwh>0 and bat_mw>0:
            st.markdown(f'<div class="explain-box">Duration: <b>{bat_mwh/bat_mw:.1f}h</b> · C-rate: {bat_mw/bat_mwh:.2f}</div>',unsafe_allow_html=True)

    results=run_dc(dc_mw,sol_mw,wind_mw,bat_mwh,bat_mw,load_profile,location,grid_price,ppa_mw,c_sol_cf,c_wind_cf,c_demand_profile)

    if results['using_real_data']:
        st.markdown('<div class="info-box">Annual simulation running on <b>your real uploaded data</b>. Grid import = demand minus renewables minus battery discharge, calculated for every one of the 8,760 hours. Results below reflect actual generation profiles from your data.</div>',unsafe_allow_html=True)

    st.markdown("<br>",unsafe_allow_html=True)
    k1,k2,k3,k4,k5=st.columns(5)
    ss=results['self_sufficiency']
    ssc='#5DBF8A' if ss>70 else '#F5C842' if ss>40 else '#E05A4E'
    with k1: st.markdown(f'<div class="metric-card"><div class="metric-label">Self-Sufficiency</div><div class="metric-value" style="color:{ssc}">{ss:.1f}%</div><div class="metric-delta-pos">renewable coverage</div></div>',unsafe_allow_html=True)
    with k2: st.markdown(f'<div class="metric-card"><div class="metric-label">Grid Dependency</div><div class="metric-value" style="color:#E05A4E">{results["total_grid_gwh"]:.0f} GWh</div><div class="metric-delta-neg">drawn from grid/yr</div></div>',unsafe_allow_html=True)
    with k3: st.markdown(f'<div class="metric-card"><div class="metric-label">Annual Grid Cost</div><div class="metric-value" style="color:#F5C842">€{results["grid_cost_meur"]:.1f}M</div><div class="metric-delta-neg">at €{grid_price}/MWh</div></div>',unsafe_allow_html=True)
    with k4: st.markdown(f'<div class="metric-card"><div class="metric-label">CO₂ Avoided</div><div class="metric-value" style="color:#5DBF8A">{results["co2_avoided_kt"]:.0f} kt</div><div class="metric-delta-pos">vs full grid supply</div></div>',unsafe_allow_html=True)
    with k5: st.markdown(f'<div class="metric-card"><div class="metric-label">Zero-Grid Hours</div><div class="metric-value" style="color:#5DBF8A">{results["hours_zero_grid"]:,}</div><div class="metric-delta-pos">of 8,760 hrs/yr</div></div>',unsafe_allow_html=True)

    st.markdown("<br>",unsafe_allow_html=True)
    tab_m,tab_w,tab_mix,tab_sc=st.tabs(["Monthly","Sample Week","Energy Mix","Scenarios"])
    with tab_m:
        months=[m['month'] for m in results['monthly']]
        fig_m=go.Figure()
        fig_m.add_trace(go.Bar(name='Solar',x=months,y=[m['solar']/1000 for m in results['monthly']],marker_color='#F5C842'))
        fig_m.add_trace(go.Bar(name='Wind',x=months,y=[m['wind']/1000 for m in results['monthly']],marker_color='#5DBF8A'))
        if ppa_opt: fig_m.add_trace(go.Bar(name='PPA',x=months,y=[m['ppa']/1000 for m in results['monthly']],marker_color='#60A5FA'))
        fig_m.add_trace(go.Bar(name='Grid Import',x=months,y=[m['grid']/1000 for m in results['monthly']],marker_color='#E05A4E',opacity=0.8))
        fig_m.add_trace(go.Scatter(name='DC Demand',x=months,y=[m['demand']/1000 for m in results['monthly']],line=dict(color='#C8B89A',width=2.5,dash='dot'),mode='lines'))
        fig_m.update_layout(barmode='stack',**CT,height=380,xaxis=AX,yaxis=AX,yaxis_title='GWh',legend=LG)
        st.plotly_chart(fig_m,use_container_width=True)
        ca,cb=st.columns(2)
        with ca: st.markdown('<div class="info-box"><b>Winter gap (Dunkelflaute):</b> Solar drops sharply. Grid dependency spikes. The hardest problem for renewable-powered data centers.</div>',unsafe_allow_html=True)
        with cb: st.markdown('<div class="info-box"><b>Summer surplus:</b> Solar often exceeds DC demand at midday. Without sufficient battery, the surplus is curtailed — wasted renewable energy.</div>',unsafe_allow_html=True)
    with tab_w:
        s=results['sample']; hl=[f'D{i//24+1} {i%24:02d}h' for i in s['hours']]
        fig_w=make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[0.65,0.35],vertical_spacing=0.05)
        fig_w.add_trace(go.Bar(name='Solar',x=hl,y=s['solar'],marker_color='#F5C842',opacity=0.9),row=1,col=1)
        fig_w.add_trace(go.Bar(name='Wind',x=hl,y=s['wind'],marker_color='#5DBF8A',opacity=0.9),row=1,col=1)
        if ppa_opt: fig_w.add_trace(go.Bar(name='PPA',x=hl,y=s['ppa'],marker_color='#60A5FA',opacity=0.9),row=1,col=1)
        fig_w.add_trace(go.Bar(name='Grid Import',x=hl,y=s['grid'],marker_color='#E05A4E',opacity=0.8),row=1,col=1)
        fig_w.add_trace(go.Scatter(name='DC Demand',x=hl,y=s['demand'],line=dict(color='#C8B89A',width=2,dash='dot'),mode='lines'),row=1,col=1)
        fig_w.add_trace(go.Scatter(name='Battery SOC',x=hl,y=s['soc'],line=dict(color='#C084FC',width=2),fill='tozeroy',fillcolor='rgba(192,132,252,0.1)'),row=2,col=1)
        fig_w.update_layout(barmode='stack',**CT,height=460,legend=LG)
        fig_w.update_yaxes(title_text='MW',row=1,col=1,**AX); fig_w.update_yaxes(title_text='MWh SOC',row=2,col=1,**AX)
        st.plotly_chart(fig_w,use_container_width=True)
    with tab_mix:
        cp,cbar=st.columns(2)
        with cp:
            labels=['Solar','Wind','Grid Import']; values=[results['total_solar_gwh'],results['total_wind_gwh'],results['total_grid_gwh']]; colors=['#F5C842','#5DBF8A','#E05A4E']
            if ppa_opt: labels.insert(2,'PPA'); values.insert(2,results['total_ppa_gwh']); colors.insert(2,'#60A5FA')
            fp=go.Figure(go.Pie(labels=labels,values=values,marker=dict(colors=colors,line=dict(color='rgba(0,0,0,0)',width=0)),hole=0.45))
            fp.update_layout(**CT,height=300,legend=LG,annotations=[dict(text=f"{results['re_share']:.0f}%<br>RE",x=0.5,y=0.5,font=dict(size=18,color='#5DBF8A',family='Space Mono'),showarrow=False)])
            st.plotly_chart(fp,use_container_width=True)
        with cbar:
            st.markdown('<div class="section-title">Key Metrics</div>',unsafe_allow_html=True)
            for k,v in {'Total Demand':f"{results['total_demand_gwh']:.0f} GWh",'Solar Gen':f"{results['total_solar_gwh']:.0f} GWh",'Wind Gen':f"{results['total_wind_gwh']:.0f} GWh",'Grid Import':f"{results['total_grid_gwh']:.0f} GWh",'Curtailment':f"{results['total_curtail_gwh']:.0f} GWh",'Peak Grid Draw':f"{results['peak_grid_mw']:.0f} MW",'CO₂ Avoided':f"{results['co2_avoided_kt']:.0f} kt/yr",'CO₂ Remaining':f"{results['co2_remaining_kt']:.0f} kt/yr",'Grid Cost':f"€{results['grid_cost_meur']:.1f}M/yr"}.items():
                color='#5DBF8A' if 'Avoided' in k or 'Solar' in k or 'Wind' in k else '#E05A4E' if 'Import' in k or 'Curtail' in k or 'Remaining' in k or 'Cost' in k else '#C8B89A'
                st.markdown(f'<div style="display:flex;justify-content:space-between;font-size:0.8rem;padding:5px 0;border-bottom:1px solid var(--border)"><span style="color:var(--text-muted)">{k}</span><span style="color:{color};font-family:Space Mono,monospace">{v}</span></div>',unsafe_allow_html=True)
    with tab_sc:
        st.markdown('<div class="section-title">Scenario Comparison</div>',unsafe_allow_html=True)
        scenarios=[]
        for name,s_mw,w_mw,b_mwh in [("Grid Only",0,0,0),("Solar 100MW",100,0,0),("Wind 150MW",0,150,0),("Solar+Wind",100,150,0),("S+W+Bat200",100,150,200),("S+W+Bat400",150,200,400),("Your Config",sol_mw,wind_mw,bat_mwh)]:
            r=run_dc(dc_mw,s_mw,w_mw,b_mwh,min(b_mwh,bat_mw),load_profile,location,grid_price,ppa_mw)
            scenarios.append({'name':name,'ss':r['self_sufficiency'],'cost':r['grid_cost_meur']})
        sc_colors=['#5DBF8A' if s['name']=='Your Config' else '#3A5A4A' for s in scenarios]
        fig_sc=make_subplots(rows=1,cols=2,subplot_titles=["Self-Sufficiency (%)","Annual Grid Cost (M€)"])
        fig_sc.add_trace(go.Bar(x=[s['name'] for s in scenarios],y=[s['ss'] for s in scenarios],marker_color=sc_colors,showlegend=False),row=1,col=1)
        fig_sc.add_trace(go.Bar(x=[s['name'] for s in scenarios],y=[s['cost'] for s in scenarios],marker_color=sc_colors,showlegend=False),row=1,col=2)
        fig_sc.update_layout(**CT,height=360,xaxis=dict(**AX,tickangle=-35),xaxis2=dict(**AX,tickangle=-35),yaxis=AX,yaxis2=AX)
        st.plotly_chart(fig_sc,use_container_width=True)
        st.markdown(f'<div class="info-box">Your config achieves <b>{results["self_sufficiency"]:.1f}% self-sufficiency</b> — drawing {results["total_grid_gwh"]:.0f} GWh at €{results["grid_cost_meur"]:.1f}M/year. To hit 80%+, increase battery capacity to bridge winter Dunkelflaute gaps or add a PPA for flat baseload cover.</div>',unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════
#  PAGE 4: LIVE SMARD DATA
# ═══════════════════════════════════════════════════════
elif page == "Live SMARD Data":
    st.markdown('<div class="info-box"><b>Live data from Bundesnetzagentur SMARD</b> — Germany\'s official grid transparency platform. No API key required. Updated every 15 minutes. Download the CSV and upload it to the Dispatch or Data Center pages to run simulations on real data.</div>',unsafe_allow_html=True)
    days_back=st.slider("Days of data to fetch",1,14,7)
    with st.spinner("Fetching from SMARD API..."):
        df_live,success=fetch_smard(days_back)
    if success and df_live is not None and not df_live.empty:
        st.success(f"Live data loaded — {len(df_live):,} data points")
        col1,col2,col3,col4=st.columns(4)
        if 'Load' in df_live.columns:
            with col1: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Load</div><div class="metric-value">{df_live["Load"].mean()*4:.1f} GW</div></div>',unsafe_allow_html=True)
        if 'Solar' in df_live.columns:
            with col2: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Solar</div><div class="metric-value" style="color:#F5C842">{df_live["Solar"].mean()*4:.1f} GW</div></div>',unsafe_allow_html=True)
        wind_cols=[c for c in ['Wind Onshore','Wind Offshore'] if c in df_live.columns]
        if wind_cols:
            with col3: st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Wind</div><div class="metric-value" style="color:#5DBF8A">{df_live[wind_cols].sum(axis=1).mean()*4:.1f} GW</div></div>',unsafe_allow_html=True)
        if 'Load' in df_live.columns and wind_cols and 'Solar' in df_live.columns:
            re_s=df_live[wind_cols+['Solar']].sum(axis=1).sum()/df_live['Load'].sum()*100
            with col4: st.markdown(f'<div class="metric-card"><div class="metric-label">RE Share</div><div class="metric-value">{re_s:.1f}%</div></div>',unsafe_allow_html=True)
        st.markdown("<br>",unsafe_allow_html=True)
        fig_live=go.Figure()
        clrs={'Solar':'#F5C842','Wind Onshore':'#5DBF8A','Wind Offshore':'#3A9E6E'}
        for col in df_live.columns:
            if col!='Load': fig_live.add_trace(go.Bar(x=df_live.index,y=df_live[col],name=col,marker_color=clrs.get(col,'#8FA898'),opacity=0.85))
        if 'Load' in df_live.columns: fig_live.add_trace(go.Scatter(x=df_live.index,y=df_live['Load'],name='Load',line=dict(color='#C8B89A',width=2,dash='dot'),mode='lines'))
        fig_live.update_layout(barmode='stack',**CT,height=400,xaxis=AX,yaxis=AX,yaxis_title='GWh per 15-min',legend=LG)
        st.plotly_chart(fig_live,use_container_width=True)
        csv=df_live.reset_index().to_csv(index=False)
        st.download_button("Download as CSV — use this in the Dispatch or DC Planner pages",csv,"smard_live_data.csv","text/csv")
        st.dataframe(df_live.tail(48).round(4),use_container_width=True)
    else:
        st.warning("Could not reach SMARD API — likely blocked by corporate network proxy.")
        st.markdown('<div class="info-box">Go to <b>smard.de/en/downloadcenter</b> → select Germany → generation by source → download CSV. Then upload it on the Dispatch or Data Center Planner page.</div>',unsafe_allow_html=True)
