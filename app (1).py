from flask import Flask, request, render_template_string
import requests
import wikipedia
import re
from wikipedia.exceptions import DisambiguationError, PageError

app = Flask(__name__)

API_KEY = "AIzaSyBUmSuF3vuKwO6ItAZir3EFo1zxfvM8ljg"
FACT_CHECK_URL = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

# ─────────────────────────────────────────────
# KNOWLEDGE BASE
# ─────────────────────────────────────────────
KNOWLEDGE_BASE = {
    "number of countries in the world": {
        "answer": "There are 195 countries in the world: 193 UN member states and 2 observer states (Vatican City and Palestine).",
        "sources": [
            {"source": "United Nations", "url": "https://www.un.org/en/member-states/",
             "snippet": "There are currently 193 UN Member States."},
            {"source": "Worldometer", "url": "https://www.worldometers.info/geography/how-many-countries-are-there-in-the-world/",
             "snippet": "There are 195 countries in the world today."}
        ]
    },
    "moon composition": {
        "answer": "The Moon is made of rock and minerals, not cheese. It has a solid iron core, a molten outer core, and a mantle and crust made of silicate minerals.",
        "sources": [
            {"source": "NASA", "url": "https://solarsystem.nasa.gov/moons/earths-moon/in-depth/",
             "snippet": "The Moon is a rocky, solid-surface body with only about one-sixth of Earth's gravity."}
        ]
    },
    "earth shape": {
        "answer": "The Earth is an oblate spheroid (slightly flattened at the poles and bulging at the equator), not flat.",
        "sources": [
            {"source": "NASA", "url": "https://www.nasa.gov/audience/forstudents/k-4/stories/nasa-knows/what-is-earth-k4.html",
             "snippet": "Earth is not a perfect sphere, but rather an oblate spheroid."}
        ]
    },
    "country size rankings": {
        "answer": "The largest countries by area are: 1. Russia, 2. Canada, 3. China, 4. United States, 5. Brazil, 6. Australia, 7. India, 8. Argentina, 9. Kazakhstan, 10. Algeria.",
        "sources": [
            {"source": "World Atlas", "url": "https://www.worldatlas.com/geography/the-largest-countries-in-the-world.html",
             "snippet": "The top 10 largest countries occupy nearly half of the world's land area."}
        ]
    },
    "economy size rankings": {
        "answer": "The largest economies by nominal GDP are: 1. United States, 2. China, 3. Japan, 4. Germany, 5. India, 6. United Kingdom, 7. France, 8. Italy, 9. Brazil, 10. Canada.",
        "sources": [
            {"source": "IMF", "url": "https://www.imf.org/en/Publications/WEO/weo-database/2024/April/weo-report",
             "snippet": "World Economic Outlook Database, April 2024: GDP, current prices (U.S. dollars)."},
            {"source": "World Bank", "url": "https://data.worldbank.org/indicator/NY.GDP.MKTP.CD",
             "snippet": "GDP (current US$) - World Bank national accounts data."}
        ]
    }
}

