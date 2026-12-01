import math
from datetime import date
from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

MATERIALS = {
    "Si": {"name":"Silicon", "formula":"Si", "Eg0":1.12, "alpha":4.73e-4, "beta":636, "Nc":2.8e19, "Nv":1.04e19, "mu_n":1400, "mu_p":450, "affinity":4.05, "density":2.33, "crystal":"Diamond cubic", "type":"Elemental", "applications":["Solar cells","ICs","Power devices"]},
    "Ge": {"name":"Germanium", "formula":"Ge", "Eg0":0.66, "alpha":4.77e-4, "beta":235, "Nc":1.04e19, "Nv":6.0e18, "mu_n":3900, "mu_p":1900, "affinity":4.0, "density":5.32, "crystal":"Diamond cubic", "type":"Elemental", "applications":["High-speed devices","IR detectors"]},
    "GaAs": {"name":"Gallium Arsenide", "formula":"GaAs", "Eg0":1.52, "alpha":5.41e-4, "beta":204, "Nc":4.7e17, "Nv":7.0e18, "mu_n":8500, "mu_p":400, "affinity":4.07, "density":5.32, "crystal":"Zincblende", "type":"III-V Compound", "applications":["LEDs","Lasers","High-frequency","Solar cells"]},
    "GaN": {"name":"Gallium Nitride", "formula":"GaN", "Eg0":3.4, "alpha":7.7e-4, "beta":600, "Nc":2.3e18, "Nv":4.6e19, "mu_n":1000, "mu_p":200, "affinity":4.1, "density":6.15, "crystal":"Wurtzite", "type":"III-V Compound", "applications":["Blue LEDs","Power electronics","RF"]},
    "ZnO": {"name":"Zinc Oxide", "formula":"ZnO", "Eg0":3.37, "alpha":8.0e-4, "beta":700, "Nc":3.7e18, "Nv":1.8e19, "mu_n":200, "mu_p":5, "affinity":4.35, "density":5.61, "crystal":"Wurtzite", "type":"II-VI Compound", "applications":["UV LEDs","Transparent electronics","Sensors"]},
}
K_B_EV = 8.617e-5
Q = 1.6e-19

st.set_page_config(page_title="SemiSim | Semiconductor Lab", page_icon="⚛️", layout="wide", initial_sidebar_state="expanded")

def bandgap(material, temp_c):
    m = MATERIALS[material]
    tk = temp_c + 273.15
    return m["Eg0"] - (m["alpha"] * tk**2) / (tk + m["beta"])

def intrinsic_carrier(material, temp_c):
    m = MATERIALS[material]
    tk = temp_c + 273.15
    eg = bandgap(material, temp_c)
    return math.sqrt(m["Nc"] * m["Nv"]) * math.exp(-eg / (2 * K_B_EV * tk))

def conductivity(material, temp_c, doping_log10, light=0.0):
    m = MATERIALS[material]
    ni = intrinsic_carrier(material, temp_c)
    nd = 10 ** doping_log10
    if nd > ni:
        n, p, carrier_type = nd, ni**2 / nd, "n-type"
    else:
        n, p, carrier_type = ni, ni, "intrinsic"
    generation = light * 1e16
    n += generation * 1e-6
    p += generation * 1e-6
    return {"n":n, "p":p, "sigma":Q * (n*m["mu_n"] + p*m["mu_p"]), "type":carrier_type}

def optimization_scores(application):
    weights = {
        "Solar Cells":{"Eg":.4,"mu_n":.3,"affinity":.2},
        "LEDs":{"Eg":.5,"mu_n":.2,"affinity":.2},
        "Photodetectors":{"Eg":.3,"mu_n":.4,"mu_p":.2,"affinity":.1},
        "Power Electronics":{"Eg":.4,"mu_n":.3},
        "High-Frequency Devices":{"mu_n":.6,"Eg":.2,"affinity":.2},
    }[application]
    rows=[]
    for _,m in MATERIALS.items():
        score=0.0
        if weights.get("Eg"): score += weights["Eg"] * (max(0,1.5-abs(m["Eg0"]-1.4)) if application=="Solar Cells" else m["Eg0"]/3.5)
        if weights.get("mu_n"): score += weights["mu_n"] * min(m["mu_n"]/10000,1)
        if weights.get("mu_p"): score += weights["mu_p"] * min(m["mu_p"]/2000,1)
        if weights.get("affinity"): score += weights["affinity"] * (1-abs(m["affinity"]-4.1))
        rows.append({"Material":m["name"],"Formula":m["formula"],"Suitability (%)":round(max(0,min(1,score))*100),"Applications":", ".join(m["applications"])})
    return pd.DataFrame(rows).sort_values("Suitability (%)",ascending=False).reset_index(drop=True)

def crystal_figure(material):
    # A clean schematic two-species cubic unit cell. It is an interactive teaching
    # visual, not an atomically exact crystallographic refinement.
    coords=[]
    for x in range(3):
        for y in range(3):
            for z in range(3):
                if (x+y+z) % 2 == 0:
                    coords.append((x,y,z,0))
                else:
                    coords.append((x,y,z,1))
    edges=[]
    for i,a in enumerate(coords):
        for j,b in enumerate(coords):
            if j <= i: continue
            d=sum((a[k]-b[k])**2 for k in range(3))
            if d == 1:
                edges.append((a,b))
    ex,ey,ez=[],[],[]
    for a,b in edges:
        ex += [a[0],b[0],None]; ey += [a[1],b[1],None]; ez += [a[2],b[2],None]
    fig=go.Figure()
    fig.add_trace(go.Scatter3d(x=ex,y=ey,z=ez,mode="lines",line=dict(color="rgba(120,170,210,.32)",width=4),hoverinfo="skip",showlegend=False))
    for species,color,label in [(0,"#61D9FF","Atom A"),(1,"#B49AFF","Atom B")]:
        pts=[p for p in coords if p[3]==species]
        fig.add_trace(go.Scatter3d(x=[p[0] for p in pts],y=[p[1] for p in pts],z=[p[2] for p in pts],
            mode="markers",name=label,marker=dict(size=10,color=color,opacity=.96,line=dict(color="white",width=1)),
            hovertemplate="x=%{x}, y=%{y}, z=%{z}<extra>"+label+"</extra>"))
    fig.update_layout(template="plotly_dark",height=410,margin=dict(l=0,r=0,t=10,b=0),
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h",y=1.02,x=0.02),
        scene=dict(bgcolor="rgba(0,0,0,0)",xaxis=dict(visible=False),yaxis=dict(visible=False),zaxis=dict(visible=False),
                   aspectmode="cube",camera=dict(eye=dict(x=1.65,y=1.55,z=1.35))))
    return fig



