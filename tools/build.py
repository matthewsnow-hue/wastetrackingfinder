#!/usr/bin/env python3
"""Static site generator for Waste Tracking Finder (D-010). Run: python3 tools/build.py
Re-runnable: drop a new data/dataset.csv (Sam's format, see data/README) and rebuild. Outputs HTML into the repo root."""
import csv,html,json,os,re,shutil,datetime
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE=os.environ.get("WTF_SITE","https://wastetrackingfinder.co.uk")  # placeholder until domain bought; github.io URL can be passed via env
PREVIEW=os.environ.get("WTF_PREVIEW","0")=="1"   # live since 20 Oct 2026; WTF_PREVIEW=1 for a noindex preview build
EMAIL=os.environ.get("WTF_EMAIL","hello@wastetrackingfinder.co.uk")  # Google Workspace alias domain (Matthew, 19 Oct 2026)
UPDATED="2026-11-16"
COMPARE_LIVE="2026-11-22"   # /compare/ pages went live 22 Nov 2026 (1acd1a1); sitemap lastmod only   # data/guide quotes last checked against GOV.UK; drives dateModified, sitemap lastmod, guide "last checked"
LEGAL_UPDATED="2026-10-29"   # terms: change only when their text changes
PRIVACY_UPDATED="2026-11-08"  # privacy text corrected independently of terms
ENTITY="Matthew Snow trading as Sno Automations"
ADDRESS="The Bristol Office, 2nd Floor, 5 High Street, Westbury-on-Trym, Bristol BS9 3BY"
ICO="ZC276141"
LIST="https://www.gov.uk/government/publications/report-receipt-of-waste-choose-a-software-provider"
RRW="https://www.gov.uk/guidance/report-receipt-of-waste"
CHECK="https://www.gov.uk/guidance/digital-waste-tracking-check-if-you-need-to-report-the-waste-you-receive"
DEV="https://www.gov.uk/government/publications/digital-waste-tracking-service/digital-waste-tracking-service"
OGL="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
E=html.escape
import importlib.util as _ilu
_spec=_ilu.spec_from_file_location("mark",os.path.join(ROOT,"tools","mark.py"));_mark=_ilu.module_from_spec(_spec);_spec.loader.exec_module(_mark)
MARK_SVG=_mark.inline_svg()   # stacked-TF mark, same geometry as assets/mark.svg (tools/mark.py), as on MTD Finder
rows=list(csv.DictReader(open(f"{ROOT}/data/dataset.csv",encoding="utf-8")))
m=re.search(r"list updated (\d{4}-\d\d-\d\d)",rows[0]["source_date"]);LIST_DATE=datetime.date.fromisoformat(m.group(1))
def dtxt(d):return f"{d.day} {d.strftime('%b %Y')}"
TYPES=[("waste management (general)","waste-management-general","Waste management (general)"),("skip hire","skip-hire","Skip hire"),("scrap metal / vehicle dismantling","scrapyards-metal","Scrap metal and vehicle dismantling"),("weighbridge / weighing","weighbridges","Weighbridges and weighing"),("agri / compost / AD","agri-compost-ad","Agriculture, compost and AD"),("ERP / business suite","erp-business-suites","ERP and business suites"),("haulage / transport management","haulage-transport","Haulage and transport management"),("field service / job management","field-service","Field service and job management")]
TMAP={k:(s,l) for k,s,l in TYPES};OTHER=("other-not-yet-categorised","Other / not yet categorised")
TYPE_SHORT={"Waste management (general)":"waste management","Skip hire":"skip hire","Scrap metal and vehicle dismantling":"scrap metal","Weighbridges and weighing":"weighbridge","Agriculture, compost and AD":"agri / compost / AD","ERP and business suites":"ERP","Haulage and transport management":"haulage / transport","Field service and job management":"field service","Other / not yet categorised":"not yet categorised"}
def short_name(p):
    s=re.sub(r"\s*\(exempt for certain PAT scenarios\)\s*","",p["name"],flags=re.I).strip()
    return s or p["name"]
# Product page title/description (Tel pack item 10, Matthew yes 14 Dec 2026 23:23 GMT). "price" wording only where the page has a public price.
# The no-price variant is a proposed variant of the approved wording: held for Snowman and Matthew to confirm.
TYPE_SITES={"Waste management (general)":"waste management sites","Skip hire":"skip hire businesses","Scrap metal and vehicle dismantling":"scrap metal sites","Weighbridges and weighing":"sites with weighbridges","Agriculture, compost and AD":"agriculture, compost and AD sites","Haulage and transport management":"haulage and transport firms","Field service and job management":"field service businesses"}  # ERP and Other: phrase dropped
def product_title(p):
    name=short_name(p)
    cands=(f"{name}: price and GOV.UK waste tracking listing",f"{name}: price and GOV.UK listing") if p["price"] else (f"{name}: GOV.UK waste tracking listing",f"{name}: GOV.UK listing")
    for c in cands+(name,):
        if len(c)<=65: return c
    return name
def product_desc(p):
    name=short_name(p)
    tail=" See its price where published, and compare it with similar software." if p["price"] else " Compare it with similar software."
    ph=TYPE_SITES.get(p["tlabel"])
    for c in ((f"{name} is on GOV.UK's Report receipt of waste list for {ph}."+tail) if ph else None,f"{name} is on GOV.UK's Report receipt of waste list."+tail,f"{name} is on GOV.UK's Report receipt of waste list."):
        if c and len(c)<=155: return c
    return f"{name} is on GOV.UK's Report receipt of waste list."

def slugify(s):return re.sub(r"-+","-",re.sub(r"[^a-z0-9]+","-",s.lower().replace("&","and"))).strip("-")
used=set();P=[]
for r in rows:
    s=slugify(re.sub(r"\(exempt for certain PAT scenarios\)","",r["product"],flags=re.I)) or slugify(r["provider"])
    if s in used:s=slugify(r["product"]+"-"+r["provider"])
    used.add(s)
    url=r["url"] if r["url"] and r["url_basis"].startswith("hand-checked") else ""
    price=r["public_price"] if r["public_price"] and r["price_note"].startswith(("hand-checked","read from pricing page")) else ""
    por=(not price) and r["price_note"].lower().startswith("price on request")  # data flag; provenance stays in price_note
    pd=re.search(r"(\d{1,2} \w{3} \d{4})",r["price_note"]);
    t=TMAP.get(r["type_category"]);ts,tl=(t if t else OTHER)
    P.append(dict(name=r["product"],prov=r["provider"],slug=s,url=url,price=price,por=por,pricedate=pd.group(1) if pd else "",pat=r["pat_exemption"]=="yes",tslug=ts,tlabel=tl,typed=bool(t),basis=r["type_basis"]))
P.sort(key=lambda p:p["name"].lower())
N=len(P);NPROV=len({p["prov"] for p in P})
# Sponsors: data/sponsors.json [{"slug":..,"blurb":..,"until":"YYYY-MM-DD"}]. Shown in a separate labelled box; never changes list order.
SP=json.load(open(f"{ROOT}/data/sponsors.json")) if os.path.exists(f"{ROOT}/data/sponsors.json") else []
pages=[]
NAV=[("software/","All software"),("what-is-digital-waste-tracking/","Guides"),("penalties/","Penalties"),("about-methodology/","Methodology"),("sponsor/","List your software")]
def q(text,src,label):return f"<blockquote>“{E(text)}”<cite class='small'>Source: <a href='{src}'>{E(label)}</a> (GOV.UK)</cite></blockquote>"
def contact():return f"<a href='mailto:{EMAIL}'>{EMAIL}</a>" if EMAIL else "<span class='tbc'>[contact email to be confirmed]</span>"
META={"":("Waste Tracking Finder: digital waste tracking software",None),
 "what-is-digital-waste-tracking/":("What is digital waste tracking? Dates and who it applies to",None),
 "report-receipt-of-waste/":("Report receipt of waste: API or spreadsheet, £26 charge",None),
 "scotland-ni-1-january-2027/":("Digital waste tracking in Scotland and NI: 1 Jan 2027",None),
 "carriers-brokers-dealers-2027/":("Waste tracking for carriers and brokers: Oct 2027 plan",None),
 "penalties/":("Waste tracking penalties: £1,000 fixed, unlimited variable",None)}
def page(path,title,desc,body,ld=None,kind="WebPage",sitemap=True,notfound=False,noindex=False,modified=None):
    if path in META:
        title=META[path][0] or title;desc=META[path][1] or desc
    elif len(title)>60 and title.endswith(" | Waste Tracking Finder"):title=title[:-len(" | Waste Tracking Finder")]
    depth=path.count("/");pre="/" if notfound else "../"*depth
    url=f"{SITE}/{path}"
    g=[{"@type":"Organization","@id":SITE+"/#org","name":"Sno Automations","alternateName":"Waste Tracking Finder","url":SITE+"/","founder":{"@type":"Person","name":"Matthew Snow"},"address":{"@type":"PostalAddress","streetAddress":"The Bristol Office, 2nd Floor, 5 High Street, Westbury-on-Trym","addressLocality":"Bristol","postalCode":"BS9 3BY","addressCountry":"GB"},"description":f"Waste Tracking Finder is run by {ENTITY}, a UK sole trader."},{"@type":"WebSite","@id":SITE+"/#site","name":"Waste Tracking Finder","url":SITE+"/","inLanguage":"en-GB","publisher":{"@id":SITE+"/#org"}}]
    if not notfound:g.append({"@type":kind,"name":title,"url":url,"dateModified":(modified or (PRIVACY_UPDATED if path == "privacy/" else LEGAL_UPDATED if path == "terms/" else UPDATED)),"isPartOf":{"@id":SITE+"/#site"}})
    lds=[{"@context":"https://schema.org","@graph":g}]+([ld] if ld else [])
    nav="".join(f"<li><a href='{pre}{h}'{' aria-current=\"page\"' if h==path else ''}>{t}</a></li>" for h,t in NAV)
    robots="<meta name='robots' content='noindex'>" if (PREVIEW or notfound or noindex) else ""
    canon="" if notfound else f"<link rel='canonical' href='{url}'>"
    doc=f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}">{robots}{canon}<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{url}"><meta name="theme-color" content="#f6f5f1"><link rel="icon" href="{pre}assets/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="{pre}assets/mark.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{pre}assets/apple-touch-icon.png"><link rel="stylesheet" href="{pre}assets/style.css"><link rel="stylesheet" href="{pre}assets/wtf.css">{''.join(f'<script type="application/ld+json">{json.dumps(l,ensure_ascii=False)}</script>' for l in lds)}</head><body>