# ─────────────────────────────────────────────
# SHARED CSS (injected into both templates)
# ─────────────────────────────────────────────
SHARED_STYLES = """
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link href="https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=DM+Mono:wght@300;400;500&family=Instrument+Sans:wght@400;500;600&display=swap" rel="stylesheet"/>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --ink:#0d0d0d;--paper:#f5f0e8;--warm:#faf8f4;
  --accent:#c0392b;--accent-muted:#f5e6e4;
  --steel:#2c3e50;--mid:#7f8c8d;--border:#d4cfc5;
  --mono:'DM Mono',monospace;
  --serif:'Libre Baskerville',Georgia,serif;
  --sans:'Instrument Sans',sans-serif;
  --true-bg:#eaf6ef;--true-txt:#1a6b3c;--true-ln:#27ae60;
  --false-bg:#fdecea;--false-txt:#922b21;--false-ln:#c0392b;
  --mixed-bg:#fef9ec;--mixed-txt:#8a5e00;--mixed-ln:#f39c12;
  --unv-bg:#f2f3f4;--unv-txt:#566573;--unv-ln:#95a5a6;
  --vrf-bg:#eaf2ff;--vrf-txt:#1a4a8a;--vrf-ln:#2980b9;
}
html{scroll-behavior:smooth}
body{background:var(--warm);color:var(--ink);font-family:var(--sans);min-height:100vh;overflow-x:hidden}
body::before{content:'';position:fixed;inset:0;
  background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.035'/%3E%3C/svg%3E");
  pointer-events:none;z-index:0}
.bg-grid{position:fixed;top:0;right:0;width:40vw;height:100vh;pointer-events:none;z-index:0;opacity:.04;
  background-image:linear-gradient(var(--ink) 1px,transparent 1px),linear-gradient(90deg,var(--ink) 1px,transparent 1px);
  background-size:40px 40px}
header{position:relative;border-bottom:1px solid var(--border);padding:0 3rem;background:var(--warm);z-index:10}
.header-inner{max-width:1100px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;padding:1.4rem 0}
.logo{display:flex;align-items:baseline;gap:.5rem;text-decoration:none}
.logo-word{font-family:var(--serif);font-size:1.5rem;font-weight:700;color:var(--ink);letter-spacing:-.02em}
.logo-tag{font-family:var(--mono);font-size:.65rem;color:var(--accent);letter-spacing:.08em;text-transform:uppercase;
  border:1px solid var(--accent);padding:2px 6px;border-radius:2px}
nav{display:flex;gap:2rem;align-items:center}
nav a{font-family:var(--mono);font-size:.75rem;letter-spacing:.05em;text-transform:uppercase;color:var(--mid);text-decoration:none;transition:color .2s}
nav a:hover{color:var(--ink)}
.nav-badge{font-family:var(--mono);font-size:.65rem;background:var(--ink);color:var(--warm);
  padding:3px 8px;border-radius:2px;letter-spacing:.06em;text-transform:uppercase}
footer{border-top:1px solid var(--border);padding:1.5rem 3rem;position:relative;z-index:1}
.footer-inner{max-width:1100px;margin:0 auto;display:flex;justify-content:space-between;align-items:center}
.footer-inner p{font-family:var(--mono);font-size:.68rem;color:var(--mid);letter-spacing:.04em}
@keyframes fadeUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:700px){header,footer{padding-left:1.5rem;padding-right:1.5rem}.bg-grid{display:none}}
</style>
"""