def dashboard_crystal_figure(material="Si"):
    """Rotating 3D lattice preview for the overview command center."""
    fig = crystal_figure(material)
    frames = []
    for step in range(48):
        angle = step * (2 * math.pi / 48)
        eye = {"x": 1.8 * math.cos(angle), "y": 1.8 * math.sin(angle), "z": 1.25}
        frames.append(go.Frame(name=str(step), layout={"scene": {"camera": {"eye": eye}}}))
    fig.frames = frames
    fig.update_layout(
        height=430,
        title={"text": "LIVE LATTICE / ROTATING UNIT CELL", "x": 0.04, "y": 0.96,
               "font": {"size": 12, "color": "#bda77f"}},
        scene={"camera": {"eye": {"x": 1.8, "y": 0.0, "z": 1.25},
                          "projection": {"type": "perspective"}}},
        updatemenus=[dict(type="buttons", showactive=False, direction="left",
            x=0.04, y=0.02, xanchor="left", yanchor="bottom",
            buttons=[
                dict(label="▶ ROTATE", method="animate",
                     args=[None, {"frame": {"duration": 85, "redraw": True},
                                  "transition": {"duration": 0}, "fromcurrent": True}]),
                dict(label="Ⅱ PAUSE", method="animate",
                     args=[[None], {"mode": "immediate",
                                    "frame": {"duration": 0, "redraw": False},
                                    "transition": {"duration": 0}}])
            ])],
        transition={"duration": 0},
        uirevision=f"lattice-{material}"
    )
    return fig

def energy_band_figure(material, temp_c, doping_log10):
    """Illustrative band-edge diagram tied to the selected material's Varshni Eg."""
    eg = bandgap(material, temp_c)
    ef = max(-0.38, min(0.38, (doping_log10 - 15.0) * 0.075))
    ec, ev = eg / 2, -eg / 2
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0.6, x1=9.4, y0=ec, y1=ec+0.20,
                  fillcolor="rgba(93,211,235,.18)", line=dict(color="#65D7E8", width=1.4))
    fig.add_shape(type="rect", x0=0.6, x1=9.4, y0=ev-0.20, y1=ev,
                  fillcolor="rgba(190,164,127,.20)", line=dict(color="#C5A77B", width=1.4))
    fig.add_hline(y=ef, line_dash="dash", line_color="#D8B77A", line_width=2,
                  annotation_text="Fermi level (illustrative)", annotation_position="top left")
    fig.add_annotation(x=8.7, y=(ec+ev)/2, text=f"Eg = {eg:.3f} eV", showarrow=True,
                       arrowhead=2, ax=0, ay=0, font=dict(color="#E6D6B7", size=13))
    fig.add_annotation(x=0.8, y=ec+0.10, text="CONDUCTION BAND", showarrow=False,
                       xanchor="left", font=dict(color="#8FE6F1", size=11))
    fig.add_annotation(x=0.8, y=ev-0.10, text="VALENCE BAND", showarrow=False,
                       xanchor="left", font=dict(color="#D6BC97", size=11))
    fig.update_layout(title="Energy-band structure · schematic", xaxis=dict(visible=False,range=[0,10]),
                      yaxis_title="Energy (eV)", showlegend=False, height=390)
    return chart_layout(fig,390)


def carrier_motion_figure(material, temp_c, doping_log10, light):
    """Animated conceptual carrier motion; not a drift-diffusion solver."""
    eg = bandgap(material, temp_c)
    base_x = [i for i in range(11)]
    base_y = [0.35,0.55,0.32,0.58,0.38,0.60,0.34,0.55,0.36,0.58,0.4]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=base_x, y=base_y, mode="markers",
        marker=dict(size=13,color="#B9A17C",symbol="circle",line=dict(color="#F0DFC0",width=1)),
        name="Lattice sites",hoverinfo="skip"))
    ex = [0.5+i*0.9 for i in range(9)]
    ey = [1.65+0.10*math.sin(i) for i in range(9)]
    hx = [0.8+i*1.0 for i in range(8)]
    hy = [-0.35+0.08*math.cos(i) for i in range(8)]
    fig.add_trace(go.Scatter(x=ex,y=ey,mode="markers",name="Electrons",
        marker=dict(size=10,color="#66D9EB",line=dict(color="#E8FBFF",width=1)),
        hovertemplate="Electron<extra></extra>"))
    fig.add_trace(go.Scatter(x=hx,y=hy,mode="markers",name="Holes",
        marker=dict(size=10,color="#D8B77A",symbol="circle-open",line=dict(width=2)),
        hovertemplate="Hole<extra></extra>"))
    frames=[]
    speed=0.10 + min(light,100)/450 + max(0,doping_log10-15)*0.025
    for step in range(24):
        phase=step*speed
        nx=[((x+phase*1.7-0.5)%10)+0.5 for x in ex]
        ny=[1.65+0.16*math.sin(i*0.9+phase*2.2) for i in range(9)]
        nhx=[((x-phase*1.15-0.5)%10)+0.5 for x in hx]
        nhy=[-0.35+0.13*math.cos(i+phase*1.7) for i in range(8)]
        frames.append(go.Frame(name=str(step),data=[
            go.Scatter(x=nx,y=ny),go.Scatter(x=nhx,y=nhy)],traces=[1,2]))
    fig.frames=frames
    fig.update_layout(title=f"Carrier transport · {material} · Eg {eg:.2f} eV",
        xaxis=dict(visible=False,range=[0,10]),yaxis=dict(visible=False,range=[-0.8,2.2]),
        height=330,showlegend=True,legend=dict(orientation="h",y=1.12,x=0.02),
        updatemenus=[dict(type="buttons",showactive=False,direction="left",x=0.02,y=-0.16,
          buttons=[dict(label="▶ Play",method="animate",args=[None,{"frame":{"duration":90,"redraw":True},"fromcurrent":True,"transition":{"duration":0}}]),
                   dict(label="Ⅱ Pause",method="animate",args=[[None],{"frame":{"duration":0,"redraw":False},"mode":"immediate","transition":{"duration":0}}])])],
        annotations=[dict(x=0.5,y=2.02,text="CONDUCTION / ELECTRON FLOW",showarrow=False,
                          xanchor="left",font=dict(size=10,color="#80DCEB")),
                     dict(x=0.5,y=-0.63,text="VALENCE / HOLE MOTION",showarrow=False,
                          xanchor="left",font=dict(size=10,color="#D8B77A"))])
    return chart_layout(fig,330)


