#!/usr/bin/env python3
# ruff: noqa: E501, RUF001
"""Build the self-contained interactive BDG2 data guide.

Usage:
    uv run python scripts/build_bdg2_data_guide.py --run-id RUN_ID
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import mlflow
import pandas as pd

from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "bdg2"
OUTPUT = ROOT / "reports" / "bdg2_data_guide.html"

METADATA_FIELDS = [
    ("building_id", "string", "—", "Unique anonymized BDG2 building identifier."),
    (
        "site_id",
        "string",
        "—",
        "Anonymized site identifier shared by co-located buildings.",
    ),
    (
        "building_id_kaggle",
        "nullable integer",
        "—",
        "Building number used in the ASHRAE Great Energy Predictor III release, when available.",
    ),
    (
        "site_id_kaggle",
        "nullable integer",
        "—",
        "Site number used in the ASHRAE Kaggle release, when available.",
    ),
    (
        "primaryspaceusage",
        "category",
        "—",
        "Broad building use, such as Education, Office, or Lodging/residential.",
    ),
    (
        "sub_primaryspaceusage",
        "category",
        "—",
        "More specific use within the primary category.",
    ),
    ("sqm", "float", "m²", "Gross building floor area in square metres."),
    ("sqft", "float", "ft²", "Gross building floor area in square feet."),
    ("lat", "float", "decimal degrees", "Approximate site latitude."),
    ("lng", "float", "decimal degrees", "Approximate site longitude."),
    (
        "timezone",
        "string",
        "IANA timezone",
        "Site timezone used to interpret local-clock timestamps.",
    ),
    (
        "electricity",
        "category / nullable",
        "availability flag",
        "Indicates whether an electricity meter is available.",
    ),
    (
        "hotwater",
        "category / nullable",
        "availability flag",
        "Indicates whether a hot-water meter is available.",
    ),
    (
        "chilledwater",
        "category / nullable",
        "availability flag",
        "Indicates whether a chilled-water meter is available.",
    ),
    (
        "steam",
        "category / nullable",
        "availability flag",
        "Indicates whether a steam meter is available.",
    ),
    (
        "water",
        "category / nullable",
        "availability flag",
        "Indicates whether a water meter is available.",
    ),
    (
        "irrigation",
        "category / nullable",
        "availability flag",
        "Indicates whether an irrigation meter is available.",
    ),
    (
        "solar",
        "category / nullable",
        "availability flag",
        "Indicates whether a solar meter is available.",
    ),
    (
        "gas",
        "category / nullable",
        "availability flag",
        "Indicates whether a gas meter is available.",
    ),
    (
        "industry",
        "category / nullable",
        "—",
        "Organization's broad industry classification.",
    ),
    (
        "subindustry",
        "category / nullable",
        "—",
        "More specific industry classification.",
    ),
    (
        "heatingtype",
        "category / nullable",
        "—",
        "Reported principal building heating system or fuel.",
    ),
    ("yearbuilt", "nullable integer", "year", "Year the building was constructed."),
    ("date_opened", "date / nullable", "date", "Reported date the building opened."),
    ("numberoffloors", "nullable integer", "floors", "Reported number of floors."),
    ("occupants", "nullable integer", "people", "Reported regular occupant count."),
    (
        "energystarscore",
        "float / nullable",
        "0–100 score",
        "ENERGY STAR performance score, when reported.",
    ),
    (
        "eui",
        "float / nullable",
        "dataset-reported EUI",
        "Energy-use intensity reported by the contributor.",
    ),
    (
        "site_eui",
        "float / nullable",
        "dataset-reported EUI",
        "Site energy-use intensity reported by the contributor.",
    ),
    (
        "source_eui",
        "float / nullable",
        "dataset-reported EUI",
        "Source energy-use intensity reported by the contributor.",
    ),
    ("leed_level", "category / nullable", "—", "Reported LEED certification level."),
    (
        "rating",
        "category / nullable",
        "—",
        "Other reported building rating or certification.",
    ),
]

WEATHER_FIELDS = [
    (
        "timestamp",
        "datetime",
        "local hourly timestamp",
        "Start of the hourly weather observation.",
    ),
    (
        "site_id",
        "string",
        "—",
        "Site identifier used to join weather to building metadata.",
    ),
    ("airTemperature", "float / nullable", "°C", "Outdoor dry-bulb air temperature."),
    (
        "cloudCoverage",
        "float / nullable",
        "oktas (0–8)",
        "Fraction of sky covered by cloud.",
    ),
    (
        "dewTemperature",
        "float / nullable",
        "°C",
        "Dew-point temperature, a measure of atmospheric moisture.",
    ),
    (
        "precipDepth1HR",
        "float / nullable",
        "mm",
        "Precipitation depth accumulated over one hour.",
    ),
    (
        "precipDepth6HR",
        "float / nullable",
        "mm",
        "Precipitation depth accumulated over six hours.",
    ),
    (
        "seaLvlPressure",
        "float / nullable",
        "millibars",
        "Atmospheric pressure adjusted to sea level.",
    ),
    (
        "windDirection",
        "float / nullable",
        "degrees",
        "Direction the wind comes from, clockwise from north.",
    ),
    ("windSpeed", "float / nullable", "m/s", "Wind speed."),
]


def field(name: str, dtype: str, unit: str, meaning: str, group: str) -> dict[str, str]:
    return {
        "name": name,
        "dtype": dtype,
        "unit": unit,
        "meaning": meaning,
        "group": group,
    }


def build_payload() -> dict[str, object]:
    electricity_path = DATA_DIR / "electricity_cleaned.csv"
    metadata_path = DATA_DIR / "metadata.csv"
    weather_path = DATA_DIR / "weather.csv"
    for path in (electricity_path, metadata_path, weather_path):
        if not path.exists():
            raise FileNotFoundError(f"Missing required input: {path}")

    electricity_columns = pd.read_csv(electricity_path, nrows=0).columns.tolist()
    sample = pd.read_csv(electricity_path, nrows=72, parse_dates=["timestamp"])
    candidates = [
        column
        for column in electricity_columns[1:]
        if sample[column].notna().sum() >= 48 and sample[column].nunique() > 1
    ]
    chart_building = candidates[0]
    chart_rows = sample[["timestamp", chart_building]].dropna()

    electricity_fields = [
        field(
            "timestamp",
            "datetime",
            "hourly timestamp",
            "Hour associated with every building reading in the row.",
            "Time",
        )
    ]
    electricity_fields.extend(
        field(
            column,
            "float / nullable",
            "kWh per hour",
            f"Hourly electricity use for building {column}. Missing cells mean no valid reading was supplied for that hour.",
            "Building meter",
        )
        for column in electricity_columns[1:]
    )

    metadata_columns = pd.read_csv(metadata_path, nrows=0).columns.tolist()
    weather_columns = pd.read_csv(weather_path, nrows=0).columns.tolist()
    if metadata_columns != [item[0] for item in METADATA_FIELDS]:
        raise ValueError("metadata.csv columns do not match the documented schema")
    if weather_columns != [item[0] for item in WEATHER_FIELDS]:
        raise ValueError("weather.csv columns do not match the documented schema")
    metadata_fields = [field(*item, "Metadata") for item in METADATA_FIELDS]
    weather_fields = [field(*item, "Weather") for item in WEATHER_FIELDS]

    return {
        "electricity": {
            "rows": 17_544,
            "columns": len(electricity_columns),
            "fields": electricity_fields,
            "chart": {
                "building": chart_building,
                "timestamps": chart_rows["timestamp"]
                .dt.strftime("%Y-%m-%d %H:%M")
                .tolist(),
                "values": chart_rows[chart_building].round(4).tolist(),
            },
        },
        "metadata": {
            "rows": 1_636,
            "columns": len(metadata_columns),
            "fields": metadata_fields,
        },
        "weather": {
            "rows": 331_166,
            "columns": len(weather_columns),
            "fields": weather_fields,
        },
    }


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BDG2 Data Guide · Peak-Aware DR Baselines</title>
<style>
:root{--ink:#17231d;--muted:#5e6f65;--paper:#f5f2e9;--card:#fffdf7;--line:#d8d5c9;--green:#146b4a;--lime:#c8e36a;--amber:#e3a23b;--blue:#477a8b;--shadow:0 12px 40px rgba(34,53,43,.09)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
button,input{font:inherit}.shell{max-width:1180px;margin:auto;padding:0 24px}.hero{padding:72px 0 42px;background:linear-gradient(135deg,#102d22 0%,#175b43 62%,#24795a 100%);color:white;overflow:hidden;position:relative}.hero:after{content:"";position:absolute;width:420px;height:420px;border:1px solid rgba(255,255,255,.16);border-radius:50%;right:-120px;top:-210px;box-shadow:0 0 0 70px rgba(255,255,255,.035),0 0 0 140px rgba(255,255,255,.025)}.eyebrow{letter-spacing:.13em;text-transform:uppercase;font-size:.75rem;font-weight:800;color:var(--lime)}h1{font-size:clamp(2.4rem,6vw,5.2rem);line-height:.96;letter-spacing:-.055em;max-width:760px;margin:12px 0 22px}.lede{font-size:1.13rem;max-width:760px;color:#e5eee8}.badges{display:flex;flex-wrap:wrap;gap:10px;margin-top:30px}.badge{background:rgba(255,255,255,.11);border:1px solid rgba(255,255,255,.2);padding:8px 12px;border-radius:999px;font-size:.88rem}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:-22px;position:relative;z-index:2}.stat{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;box-shadow:var(--shadow)}.stat b{display:block;font-size:1.8rem;letter-spacing:-.04em}.stat span{color:var(--muted);font-size:.87rem}main{padding:55px 0 90px}.section{margin:0 0 64px;opacity:0;transform:translateY(18px);transition:.65s ease}.section.visible{opacity:1;transform:none}.section-head{display:flex;justify-content:space-between;align-items:end;gap:24px;margin-bottom:20px}.section h2{font-size:clamp(1.7rem,3vw,2.5rem);letter-spacing:-.04em;margin:0}.section-head p{max-width:620px;color:var(--muted);margin:0}.split{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:18px;overflow:hidden;background:var(--card)}.split>div{padding:26px}.split>div+div{border-left:1px solid var(--line)}.year{font-weight:850;font-size:2rem}.dev{border-top:5px solid var(--green)}.test{border-top:5px solid var(--amber)}.note{padding:14px 16px;border-left:4px solid var(--amber);background:#fff8e9;border-radius:3px 10px 10px 3px;color:#665126;margin-top:16px}.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px}.tab{border:1px solid var(--line);background:var(--card);padding:10px 16px;border-radius:999px;cursor:pointer;color:var(--muted);transition:.2s}.tab:hover,.tab.active{background:var(--green);border-color:var(--green);color:white;transform:translateY(-1px)}.panel{display:none;animation:enter .35s ease}.panel.active{display:block}@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}.file-card{background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);overflow:hidden}.file-top{padding:24px 26px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:20px;align-items:start}.file-top h3{margin:0 0 7px;font-size:1.35rem}.file-top p{margin:0;color:var(--muted)}.pill{white-space:nowrap;color:var(--green);background:#e8f4ec;padding:7px 10px;border-radius:8px;font-size:.82rem;font-weight:700}.inner{padding:24px 26px}.chart-wrap{height:280px;background:#fbfaf4;border:1px solid var(--line);border-radius:14px;padding:12px;margin-bottom:24px;position:relative}canvas{width:100%;height:100%}.tooltip{position:fixed;pointer-events:none;background:#14251d;color:white;padding:8px 10px;border-radius:8px;font-size:.78rem;opacity:0;transform:translate(10px,-110%);transition:opacity .15s;z-index:9}.tools{display:flex;gap:10px;justify-content:space-between;align-items:center;margin:15px 0}.search{width:min(440px,100%);border:1px solid var(--line);background:white;border-radius:10px;padding:10px 12px}.count{font-size:.85rem;color:var(--muted)}.dictionary{border:1px solid var(--line);border-radius:12px;overflow:hidden}.row{display:grid;grid-template-columns:minmax(180px,1.25fr) minmax(120px,.8fr) minmax(110px,.65fr) minmax(260px,2fr);border-top:1px solid var(--line);background:white}.row:first-child{border-top:0}.row>div{padding:11px 13px;min-width:0}.row.header{font-size:.75rem;text-transform:uppercase;letter-spacing:.08em;font-weight:800;background:#eef0e9;color:var(--muted)}.name{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.84rem;overflow-wrap:anywhere;color:#174e3a}.unit,.dtype{font-size:.86rem;color:var(--muted)}.meaning{font-size:.9rem}.show-more{display:block;margin:16px auto 0;border:0;background:var(--ink);color:white;padding:9px 16px;border-radius:9px;cursor:pointer}.details{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.detail{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px}.detail h3{font-size:1rem;margin:0 0 6px}.detail p{font-size:.9rem;color:var(--muted);margin:0}.footer{border-top:1px solid var(--line);padding:28px 0 50px;color:var(--muted);font-size:.86rem}.noscript{margin:20px;padding:15px;background:#fee;border:1px solid #d88}
@media(max-width:800px){.stats{grid-template-columns:1fr 1fr}.split,.details{grid-template-columns:1fr}.split>div+div{border-left:0;border-top:1px solid var(--line)}.row{grid-template-columns:1fr 1fr}.row.header{display:none}.meaning{grid-column:1/-1}.file-top{display:block}.pill{display:inline-block;margin-top:12px}}@media(max-width:480px){.stats{grid-template-columns:1fr}.hero{padding-top:52px}.shell{padding:0 16px}}
</style>
</head>
<body>
<header class="hero"><div class="shell">
  <div class="eyebrow">Peak-Aware Demand-Response Baselines</div>
  <h1>Building Data Genome 2, decoded.</h1>
  <p class="lede">A field guide to the cleaned electricity, building metadata, and site weather used in this research—what every column means, how the files connect, and which years may be used.</p>
  <div class="badges"><span class="badge">BDG2 v1.0</span><span class="badge">Hourly · 2016–2017</span><span class="badge">Non-residential buildings</span><span class="badge">Offline and self-contained</span></div>
</div></header>
<div class="shell stats">
  <div class="stat"><b>1,636</b><span>buildings in metadata</span></div>
  <div class="stat"><b>1,578</b><span>electricity meter columns</span></div>
  <div class="stat"><b>19</b><span>sites with local weather</span></div>
  <div class="stat"><b>17,544</b><span>hourly timestamps</span></div>
</div>
<main class="shell">
  <section class="section"><div class="section-head"><div><div class="eyebrow" style="color:var(--green)">Project context</div><h2>Why this dataset is here</h2></div><p>A demand-response baseline estimates how much electricity a building would have used without a curtailment event. A peak-aware baseline aims to avoid systematically estimating too low on unusually high-load days, while using only information available before the event.</p></div>
    <div class="split"><div class="dev"><div class="year">2016 · Development</div><p>Used for data quality work, method development, tuning, and blocked temporal validation. Candidate historical days must precede the event being predicted.</p></div><div class="test"><div class="year">2017 · Untouched test</div><p>Reserved for one final evaluation only after the protocol and model choices are frozen. No 2017 performance metric may be inspected early.</p></div></div>
    <div class="note"><strong>Leakage rule:</strong> event-window electricity is an evaluation target, never a model input. Observed event-window weather is excluded from the primary leakage-strict track.</div>
  </section>

  <section class="section"><div class="section-head"><div><div class="eyebrow" style="color:var(--green)">Data dictionary</div><h2>Three files, one connected view</h2></div><p>Choose a file, inspect its shape, search every field, and hover over the sample load curve. The browser does not load the large raw CSVs.</p></div>
    <div class="tabs" role="tablist"><button class="tab active" data-tab="electricity">Electricity</button><button class="tab" data-tab="metadata">Metadata</button><button class="tab" data-tab="weather">Weather</button></div>
    <div id="electricity" class="panel active"></div><div id="metadata" class="panel"></div><div id="weather" class="panel"></div>
  </section>

  <section class="section"><div class="section-head"><div><div class="eyebrow" style="color:var(--green)">How the pieces join</div><h2>From meter to context</h2></div></div>
    <div class="details"><div class="detail"><h3>Electricity ↔ metadata</h3><p>Each electricity column name is a <code>building_id</code> in metadata. This supplies site, use type, floor area, timezone, and other building context.</p></div><div class="detail"><h3>Metadata ↔ weather</h3><p><code>site_id</code> links each building to its site's hourly weather. Timezone comes from metadata and must be applied explicitly.</p></div><div class="detail"><h3>Time alignment</h3><p><code>timestamp</code> aligns electricity and weather by hour. Daylight-saving transitions require a documented site-local policy.</p></div></div>
  </section>

  <section class="section"><div class="section-head"><div><div class="eyebrow" style="color:var(--green)">Interpret carefully</div><h2>Important limits</h2></div></div>
    <div class="details"><div class="detail"><h3>Missing does not mean zero</h3><p>Blank meter or weather cells are unavailable observations. Treating them as zero would invent measurements.</p></div><div class="detail"><h3>Observed weather is not a forecast</h3><p>BDG2 weather describes what occurred. It does not prove that the same information was available at prediction time.</p></div><div class="detail"><h3>Metadata coverage varies</h3><p>Many optional metadata fields are sparse. Eligibility rules must be fixed before comparing model outcomes.</p></div></div>
  </section>
</main>
<footer class="footer"><div class="shell">BDG2 v1.0 · DOI 10.5281/zenodo.3887306 · CC BY 4.0. Generated from the project’s cleaned local inputs. No external scripts, fonts, or network requests.</div></footer>
<div id="tooltip" class="tooltip"></div><noscript><div class="noscript">JavaScript is required for tabs, search, and the sample chart.</div></noscript>
<script>
const DATA=__DATA__;
const descriptions={
 electricity:["electricity_cleaned.csv","One row per hour. The first column is time; every other column is one building's electricity use.","Hourly kWh"],
 metadata:["metadata.csv","One row per building, with identifiers, use, geometry, location, meter availability, and optional ratings.","Building attributes"],
 weather:["weather.csv","One row per site and hour, containing outdoor conditions used as contextual variables.","Site-hour observations"]
};
let limits={electricity:80,metadata:100,weather:100};
function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function renderPanel(key,query=""){
 const d=DATA[key], info=descriptions[key], q=query.toLowerCase();
 const filtered=d.fields.filter(f=>Object.values(f).join(" ").toLowerCase().includes(q));
 const shown=filtered.slice(0,limits[key]);
 const chart=key==="electricity"?`<div><h4>Sample 2016 load curve · <code>${esc(d.chart.building)}</code></h4><div class="chart-wrap"><canvas id="loadChart" aria-label="Sample hourly electricity load curve"></canvas></div></div>`:"";
 const rows=shown.map(f=>`<div class="row"><div class="name">${esc(f.name)}</div><div class="dtype">${esc(f.dtype)}</div><div class="unit">${esc(f.unit)}</div><div class="meaning">${esc(f.meaning)}</div></div>`).join("");
 const more=shown.length<filtered.length?`<button class="show-more" data-more="${key}">Show more fields</button>`:"";
 document.getElementById(key).innerHTML=`<article class="file-card"><div class="file-top"><div><h3>${info[0]}</h3><p>${info[1]}</p></div><span class="pill">${d.rows.toLocaleString()} rows · ${d.columns.toLocaleString()} columns</span></div><div class="inner">${chart}<div class="tools"><input class="search" data-search="${key}" value="${esc(query)}" placeholder="Search column names, units, or meanings…" aria-label="Search ${key} fields"><span class="count">${filtered.length.toLocaleString()} fields</span></div><div class="dictionary"><div class="row header"><div>Column</div><div>Data type</div><div>Unit</div><div>Plain-language meaning</div></div>${rows}</div>${more}</div></article>`;
 if(key==="electricity") requestAnimationFrame(drawChart);
}
function drawChart(){
 const canvas=document.getElementById("loadChart");if(!canvas)return;
 const box=canvas.getBoundingClientRect(),ratio=window.devicePixelRatio||1;canvas.width=box.width*ratio;canvas.height=box.height*ratio;
 const c=canvas.getContext("2d");c.scale(ratio,ratio);const w=box.width,h=box.height,p={l:46,r:18,t:18,b:34},vals=DATA.electricity.chart.values;
 const min=Math.min(...vals),max=Math.max(...vals),x=i=>p.l+i*(w-p.l-p.r)/(vals.length-1),y=v=>p.t+(max-v)*(h-p.t-p.b)/(max-min||1);
 c.strokeStyle="#d8d5c9";c.lineWidth=1;for(let i=0;i<4;i++){let yy=p.t+i*(h-p.t-p.b)/3;c.beginPath();c.moveTo(p.l,yy);c.lineTo(w-p.r,yy);c.stroke()}
 c.fillStyle="#68776e";c.font="11px system-ui";c.fillText(max.toFixed(1)+" kWh",3,p.t+4);c.fillText(min.toFixed(1)+" kWh",3,h-p.b+4);c.fillText(DATA.electricity.chart.timestamps[0],p.l,h-9);c.textAlign="right";c.fillText(DATA.electricity.chart.timestamps.at(-1),w-p.r,h-9);c.textAlign="left";
 c.strokeStyle="#146b4a";c.lineWidth=2.5;c.lineJoin="round";c.beginPath();vals.forEach((v,i)=>i?c.lineTo(x(i),y(v)):c.moveTo(x(i),y(v)));c.stroke();
 canvas.onmousemove=e=>{const r=canvas.getBoundingClientRect(),i=Math.max(0,Math.min(vals.length-1,Math.round((e.clientX-r.left-p.l)*(vals.length-1)/(w-p.l-p.r))));const tip=document.getElementById("tooltip");tip.textContent=`${DATA.electricity.chart.timestamps[i]} · ${vals[i]} kWh`;tip.style.left=e.clientX+"px";tip.style.top=e.clientY+"px";tip.style.opacity=1};
 canvas.onmouseleave=()=>document.getElementById("tooltip").style.opacity=0;
}
["electricity","metadata","weather"].forEach(k=>renderPanel(k));
document.addEventListener("click",e=>{if(e.target.matches(".tab")){document.querySelectorAll(".tab,.panel").forEach(x=>x.classList.remove("active"));e.target.classList.add("active");document.getElementById(e.target.dataset.tab).classList.add("active");if(e.target.dataset.tab==="electricity")drawChart()}if(e.target.matches("[data-more]")){const k=e.target.dataset.more;limits[k]+=200;renderPanel(k,document.querySelector(`[data-search="${k}"]`)?.value||"")}});
document.addEventListener("input",e=>{if(e.target.matches("[data-search]")){const k=e.target.dataset.search;renderPanel(k,e.target.value);const input=document.querySelector(`[data-search="${k}"]`);input.focus();input.setSelectionRange(input.value.length,input.value.length)}});
const observer=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting&&e.target.classList.add("visible")),{threshold:.08});document.querySelectorAll(".section").forEach(s=>observer.observe(s));window.addEventListener("resize",()=>document.getElementById("electricity").classList.contains("active")&&drawChart());
</script>
</body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    params = {
        "dataset": "BDG2 v1.0",
        "data_split": "2016-development-only-chart",
        "electricity_sample_hours": 72,
        "output_format": "self-contained HTML",
        "external_dependencies": False,
    }
    tags = {
        "protocol_status": "draft",
        "data_split": "2016-development",
        "artifact_type": "data-guide",
    }
    with tracked_run(run_name=args.run_id, params=params, tags=tags) as run:
        payload = build_payload()
        html = HTML_TEMPLATE.replace(
            "__DATA__", json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        )
        OUTPUT.write_text(html, encoding="utf-8")
        mlflow.log_metrics(
            {
                "electricity_buildings_documented": len(
                    payload["electricity"]["fields"]  # type: ignore[index]
                )
                - 1,
                "metadata_fields_documented": len(
                    payload["metadata"]["fields"]  # type: ignore[index]
                ),
                "weather_fields_documented": len(
                    payload["weather"]["fields"]  # type: ignore[index]
                ),
            }
        )
        mlflow.log_artifact(OUTPUT)
        print(f"MLflow run ID: {run.info.run_id}")
        print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