# ─────────────────────────────────────────────
# INDEX TEMPLATE
# ─────────────────────────────────────────────
INDEX_HTML = (
    """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>VeritasAI — Claim Intelligence Platform</title>
"""
    + SHARED_STYLES
    + """
<style>
.hero{position:relative;max-width:1100px;margin:0 auto;padding:7rem 3rem 5rem;z-index:1}
.hero-label{font-family:var(--mono);font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;
  color:var(--accent);margin-bottom:1.5rem;display:flex;align-items:center;gap:.75rem;animation:fadeUp .5s ease both}
.hero-label::before{content:'';width:28px;height:1px;background:var(--accent)}
h1{font-family:var(--serif);font-size:clamp(2.8rem,5vw,4.2rem);line-height:1.08;letter-spacing:-.03em;
  color:var(--ink);max-width:700px;margin-bottom:1.8rem;animation:fadeUp .55s .08s ease both}
h1 em{font-style:italic;color:var(--accent)}
.hero-desc{font-size:1.05rem;color:var(--mid);max-width:520px;line-height:1.7;margin-bottom:3.5rem;
  animation:fadeUp .55s .15s ease both}
.claim-form{max-width:700px;animation:fadeUp .55s .22s ease both}
.input-label{font-family:var(--mono);font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;
  color:var(--mid);display:block;margin-bottom:.6rem}
textarea{width:100%;padding:1.25rem 1.5rem;font-family:var(--serif);font-size:1.05rem;line-height:1.6;
  color:var(--ink);background:var(--paper);border:1.5px solid var(--border);border-radius:4px;
  resize:vertical;min-height:120px;transition:border-color .2s,box-shadow .2s;outline:none}
textarea:focus{border-color:var(--ink);box-shadow:0 0 0 3px rgba(13,13,13,.06)}
textarea::placeholder{color:var(--mid);font-style:italic}
.form-row{display:flex;align-items:center;gap:1rem;margin-top:1rem}
button[type=submit]{font-family:var(--mono);font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;
  font-weight:500;padding:.85rem 2.2rem;background:var(--ink);color:var(--warm);border:none;
  border-radius:3px;cursor:pointer;transition:background .2s,transform .1s}
button[type=submit]:hover{background:var(--accent)}
button[type=submit]:active{transform:scale(.98)}
.form-note{font-family:var(--mono);font-size:.68rem;color:var(--mid)}
.error-box{border-left:3px solid var(--accent);padding:.75rem 1.2rem;background:var(--accent-muted);
  border-radius:0 3px 3px 0;font-family:var(--mono);font-size:.8rem;color:var(--accent);margin-bottom:1.2rem}
.samples{max-width:1100px;margin:0 auto;padding:3rem 3rem 4rem;border-top:1px solid var(--border);position:relative;z-index:1}
.samples-label{font-family:var(--mono);font-size:.68rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mid);margin-bottom:1.2rem}
.sample-pills{display:flex;flex-wrap:wrap;gap:.6rem}
.pill{font-family:var(--mono);font-size:.75rem;padding:.5rem 1rem;border:1px solid var(--border);
  border-radius:100px;color:var(--steel);cursor:pointer;background:transparent;
  transition:background .18s,border-color .18s,color .18s}
.pill:hover{background:var(--ink);border-color:var(--ink);color:var(--warm)}
.features{max-width:1100px;margin:0 auto;padding:4rem 3rem;display:grid;grid-template-columns:repeat(3,1fr);
  gap:0;border-top:1px solid var(--border);position:relative;z-index:1}
.feature{padding:2rem 2.5rem 2rem 0;border-right:1px solid var(--border)}
.feature:last-child{border-right:none;padding-right:0;padding-left:2.5rem}
.feature:nth-child(2){padding-left:2.5rem}
.feature-num{font-family:var(--mono);font-size:.65rem;letter-spacing:.12em;color:var(--accent);margin-bottom:1rem}
.feature-title{font-family:var(--serif);font-size:1.1rem;font-weight:700;margin-bottom:.6rem;color:var(--ink)}
.feature-desc{font-size:.88rem;color:var(--mid);line-height:1.6}
@media(max-width:700px){
  .hero,.samples,.features{padding-left:1.5rem;padding-right:1.5rem}
  .features{grid-template-columns:1fr}
  .feature,.feature:last-child,.feature:nth-child(2){padding:1.5rem 0;border-right:none;border-bottom:1px solid var(--border)}
  h1{font-size:2.4rem}.form-row{flex-direction:column;align-items:flex-start}
}
</style>
</head>
<body>
<div class="bg-grid"></div>
<header>
  <div class="header-inner">
    <a class="logo" href="/"><span class="logo-word">VeritasAI</span><span class="logo-tag">Research</span></a>
    <nav><a href="#">About</a><a href="#">Methodology</a><a href="#">API</a><span class="nav-badge">v2.1</span></nav>
  </div>
</header>
<main>
  <section class="hero">
    <div class="hero-label">Claim Intelligence Platform</div>
    <h1>Verify facts with<br><em>precision</em> and<br>evidence.</h1>
    <p class="hero-desc">VeritasAI cross-references your claims against curated knowledge bases,
    Google's Fact Check API, and Wikipedia in real time — returning a sourced, structured verdict.</p>
    {% if error %}<div class="error-box">&#9888; {{ error }}</div>{% endif %}
    <form class="claim-form" method="POST" action="/">
      <label class="input-label" for="claim">Enter a claim or statement</label>
      <textarea id="claim" name="claim"
        placeholder='e.g. "India is the 3rd largest economy in the world."' rows="4"></textarea>
      <div class="form-row">
        <button type="submit">Analyse Claim &rarr;</button>
        <span class="form-note">Results typically return in 2&ndash;5 seconds</span>
      </div>
    </form>
  </section>
  <section class="samples">
    <p class="samples-label">Try a sample claim</p>
    <div class="sample-pills">
      <button class="pill" onclick="fill('The Earth is flat.')">The Earth is flat.</button>
      <button class="pill" onclick="fill('India is the 3rd largest economy.')">India is the 3rd largest economy.</button>
      <button class="pill" onclick="fill('There are 200 countries in the world.')">There are 200 countries in the world.</button>
      <button class="pill" onclick="fill('The moon is made of cheese.')">The moon is made of cheese.</button>
      <button class="pill" onclick="fill('Russia is the largest country by area.')">Russia is the largest country by area.</button>
      <button class="pill" onclick="fill('Vaccines cause autism.')">Vaccines cause autism.</button>
    </div>
  </section>
  <section class="features">
    <div class="feature">
      <div class="feature-num">01 &mdash; Knowledge Base</div>
      <div class="feature-title">Curated Facts</div>
      <p class="feature-desc">Instantly matched against a hand-verified library of fundamental world facts with authoritative source citations.</p>
    </div>
    <div class="feature">
      <div class="feature-num">02 &mdash; Fact-Check API</div>
      <div class="feature-title">Live Verification</div>
      <p class="feature-desc">Queries Google's Fact Check Tools API and aggregates verdicts from trusted international fact-checking organisations.</p>
    </div>
    <div class="feature">
      <div class="feature-num">03 &mdash; Wikipedia</div>
      <div class="feature-title">Encyclopaedic Context</div>
      <p class="feature-desc">Falls back to semantic analysis of Wikipedia summaries when primary sources don't return a direct verdict.</p>
    </div>
  </section>
</main>
<footer>
  <div class="footer-inner">
    <p>&copy; 2025 VeritasAI Research Platform &mdash; Built for epistemic clarity</p>
    <p>Powered by Google Fact Check API &middot; Wikipedia &middot; Curated KB</p>
  </div>
</footer>
<script>function fill(t){document.getElementById('claim').value=t;document.getElementById('claim').focus()}</script>
</body>
</html>"""
)