def chart_layout(fig, height=360):
    fig.update_layout(template="plotly_dark",height=height,margin=dict(l=12,r=12,t=38,b=12),
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif",color="#C7D3E2"),
        xaxis=dict(showgrid=False,zeroline=False),yaxis=dict(gridcolor="rgba(150,175,210,.12)",zeroline=False),
        hoverlabel=dict(bgcolor="#101C2B",font_color="#F3F7FC"),
        transition=dict(duration=650,easing="cubic-in-out"))
    return fig

def make_pdf(result, student, experiment, notes):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        return None
    buffer=BytesIO(); pdf=canvas.Canvas(buffer,pagesize=A4); _,height=A4; y=height-55
    pdf.setFont("Helvetica-Bold",18); pdf.drawString(48,y,"SemiSim Experiment Report"); y-=35
    pdf.setFont("Helvetica",11)
    lines=[f"Student: {student or 'Student'}",f"Experiment: {experiment}",f"Date: {date.today().isoformat()}",
           "","SIMULATION RESULTS",f"Material: {result['name']} ({result['formula']})",
           f"Temperature: {result['temperature']} deg C",f"Doping (log10): {result['doping']}",
           f"Bandgap: {result['Eg']:.4f} eV",f"Intrinsic carrier concentration: {result['ni']:.4e} cm^-3",
           f"Conductivity: {result['sigma']:.4e} S/cm",f"Carrier type: {result['type']}","","OBSERVATIONS"]
    for line in lines+(notes or "").splitlines():
        if y<70: pdf.showPage(); y=height-55; pdf.setFont("Helvetica",11)
        if line in ("SIMULATION RESULTS","OBSERVATIONS"): pdf.setFont("Helvetica-Bold",12)
        pdf.drawString(48,y,line[:105]); y-=19; pdf.setFont("Helvetica",11)
    pdf.save(); buffer.seek(0); return buffer.getvalue()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--ink:#eaf2ff;--muted:#8ea3bd;--cyan:#55d9f5;--violet:#a78bfa;--line:rgba(139,174,215,.15)}