<a class="skip" href="#main">Skip to content</a>{'<div class="previewbar">Preview build: not published. Not yet checked by QA.</div>' if PREVIEW else ''}
<header class="site"><div class="wrap nav"><a class="brand" href="{pre or './'}">{MARK_SVG}<span>Waste Tracking <em>Finder</em></span></a><button class="menu-btn" aria-expanded="false" aria-controls="navlist" aria-label="Menu">Menu</button><ul id="navlist">{nav}</ul></div></header>
<main id="main">{body}</main>
<a class="totop" href="#top" aria-label="Back to top"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path d="M12 19V5M5 12l7-7 7 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
<footer><div class="wrap"><div class="cols"><div><a class="brand" href="{pre or './'}">Waste Tracking <em>Finder</em></a><p>An independent guide to the software on GOV.UK's list of software providers for the Report receipt of waste service. Not run by, affiliated with or endorsed by Defra, the Environment Agency or any UK government body. Not legal advice.</p><p>Run by <a href="https://snoautomations.co.uk/">{ENTITY}</a>. Business address: {ADDRESS}. ICO registration {ICO}. Contact: {contact()}</p><p class="small">Contains public sector information licensed under the <a href="{OGL}">Open Government Licence v3.0</a>. Product and provider names from GOV.UK's <a href="{LIST}">Report receipt of waste: choose a software provider</a>, list updated {dtxt(LIST_DATE)}.</p></div>
<div><p><a href="{pre}software/">All software</a><br><a href="{pre}compare/">Compare software</a><br><a href="{pre}what-is-digital-waste-tracking/">What is digital waste tracking?</a><br><a href="{pre}report-receipt-of-waste/">Report receipt of waste</a><br><a href="{pre}scotland-ni-1-january-2027/">Scotland and NI: 1 Jan 2027</a><br><a href="{pre}carriers-brokers-dealers-2027/">Carriers, brokers, dealers</a><br><a href="{pre}penalties/">Penalties</a></p></div>
<div><p><a href="{pre}about-methodology/">Methodology</a><br><a href="{pre}sponsor/">List your software</a><br><a href="{pre}newsletter/">Newsletter</a><br><a href="{pre}disclaimer/">Disclaimer</a><br><a href="{pre}privacy/">Privacy</a><br><a href="{pre}terms/">Terms</a><br><a href="{pre}contact/">Contact</a></p></div></div></div></footer>
<script src="{pre}assets/wtf.js" defer></script><script data-goatcounter="https://wastetrackingfinder.goatcounter.com/count" async src="/assets/count.js"></script></body></html>"""
    doc=re.sub(r"<a href='(https?://[^']+)'>",lambda m:f"<a href='{m.group(1)}' target='_blank' rel='noopener'>",doc)
    doc=re.sub(r'<a href="(https?://[^"]+)">',lambda m:f'<a href="{m.group(1)}" target="_blank" rel="noopener">',doc)
    out=f"{ROOT}/404.html" if notfound else f"{ROOT}/{path}index.html"
    os.makedirs(os.path.dirname(out),exist_ok=True);open(out,"w",encoding="utf-8").write(doc)
    if sitemap and not notfound:pages.append(path)
def card(p,pre):
    tags=[f"<a class='tag' href='{pre}{p['tslug']}/'>{E(p['tlabel'])}</a>"]
    if p["pat"]:tags.append("<span class='tag pat'>Exempt for certain PAT scenarios (per GOV.UK)</span>")
    price=f"<p class='price'>{E(p['price'])} <span class='small'>· price checked {p['pricedate']}</span></p>" if p["price"] else (f"<p class='small'>Price on request <span class='small'>· checked {p['pricedate']}</span></p>" if p["por"] else "<p class='small'>No public price checked yet.</p>")
    site=f"<a href='{p['url']}' rel='nofollow noopener'>Vendor website</a>" if p["url"] else f"<a href='{LIST}'>See GOV.UK's list</a>"
    return f"<article class='card prod' data-type='{p['tslug']}' data-pat='{int(p['pat'])}' data-price='{int(bool(p['price']))}' data-q='{E((p['name']+' '+p['prov']).lower())}'><h3><a href='{pre}software/{p['slug']}/'>{E(p['name'])}</a></h3><p class='small'>by {E(p['prov'])}</p><p>{''.join(tags)}</p>{price}<p class='small'>{site}</p></article>"
for _s in SP:
    if _s.get("url") and not str(_s["url"]).startswith("https://"):
        raise SystemExit(f"data/sponsors.json: sponsor {_s.get('slug')!r} url must start with https:// (got {_s['url']!r})")
def sponsor_box(pre,tslug=None):
    bs={p["slug"]:p for p in P}
    live=sorted([s for s in SP if s.get("until","9999-12-31")>=UPDATED and (tslug is None or s.get("type") in (None,tslug)) and s["slug"] in bs],key=lambda s:bs[s["slug"]]["name"].lower())
    items="".join(f"<div class='card featured'><span class='badge'>Sponsored</span><h3>{E(bs[s['slug']]['name'])}</h3><p>{E(s.get('blurb',''))}</p><p><a href='{E(s.get('url') or bs[s['slug']]['url'] or LIST)}' rel='sponsored noopener'>Visit</a></p></div>" for s in live)
    return f"<aside class='sponsored' aria-label='Sponsored listings'><p class='small'>Sponsored listings are paid for, always labelled, and shown here only. They never change the order of the list below.</p>{items}</aside>" if items else ""
TYPED=sum(p["typed"] for p in P);PRICED=sum(bool(p["price"]) for p in P);URLS=sum(bool(p["url"]) for p in P);PATN=sum(p["pat"] for p in P)
def finder(pre,subset,filters=True):
    tcount={};[tcount.__setitem__(p["tslug"],tcount.get(p["tslug"],0)+1) for p in subset]
    opts="".join(f"<label class='chk'><input type='checkbox' name='type' value='{s}'> {E(l)} ({tcount[s]})</label>" for k,s,l in TYPES if s in tcount)
    if OTHER[0] in tcount:opts+=f"<p class='small'>{tcount[OTHER[0]]} products are <a href='{pre}{OTHER[0]}/'>not yet categorised</a> and are hidden while a type filter is ticked.</p>"
    side=f"""<div class='side' id='filters'><h2>Filter</h2><div class='grp'><strong>Site type</strong>{opts}</div><div class='grp'><label class='chk'><input type='checkbox' name='pat' value='1'> Exempt for certain PAT scenarios</label><label class='chk'><input type='checkbox' name='price' value='1'> Public price shown</label></div></div>""" if filters else ""
    return f"""<div class='finder{'' if filters else ' nofilter'}'>{side}<div><div class='searchbar'><label style='flex:1'><span class='vh'>Search by product or provider</span><input id='q' type='search' placeholder='Search {len(subset)} products or providers' autocomplete='off'></label>{'<button class="btn ghost filter-toggle" type="button" aria-controls="filters" aria-expanded="false">Filters</button>' if filters else ''}</div><p class='resbar small' role='status' aria-live='polite'><span id='count'>{len(subset)}</span>&nbsp;of {len(subset)} shown, A–Z. Order is never changed by payment.</p><div class='grid' id='list'>{''.join(card(p,pre) for p in subset)}</div><p id='none' class='small' hidden>No products match. Clear a filter or search again.</p></div></div>"""
def itemlist(subset,name):return {"@context":"https://schema.org","@type":"ItemList","name":name,"numberOfItems":len(subset),"itemListElement":[{"@type":"ListItem","position":i+1,"url":f"{SITE}/software/{p['slug']}/","name":p["name"]} for i,p in enumerate(subset)]}
def hero(eyebrow,h1,lede):return f"<section class='wrap narrow'><span class='eyebrow'>{eyebrow}</span><h1>{h1}</h1><p class='lede'>{lede}</p></section>"
INTRO=q("Permitted or licenced waste receiving sites in England and Wales must report their waste digitally, using the report receipt of waste service. This came into effect on 1 October 2026. In Northern Ireland and Scotland this comes into effect on 1 January 2027.",LIST,"Report receipt of waste: choose a software provider")
# Home
page("","Digital waste tracking software finder (UK) | Waste Tracking Finder",f"Search all {N} products on GOV.UK's list of software providers for the Report receipt of waste service, filtered by site type. Independent, free, A–Z.",
 hero("Independent · Free · A–Z",f"Find <em>digital waste tracking</em> software",f"All {N} products on GOV.UK's list of software providers for the Report receipt of waste service, with site type, PAT exemptions and checked prices. List updated by GOV.UK {dtxt(LIST_DATE)}.")+
 f"<section class='wrap narrow'>{INTRO}<p class='small'>GOV.UK's list gives only product and provider names. We add site type ({TYPED} of {N} so far), vendor websites we have hand-checked ({URLS}) and public prices read on vendors' own sites ({PRICED}). See <a href='about-methodology/'>how we build the list</a>.</p></section>"+
 f"<section class='wrap'>{sponsor_box('')}{finder('',P)}</section>"+
 "<section class='wrap narrow'><h2>Get the waste tracking countdown</h2><p>Short emails when GOV.UK's list changes and before key dates.</p><div class='kit'><script async data-uid=\"a32b61c615\" src=\"https://mtd-finder.kit.com/a32b61c615/index.js\"></script></div><p class='small'>Double opt-in. Unsubscribe any time. See our <a href='privacy/'>privacy policy</a>.</p></section>",ld=itemlist(P,"Software on GOV.UK's list for Report receipt of waste"))
page("software/","All digital waste tracking software, A–Z | Waste Tracking Finder",f"All {N} products on GOV.UK's Report receipt of waste software list, A–Z.",
 hero("A–Z",f"All {N} products, A to Z",f"In the same order for everyone. Each links to its own page. List updated by GOV.UK {dtxt(LIST_DATE)}.")+f"<section class='wrap'>{finder('../',P,False)}</section>",ld=itemlist(P,"All software A–Z"),kind="CollectionPage")
TYPE_NOTE={"skip-hire":"Carry waste for other people? Registration is being replaced by permits and registered exemptions in England. <a href='../waste-carrier-permits/'>See the guide</a>.",
 "haulage-transport":"Carry waste for other people? Registration is being replaced by permits and registered exemptions in England. <a href='../waste-carrier-permits/'>See the guide</a>.",
 "scrapyards-metal":"Using a waste exemption for scrap metal, tyres or vehicle parts? Some are being withdrawn on 6 April 2027, per <a href='https://www.gov.uk/government/publications/waste-exemptions-how-to-choose-register-and-pay/waste-exemptions-new-rules-from-january-2027'>GOV.UK</a>. <a href='../waste-carrier-permits/#exemptions'>More on our permits guide</a>."}
# Buyer's guide on /waste-management-general/ (Matthew yes 15 Dec 2026 00:11 GMT, card t1826s9489). Wording exactly as approved in draft.md; do not edit without a new yes.
BUYERS_JUMP="<p><a href='#buyers-guide'>Choosing software? Read the buyer's guide below</a></p>"
BUYERS_GUIDE=("<section class='wrap narrow prose'><h2 id='buyers-guide'>Choosing digital waste tracking software</h2>"
 "<p>This page lists 122 products we have classed as general waste management software, A to Z. Site type is our own reading, not a GOV.UK category.</p>"
 "<h3>Questions to ask a vendor</h3><ul>"
 "<li><strong>Sites and users.</strong> How many sites and users does the price cover, and what does an extra site or user cost?</li>"
 "<li><strong>Weighbridge and drivers.</strong> Does it link to your weighbridge? Is there an app for drivers or site staff, and does it work without a signal?</li>"
 "<li><strong>Integrations.</strong> Does it connect to the systems you already use, such as accounts or job management?</li>"
 "<li><strong>Defra's service.</strong> How does it send records to Defra's Report receipt of waste service, using the API code GOV.UK says each organisation gets?</li>"
 "<li><strong>PAT scenarios.</strong> Which of Defra's Production Approval Test (PAT) scenarios does it support? GOV.UK says providers must make clear which scenarios their software does not support.</li>"
 "<li><strong>Pricing.</strong> Is it charged per month, per user, per site or per load? Is VAT included? Is there a contract term, a setup fee or a free trial?</li>"
 "<li><strong>Leaving and support.</strong> Can you export your records if you leave, and what support is included?</li></ul>"
 "<h3>Prices we have checked</h3>"
 "<p>We have checked a published price for 33 of the 122 products on this page. These are vendor-published prices, as shown on each vendor's own website when we read it: 20 on 4 Nov 2026, 6 on 16 Nov 2026, 6 on 14 Dec 2026 and 1 on 19 Oct 2026.</p><ul>"
 "<li>4 of the 33 have a free plan or free core use.</li>"
 "<li>Of the 28 with a paid price in pounds, the lowest starting price is £12 a month. The typical starting price (the median) is about £43.50 a month, midway between £39.99 and £47.</li>"
 "<li>Starting prices are not like for like. Some are per user or per site, some are launch or founding prices, and VAT is not always stated.</li>"
 "<li>One product lists its price in South African rand, so it is left out of these figures.</li></ul>"
 "<p>Check the vendor's own page for the current price.</p>"
 "<h3>Searching and filtering</h3>"
 "<p>This page has a search box for product and provider names. The <a href='/'>home page</a> has the filters:</p><ul>"
 "<li><strong>Site type.</strong> Eight site types, including this one.</li>"
 "<li><strong>Exempt for certain PAT scenarios.</strong> Three products on this page carry this note from GOV.UK.</li>"
 "<li><strong>Public price shown.</strong></li></ul>"
 "<p>Other site type pages may also fit, such as <a href='/weighbridges/'>weighbridges and weighing</a> (17) or <a href='/haulage-transport/'>haulage and transport management</a> (7). 72 products are <a href='/other-not-yet-categorised/'>not yet categorised</a>. <a href='/compare/wastrio-vs-checkwright/'>Wastrio vs Checkwright</a> compares two products on this page side by side.</p>"
 "<h3>What the rules say</h3><ul>"
 f"<li>Permitted or licensed waste receiving sites in England and Wales must report digitally from 1 October 2026. In Scotland and Northern Ireland this starts on 1 January 2027. <a href='{LIST}/{LIST.rsplit('/',1)[1]}'>GOV.UK: choose a software provider</a></li>"
 f"<li>Records must be submitted \"within 2 working days (excluding weekends and bank holidays), starting on the day after you receive the waste.\" <a href='{CHECK}'>GOV.UK: check if you need to report</a></li>"
 f"<li>You can use software linked to Defra's API, Defra's spreadsheet, or both. <a href='{RRW}'>GOV.UK: Report receipt of waste</a></li>"
 f"<li>\"The service costs £26 per year for each organisation on your account.\" The first payment is due by 31 January 2027. <a href='{RRW}'>GOV.UK: Report receipt of waste</a></li></ul>"
 "<h3>About GOV.UK's list</h3>"
 f"<p>GOV.UK says the providers on its list \"have self-certified that their software complies with the digital waste tracking requirements\". It adds: \"Buying software is at your own risk.\" <a href='{LIST}/{LIST.rsplit('/',1)[1]}'>GOV.UK: choose a software provider</a></p>"
 "<p>This is general information, not legal advice. Check your duties with your regulator.</p></section>")
for k,s,l in TYPES+[(None,)+OTHER]:
    sub=[p for p in P if p["tslug"]==s]
    if not sub:continue
    note="These products haven't been given a site type yet. They're checked by hand, so the group shrinks over time." if k is None else "Site type is our own reading of each product's name or website, not a GOV.UK category. It may be refined."
    ll=TYPE_SHORT[l] if l in TYPE_SHORT else l.lower()
    ctitle=next(c for c in (f"{l} software for digital waste tracking",f"{l} digital waste tracking software",f"{l} waste tracking software",f"{l} software list") if len(c)<=60)
    cdesc=next(c for c in (f"{len(sub)} {ll} products on GOV.UK's Report receipt of waste software list, A–Z, with price and website where we have checked them.",f"{len(sub)} {ll} products on GOV.UK's Report receipt of waste list, A–Z, with price and website where checked.") if len(c)<=155)
    page(f"{s}/",ctitle,cdesc,
     (lambda h:h.replace("</p></section>","</p>"+BUYERS_JUMP+"</section>",1) if s=="waste-management-general" else h)(hero("Site type",E(l),f"{len(sub)} of the {N} products on GOV.UK's list. {note}"))+(f"<section class='wrap narrow'><p class='small'>{TYPE_NOTE[s]}</p></section>" if s in TYPE_NOTE else "")+f"<section class='wrap'>{sponsor_box('../',s)}{finder('../',sub,False)}</section>"+(BUYERS_GUIDE if s=="waste-management-general" else ""),ld=itemlist(sub,l),kind="CollectionPage")
# ---- Comparison pages (X vs Y). Facts: data/dataset.csv fields + short, attributed notes from each vendor's own public page (read 22 Nov 2026). No ranking, no sponsorship influence.
CMP_READ="22 Nov 2026"
VN={ # slug -> (clean source url, [notes: what the vendor's own page says])
 "wastrio":("https://wastrio.co.uk",["Its page title calls it “Digital Waste Tracking Software for Permitted Waste Receiving Sites”.","Its page description says it is “compatible with Digital Waste Tracking, Report Receipt of Waste”. The rest of the page loads by script and was not readable in our check."]),
 "checkwright":("https://checkwright.co.uk",["Says it is built for UK waste carriers, skip hire operators and receiving sites.","Says it has live production access for Phase 1 submissions, and advertises a 14-day free trial, no contracts and no setup fees."]),
 "weighsoft":("https://www.theaccessgroup.com/en-gb/our-brands/isys/",["The Access Group's Isys page says Weighsoft and Roundsman are the Isys products, now under The Access Group.","Its weighbridge software page text says it helps you manage incoming and outgoing loads and process weights in a few clicks."]),
 "openweigh":("https://openweigh.com",["Describes itself as weighbridge ticketing software, and advertises a 7-day free trial.","Lists customer, product and vehicle databases, and EWC code and waste carrier licence storage."]),
 "cyrus-tms":("https://www.eurora-group.com/what-we-do/transport-management-software",["Eurora Group describes Cyrus TMS as a cloud transport management system for transport operators, sold as software as a service with monthly costs.","Its page lists job input, planning tools, automated pricing and job execution. We did not find a Cyrus page about digital waste tracking in this check."]),
 "wastetrak-360":("https://wastetrak360.co.uk",["Says it is for waste and recycling operators: route planning, digital waste transfer notes, invoicing and a free customer panel.","Lists “DWT integration” to connect an operation to digital waste tracking."]),
 "metal-track":("https://www.metaltrack.co.uk/",["Describes itself as scrap metal management software for dealers, and says it is “Defra approved”. That is the vendor's claim; we have not verified it.","Lists “Automated Submissions to DEFRA and SEPA” under digital waste tracking."]),
 "scrap-tracker":("https://www.scraptracker.co.uk/",["Describes itself as a scrap business system covering purchases, self bills, sales, payments and weighbridge tickets, and advertises a free 7-day trial.","Says it can prepare structured waste movement records to support digital submissions."]),
 "skipm8":("https://www.skipm8.com/",["Says it covers bookings, dispatch, waste transfer notes, DEFRA reporting and invoicing in one system for skip hire and waste operators.","Says invoices can go to Xero, QuickBooks, Sage or FreeAgent."]),
 "skip-tracker":("https://www.skiptracker.co.uk/",["Describes itself as a skip hire management system and shows “DEFRA Digital Waste Tracking Ready!” on its homepage. That is the vendor's claim; we have not verified it.","Advertises £49 + VAT a month for up to 10 users and a free 7-day trial."]),
}
CMP=[("wastrio","checkwright","Wastrio","Checkwright","Wastrio (254 impressions in Search Console, 23 Oct to 19 Nov 2026) and Checkwright are both in our general waste management group and both have a hand-checked website."),
 ("weighsoft","openweigh","Weighsoft","OpenWeigh","Both are in our weighbridges and weighing group, and both have a hand-checked website. Weighsoft had 132 Search Console impressions in the same period."),
 ("cyrus-tms","wastetrak-360","Cyrus TMS","WasteTrak 360","Both are in our haulage and transport management group. Cyrus TMS was one of the product-name searches in Search Console."),
 ("metal-track","scrap-tracker","Metal Track","Scrap Tracker","Both are in our scrap metal group and have similar names, so people often mix them up. Both have a hand-checked website."),
 ("skipm8","skip-tracker","SkipM8","Skip Tracker","Both are in our skip hire group and both have a hand-checked website.")]
BYSLUG={p["slug"]:p for p in P}
for a,b,*_ in CMP:
    assert a in BYSLUG and b in BYSLUG and a in VN and b in VN,(a,b)
CMPOF={}
for a,b,*_ in CMP:CMPOF.setdefault(a,[]).append((a,b));CMPOF.setdefault(b,[]).append((a,b))
def cmp_links(p,pre):
    l=CMPOF.get(p["slug"],[])
    return "<p class='small'>Compare side by side: "+", ".join(f"<a href='{pre}compare/{a}-vs-{b}/'>{E(BYSLUG[a]['name'])} vs {E(BYSLUG[b]['name'])}</a>" for a,b in l)+"</p>" if l else ""
for p in P:
    pre="../../"
    rows_=[("Product (as on GOV.UK)",E(p["name"])),("Provider (as on GOV.UK)",E(p["prov"])),("On GOV.UK's list",f"Yes, list updated {dtxt(LIST_DATE)}: <a href='{LIST}'>see GOV.UK</a>"),("PAT exemption","GOV.UK marks it “exempt for certain PAT scenarios”. Ask the provider which scenarios." if p["pat"] else "None shown on GOV.UK's list"),("Site type (our reading)",f"<a href='{pre}{p['tslug']}/'>{E(p['tlabel'])}</a>"),("Public price",f"{E(p['price'])} (price checked {p['pricedate']}, as shown on the vendor's site, VAT as stated)" if p["price"] else (f"Price on request (vendor's site, checked {p['pricedate']})" if p["por"] else "Not checked yet. Ask the provider.")),("Website",f"<a href='{p['url']}' rel='nofollow noopener'>{E(p['url'])}</a> (hand-checked; may be the provider's company site)" if p["url"] else f"Not found yet. Find the provider on <a href='{LIST}'>GOV.UK's list</a>.")]
    tbl="".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a,b in rows_)
    ld={"@context":"https://schema.org","@type":"SoftwareApplication","name":p["name"],"applicationCategory":"BusinessApplication","publisher":{"@type":"Organization","name":p["prov"]},**({"url":p["url"]} if p["url"] else {})}
    page(f"software/{p['slug']}/",product_title(p),product_desc(p),
     f"<section class='wrap narrow'><p class='small'><a href='{pre}software/'>All software</a> › {E(p['name'])}</p><span class='eyebrow'>Digital waste tracking software · on GOV.UK's list</span><h1>{E(p['name'])}</h1><p class='lede'>by {E(p['prov'])}</p><table class='facts'>{tbl}</table><p class='small'>Being on GOV.UK's list means the provider is listed for the Report receipt of waste service. It is not an endorsement by Defra or by us. Check fit, price and support with the provider before you buy.</p><p><a class='btn ghost' href='{pre}{p['tslug']}/'>More {E(p['tlabel'].lower())} software</a></p>{cmp_links(p,pre)}</section>",ld=ld)
for a,b,na,nb,why in CMP:
    pa,pb=BYSLUG[a],BYSLUG[b];pre="../../"
    def facts(p):
        return [("Provider (as on GOV.UK)",E(p["prov"])),("On GOV.UK's list",f"Yes, list updated {dtxt(LIST_DATE)}"),("PAT exemption","Marked “exempt for certain PAT scenarios” on GOV.UK" if p["pat"] else "None shown on GOV.UK's list"),("Site type (our reading)",E(p["tlabel"])),("Public price",f"{E(p['price'])} (checked {p['pricedate']}, VAT as stated)" if p["price"] else (f"Price on request (checked {p['pricedate']})" if p["por"] else "No public price found yet. Ask the provider.")),("Website",f"<a href='{VN[p['slug']][0]}' rel='nofollow noopener'>{E(VN[p['slug']][0])}</a>" if p["url"] or p["slug"]=="cyrus-tms" else "Not found yet")]
    fa,fb=facts(pa),facts(pb)
    tbl="".join(f"<tr><th scope='row'>{x[0]}</th><td>{x[1]}</td><td>{y[1]}</td></tr>" for x,y in zip(fa,fb))
    def notes(p):
        u,ns=VN[p["slug"]]
        return f"<h3><a href='{pre}software/{p['slug']}/'>{E(p['name'])}</a></h3><ul>{''.join(f'<li>{E(n)}</li>' for n in ns)}</ul><p class='small'>Source: <a href='{u}' rel='nofollow noopener'>vendor's own page</a>, read {CMP_READ}. Vendor claims, not our checks.</p>"
    title=f"{na} vs {nb}: digital waste tracking software";desc=f"{na} vs {nb}: GOV.UK listing, site type, public price and website side by side, from our dataset and each vendor's site."
    if len(title)>60:title=f"{na} vs {nb}: waste tracking software"
    if len(desc)>155:desc=f"{na} vs {nb}: GOV.UK listing, site type, price and website side by side."
    assert len(title)<=60 and len(desc)<=155,(title,desc)
    others=" ".join(f"<a class='btn ghost' href='{pre}compare/{x[0]}-vs-{x[1]}/'>{E(BYSLUG[x[0]]['name'])} vs {E(BYSLUG[x[1]]['name'])}</a>" for x in [(c[0],c[1]) for c in CMP if (c[0],c[1])!=(a,b)])
    body=(f"<section class='wrap narrow'><p class='small'><a href='{pre}compare/'>Compare software</a> › {E(na)} vs {E(nb)}</p><span class='eyebrow'>Side by side · neutral</span><h1>{E(na)} vs {E(nb)}</h1>"
     f"<p class='lede'>Both products are on GOV.UK's list of software providers for the Report receipt of waste service. This page puts our dataset facts next to each other. It does not say which is better.</p>"
     f"<p class='small'>Why these two: {E(why)} The column order is not a ranking. No payment or sponsorship affects what is shown here.</p>"
     f"<table class='facts' style='overflow-wrap:anywhere;word-break:break-word;table-layout:fixed;width:100%'><thead><tr><th scope='col'>Fact</th><th scope='col'>{E(na)}</th><th scope='col'>{E(nb)}</th></tr></thead><tbody>{tbl}</tbody></table>"
     f"<h2>What each vendor's own site says</h2>{notes(pa)}{notes(pb)}"
     f"<h2>Questions to ask both providers</h2><ul><li>Does it submit to the Report receipt of waste service for your site type, and is that included in the price?</li><li>What does it cost for your number of sites, users or vehicles, and is VAT extra?</li><li>Can you try it first, and what support do you get?</li></ul>"
     f"<p>GOV.UK's guidance: <a href='{RRW}'>Report receipt of waste</a>, and <a href='{CHECK}'>check if you need to report the waste you receive</a>. The provider list is <a href='{LIST}'>here</a>.</p>"
     f"<p class='small'><strong>Not an endorsement.</strong> Being on GOV.UK's list is not an endorsement by Defra or by us. Prices and features change: check everything with the vendor before you buy. Not legal advice.</p>"
     f"<p>{others}</p></section>")
    page(f"compare/{a}-vs-{b}/",title,desc,body)
page("compare/","Compare digital waste tracking software, side by side","Neutral side-by-side comparisons of products on GOV.UK's Report receipt of waste list: dataset facts and vendor links, no rankings.",
 hero("Side by side · neutral","Compare <em>software</em>","Five pairs of similar products from GOV.UK's Report receipt of waste list. Facts only, with vendor sources. Not rankings, and not endorsements.")+
 "<section class='wrap narrow'><ul>"+"".join(f"<li><a href='../compare/{a}-vs-{b}/'>{E(na)} vs {E(nb)}</a> <span class='small'>({E(BYSLUG[a]['tlabel'])})</span></li>" for a,b,na,nb,_ in CMP)+f"</ul><p class='small'>Want another pair? <a href='../contact/'>Tell us</a>. See <a href='../about-methodology/'>how we build the list</a>. Not an endorsement of any product; check with the vendor.</p></section>")
def guide(path,title,desc,eyebrow,h1,body,label=""):
    page(path,title,desc,f"<section class='wrap narrow'><span class='eyebrow'>{eyebrow}</span>{label}<h1>{h1}</h1><p class='small'>Last checked against GOV.UK {dtxt(datetime.date.fromisoformat(UPDATED))}. Not legal advice; check your duties with your regulator.</p>{body}<p><a class='btn' href='{'../'*path.count('/')}'>Find software</a></p></section>",kind="Article")
guide("what-is-digital-waste-tracking/","What is digital waste tracking? Dates and who it applies to | Waste Tracking Finder","Plain-English guide to UK digital waste tracking: who must report the waste they receive, when, and how, quoted from GOV.UK.","Guide","What is <em>digital waste tracking</em>?",
 "<h2>Who must report now</h2>"+q("If you are licensed or permitted to receive controlled waste, you will need to enter details of every load you receive using the ‘Report receipt of waste’ service.",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 q("If you receive waste in England or Wales, you must use the service from 1 October 2026.",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 "<h2>How fast</h2>"+q("You must submit records within 2 working days (excluding weekends and bank holidays), starting on the day after you receive the waste.",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 "<h2>Paper notes carry on for now</h2>"+q("This means you must continue to complete waste transfer notes, Annex VII forms and hazardous waste consignment notes (where required).",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 "<h2>Timeline</h2><ul><li>1 Oct 2026: receiving sites in England and Wales (in force).</li><li>1 Jan 2027: receiving sites in Scotland and Northern Ireland. <a href='../scotland-ni-1-january-2027/'>Guide</a></li><li>31 Jan 2027: first £26 service charge due. <a href='../report-receipt-of-waste/'>Guide</a></li><li>Expected July 2027: carrier, broker and dealer registration in England starts being replaced by permits and registered exemptions. This is separate from digital waste tracking. <a href='../waste-carrier-permits/'>Guide</a></li><li>Oct 2027: carriers, brokers and dealers, <strong>is a plan, not a legal duty yet</strong>. <a href='../carriers-brokers-dealers-2027/'>Guide</a></li></ul>"
 "<p>Choosing software for a general waste management business? Read our <a href='/waste-management-general/#buyers-guide'>buyer's guide to waste management software</a>.</p>")
guide("report-receipt-of-waste/","Report receipt of waste: API or spreadsheet, and the £26 charge | Waste Tracking Finder","How to send data to the Report receipt of waste service by software (API) or spreadsheet, and the £26 a year charge due 31 January 2027.","Guide","Report receipt of waste: <em>API or spreadsheet</em>",
 q("You do not have to choose one method – you can submit your data using a combination of the API and spreadsheet.",RRW,"Report receipt of waste")+
 "<h2>Software (API)</h2>"+q("If you want to use the API , your organisation must have waste specific software. Your software provider will need to connect it to Defra ’s Receipt of Waste API .".replace(" ,",",").replace(" ’","’").replace(" .","."),RRW,"Report receipt of waste")+f"<p>That's the list this site covers: <a href='../'>all {N} products</a>.</p>"+
 "<h2>Spreadsheet</h2>"+q("You cannot use your own spreadsheet or make format changes to Defra’s version.",RRW,"Report receipt of waste")+
 "<h2>The charge</h2>"+q("The service costs £26 per year for each organisation on your account. The charge covers all waste-receiving sites that organisation has. The first payment is due by 31 January 2027.",RRW,"Report receipt of waste"))
guide("scotland-ni-1-january-2027/","Digital waste tracking in Scotland and Northern Ireland: 1 January 2027 | Waste Tracking Finder","Receiving sites in Scotland and Northern Ireland must report waste digitally from 1 January 2027, per GOV.UK.","Deadline · 1 Jan 2027","Scotland and Northern Ireland: <em>1 January 2027</em>",
 INTRO+q("January 2027 – service mandatory for receiving site operators in Northern Ireland and Scotland",DEV,"Developing the digital waste tracking service")+"<p>For questions about your duties, GOV.UK points to SEPA in Scotland and DAERA in Northern Ireland (source: <a href='"+RRW+"'>Report receipt of waste</a>).</p>")
guide("carriers-brokers-dealers-2027/","Digital waste tracking for carriers, brokers and dealers: Oct 2027 is a plan, not a legal duty yet | Waste Tracking Finder","Defra plans to make digital waste tracking mandatory for waste collectors from October 2027. This is a plan, not a legal duty yet.","Oct 2027 · is a plan, not a legal duty yet","Carriers, brokers and dealers: <em>October 2027</em>",
 "<div class='warn'><strong>Oct 2027 is a plan, not a legal duty yet.</strong> This date comes from a Defra policy paper, and it could change.</div>"+
 q("from autumn 2026 – digital waste tracking service to be available to an invited group of waste collectors in increasing numbers (private beta phase)",DEV,"Developing the digital waste tracking service")+q("from spring 2027 – digital waste tracking service to be available publicly for all waste collectors (public beta phase)",DEV,"Developing the digital waste tracking service")+q("from October 2027 – digital waste tracking service mandatory for waste collectors",DEV,"Developing the digital waste tracking service")+
 "<p>On the spreadsheet route:</p>"+q("We currently expect it to remain in place until at least October 2027.",DEV,"Developing the digital waste tracking service")+
 "<p>Separate from digital waste tracking: Defra is replacing registration for carriers, brokers and dealers in England with permits and registered exemptions (<a href='https://www.gov.uk/government/publications/reforming-the-waste-carrier-broker-and-dealer-system/reforming-the-waste-carrier-broker-and-dealer-system'>Defra policy paper</a>). See <a href='../waste-carrier-permits/'>waste carrier permits in England</a>.</p>",label="<span class='tag warn-tag'>Is a plan, not a legal duty yet</span>")
guide("penalties/","Digital waste tracking penalties: £1,000 fixed and unlimited variable | Waste Tracking Finder","The penalties for not following the digital waste tracking rules in England and Wales, quoted from GOV.UK.","Guide","Digital waste tracking <em>penalties</em>",
 q("You will be committing an offence if you do not comply with the rules. This includes rules on deadlines, outages, written records, correcting errors, digital exclusion and making accurate records using the service.",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 "<p>GOV.UK lists these possible outcomes: “compliance notice”, “enforcement cost recovery notice”, “variable monetary penalty of an unlimited amount”, “fixed monetary penalty of £1,000” and “criminal prosecution and, if convicted, an unlimited fine” (<a href='"+CHECK+"'>source</a>).</p>"+
 q("You could also face up to 2 years in prison if you knowingly make false or misleading statements or records to regulators.",CHECK,"Digital waste tracking: check if you need to report the waste you receive")+
 q("If you receive a notice of intention to serve a monetary penalty, you have 28 days to submit a written objection to your regulator.",CHECK,"Digital waste tracking: check if you need to report the waste you receive"))
# ---- Waste carrier permits (D-035, with D-041 as a separate section). Drafted 12 Dec 2026; HELD, not pushed. Needs Matthew's yes to publish.
PERMITS_CHECKED="2026-12-12"
PP="https://www.gov.uk/government/publications/reforming-the-waste-carrier-broker-and-dealer-system/reforming-the-waste-carrier-broker-and-dealer-system"
SI="https://www.legislation.gov.uk/uksi/2026/873/made"
SI1="https://www.legislation.gov.uk/uksi/2026/873/regulation/1/made"
SI28="https://www.legislation.gov.uk/uksi/2026/873/regulation/28/made"
SI30="https://www.legislation.gov.uk/uksi/2026/873/regulation/30/made"
EM="https://www.legislation.gov.uk/uksi/2026/873/pdfs/uksiem_20260873_en_001.pdf"
REG24="https://www.legislation.gov.uk/uksi/2011/988/regulation/24"
REGPG="https://www.gov.uk/register-renew-waste-carrier-broker-dealer-england"
PUBREG="https://environment.data.gov.uk/public-register/view/search-waste-carriers-brokers"
EAOPEN="https://www.gov.uk/search/policy-papers-and-consultations?organisations%5B%5D=environment-agency&content_store_document_type%5B%5D=open_consultations"
WEX="https://www.gov.uk/government/publications/waste-exemptions-how-to-choose-register-and-pay/waste-exemptions-new-rules-from-january-2027"
WEXC="https://www.gov.uk/government/collections/waste-exemption-guides"
MR34="https://www.gov.uk/government/consultations/metal-recycling-facilities-standard-rules-consultation-34"
NRW="https://naturalresourceswales.gov.uk/permits-and-permissions/waste-permitting/register-as-a-waste-carrier-broker-or-dealer/?lang=en"
SEPA="https://www.sepa.org.uk/regulation/authorisations/easr-authorisations/make-an-application/transporting-waste-or-acting-as-a-broker-or-dealer-of-waste/"
DAERA="https://www.daera-ni.gov.uk/articles/registration-carriers-and-brokers"
DOC="https://www.gov.uk/government/publications/waste-duty-of-care-code-of-practice"
def qs(text,src,label,host="GOV.UK"):return f"<blockquote>“{E(text)}”<cite class='small'>Source: <a href='{src}'>{E(label)}</a> ({host})</cite></blockquote>"
PPL="Reforming the waste carrier, broker and dealer system"
PERMITS_BODY=(
"<section class='wrap narrow'><span class='eyebrow'>Guide · England</span><span class='tag warn-tag'>In law. Guidance and fees not published yet</span>"
"<h1>Waste carrier permits in England: <em>expected July 2027</em></h1>"
"<p class='small'>Last checked against GOV.UK and legislation.gov.uk on 12 December 2026. Not legal advice; check your duties with the Environment Agency.</p>"
"<h2>The short version</h2><ul>"
f"<li>England is replacing waste carrier, broker and dealer registration with a ‘standard rules’ environmental permit or a registered exemption (<a href='{PP}'>Defra policy paper</a>; <a href='{SI}'>SI 2026/873</a>).</li>"
f"<li>The regulations were made on 22 July 2026. Working from their commencement wording, we expect the main rules to start on 22 July 2027. GOV.UK does not state that date. The working is <a href='#start'>below</a>.</li>"
f"<li>Today, GOV.UK's <a href='{REGPG}'>register or renew page</a> still tells carriers, brokers and dealers in England to register.</li>"
f"<li>Defra says upper tier registrants switch when their registration is due for renewal, and lower tier registrants within 12 months of the system going live (<a href='{PP}'>policy paper</a>).</li>"
"<li>The Environment Agency has not published application guidance or fees yet. See the box below.</li>"
"<li>Wales, Scotland and Northern Ireland have their own rules.</li></ul>"
"<h2>Not yet published, last checked 12 December 2026</h2>"
"<div class='warn'><strong>As of 12 December 2026, these are not published:</strong><ul>"
f"<li><strong>Environment Agency guidance on how to apply</strong> for a permit or register an exemption. The explanatory memorandum to the regulations says the Environment Agency will publish it before the rules start (<a href='{EM}'>paragraph 8.2</a>).</li>"
f"<li><strong>Permit and exemption fees.</strong> Defra says the Environment Agency will consult on charges separately (<a href='{PP}'>policy paper</a>). On 12 December 2026 we found no such consultation among the Environment Agency's <a href='{EAOPEN}'>open consultations on GOV.UK</a>.</li>"
f"<li><strong>The detail of the standard rules permits</strong>, such as the risk levels, volume limits and competence modules. Defra says these will come in a later Environment Agency consultation (<a href='{PP}'>policy paper</a>).</li></ul>"
f"<p>Until then, today's registration fees still apply (see <a href='#costs'>what it costs today</a>). We will update this page when any of these appear.</p></div>"
"<h2 id='start'>When do the new rules start?</h2>"
f"<p>No GOV.UK page gives a calendar date, so here is our working. The regulations were made on 22 July 2026 (<a href='{SI}'>SI 2026/873</a>). Regulation 1(2) says:</p>"
+qs("This regulation and regulations 2, 27 to 31 come into force on the 21st day after the day on which the Regulations are made and the remainder of the Regulations come into force at the end of the period of 12 months beginning with the day on which these Regulations are made.",SI1,"SI 2026/873, regulation 1","legislation.gov.uk")+
"<p>Counting from 22 July 2026, the 21st day after is 12 August 2026, and a period of 12 months beginning on 22 July 2026 ends at the end of 21 July 2027. On that reading the main rules start on 22 July 2027. This is our arithmetic, not an official statement, so check the date with the Environment Agency.</p>"
"<table class='facts'><tbody>"
f"<tr><th scope='row'>22 Jul 2026</th><td>The regulations were made (<a href='{SI}'>SI 2026/873</a>).</td></tr>"
f"<tr><th scope='row'>12 Aug 2026 (our working)</th><td>The transitional rules in regulations 27 to 31 came into force (<a href='{SI1}'>regulation 1(2)</a>).</td></tr>"
f"<tr><th scope='row'>22 Jul 2027 (our working)</th><td>The remaining rules, including the permit and registered exemption system, start (<a href='{SI1}'>regulation 1(2)</a>).</td></tr>"
"</tbody></table>"
"<h2>What replaces what</h2>"
f"<p>Defra's policy paper says registrations will be replaced with “a ‘standard rules’ environmental permit or a registered exemption”. There will be three permit types: waste controller only, waste transporter only, and a combined controller-transporter permit (<a href='{PP}'>policy paper</a>). Defra's examples:</p><ul>"
f"<li><strong>Transporters:</strong> hauliers, contractors and delivery drivers.</li><li><strong>Controllers:</strong> brokers, dealers, consultants and waste sites.</li><li><strong>Controller-transporters:</strong> skip companies, waste collection companies and waste sites that also transport waste.</li></ul>"
f"<p>Permits will last 3 years, and registered exemptions will need re-registering every 3 years (<a href='{PP}'>policy paper</a>). Which one applies depends on what you do, how much, and what waste. The policy paper says the Environment Agency will consult on volume limits, so we do not list them here.</p>"
"<h2>Who switches, and when</h2>"
"<h3>Upper tier</h3>"
+qs("Once the new system is ‘live’, those with an existing upper-tier registration will be required to apply for the relevant permit when their registration is due for renewal, thereby naturally creating a staggered approach over 3 years.",PP,PPL)+
f"<p>The policy paper says the Environment Agency will notify upper-tier registrants. The regulations say other registrants need a permit or registered exemption “on the day after the date on which that carrier, broker or dealer’s registration was scheduled to expire” (<a href='{SI28}'>regulation 28(2)</a>).</p>"
"<h3>Lower tier</h3>"
+qs("Those with existing lower tier-registrations, where there is no requirement to renew, and who will be required to either register an exemption or apply for a permit, must do so within 12 months of the system going ‘live’. After this time, their lower-tier registration will cease to exist.",PP,PPL)+
f"<p>The regulations word this differently. Regulation 28(1) covers a “specified person”, who “is not required to do so until the end of the period of 12 months beginning with the day on which Part 2 of these Regulations comes into force” (<a href='{SI28}'>regulation 28(1)</a>). The definition of “specified person” is in <a href='{REG24}'>regulation 24(5) of the Waste (England and Wales) Regulations 2011</a>. It includes charities and voluntary organisations, waste collection and disposal authorities, carriers that only transport waste they produced themselves (except construction or demolition waste), and carriers of only animal by-products, mine or quarry waste or agricultural waste.</p>"
f"<p>We have not found official guidance saying that “lower tier” and “specified person” are exactly the same group, so check which applies to you with the Environment Agency. That is 12 months from the day Part 2 starts. No official source gives a calendar date for it yet.</p>"
"<h3>New applicants, and a few other cases</h3>"
+qs("New applicants (who do not already hold an upper- or lower-tier registration) will be required to apply for a permit or register an exemption (whichever is applicable) from the date the new system goes live.",PP,PPL)+
f"<p>Regulation 28(3) also says some carriers who are not required to be registered today must have a permit or registered exemption on the day Part 2 starts, if the new rules require one of them (<a href='{SI28}'>regulation 28(3)</a>). Regulation 30 covers timing. If you apply more than three months before your compliance date, your registration stays in force while the application is decided. If you apply later, it stays in force only until the earlier of the decision and your compliance date (<a href='{SI30}'>regulation 30</a>).</p>"
"<h2>Getting a permit: what Defra has said so far</h2><ul>"
f"<li>The 3-year permits will need “a single, up-front payment”, made up of an application fee and a subsistence fee (<a href='{PP}'>policy paper</a>).</li>"
f"<li>“Mandatory technical competence will be introduced for the permit holder and any nominated persons within the business”, with two routes: individual and workplace based (<a href='{PP}'>policy paper</a>).</li>"
f"<li>For the individual route, Defra's current expectation is an e-learning course and then an in-person test, similar to the current CIWM (WAMITAB) assessment for site permits, although the content may differ (<a href='{PP}'>policy paper</a>). That is not final.</li>"
f"<li>The regulator will not grant a permit to someone it thinks will not operate in line with it. That may include people with more serious unspent convictions (<a href='{PP}'>policy paper</a>).</li></ul>"
+qs("Further detail on the types of standard rules permits and the conditions of these will be outlined in a subsequent Environment Agency consultation.",PP,PPL)+
"<h2 id='costs'>What it costs today</h2>"
f"<p>These are today's registration fees, which still apply until the new system starts (<a href='{REGPG}'>GOV.UK</a>):</p><ul>"
"<li>Registering costs £191.02. It is usually free if you only transport waste you produce yourself.</li>"
"<li>Renewing an upper tier registration, every 3 years, costs £130.25. Lower tier registrations do not need renewing.</li>"
"<li>Changing what your organisation does costs £49.62.</li></ul>"
f"<p>Permit and exemption fees have not been published. Defra says they will be proportionate to the size and activities of the business, and that the Environment Agency will consult on them separately before they are final (<a href='{PP}'>policy paper</a>).</p>"
"<h2>Wales, Scotland and Northern Ireland</h2>"
f"<p>GOV.UK says there is a different process for registering in Northern Ireland, Scotland and Wales (<a href='{REGPG}'>register or renew page</a>). The explanatory memorandum to SI 2026/873 says the existing registration regime “continues to apply in relation to Wales” (<a href='{EM}'>paragraph 6.5</a>). For the other nations, go to the regulator:</p><ul>"
f"<li>Wales: <a href='{NRW}'>Natural Resources Wales, register or renew as a waste carrier, broker or dealer</a></li>"
f"<li>Scotland: <a href='{SEPA}'>SEPA, transporting waste or acting as a broker or dealer of waste</a></li>"
f"<li>Northern Ireland: <a href='{DAERA}'>DAERA, registration of carriers and brokers</a></li></ul>"
"<h2>Checking a carrier</h2>"
f"<p>If you hire someone to take your waste, the register is the place to check. GOV.UK says registered carriers, brokers and dealers appear in the public register (<a href='{REGPG}'>GOV.UK</a>), which you can search on the <a href='{PUBREG}'>public register of waste carriers, brokers and dealers</a>. Its own warning reads:</p>"
+qs("You could be fined if you give your waste to someone who is not registered to take it.",PUBREG,"Register of Waste Carriers, Brokers and Dealers","Environment Agency public registers")+
f"<p>Waste producers have a duty of care for their waste (<a href='{PP}'>policy paper</a>). The statutory guidance is the <a href='{DOC}'>waste duty of care code of practice</a>.</p>"
"<h2>Not the same as digital waste tracking</h2>"
f"<p>Permits are about who may carry or arrange waste (<a href='{PP}'>policy paper</a>). Digital waste tracking is a separate duty about reporting waste you receive (<a href='{CHECK}'>GOV.UK</a>). For waste collectors, Defra's plan for the tracking service is October 2027, and that is a plan, not a legal duty yet (<a href='{DEV}'>Defra policy paper</a>). See our guide to <a href='../carriers-brokers-dealers-2027/'>carriers, brokers and dealers and digital waste tracking</a>, or <a href='../what-is-digital-waste-tracking/'>what digital waste tracking is</a>. To compare tracking software, see the <a href='../software/'>full A to Z list</a>.</p>"
"<h2 id='exemptions'>Waste exemptions are changing too: a separate change</h2>"
f"<p>This is a different change from the carrier rules above. GOV.UK says a waste exemption is “a waste management activity that is exempt from needing an environmental permit” (<a href='{WEXC}'>waste exemption guides</a>). It is not the new “registered exemption” for carriers, brokers and dealers. GOV.UK's page on the changes covers England only; exemption holders in Wales, Scotland and Northern Ireland are not affected (<a href='{WEX}'>GOV.UK</a>).</p><ul>"
f"<li><strong>6 January 2027:</strong> the reforms, approved by Parliament, come into force.</li>"
f"<li><strong>6 April 2027:</strong> exemptions T8 (mechanically treating end-of-life tyres), T9 (recovering scrap metal) and U16 (using depolluted end-of-life vehicles for parts) are withdrawn, and you need a permit instead. You can keep working under the exemption while a permit application is processed, if you applied before 6 April 2027. T9 holders who need more time can see RPS 385 and notify the Environment Agency.</li>"
f"<li><strong>6 July 2027:</strong> if you have more than one exemption at a site, storage for each waste type is limited to the lowest amount in those exemptions. Operators with waste operation or installation permits, and exemptions technically connected to the permitted activity, must vary the permit to include them, or stop the exempt activities.</li></ul>"
f"<p>All of the above is from <a href='{WEX}'>GOV.UK: Waste exemptions, new rules from January 2027</a> (updated 9 December 2026).</p>"
f"<p>The Environment Agency is also consulting on proposed changes to standard rules permits for metal recycling facilities. The consultation opened on 1 December 2026 and closes on 9 February 2027 (<a href='{MR34}'>GOV.UK</a>). If you work in scrap metal or vehicle dismantling, our <a href='../scrapyards-metal/'>scrap metal software list</a> is the part of this site most likely to be relevant to you.</p>"
"<h2>Questions</h2>"
"<h3>Do I need a waste carrier permit now?</h3>"
f"<p>Not yet, as far as GOV.UK's pages show. Its <a href='{REGPG}'>register or renew page</a> still describes registration, and the main permit rules start on the date worked out above. Check your own position with the Environment Agency.</p>"
"<h3>When do the new rules start?</h3>"
f"<p>We expect 22 July 2027, from the commencement wording of <a href='{SI1}'>SI 2026/873</a>. GOV.UK does not state a date. See <a href='#start'>our working</a>.</p>"
"<h3>Will I need a permit or a registered exemption?</h3>"
f"<p>It depends on what you do. Defra's policy paper gives examples: farmers transporting their own agricultural waste will only need a registered exemption, while companies transporting agricultural waste for others will need a permit. It also says volume limits will come from the Environment Agency's consultation (<a href='{PP}'>policy paper</a>). Those limits are not published yet.</p>"
"<h3>What happens to my upper tier registration?</h3>"
f"<p>Defra says you will need to apply for the relevant permit when your registration is due for renewal, and that the Environment Agency will notify upper tier registrants (<a href='{PP}'>policy paper</a>).</p>"
"<h3>What about lower tier?</h3>"
f"<p>Defra says lower tier registrants must register an exemption or apply for a permit within 12 months of the system going live (<a href='{PP}'>policy paper</a>). The regulations use the term “specified person”; see <a href='#start'>above</a>.</p>"
"<h3>How much will a permit cost?</h3>"
f"<p>The fees have not been published. Today's registration fees are listed <a href='#costs'>above</a> (<a href='{REGPG}'>GOV.UK</a>).</p>"
"<h3>Will I need a qualification?</h3>"
f"<p>Defra says mandatory technical competence will be introduced for the permit holder and nominated persons, with two routes. The details are due in a later consultation (<a href='{PP}'>policy paper</a>).</p>"
"<h3>Does this apply in Wales, Scotland and Northern Ireland?</h3>"
f"<p>The permit system described here is for England. The explanatory memorandum says the existing registration regime continues in Wales (<a href='{EM}'>paragraph 6.5</a>), and GOV.UK says Scotland and Northern Ireland have different processes (<a href='{REGPG}'>GOV.UK</a>). Regulator pages: <a href='{NRW}'>Wales</a>, <a href='{SEPA}'>Scotland</a> and <a href='{DAERA}'>Northern Ireland</a>.</p>"
"<h3>How do I check a carrier is registered?</h3>"
f"<p>Use the <a href='{PUBREG}'>public register</a>.</p>"
"<h2>Sources and last checked</h2>"
"<p class='small'>All checked on 12 December 2026. Nothing on this page is legal advice. This site is independent and is not run by Defra, the Environment Agency or any regulator; see our <a href='../disclaimer/'>disclaimer</a> and <a href='../about-methodology/'>how we check things</a>.</p><ul class='small'>"
f"<li><a href='{PP}'>Reforming the waste carrier, broker and dealer system</a> (Defra policy paper, published 22 August 2025)</li>"
f"<li><a href='{SI}'>The Environmental Permitting (Waste Controlling or Transporting) and Relevant Functions of Primary Authorities (Amendment) (England) Regulations 2026</a> (SI 2026/873, made 22 July 2026)</li>"
f"<li><a href='{EM}'>Explanatory memorandum to SI 2026/873</a> (PDF)</li>"
f"<li><a href='{REG24}'>Waste (England and Wales) Regulations 2011, regulation 24</a></li>"
f"<li><a href='{REGPG}'>Register or renew as a waste carrier, broker or dealer</a> (GOV.UK)</li>"
f"<li><a href='{PUBREG}'>Public register of waste carriers, brokers and dealers</a> (Environment Agency)</li>"
f"<li><a href='{EAOPEN}'>Open Environment Agency consultations</a> (GOV.UK)</li>"
f"<li><a href='{WEX}'>Waste exemptions: new rules from January 2027</a> and <a href='{WEXC}'>waste exemption guides</a> (GOV.UK)</li>"
f"<li><a href='{MR34}'>Metal recycling facilities: standard rules consultation 34</a> (GOV.UK)</li>"
f"<li><a href='{DOC}'>Waste duty of care code of practice</a> (GOV.UK)</li>"
f"<li><a href='{CHECK}'>Digital waste tracking: check if you need to report the waste you receive</a> and <a href='{DEV}'>Developing the digital waste tracking service</a> (GOV.UK)</li></ul>"
"<p><a class='btn' href='../'>Find software</a></p></section>")
page("waste-carrier-permits/","Waste carrier permits in England: expected July 2027 | Waste Tracking Finder","England is replacing waste carrier registration with permits and registered exemptions. What is in law, what is not published yet. Checked 12 Dec 2026.",PERMITS_BODY,kind="Article",modified=PERMITS_CHECKED)
def simple(path,title,desc,eyebrow,h1,body):page(path,title,desc,f"<section class='wrap narrow prose'><span class='eyebrow'>{eyebrow}</span><h1>{h1}</h1>{body}</section>")
simple("about-methodology/","How we build the list: methodology | Waste Tracking Finder","How Waste Tracking Finder sources, orders and checks its listings.","About","How we build <em>the list</em>",
 f"<p>Waste Tracking Finder is independent. It's run by {ENTITY} and is not run by, affiliated with or endorsed by Defra or any regulator. We never describe a product as “approved by Defra”; we say it is on GOV.UK's list of software providers.</p><h2>Source</h2><p>Every product and provider comes from GOV.UK's <a href='{LIST}'>Report receipt of waste: choose a software provider</a>, list updated {dtxt(LIST_DATE)} ({N} products, {NPROV} providers); we last checked our copy against it on {dtxt(datetime.date.fromisoformat(UPDATED))}. Names are shown exactly as GOV.UK writes them. If GOV.UK removes a product, we remove it.</p><h2>What we add</h2><ul><li><strong>Site type</strong> ({TYPED} of {N}): our reading of the product's name or its vendor's website, last updated 16 Nov 2026. {N-TYPED} are “Other / not yet categorised” and don't appear in any type filter.</li><li><strong>Websites</strong> ({URLS} of {N}): found by hand and checked on 19 Oct 2026, with further checks on 16 Nov 2026. Some are the provider's company site. Where we haven't found one, we link to GOV.UK's list rather than guess.</li><li><strong>Prices</strong> ({PRICED} of {N}): only prices we read on the vendor's own site, as shown (VAT as stated), each with the date we checked it.</li><li><strong>PAT exemptions</strong> ({PATN}): copied from GOV.UK's list. We don't know which scenarios apply.</li></ul><h2>Order and sponsorship</h2><p>Lists are A–Z by product name, the same for everyone. Sponsored listings are labelled “Sponsored”, shown in a separate box, use rel=\"sponsored\", and never change the order or contents of any list or guide. If we ever use affiliate links, we'll say so next to the link.</p><h2>Errors</h2><p>Spotted a mistake? Contact {contact()}.</p>")
simple("sponsor/","List your software: sponsored listings | Waste Tracking Finder","Sponsored listings for providers on GOV.UK's Report receipt of waste software list.","For providers","List your <em>software</em>",
 f"<p>Every product on GOV.UK's list already has a free page here, A–Z. A sponsored listing adds a labelled box at the top of the finder and your type page.</p><ul><li>Always labelled “Sponsored”, with rel=\"sponsored\".</li><li>Never changes the order of any list or our guides.</li><li>Only for products on GOV.UK's list.</li></ul><h2>Price</h2><p><strong>£29 a month</strong> for each of the first 5 sponsored listings, then <strong>£49 a month</strong>. The first five sponsors keep the £29 a month price for as long as their listing stays live. Billed monthly through Stripe; cancel any time. Every sponsored listing is labelled “Sponsored” and never changes the order of any list.</p><p><a class='btn' href='https://buy.stripe.com/eVq8wQcq0ct82et6dta3u01' rel='nofollow'>Book a founding listing, £29 a month</a></p><p class='small'>Payment is taken securely by Stripe. Your listing goes live once we've checked the product is on GOV.UK's list.</p><p>To ask about a listing or correct your free page, contact {contact()}.</p>")
simple("newsletter/","Waste tracking countdown newsletter | Waste Tracking Finder","Get GOV.UK list changes and deadline reminders for digital waste tracking.","Newsletter","Waste tracking <em>countdown</em>",
 "<p>Short emails when GOV.UK's software list changes and before key dates: 1 January 2027 (Scotland and Northern Ireland) and 31 January 2027 (first £26 charge).</p><div class='kit'><script async data-uid=\"a32b61c615\" src=\"https://mtd-finder.kit.com/a32b61c615/index.js\"></script></div><p class='small'>Double opt-in: you'll get an email to confirm. Unsubscribe any time. See our <a href='../privacy/'>privacy policy</a>.</p>")
page("newsletter/confirmed/","You're confirmed | Waste Tracking Finder","Your Waste Tracking Finder newsletter subscription is confirmed.","<section class='wrap narrow prose'><span class='eyebrow'>Newsletter</span><h1>You're <em>confirmed</em></h1><p>Thanks for confirming your email. You're now on the Waste Tracking Finder newsletter. We'll email you when GOV.UK's software list changes and before key dates: 1 January 2027 (Scotland and Northern Ireland) and 31 January 2027 (first £26 charge).</p><p>You can unsubscribe at any time with the link in every email. See our <a href='../../privacy/'>privacy policy</a>.</p><p><a class='btn' href='../../'>Find waste tracking software</a></p></section>",sitemap=False,noindex=True)
simple("disclaimer/","Disclaimer | Waste Tracking Finder","Disclaimer for Waste Tracking Finder.","Legal","Disclaimer",f"<p>Waste Tracking Finder is an independent information site, not legal or compliance advice. It is not run by, affiliated with or endorsed by Defra, the Environment Agency, Natural Resources Wales, SEPA, DAERA or any government body. Product details come from GOV.UK's public list and vendors' own websites and can change. Always check with GOV.UK, your regulator or the provider before relying on them.</p>")
simple("contact/","Contact | Waste Tracking Finder","Contact Waste Tracking Finder.","Contact","Contact",f"<p>{ENTITY}<br>Business address: {ADDRESS}</p><p>Email: {contact()}</p><p>For questions about your legal duties, contact your regulator; GOV.UK lists them on <a href='{RRW}'>Report receipt of waste</a>.</p>")
simple("privacy/","Privacy policy | Waste Tracking Finder",f"How Waste Tracking Finder, run by {ENTITY}, handles personal data under UK GDPR.","Legal","Privacy policy",
 f"<p class='small'>Last updated {PRIVACY_UPDATED}.</p><h2>Who we are</h2><p>Waste Tracking Finder is run by {ENTITY}, a UK sole trader. Business address: {ADDRESS}. For UK data protection law (the UK GDPR and the Data Protection Act 2018), Matthew Snow is the data controller. Contact: {contact()}. Matthew Snow is registered with the Information Commissioner's Office (ICO), registration number {ICO}. You can check this on the <a href='https://ico.org.uk/ESDWebPages/Search'>ICO register</a>.</p><h2>Browsing the site</h2><p>We don't use advertising or tracking cookies, and this site sets no cookies of its own. The search and filters run in your browser. The site is hosted by GitHub Pages (GitHub, Inc.), which processes technical information such as your IP address to deliver and secure the site. See <a href='https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement'>GitHub's privacy statement</a>. Our lawful basis is legitimate interests in running a secure, working website.</p><h2>Businesses we list</h2><p>We list products and providers from GOV.UK's public list. A few providers may be sole traders, so a listing can include a person's trading name. We use this public business information on the basis of legitimate interests in helping waste businesses find software. To correct or query your listing, contact us.</p><h2>If you email us</h2><p>We use your email address and message to reply, on the basis of legitimate interests, and keep correspondence normally no more than two years.</p><h2>Sponsors and payments</h2><p>If you buy a sponsored listing, payment is taken by Stripe, which collects your card details directly. We never see your full card number. We use your name, business name, email, billing address and payment status to provide the listing and keep accounts (lawful basis: contract and legal obligation). Payment and accounting records are kept for at least 5 years after the 31 January deadline for the tax year they relate to, which is GOV.UK's guidance for sole traders (<a href='https://www.gov.uk/self-employed-records/how-long-to-keep-your-records'>GOV.UK</a>). See <a href='https://stripe.com/gb/privacy'>Stripe's privacy policy</a>.</p><h2>Business contacts we approach</h2><p>Now and then we email software providers that appear on <a href='{LIST}'>GOV.UK's public list of software providers</a> for the Report receipt of waste service, to tell them about the site, check their listing details or discuss a sponsored listing. We use only business contact details they publish themselves on their own websites, such as a role inbox or contact form, on the basis of legitimate interests in telling relevant organisations about the site. We don't record the names of individuals. We keep a record of who we contacted and when, and if you ask us not to contact you again, we add you to a suppression list and won't. Contact: {contact()}.</p><h2>Your rights</h2><p>You can ask to access, correct, delete or restrict your data, object to processing, or withdraw consent at any time. Contact {contact()}. You can also complain to the <a href='https://ico.org.uk/make-a-complaint/'>ICO</a>.</p><h2>Newsletter</h2><p>If you sign up, we use your email address to send the newsletter, on the basis of your consent. That means short emails when GOV.UK's software list changes and before key dates. Sign-up uses double opt-in, so you confirm by email first.</p><p>Sign-ups and our mailing list are managed by Kit (Kit, Inc.), a US-based email service that processes the data on our behalf (see its <a href='https://kit.com/dpa'>data processing addendum</a>). Transfers of UK personal data to the US are protected by the UK Extension to the EU-US Data Privacy Framework and/or the UK International Data Transfer Addendum to the EU standard contractual clauses. Kit may record whether you open or click our emails. Every email has an unsubscribe link, and you can also email {contact()} to unsubscribe. When you unsubscribe, Kit marks your subscription as unsubscribed so you no longer receive our newsletter. This does not automatically delete your subscriber record or email history. You can contact {contact()} to ask us to delete your data. See <a href='https://kit.com/privacy'>Kit's privacy policy</a>.</p><h2>Visitor statistics</h2><p>We use GoatCounter to count visits. It sets no cookies and doesn't store IP addresses or build profiles of visitors. It tells us totals such as which pages are read and which sites sent visitors. GoatCounter is run from Ireland and stores its data in Finland and Germany. Our lawful basis is legitimate interests in understanding how the site is used. See <a href='https://www.goatcounter.com/help/privacy'>GoatCounter's privacy notes</a>.</p>")
simple("terms/","Terms of use and sponsorship terms | Waste Tracking Finder",f"Terms of use and sponsored listing terms for Waste Tracking Finder, run by {ENTITY}.","Legal","Terms",
 f"<p class='small'>Last updated {LEGAL_UPDATED}.</p><h2>About these terms</h2><p>These terms apply to your use of Waste Tracking Finder, run by {ENTITY}, a UK sole trader (“we”, “us”). Business address: {ADDRESS}. Contact: {contact()}. By using the site you accept these terms.</p><h2>Using the site</h2><p>Waste Tracking Finder is an independent information site. We're not affiliated with or endorsed by Defra or any regulator, and nothing here is legal or compliance advice. Details come from GOV.UK's public list and vendors and can change, so confirm with GOV.UK or the vendor before you rely on them. See our <a href='../disclaimer/'>disclaimer</a>. You may share the content for personal, non-commercial use with a link back. GOV.UK material is used under the Open Government Licence v3.0.</p><h2>Our liability</h2><p>We provide the site “as is” and don't guarantee it will be accurate, complete or always available. As far as the law allows, we aren't liable for any loss arising from your use of, or reliance on, the site or any site we link to. Nothing in these terms limits liability for death or personal injury caused by negligence, for fraud, or for anything else that can't be limited by law.</p><h2>Sponsorship terms</h2><p><strong>The listing.</strong> A sponsored listing is a clearly labelled “Sponsored” slot. Listings are only for products on GOV.UK's list. We may edit listing text for accuracy, clarity and tone.</p><p><strong>Editorial independence.</strong> Sponsorship never changes the order of any list, our guides or our editorial judgement, and we always label paid placements.</p><p><strong>Price and billing.</strong> £29 a month for each of the first 5 sponsored listings, then £49 a month. The first five sponsors keep the £29 a month price for as long as their listing stays live. Billed monthly in advance through Stripe until you cancel. We don't currently charge VAT. We'll give at least 30 days' notice of any price change.</p><p><strong>Cancelling.</strong> You can cancel at any time by replying to your confirmation email or emailing {contact()}; cancellation takes effect at the end of the paid period. We don't refund partial months, except where the law requires it.</p><p><strong>Refusing or removing listings.</strong> We may refuse any listing, and remove one if the product leaves GOV.UK's list, the information is misleading, or it breaks these terms or the law. If we remove a listing for any reason other than your breach, we'll refund the unused part of the current month.</p><p><strong>Liability for sponsors.</strong> We don't guarantee any level of traffic, clicks or sales. As far as the law allows, our total liability to a sponsor is limited to the fees paid in the three months before the claim.</p><h2>Changes and law</h2><p>We may update these terms and will show the date at the top. These terms are governed by the law of England and Wales.</p>")
page("404/","Page not found | Waste Tracking Finder","Page not found.",hero("404","Page <em>not found</em>","That page doesn't exist. Try the <a href='/'>software finder</a>."),notfound=True)
open(f"{ROOT}/sitemap.xml","w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join(f"<url><loc>{SITE}/{p}</loc><lastmod>{COMPARE_LIVE if p.startswith('compare/') else (PERMITS_CHECKED if p=='waste-carrier-permits/' else UPDATED)}</lastmod></url>" for p in pages)+"</urlset>\n")
open(f"{ROOT}/robots.txt","w").write(("User-agent: *\nDisallow: /\n" if PREVIEW else "User-agent: *\nAllow: /\n")+f"Sitemap: {SITE}/sitemap.xml\n")
print(f"built {len(pages)} sitemap pages + 404; products {N}, typed {TYPED}, urls {URLS}, prices {PRICED}, PAT {PATN}")