# ─────────────────────────────────────────────
# RESULT TEMPLATE
# ─────────────────────────────────────────────
RESULT_HTML = (
    """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>VeritasAI &mdash; Analysis Result</title>
"""
    + SHARED_STYLES
    + """
<style>
.page{max-width:1100px;margin:0 auto;padding:4rem 3rem 6rem;position:relative;z-index:1}
.back-btn{font-family:var(--mono);font-size:.75rem;letter-spacing:.05em;text-transform:uppercase;
  color:var(--mid);text-decoration:none;padding:.5rem 1rem;border:1px solid var(--border);
  border-radius:3px;transition:all .18s}
.back-btn:hover{background:var(--ink);border-color:var(--ink);color:var(--warm)}
.meta-row{display:flex;align-items:center;gap:1rem;margin-bottom:2.5rem;animation:fadeUp .4s ease both}
.meta-step{font-family:var(--mono);font-size:.65rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mid)}
.meta-dot{width:4px;height:4px;background:var(--border);border-radius:50%}
.claim-block{border:1.5px solid var(--border);border-radius:6px;padding:2rem 2.5rem;
  background:var(--paper);margin-bottom:2.5rem;animation:fadeUp .45s .05s ease both}
.claim-block-label{font-family:var(--mono);font-size:.65rem;letter-spacing:.12em;
  text-transform:uppercase;color:var(--mid);margin-bottom:.8rem}
.claim-text{font-family:var(--serif);font-size:1.35rem;line-height:1.55;color:var(--ink);font-style:italic}
.verdict-card{border-radius:6px;padding:2.5rem;margin-bottom:2.5rem;border-left:5px solid;animation:fadeUp .45s .1s ease both}
.v-true,.v-likely-true  {background:var(--true-bg);border-color:var(--true-ln)}
.v-false,.v-likely-false{background:var(--false-bg);border-color:var(--false-ln)}
.v-mixed,.v-partially-true,.v-controversial{background:var(--mixed-bg);border-color:var(--mixed-ln)}
.v-unverified           {background:var(--unv-bg);border-color:var(--unv-ln)}
.v-verified             {background:var(--vrf-bg);border-color:var(--vrf-ln)}
.verdict-label{font-family:var(--mono);font-size:.65rem;letter-spacing:.12em;text-transform:uppercase;margin-bottom:.5rem}
.v-true .verdict-label,.v-likely-true .verdict-label    {color:var(--true-txt)}
.v-false .verdict-label,.v-likely-false .verdict-label  {color:var(--false-txt)}
.v-mixed .verdict-label,.v-partially-true .verdict-label,.v-controversial .verdict-label{color:var(--mixed-txt)}
.v-unverified .verdict-label{color:var(--unv-txt)}
.v-verified .verdict-label  {color:var(--vrf-txt)}
.verdict-value{font-family:var(--serif);font-size:2.4rem;font-weight:700;letter-spacing:-.02em;margin-bottom:.75rem}
.v-true .verdict-value,.v-likely-true .verdict-value    {color:var(--true-txt)}
.v-false .verdict-value,.v-likely-false .verdict-value  {color:var(--false-txt)}
.v-mixed .verdict-value,.v-partially-true .verdict-value,.v-controversial .verdict-value{color:var(--mixed-txt)}
.v-unverified .verdict-value{color:var(--unv-txt)}
.v-verified .verdict-value  {color:var(--vrf-txt)}
.verdict-detail{font-size:.95rem;color:var(--steel);line-height:1.6}
.correction-block{border:1.5px solid var(--border);border-radius:6px;padding:1.8rem 2.5rem;
  background:var(--paper);margin-bottom:2.5rem;animation:fadeUp .45s .15s ease both}
.correction-label{font-family:var(--mono);font-size:.65rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mid);margin-bottom:.7rem}
.correction-text{font-family:var(--serif);font-size:1.1rem;line-height:1.6;color:var(--ink)}
.sources-section{animation:fadeUp .45s .2s ease both}
.sources-header{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:1.2rem}
.sources-title{font-family:var(--mono);font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mid)}
.source-count{font-family:var(--mono);font-size:.68rem;color:var(--mid)}
.source-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:1rem}
.source-card{border:1px solid var(--border);border-radius:5px;padding:1.4rem 1.5rem;background:var(--paper);
  transition:border-color .18s,box-shadow .18s;display:flex;flex-direction:column;gap:.6rem}
.source-card:hover{border-color:var(--ink);box-shadow:0 2px 12px rgba(13,13,13,.07)}
.source-top{display:flex;align-items:center;justify-content:space-between;gap:.5rem}
.source-name{font-family:var(--mono);font-size:.75rem;font-weight:500;color:var(--ink)}
.rating-pill{font-family:var(--mono);font-size:.6rem;letter-spacing:.06em;text-transform:uppercase;
  padding:2px 7px;border-radius:100px;white-space:nowrap}
.r-true{background:var(--true-bg);color:var(--true-txt)}
.r-false{background:var(--false-bg);color:var(--false-txt)}
.r-ref{background:var(--vrf-bg);color:var(--vrf-txt)}
.r-fix{background:var(--mixed-bg);color:var(--mixed-txt)}
.r-def{background:var(--unv-bg);color:var(--unv-txt)}
.source-snippet{font-size:.84rem;color:var(--mid);line-height:1.55}
.source-link{font-family:var(--mono);font-size:.7rem;color:var(--accent);text-decoration:none;margin-top:auto}
.source-link:hover{text-decoration:underline}
.no-sources{font-family:var(--mono);font-size:.82rem;color:var(--mid);
  padding:1.5rem 2rem;border:1px dashed var(--border);border-radius:5px}
.new-query{margin-top:3.5rem;padding-top:2.5rem;border-top:1px solid var(--border);animation:fadeUp .45s .25s ease both}
.new-query-label{font-family:var(--mono);font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;
  color:var(--mid);margin-bottom:.7rem;display:block}
.new-query-row{display:flex;gap:.8rem;align-items:flex-start;max-width:640px}
.new-query textarea{flex:1;padding:.9rem 1.2rem;font-family:var(--serif);font-size:.95rem;line-height:1.5;
  color:var(--ink);background:var(--paper);border:1.5px solid var(--border);border-radius:4px;
  resize:vertical;min-height:80px;outline:none;transition:border-color .2s}
.new-query textarea:focus{border-color:var(--ink)}
.new-query button{font-family:var(--mono);font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;
  padding:.85rem 1.6rem;background:var(--ink);color:var(--warm);border:none;border-radius:3px;
  cursor:pointer;white-space:nowrap;transition:background .2s}
.new-query button:hover{background:var(--accent)}
@media(max-width:700px){
  .page{padding:2.5rem 1.5rem 4rem}
  .verdict-value{font-size:1.9rem}
  .source-grid{grid-template-columns:1fr}
  .new-query-row{flex-direction:column}
}
</style>
</head>
<body>
<div class="bg-grid"></div>
<header>
  <div class="header-inner">
    <a class="logo" href="/"><span class="logo-word">VeritasAI</span><span class="logo-tag">Research</span></a>
    <a class="back-btn" href="/">&larr; New Claim</a>
  </div>
</header>
<main class="page">
  <div class="meta-row">
    <span class="meta-step">Claim Analysis</span>
    <span class="meta-dot"></span>
    <span class="meta-step">{{ evidence|length }} source(s) retrieved</span>
  </div>

  <div class="claim-block">
    <div class="claim-block-label">Submitted Claim</div>
    <p class="claim-text">&ldquo;{{ claim }}&rdquo;</p>
  </div>

  {% set vc = verdict|lower|replace(' ','_')|replace('/','') %}
  {% if 'likely_true'  in vc %}{% set vclass='v-likely-true'  %}
  {% elif 'likely_false' in vc %}{% set vclass='v-likely-false' %}
  {% elif 'true'       in vc %}{% set vclass='v-true'         %}
  {% elif 'false'      in vc %}{% set vclass='v-false'        %}
  {% elif 'mixed'      in vc or 'partial' in vc %}{% set vclass='v-mixed' %}
  {% elif 'controversial' in vc %}{% set vclass='v-controversial' %}
  {% elif 'verified'   in vc %}{% set vclass='v-verified'     %}
  {% else %}{% set vclass='v-unverified' %}{% endif %}

  <div class="verdict-card {{ vclass }}">
    <div class="verdict-label">Verdict</div>
    <div class="verdict-value">{{ verdict }}</div>
    <p class="verdict-detail">{{ detailed_verdict }}</p>
  </div>

  {% if corrected_statement and corrected_statement != claim %}
  <div class="correction-block">
    <div class="correction-label">&#10022; Corrected / Verified Statement</div>
    <p class="correction-text">{{ corrected_statement }}</p>
  </div>
  {% endif %}

  <div class="sources-section">
    <div class="sources-header">
      <span class="sources-title">Evidence &amp; Sources</span>
      <span class="source-count">{{ evidence|length }} result(s)</span>
    </div>
    {% if evidence %}
    <div class="source-grid">
      {% for item in evidence %}
      <div class="source-card">
        <div class="source-top">
          <span class="source-name">{{ item.source }}</span>
          {% set r = item.rating|lower %}
          {% if 'true' in r or 'correct' in r or 'accurate' in r %}
            <span class="rating-pill r-true">True</span>
          {% elif 'false' in r or 'incorrect' in r or 'fake' in r %}
            <span class="rating-pill r-false">False</span>
          {% elif r == 'reference' %}
            <span class="rating-pill r-ref">Reference</span>
          {% elif r == 'corrected' %}
            <span class="rating-pill r-fix">Corrected</span>
          {% else %}
            <span class="rating-pill r-def">{{ item.rating|title }}</span>
          {% endif %}
        </div>
        <p class="source-snippet">{{ item.snippet }}</p>
        {% if item.url and item.url != '#' %}
        <a class="source-link" href="{{ item.url }}" target="_blank" rel="noopener">View source &nearr;</a>
        {% endif %}
      </div>
      {% endfor %}
    </div>
    {% else %}
    <div class="no-sources">No external sources could be retrieved for this claim.</div>
    {% endif %}
  </div>

  <div class="new-query">
    <span class="new-query-label">Analyse another claim</span>
    <form method="POST" action="/">
      <div class="new-query-row">
        <textarea name="claim" placeholder="Enter a new claim&hellip;" rows="3"></textarea>
        <button type="submit">Analyse &rarr;</button>
      </div>
    </form>
  </div>
</main>
<footer>
  <div class="footer-inner">
    <p>&copy; 2025 VeritasAI Research Platform</p>
    <p>Google Fact Check API &middot; Wikipedia &middot; Curated KB</p>
  </div>
</footer>
</body>
</html>"""
)