html,body,[class*="css"]{font-family:'Manrope',sans-serif}
.stApp{background:radial-gradient(ellipse at 10% 0%,rgba(29,100,160,.22),transparent 34%),radial-gradient(ellipse at 92% 12%,rgba(115,73,190,.17),transparent 30%),#07111f;color:var(--ink)}
[data-testid="stHeader"]{background:rgba(7,17,31,.72);backdrop-filter:blur(16px)}
.block-container{max-width:1500px;padding-top:1.5rem;padding-bottom:3.2rem}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0b192a,#091321);border-right:1px solid var(--line)}
section[data-testid="stSidebar"] *{color:#dce9f8}
.hero{position:relative;overflow:hidden;padding:30px 34px;border:1px solid rgba(110,190,235,.24);border-radius:24px;background:linear-gradient(112deg,rgba(14,38,63,.97),rgba(22,35,69,.9) 60%,rgba(58,39,93,.78));box-shadow:0 24px 80px rgba(0,0,0,.24);margin:8px 0 24px;animation:rise .75s ease both}
.hero:before{content:'';position:absolute;width:360px;height:360px;right:4%;top:-210px;border-radius:50%;background:rgba(65,209,246,.24);filter:blur(55px);animation:pulse 6s ease-in-out infinite}
.hero:after{content:'';position:absolute;width:180px;height:180px;right:20%;bottom:-140px;border-radius:50%;background:rgba(160,119,255,.3);filter:blur(35px)}
.eyebrow{font:500 11px 'DM Mono',monospace;letter-spacing:3px;color:#72dff8;text-transform:uppercase}
.hero h1{font-size:clamp(36px,5vw,58px);font-weight:800;letter-spacing:-2.5px;margin:9px 0 4px;color:#f5f9ff}
.hero p{color:#afc3db;font-size:15px;max-width:650px;margin:0}
.hero-tag{display:inline-block;margin-top:20px;padding:7px 11px;border:1px solid rgba(116,220,248,.28);border-radius:30px;color:#aeeeff;font:11px 'DM Mono',monospace;background:rgba(53,168,205,.08)}
.section-kicker{font:500 10px 'DM Mono',monospace;letter-spacing:2px;color:#69d8f2;text-transform:uppercase;margin:10px 0 6px}
.panel{background:linear-gradient(145deg,rgba(18,35,55,.88),rgba(11,24,40,.86));border:1px solid var(--line);border-radius:18px;padding:18px 20px;box-shadow:0 12px 38px rgba(0,0,0,.13);transition:transform .25s ease,border-color .25s ease}
.panel:hover{transform:translateY(-3px);border-color:rgba(91,213,245,.35)}
.metric-label{font-size:11px;color:#8ea7c2;text-transform:uppercase;letter-spacing:1.3px}
.metric-value{font-size:25px;font-weight:800;color:#f0f7ff;margin-top:5px;letter-spacing:-.7px}
.metric-foot{font:10px 'DM Mono',monospace;color:#68d8f1;margin-top:3px}
div[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(18,39,61,.9),rgba(11,25,42,.9));border:1px solid var(--line);padding:16px 18px;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.12)}
div[data-testid="stMetric"] label{color:#91a9c4}
div[data-testid="stMetric"] [data-testid="stMetricValue"]{color:#f2f7ff}
.stTabs [data-baseweb="tab-list"]{gap:7px;background:rgba(12,26,43,.78);padding:7px;border:1px solid var(--line);border-radius:15px}
.stTabs [data-baseweb="tab"]{height:42px;border-radius:10px;color:#9bb0c9;font-weight:700}
.stTabs [aria-selected="true"]{background:linear-gradient(100deg,rgba(48,157,190,.25),rgba(133,99,220,.22));color:#effaff}
.stButton>button,.stDownloadButton>button{border:1px solid rgba(86,212,241,.4);border-radius:11px;background:linear-gradient(110deg,#126b8d,#51418c);color:white;font-weight:700;transition:all .2s ease}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-2px);border-color:#70e5ff;box-shadow:0 8px 25px rgba(39,171,208,.2);color:white}
.stSelectbox>div>div,.stTextInput input,.stTextArea textarea{background:#101f32!important;border-color:var(--line)!important;border-radius:10px!important}
div[data-testid="stSlider"] [data-testid="stThumbValue"]{color:#72def7}
hr{border-color:var(--line)}
footer{visibility:hidden}
@keyframes rise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:translateY(0)}}
@keyframes pulse{0%,100%{transform:scale(.92);opacity:.6}50%{transform:scale(1.12);opacity:1}}
/* Ambient laboratory motion */
.stApp:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.32;background-image:linear-gradient(rgba(91,174,220,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(91,174,220,.035) 1px,transparent 1px);background-size:54px 54px;mask-image:linear-gradient(to bottom,black,transparent 82%);animation:gridDrift 28s linear infinite}
.stApp:after{content:"";position:fixed;width:420px;height:420px;right:-180px;bottom:4%;border-radius:50%;pointer-events:none;z-index:0;background:radial-gradient(circle,rgba(91,117,255,.12),rgba(91,117,255,0) 68%);filter:blur(12px);animation:orbFloat 13s ease-in-out infinite alternate}
.block-container{position:relative;z-index:1}
.hero{isolation:isolate}
.hero:before{animation:pulse 6s ease-in-out infinite,orbFloat 15s ease-in-out infinite alternate}
.hero-tag{position:relative;overflow:hidden}
.hero-tag:before{content:"";display:inline-block;width:7px;height:7px;margin:0 8px 1px 0;border-radius:50%;background:#67e7ff;box-shadow:0 0 9px #67e7ff;animation:signal 1.8s ease-in-out infinite}
.hero-tag{font-size:0}
.hero-tag:after{content:"LIVE SIMULATION ENVIRONMENT   /   PYTHON + STREAMLIT";font:11px 'DM Mono',monospace;letter-spacing:0}
.panel{position:relative;overflow:hidden}
.panel:before{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(115deg,transparent 20%,rgba(103,220,255,.055) 48%,transparent 72%);transform:translateX(-130%);transition:transform .8s ease}
.panel:hover:before{transform:translateX(130%)}
div[data-testid="stMetric"]{transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease}
div[data-testid="stMetric"]:hover{transform:translateY(-4px);border-color:rgba(91,213,245,.35);box-shadow:0 16px 36px rgba(16,139,185,.13)}
.stPlotlyChart{animation:chartEnter .65s cubic-bezier(.2,.8,.2,1) both}
.stTabs [data-baseweb="tab"]{transition:background .2s ease,color .2s ease,transform .2s ease}
.stTabs [data-baseweb="tab"]:hover{transform:translateY(-1px);color:#eafaff}
.stButton>button:active,.stDownloadButton>button:active{transform:scale(.98)}
@keyframes signal{0%,100%{opacity:.55;box-shadow:0 0 5px #67e7ff}50%{opacity:1;box-shadow:0 0 15px #67e7ff}}
@keyframes gridDrift{from{background-position:0 0,0 0}to{background-position:0 54px,54px 0}}
@keyframes orbFloat{from{transform:translate3d(0,0,0)}to{transform:translate3d(-34px,24px,0)}}
@keyframes chartEnter{from{opacity:0;transform:translateY(12px) scale(.992)}to{opacity:1;transform:translateY(0) scale(1)}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important;scroll-behavior:auto!important}}

/* Classic modern scientific instrument finish */
:root{--ink:#edf0ee;--muted:#a5adae;--cyan:#83cbd1;--violet:#b9a17c;--line:rgba(193,183,158,.17)}
.stApp{background:radial-gradient(ellipse at 12% 0%,rgba(67,112,119,.19),transparent 36%),radial-gradient(ellipse at 92% 8%,rgba(153,123,78,.12),transparent 32%),#0b1217}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#111b20,#0b1217);border-right:1px solid rgba(193,183,158,.2)}
.hero{border-color:rgba(190,174,142,.32);background:linear-gradient(112deg,rgba(19,38,43,.97),rgba(25,39,45,.94) 62%,rgba(54,50,42,.82));box-shadow:0 24px 70px rgba(0,0,0,.27)}
.hero:before{background:rgba(104,183,185,.15)}
.hero h1{font-family:'Manrope',sans-serif;letter-spacing:-2.8px}
.eyebrow,.section-kicker{color:#bda77f}
.hero-tag{border-color:rgba(189,167,127,.34);color:#e2d1ad;background:rgba(189,167,127,.07)}
.hero-tag:before{background:#c8b184;box-shadow:0 0 9px #c8b184}
.panel{background:linear-gradient(145deg,rgba(24,39,43,.91),rgba(15,26,30,.9));border-color:rgba(193,183,158,.17);box-shadow:0 14px 40px rgba(0,0,0,.16)}
.panel:hover{border-color:rgba(131,203,209,.36)}
div[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(27,43,47,.92),rgba(16,28,32,.92));border-color:rgba(193,183,158,.18)}
.stTabs [data-baseweb="tab-list"]{background:rgba(17,29,33,.88);border-color:rgba(193,183,158,.17)}
.stTabs [aria-selected="true"]{background:linear-gradient(100deg,rgba(90,153,155,.22),rgba(166,137,91,.18));color:#f0eee7}
.stButton>button,.stDownloadButton>button{border-color:rgba(177,157,119,.48);background:linear-gradient(110deg,#315e61,#6c5b43)}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#c9b58e;box-shadow:0 8px 25px rgba(151,128,85,.18)}
.stSelectbox>div>div,.stTextInput input,.stTextArea textarea{background:#142126!important;border-color:rgba(193,183,158,.19)!important}
.stPlotlyChart{border:1px solid rgba(193,183,158,.10);border-radius:16px;overflow:hidden;background:rgba(17,29,33,.28)}
@media(max-width:800px){.hero{padding:24px 22px;border-radius:18px}.hero h1{font-size:40px}.block-container{padding-left:1rem;padding-right:1rem}}

/* Dashboard command-center refinement */
.dashboard-focus{min-height:430px;padding:28px!important;background:linear-gradient(150deg,rgba(31,57,59,.94),rgba(18,31,35,.96))!important}
.dashboard-focus h3{font-size:clamp(23px,2.4vw,32px);line-height:1.16;letter-spacing:-1.2px;margin:16px 0 12px;color:#f0eee7}
.dashboard-focus p,.dashboard-note p{color:#aab8b5;line-height:1.7;font-size:13px}
.focus-rule{height:1px;background:linear-gradient(90deg,rgba(131,203,209,.6),rgba(193,183,158,.12),transparent);margin:24px 0}
.focus-stat{display:flex;align-items:center;gap:14px;margin:17px 0}
.focus-stat span{font-size:25px;font-weight:800;letter-spacing:-1px;color:#9bd5d2;min-width:48px}
.focus-stat small{font:10px 'DM Mono',monospace;letter-spacing:1.3px;color:#a5adae}
.dashboard-note{margin-top:14px;padding:22px!important}
.dashboard-note b{display:block;color:#e7e7df;font-size:12px;margin-top:13px}
.dashboard-note p{margin:3px 0 0 0;font-size:12px}
.stPlotlyChart{transition:filter .3s ease,transform .3s ease}
.stPlotlyChart:hover{filter:brightness(1.045)}
@media(max-width:900px){.dashboard-focus{min-height:0}.dashboard-focus h3{font-size:25px}}
@media(prefers-reduced-motion:reduce){.stPlotlyChart,.dashboard-focus,.dashboard-note{transition:none!important}}

/* ============================================================
   SemiSim supplied redesign integration
   Native Streamlit implementation of tokens.css + motion.css.
   The React-only shell is intentionally not loaded by Streamlit.
   ============================================================ */
:root {
  --bg:#111416;
  --surface:#16191c;
  --surface-hover:#1b1f23;
  --surface-sunken:#0d1012;
  --hairline:rgba(255,255,255,.075);
  --hairline-strong:rgba(255,255,255,.13);
  --teal:#14b8a6;
  --teal-dim:rgba(20,184,166,.16);
  --cyan:#22d3ee;
  --cyan-dim:rgba(34,211,238,.14);
  --brass:#c9a227;
  --brass-dim:rgba(201,162,39,.18);
  --glow-cyan:0 0 12px rgba(34,211,238,.35);
  --glow-brass:0 0 12px rgba(201,162,39,.35);
  --text:#e7ecef;
  --text-dim:#8a949b;
  --text-faint:#5a646b;
  --font-ui:Inter,system-ui,-apple-system,sans-serif;
  --font-data:"JetBrains Mono","SFMono-Regular",Consolas,monospace;
  --dur-fast:150ms;
  --dur-page:220ms;
  --dur-morph:600ms;
  --ease-out:cubic-bezier(.2,.8,.2,1);
}
html,body,[class*="css"]{font-family:var(--font-ui)}
.stApp{
  color:var(--text);
  background:
    linear-gradient(180deg,rgba(9,15,17,.82) 0%,rgba(9,15,17,.91) 48%,rgba(9,15,17,.96) 100%),
    url("https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=2400&q=85") center center / 108% auto fixed,
    var(--bg);
  background-attachment:scroll,fixed,scroll;
  animation:semisim-photo-drift 52s ease-in-out infinite alternate;
}
[data-testid="stHeader"]{background:rgba(17,20,22,.82);backdrop-filter:blur(14px)}
.block-container{max-width:1500px;padding-top:1.35rem;padding-bottom:3rem}
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#161b1e,#111619);
  border-right:1px solid var(--hairline-strong);
}
section[data-testid="stSidebar"] *{color:var(--text)}
section[data-testid="stSidebar"] [data-testid="stRadio"] label{
  border-radius:6px;padding:7px 9px;margin:2px 0;
  transition:background var(--dur-fast) var(--ease-out),color var(--dur-fast) var(--ease-out);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:var(--surface-hover)}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){
  background:var(--cyan-dim);color:#a8edf5;border-left:2px solid var(--brass);
}
.hero{
  border-radius:8px;
  border:1px solid var(--hairline-strong);
  background:linear-gradient(112deg,rgba(22,31,34,.98),rgba(20,29,31,.96) 66%,rgba(45,41,31,.88));
  box-shadow:0 18px 54px rgba(0,0,0,.22);
}
.hero:before{background:rgba(34,211,238,.12)}
.hero:after{background:rgba(201,162,39,.10)}
.hero h1{font-weight:650;letter-spacing:-2px}
.eyebrow,.section-kicker{color:#c9a227;letter-spacing:.14em}
.hero-tag{border-radius:4px;border-color:rgba(201,162,39,.34);background:rgba(201,162,39,.06);color:#dfc98e}
.hero-tag:before{background:var(--brass);box-shadow:0 0 9px var(--brass)}
.panel{
  border-radius:6px;
  background:linear-gradient(145deg,rgba(25,31,33,.94),rgba(19,24,26,.96));
  border:1px solid var(--hairline);
  box-shadow:none;
  transition:background var(--dur-fast) var(--ease-out),border-color var(--dur-fast) var(--ease-out),transform var(--dur-fast) var(--ease-out);
}
.panel:hover{transform:translateY(-2px);border-color:rgba(34,211,238,.28);background:var(--surface-hover)}
.metric-label{color:var(--text-dim);letter-spacing:.1em}
.metric-value{font-family:var(--font-data);font-variant-numeric:tabular-nums;color:var(--text)}
.metric-foot{color:var(--cyan)}
div[data-testid="stMetric"]{
  border-radius:6px;background:var(--surface);border:1px solid var(--hairline);
  box-shadow:none;transition:border-color var(--dur-fast) var(--ease-out),transform var(--dur-fast) var(--ease-out);
}
div[data-testid="stMetric"]:hover{transform:translateY(-2px);border-color:rgba(34,211,238,.28);box-shadow:none}
div[data-testid="stMetric"] label{color:var(--text-dim)}
div[data-testid="stMetric"] [data-testid="stMetricValue"]{font-family:var(--font-data);color:var(--text)}
.stTabs [data-baseweb="tab-list"]{
  gap:4px;background:var(--surface);padding:5px;border:1px solid var(--hairline);border-radius:6px;
}
.stTabs [data-baseweb="tab"]{border-radius:4px;color:var(--text-dim);transition:all var(--dur-fast) var(--ease-out)}
.stTabs [aria-selected="true"]{background:var(--cyan-dim);color:var(--cyan)}
.stButton>button,.stDownloadButton>button{
  border-radius:5px;border:1px solid rgba(201,162,39,.45);
  background:linear-gradient(110deg,#245a58,#645338);color:#f1eee5;
  transition:transform var(--dur-fast) var(--ease-out),box-shadow var(--dur-fast) var(--ease-out),border-color var(--dur-fast) var(--ease-out);
}
.stButton>button:hover,.stDownloadButton>button:hover{
  transform:translateY(-1px);border-color:var(--brass);box-shadow:var(--glow-brass);color:#fff;
}
.stButton>button:active,.stDownloadButton>button:active{transform:scale(.98)}
.stSelectbox>div>div,.stTextInput input,.stTextArea textarea{
  background:#151c1f!important;border-color:var(--hairline-strong)!important;border-radius:5px!important;
}
.stSlider [data-testid="stThumbValue"]{color:var(--cyan)}
.stPlotlyChart{
  border:1px solid var(--hairline);border-radius:6px;overflow:hidden;
  background:rgba(13,16,18,.35);
  animation:semisim-chart-in 420ms var(--ease-out) both;
  transition:border-color var(--dur-fast) var(--ease-out);
}
.stPlotlyChart:hover{border-color:rgba(34,211,238,.22)}
hr{border-color:var(--hairline-strong)}
.num,.metric-value{font-family:var(--font-data);font-variant-numeric:tabular-nums}
@keyframes semisim-chart-in{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
@keyframes semisim-photo-drift{
  0%{background-position:center,50% 50%,center}
  100%{background-position:center,54% 46%,center}
}
/* Keep the photographic lab scene atmospheric, never brighter than the UI. */
.stApp:before{
  opacity:.20;
  background-image:
    linear-gradient(rgba(112,196,194,.045) 1px,transparent 1px),
    linear-gradient(90deg,rgba(112,196,194,.045) 1px,transparent 1px);
  background-size:58px 58px;
}
[data-testid="stHeader"]{background:rgba(11,17,19,.72);backdrop-filter:blur(16px)}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,rgba(17,27,30,.97),rgba(11,18,21,.98))}
.panel,div[data-testid="stMetric"],.stTabs [data-baseweb="tab-list"]{
  backdrop-filter:blur(12px);
}
@media(max-width:800px){
  .stApp{background-size:auto,cover,auto;background-position:center,center,center}
}
@media(prefers-reduced-motion:reduce){
  .stApp{animation:none!important}
}
@keyframes semisim-panel-in{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
.panel,.dashboard-focus,.dashboard-note{animation:semisim-panel-in var(--dur-page) var(--ease-out) both}
:focus-visible{outline:none;box-shadow:0 0 0 1px var(--teal)!important}
@media(max-width:800px){
  .block-container{padding-left:1rem;padding-right:1rem}
  .hero{padding:22px 20px;border-radius:6px}
  .hero h1{font-size:38px;letter-spacing:-1.5px}
  .dashboard-focus{min-height:0}
}
@media(prefers-reduced-motion:reduce){
  *,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
}

</style>
<div class="hero">
  <div class="eyebrow">Semiconductor physics · interactive laboratory</div>
  <h1>SEMI<span style="color:#62dcf5">SIM</span></h1>
  <p>Explore material properties, simulate charge transport and visualize semiconductor behaviour in an interactive digital lab.</p>
  <div class="hero-tag">● LIVE SIMULATION ENVIRONMENT &nbsp; / &nbsp; PYTHON + STREAMLIT</div>
</div>
""",unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ⚛️ SemiSim")
    st.caption("SEMICONDUCTOR LAB / 01")
    page=st.radio("WORKSPACE",["Overview","Material Explorer","Simulation Lab","3D Crystal Model","Energy Band Studio","Analytics","Material Optimizer","Lab Report"],label_visibility="visible")
    st.divider()
    st.markdown("**MATERIAL DATABASE**")
    st.caption("05 semiconductor materials")
    st.caption("Varshni · Carrier transport · Conductivity")
    st.markdown("---")
    st.caption("Educational model · v2.0")

def section(title, subtitle):
    st.markdown(f'<div class="section-kicker">SEMI SIM / WORKSPACE</div><h2 style="letter-spacing:-1px;margin:0 0 4px">{title}</h2><p style="color:#8ea3bd;margin:0 0 22px">{subtitle}</p>',unsafe_allow_html=True)

def metric_card(label,value,foot):
    st.markdown(f'<div class="panel"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-foot">{foot}</div></div>',unsafe_allow_html=True)

if page=="Overview":
    section("Semiconductor command center","A live overview of the material library and simulation capabilities.")
    a,b,c=st.columns(3)
    with a: metric_card("Material library","05","ELEMENTAL + COMPOUND")
    with b: metric_card("Physics engine","3 MODELS","BANDGAP · CARRIERS · CONDUCTIVITY")
    with c: metric_card("Visualization","3D + 2D","INTERACTIVE PLOTS")
    st.write("")
    preview_left, preview_right = st.columns([1.18, 0.82], gap="large")
    with preview_left:
        st.markdown('<div class="section-kicker">LIVE STRUCTURE / 3D VIEW</div>', unsafe_allow_html=True)
        preview_material = st.selectbox("LATTICE MATERIAL", list(MATERIALS),
            format_func=lambda k: f'{MATERIALS[k]["name"]} · {k}', key="overview_lattice")
        st.plotly_chart(dashboard_crystal_figure(preview_material), use_container_width=True,
            config={"displaylogo": False, "scrollZoom": True, "responsive": True})
    with preview_right:
        st.markdown('<div class="panel dashboard-focus"><div class="section-kicker">SIMULATION STATUS</div><h3>Material intelligence, in motion.</h3><p>Move from atomic structure to measurable electrical behaviour. Explore the lattice, then open a workspace to tune temperature, doping and illumination.</p><div class="focus-rule"></div><div class="focus-stat"><span>05</span><small>SEMICONDUCTOR MATERIALS</small></div><div class="focus-stat"><span>08</span><small>INTERACTIVE WORKSPACES</small></div><div class="focus-stat"><span>3D</span><small>ROTATE · ZOOM · INSPECT</small></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="panel dashboard-note"><div class="section-kicker">QUICK START</div><b>01 / Choose a material</b><p>Start in Material Explorer.</p><b>02 / Set experiment conditions</b><p>Use Simulation Lab to calculate the response.</p><b>03 / Inspect the physics</b><p>Open Energy Band Studio for band edges and carrier motion.</p></div>', unsafe_allow_html=True)
    st.write("")
    left,right=st.columns([1.25,1])
    with left:
        st.markdown('<div class="panel"><div class="section-kicker">LAB OVERVIEW</div><h3>From material to measurable behaviour</h3><p style="color:#9bb0c8">Change temperature, doping and illumination to explore how semiconductor properties respond. Every simulation result is calculated from the selected material parameters.</p></div>',unsafe_allow_html=True)
        st.markdown("#### Explore the workspace")
        st.markdown("- **Material Explorer** — compare physical and electrical properties.\n- **Simulation Lab** — calculate bandgap, carrier density and conductivity.\n- **3D Crystal Model** — rotate and inspect a schematic atomic lattice.\n- **Analytics** — explore temperature and doping response curves.\n- **Material Optimizer** — compare materials for device applications.")
    with right:
        st.markdown("#### Material quick view")
        for key,m in MATERIALS.items():
            st.markdown(f'<div class="panel" style="padding:11px 15px;margin-bottom:9px"><span style="color:#6edcf5;font-weight:800">{key}</span> &nbsp; <b>{m["name"]}</b><span style="float:right;color:#9bb0c8;font:11px DM Mono">{m["Eg0"]:.2f} eV</span><div style="font-size:11px;color:#8098b3">{m["crystal"]} · {m["type"]}</div></div>',unsafe_allow_html=True)

elif page=="Material Explorer":
    section("Material explorer","Select a semiconductor to inspect its physical properties and common applications.")
    chosen=st.selectbox("SELECT MATERIAL",list(MATERIALS),format_func=lambda k:f'{MATERIALS[k]["name"]}  ·  {k}')
    m=MATERIALS[chosen]
    st.markdown(f'<div class="panel"><div class="section-kicker">{m["type"]} / {m["crystal"]}</div><h1 style="font-size:38px;margin:0">{m["name"]} <span style="color:#61d9f5">{m["formula"]}</span></h1><p style="color:#91a9c4">Semiconductor material profile</p></div>',unsafe_allow_html=True)
    st.write("")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Bandgap at 0 K",f'{m["Eg0"]:.2f} eV')
    c2.metric("Electron mobility",f'{m["mu_n"]:,} cm²/V·s')
    c3.metric("Hole mobility",f'{m["mu_p"]:,} cm²/V·s')
    c4.metric("Electron affinity",f'{m["affinity"]:.2f} eV')
    c5,c6,c7,c8=st.columns(4)
    c5.metric("Density",f'{m["density"]:.2f} g/cm³')
    c6.metric("Effective Nc",f'{m["Nc"]:.2e}')
    c7.metric("Effective Nv",f'{m["Nv"]:.2e}')
    c8.metric("Crystal structure",m["crystal"])
    st.markdown("#### Typical applications")
    st.write("  ·  ".join(m["applications"]))
    st.plotly_chart(crystal_figure(chosen),use_container_width=True,config={"displaylogo":False,"scrollZoom":True})

elif page=="Simulation Lab":
    section("Simulation lab","Adjust the experimental conditions and observe calculated semiconductor responses.")
    with st.container(border=True):
        col1,col2=st.columns([1,1.2])
        with col1:
            material=st.selectbox("SEMICONDUCTOR",list(MATERIALS),format_func=lambda k:f'{MATERIALS[k]["name"]} ({k})',key="lab_material")
            temp=st.slider("Temperature (°C)",-20,150,25,1)
            doping=st.slider("Doping concentration · log₁₀ cm⁻³",13.0,19.0,15.0,.1)
            light=st.slider("Relative illumination",0.0,100.0,0.0,1.0)
            voltage=st.slider("Voltage (V)",0.0,5.0,.5,.1)
            st.caption("Voltage is displayed for experimental context; the original conductivity equation does not use voltage.")
        with col2:
            m=MATERIALS[material]; eg=bandgap(material,temp); ni=intrinsic_carrier(material,temp); cond=conductivity(material,temp,doping,light)
            st.markdown("#### Computed output")
            k1,k2=st.columns(2)
            k1.metric("Bandgap · Eg",f"{eg:.4f} eV")
            k2.metric("Intrinsic carriers · ni",f"{ni:.3e} cm⁻³")
            k3,k4=st.columns(2)
            k3.metric("Conductivity · σ",f'{cond["sigma"]:.3e} S/cm')
            k4.metric("Carrier regime",cond["type"])
            st.markdown(f'<div class="panel"><div class="metric-label">CHARGE CARRIER DENSITY</div><div style="display:flex;justify-content:space-between;margin-top:12px"><span style="color:#62d9f5">Electrons (n)</span><b>{cond["n"]:.3e} cm⁻³</b></div><div style="height:7px;border-radius:8px;background:linear-gradient(90deg,#53d5f2 0%,#53d5f2 65%,#293a50 65%);margin:9px 0 13px"></div><div style="display:flex;justify-content:space-between"><span style="color:#b69aff">Holes (p)</span><b>{cond["p"]:.3e} cm⁻³</b></div></div>',unsafe_allow_html=True)
    result={"material":material,"name":MATERIALS[material]["name"],"formula":MATERIALS[material]["formula"],"temperature":temp,"doping":doping,"light":light,"voltage":voltage,"Eg":eg,"ni":ni,**cond}
    st.session_state["last_result"]=result
    st.markdown("#### Bandgap response at selected temperature")
    t_range=list(range(-20,151,5))
    fig=go.Figure(go.Scatter(x=t_range,y=[bandgap(material,t) for t in t_range],mode="lines",name="Bandgap",
        line=dict(color="#5bdcf5",width=3),fill="tozeroy",fillcolor="rgba(76,199,235,.10)"))
    fig.add_vline(x=temp,line_dash="dot",line_color="#b49aff",annotation_text="Selected temperature")
    fig.update_layout(title="Varshni bandgap model",xaxis_title="Temperature (°C)",yaxis_title="Bandgap (eV)")
    st.plotly_chart(chart_layout(fig),use_container_width=True,config={"displaylogo":False})

elif page=="3D Crystal Model":
    section("3D crystal laboratory","Explore an interactive schematic unit cell. Drag to rotate, scroll to zoom and hover over atoms.")
    material=st.selectbox("SELECT MATERIAL",list(MATERIALS),format_func=lambda k:f'{MATERIALS[k]["name"]} · {MATERIALS[k]["crystal"]}',key="crystal_material")
    m=MATERIALS[material]
    st.markdown(f'<div class="panel"><div class="section-kicker">INTERACTIVE ATOMIC LATTICE</div><h2 style="margin:0">{m["name"]} <span style="color:#62d9f5">{m["formula"]}</span></h2><p style="color:#91a9c4;margin:3px 0">Structure family: {m["crystal"]} · Two-species schematic view</p></div>',unsafe_allow_html=True)
    st.plotly_chart(crystal_figure(material),use_container_width=True,config={"displaylogo":False,"scrollZoom":True,"responsive":True})
    a,b=st.columns(2)
    with a: metric_card("Crystal family",m["crystal"],"MATERIAL DATABASE VALUE")
    with b: metric_card("Lattice view","INTERACTIVE 3D","ROTATE · PAN · ZOOM")
    st.info("The 3D lattice is an illustrative two-species teaching model, not an exact crystallographic unit cell or bond-length model. Use a crystallography dataset for atomically precise structures.")


elif page=="Energy Band Studio":
    section("Energy band studio","Explore the bandgap, Fermi-level position and conceptual carrier motion as experimental conditions change.")
    left,right=st.columns([0.78,1.22],gap="large")
    with left:
        material=st.selectbox("MATERIAL",list(MATERIALS),format_func=lambda k:f'{MATERIALS[k]["name"]} · {k}',key="band_material")
        temp=st.slider("TEMPERATURE (°C)",-20,150,25,1,key="band_temp")
        doping=st.slider("DOPING · log₁₀ cm⁻³",13.0,19.0,15.0,.1,key="band_doping")
        light=st.slider("ILLUMINATION",0.0,100.0,20.0,1.0,key="band_light")
        eg=bandgap(material,temp)
        ni=intrinsic_carrier(material,temp)
        st.metric("Calculated bandgap",f"{eg:.4f} eV")
        st.metric("Intrinsic carrier concentration",f"{ni:.3e} cm⁻³")
        st.caption("Band edges use the selected material's Varshni bandgap. The Fermi-level offset and carrier animation are conceptual teaching visuals, not a self-consistent quantum or drift-diffusion solution.")
    with right:
        st.plotly_chart(energy_band_figure(material,temp,doping),use_container_width=True,config={"displaylogo":False,"responsive":True})
    st.markdown("#### Animated charge transport")
    st.plotly_chart(carrier_motion_figure(material,temp,doping,light),use_container_width=True,
                    config={"displaylogo":False,"responsive":True})
    st.caption("Use the Play control to animate electron and hole motion through the schematic lattice. Temperature changes the calculated bandgap; doping and illumination adjust the illustrative carrier motion.")

elif page=="Analytics":
    section("Analytics studio","Interactive response curves for temperature, doping and material comparison.")
    mat=st.selectbox("FOCUS MATERIAL",list(MATERIALS),format_func=lambda k:MATERIALS[k]["name"],key="analytics_material")
    temps=list(range(-20,151,5))
    fig=go.Figure()
    for key in MATERIALS:
        vals=[conductivity(key,t,15)["sigma"] for t in temps]
        fig.add_trace(go.Scatter(x=temps,y=vals,mode="lines",name=key,line=dict(width=2.5 if key==mat else 1.3)))
    fig.update_layout(title="Conductivity vs temperature · all materials",xaxis_title="Temperature (°C)",yaxis_title="Conductivity (S/cm)",yaxis_type="log",legend_title="Material")
    st.plotly_chart(chart_layout(fig,420),use_container_width=True,config={"displaylogo":False})
    dops=[13+i*.25 for i in range(25)]
    fig2=go.Figure()
    for key in MATERIALS:
        vals=[conductivity(key,25,d)["n"] for d in dops]
        fig2.add_trace(go.Scatter(x=dops,y=vals,mode="lines",name=key,line=dict(width=2.5 if key==mat else 1.3)))
    fig2.update_layout(title="Electron concentration vs doping",xaxis_title="Doping · log₁₀ cm⁻³",yaxis_title="Electron concentration (cm⁻³)",yaxis_type="log")
    st.plotly_chart(chart_layout(fig2,420),use_container_width=True,config={"displaylogo":False})
    egfig=go.Figure()
    for key in MATERIALS:
        egfig.add_trace(go.Scatter(x=temps,y=[bandgap(key,t) for t in temps],mode="lines",name=key))
    egfig.update_layout(title="Bandgap vs temperature · Varshni model",xaxis_title="Temperature (°C)",yaxis_title="Bandgap (eV)")
    st.plotly_chart(chart_layout(egfig,380),use_container_width=True,config={"displaylogo":False})

elif page=="Material Optimizer":
    section("Material optimizer","Compare a heuristic material ranking for a target semiconductor application.")
    application=st.selectbox("TARGET APPLICATION",["Solar Cells","LEDs","Photodetectors","Power Electronics","High-Frequency Devices"])
    ranking=optimization_scores(application)
    fig=go.Figure(go.Bar(x=ranking["Suitability (%)"],y=ranking["Material"],orientation="h",
        marker=dict(color=ranking["Suitability (%)"],colorscale=[[0,"#435c80"],[1,"#57d8f4"]],line=dict(width=0)),
        text=ranking["Suitability (%)"].astype(str)+"%",textposition="outside"))
    fig.update_layout(title=f"Relative material score · {application}",xaxis_title="Heuristic score (%)",yaxis_title="",yaxis=dict(autorange="reversed"),xaxis=dict(range=[0,115]))
    st.plotly_chart(chart_layout(fig,380),use_container_width=True,config={"displaylogo":False})
    st.dataframe(ranking,hide_index=True,use_container_width=True)
    st.caption("Scores are heuristic comparisons based on the original platform's weighting approach. They are not experimentally validated device-performance predictions.")

elif page=="Lab Report":
    section("Experiment report","Generate a downloadable PDF from your latest simulation.")
    last=st.session_state.get("last_result")
    if last:
        st.markdown(f'**Latest run:** {last["name"]} · {last["temperature"]} °C · {last["type"]}')
        student=st.text_input("Student name")
        experiment=st.text_input("Experiment title",value="Semiconductor Bandgap and Conductivity Simulation")
        notes=st.text_area("Observations / notes")
        pdf=make_pdf(last,student,experiment,notes)
        if pdf: st.download_button("Download experiment report · PDF",pdf,file_name="SemiSim_Experiment_Report.pdf",mime="application/pdf")
        else: st.warning("Install reportlab to enable PDF export.")
    else:
        st.info("Run a simulation in the Simulation Lab first. Your latest result will appear here.")
    st.markdown("#### Report preview")
    if last: st.json({k:last[k] for k in ["formula","temperature","doping","Eg","ni","sigma","type"]})

st.markdown('<div style="margin-top:38px;padding:16px 0;border-top:1px solid rgba(139,174,215,.15);display:flex;justify-content:space-between;color:#7087a2;font:10px DM Mono;letter-spacing:1px"><span>SEMISIM / SEMICONDUCTOR DIGITAL LAB</span><span>PYTHON · STREAMLIT · PLOTLY</span></div>',unsafe_allow_html=True)