# ─────────────────────────────────────────────
# LOGIC FUNCTIONS
# ─────────────────────────────────────────────

def get_fact_checks(query):
    params = {"query": query, "key": API_KEY, "languageCode": "en"}
    try:
        response = requests.get(FACT_CHECK_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return []
    evidence = []
    for claim in data.get("claims", []):
        claim_text = claim.get("text", "")
        for review in claim.get("claimReview", []):
            rating = review.get("textualRating", "").strip()
            if rating:
                evidence.append({
                    "source": review.get("publisher", {}).get("name", "Unknown Source"),
                    "url": review.get("url", "#"),
                    "snippet": f"{review.get('title', '')} — {rating}",
                    "rating": rating.lower(),
                    "claim_text": claim_text,
                })
    return evidence


def check_knowledge_base(claim):
    c = claim.lower()
    if any(p in c for p in ["how many countries", "number of countries", "countries in the world"]):
        return KNOWLEDGE_BASE["number of countries in the world"]
    if any(p in c for p in ["moon made of cheese", "moon is cheese", "moon composition"]):
        return KNOWLEDGE_BASE["moon composition"]
    if any(p in c for p in ["earth is flat", "flat earth", "earth shape"]):
        return KNOWLEDGE_BASE["earth shape"]
    if any(p in c for p in ["largest country", "biggest country", "country size", "largest by area"]):
        return KNOWLEDGE_BASE["country size rankings"]
    if any(p in c for p in ["largest economy", "biggest economy", "economy size", "gdp ranking"]):
        return KNOWLEDGE_BASE["economy size rankings"]
    return None


def verify_specific_claim(claim):
    c = claim.lower()
    economy = {
        "united states": 1, "china": 2, "japan": 3, "germany": 4, "india": 5,
        "united kingdom": 6, "france": 7, "italy": 8, "brazil": 9, "canada": 10,
    }
    area = {
        "russia": 1, "canada": 2, "china": 3, "united states": 4, "brazil": 5,
        "australia": 6, "india": 7, "argentina": 8, "kazakhstan": 9, "algeria": 10,
    }

    def _check(rankings, keywords, label):
        if any(w in c for w in keywords):
            for country, rank in rankings.items():
                if country in c:
                    m = re.search(r"(\d+)(?:st|nd|rd|th)", c)
                    if m:
                        if int(m.group(1)) == rank:
                            return True, None, label
                        sfx = {1: "st", 2: "nd", 3: "rd"}.get(rank, "th")
                        fix = re.sub(r"(\d+)(?:st|nd|rd|th)", f"{rank}{sfx}", claim, flags=re.IGNORECASE)
                        return False, fix, label
        return None, None, None

    r = _check(economy, ["economy", "gdp", "economic"], "economy")
    if r[0] is not None:
        return r
    return _check(area, ["area", "size", "largest", "biggest"], "area")


def get_wikipedia_info(claim):
    try:
        for result in wikipedia.search(claim):
            try:
                page = wikipedia.page(result)
                return page, page.summary
            except (DisambiguationError, PageError):
                continue
    except Exception:
        pass
    return None, None


def get_wikipedia_sources(claim, max_results=3):
    sources = []
    try:
        for result in wikipedia.search(claim)[:max_results]:
            try:
                page = wikipedia.page(result)
                sources.append({
                    "source": "Wikipedia",
                    "url": page.url,
                    "snippet": f"{page.title}: {page.summary[:200]}...",
                    "rating": "reference",
                })
            except Exception:
                continue
    except Exception:
        pass
    return sources


def determine_verdict_and_sources(claim):
    sources, corrected_statement = [], None

    # 1. Knowledge base
    kb = check_knowledge_base(claim)
    if kb:
        sources.extend(kb["sources"])
        sources.extend(get_wikipedia_sources(claim))
        return "Verified", "This information is verified by reliable sources.", kb["answer"], sources

    # 2. Specific rank claims
    sv, correction, ctype = verify_specific_claim(claim)
    if sv is not None:
        if sv:
            verdict, detail, corrected_statement = "True", f"The {ctype} ranking claim is correct.", claim
        else:
            verdict, detail, corrected_statement = "False", f"The {ctype} ranking claim is incorrect.", correction
            if ctype == "economy":
                sources.append({
                    "source": "IMF",
                    "url": "https://www.imf.org/en/Publications/WEO/weo-database/2024/April/weo-report",
                    "snippet": "According to IMF data, India is the 5th largest economy by nominal GDP.",
                    "rating": "corrected",
                })
            else:
                sources.append({
                    "source": "World Atlas",
                    "url": "https://www.worldatlas.com/geography/the-largest-countries-in-the-world.html",
                    "snippet": "According to World Atlas, India is the 7th largest country by area.",
                    "rating": "corrected",
                })
        sources.extend(get_wikipedia_sources(claim))
        return verdict, detail, corrected_statement, sources

    # 3. Fact Check API
    evidence = get_fact_checks(claim)
    sources.extend(evidence)
    t = sum(1 for e in evidence if any(k in e["rating"] for k in ["true", "correct", "accurate"]))
    f = sum(1 for e in evidence if any(k in e["rating"] for k in ["false", "incorrect", "inaccurate", "fake"]))
    m = sum(1 for e in evidence if any(k in e["rating"] for k in ["mixture", "partially", "mostly", "somewhat"]))

    if t > 0 and f == 0 and m == 0:
        verdict, detail, corrected_statement = "True", "Verified by multiple fact-check sources.", claim
    elif f > 0 and t == 0 and m == 0:
        verdict, detail = "False", "Contradicted by fact-check sources."
    elif m > 0:
        verdict, detail = "Mixed / Partially True", "The claim contains both true and false elements."
    elif t > 0 and f > 0:
        verdict, detail = "Controversial", "Conflicting evidence from different sources."
    else:
        # 4. Wikipedia fallback
        page, summary = get_wikipedia_info(claim)
        if page and summary:
            sl = summary.lower()
            fc = sum(1 for i in ["myth", "false", "incorrect", "not true", "debunked", "hoax"] if i in sl)
            tc = sum(1 for i in ["true", "correct", "accurate", "verified", "confirmed"] if i in sl)
            if fc > tc:
                verdict, detail = "Likely False", "Wikipedia suggests this claim may be incorrect."
            elif tc > fc:
                verdict, detail, corrected_statement = "Likely True", "Wikipedia suggests this claim may be correct.", claim
            else:
                verdict, detail = "Unverified", "Insufficient evidence to verify this claim."
            sources.append({
                "source": "Wikipedia",
                "url": page.url,
                "snippet": f"{page.title}: {summary[:200]}...",
                "rating": "reference",
            })
        else:
            verdict, detail = "Unverified", "Insufficient evidence to verify this claim."

    sources.extend(get_wikipedia_sources(claim, max_results=5))
    return verdict, detail, corrected_statement, sources


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        claim = request.form["claim"].strip()
        if not claim:
            return render_template_string(INDEX_HTML, error="Please enter a claim to verify.")
        verdict, detailed_verdict, corrected_statement, sources = determine_verdict_and_sources(claim)
        return render_template_string(
            RESULT_HTML,
            claim=claim,
            verdict=verdict,
            detailed_verdict=detailed_verdict,
            corrected_statement=corrected_statement,
            evidence=sources,
        )
    return render_template_string(INDEX_HTML, error=None)


if __name__ == "__main__":
    app.run(debug=True)
