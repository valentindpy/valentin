#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construit le site public de VD SERVICES \u00e0 partir des pages de docs/.

    python3 outils/construire-site.py

Sortie : site/index.html et site/formulaire/index.html, pr\u00eats \u00e0 d\u00e9poser sur Vercel.
Le formulaire est extrait du prototype de docs/parcours-qr.html : m\u00eames \u00e9crans,
m\u00eames questions, sans le chronom\u00e8tre ni la fiche de d\u00e9monstration, et avec
l'envoi r\u00e9el au bout. Les deux fichiers de site/ sont donc des produits : ne les
modifiez pas \u00e0 la main, changez docs/ puis relancez ce script.
"""
import datetime, io, json, os, re
from traduire import Langue

# Les langues produites en plus du francais. Une ligne de plus ici, un
# fichier dans outils/langues/, et rien d'autre a changer.
LANGUES = ("en",)
# Une seule instance par langue : le formulaire et la page d'accueil
# puisent dans le meme dictionnaire, et ce qui n'a servi nulle part n'est
# signale qu'une fois, a la fin.
DICTIONNAIRES = {}

def langue(code):
    if code not in DICTIONNAIRES:
        DICTIONNAIRES[code] = Langue(code)
    return DICTIONNAIRES[code]

# ---------------------------------------------------------------------
#  Les espaces de la typographie française
#  « un établissement public ? » : avec une espace ordinaire, le
#  navigateur a le droit de renvoyer le point d'interrogation à la ligne
#  suivante. Il le fait, et cela se voit.
#
#  La règle : espace fine insécable avant ? ! ; et dans les guillemets,
#  espace insécable avant les deux-points. On ne la pose qu'à la
#  construction — la source reste tapable au clavier ordinaire.
# ---------------------------------------------------------------------
FINE = u"\u202F"      # espace fine insécable
INSEC = u"\u00A0"     # espace insécable

def ponctuer(texte):
    texte = re.sub(r"[ ]+([?!;»])", FINE + r"\1", texte)
    texte = re.sub(r"(«)[ ]+", r"\1" + FINE, texte)
    texte = re.sub(r"[ ]+:", INSEC + ":", texte)
    return texte

def typographier(html):
    """N'agit que sur le texte visible : ni le script, ni le style, ni
    le contenu des attributs, où une espace fine casserait un sélecteur
    ou une adresse."""
    morceaux = re.split(r"(<script\b.*?</script>|<style\b.*?</style>)", html, flags=re.S)
    for i, m in enumerate(morceaux):
        if m.startswith("<script") or m.startswith("<style"):
            continue
        morceaux[i] = re.sub(r">([^<]+)<", lambda k: ">" + ponctuer(k.group(1)) + "<", m)
    return "".join(morceaux)

src = io.open("docs/parcours-qr.html", encoding="utf-8").read().split("\n")


def bloc(debut, fin_exclue):
    """Decoupe le prototype entre deux lignes reperees par leur contenu.

    Les bornes etaient des numeros de ligne. Une seule ligne ajoutee dans
    docs/parcours-qr.html decalait les quatre blocs sans rien dire, et le
    formulaire sortait coupe en plein milieu. Repere par le contenu, une
    borne qui disparait arrete le script au lieu de produire une page morte.
    """
    def ou(t):
        i = [k for k, l in enumerate(src) if l == t]
        assert len(i) == 1, "borne absente ou ambigue dans docs/parcours-qr.html : %r" % t
        return i[0]
    a, b = ou(debut), ou(fin_exclue)
    assert a < b, "bornes inversees : %r avant %r" % (debut, fin_exclue)
    return "\n".join(src[a:b])


# variables de couleur, clair et sombre
theme  = bloc(":root{", "*{box-sizing:border-box}")
# tout ce qui s'affiche dans l'ecran du telephone
ecran  = bloc(".dots{display:flex;gap:5px;margin-bottom:16px}",
              ".side{display:flex;flex-direction:column;gap:18px}")
# listes de metiers, prestations, gestes, libelles
consts = bloc("var TRADES=[", "var S,step,t0,tick,taps;")
# dots, back, aides, okContact, grp, tiles, render
moteur = bloc("function dots(){", 'function row(k,v){return \'<div class="frow"><dt>\'+k+\'</dt><dd class="\'+(v?"":"empty")+\'">\'+(esc(v)||"—")+\'</dd></div>\'}')

# --- le moteur est repris tel quel, à trois endroits près -------------------
old_done = moteur[moteur.index('  else if(step==="done"){'):moteur.index("  sc.innerHTML=h;")]
new_done = '''  else if(step==="envoi"){
    h+='<div class="ok"><div class="mark mark-att">…</div><p class="q">Envoi en cours</p>'
      +'<p class="qs">Quelques secondes.</p></div>';
  }
  else if(step==="done"){
    h+=ecranFinal();
  }
'''
moteur = moteur.replace(old_done, new_done)

old_tel = """    h+='<a class="cta urg" href="tel:+33400000010">Appeler l\\'entreprise d\\'astreinte</a>';"""
new_tel = """    h+='<a class="cta urg" href="tel:'+CONFIG.telAstreinte+'">Appeler l\\'entreprise d\\'astreinte</a>';"""
assert moteur.count(old_tel) == 1
moteur = moteur.replace(old_tel, new_tel)

old_tel2 = """    h+='<a class="cta" style="margin-top:0;background:var(--ink)" href="tel:+33400000011">Appeler le second contact</a>';"""
new_tel2 = """    h+='<a class="cta" style="margin-top:0;background:var(--ink)" href="tel:'+CONFIG.telSecond+'">Appeler le second contact</a>';"""
assert moteur.count(old_tel2) == 1
moteur = moteur.replace(old_tel2, new_tel2)

# le prototype cochait une case « photo » ; ici le fichier part vraiment
old_photo = ("""    h+='<button class="opt n" data-photo="1" aria-pressed="'+S.photo+'">"""
             """<b>'+(S.photo?"Photo jointe ✓":"Prendre une photo")+'</b>"""
             """<span>'+(S.photo?"Touchez pour retirer":"Souvent suffisant pour chiffrer sans déplacement")+'</span></button>';""")
new_photo = ("""    h+='<label class="opt n" for="f-photo" style="display:block;cursor:pointer">'
      +'<b>'+(FICHIERS.length?FICHIERS.length+" photo(s) jointe(s) ✓":"Ajouter une photo")+'</b>'
      +'<span>'+(FICHIERS.length?"Touchez pour refaire votre choix":"Souvent suffisant pour chiffrer sans déplacement")+'</span>'
      +'<input id="f-photo" type="file" accept="image/*" multiple hidden></label>';""")
assert moteur.count(old_photo) == 1, "le bouton photo du prototype a changé"
moteur = moteur.replace(old_photo, new_photo)

page = u'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Signaler un besoin — VD Services</title>
<meta name="description" content="Décrivez votre besoin en moins d'une minute. VD Services trouve l'entreprise, compare les devis et suit les travaux. Secteur Fréjus – Nice.">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#17222E">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<meta property="og:title" content="Signaler un besoin — VD Services">
<meta property="og:description" content="Décrivez votre besoin en moins d'une minute.">
<meta property="og:type" content="website">
<!-- Installable sur l'ecran d'accueil : le manifeste dit comment
     l'application s'appelle, de quoi elle a l'air, et sur quoi elle
     s'ouvre — l'ecran du choix, jamais une page d'accueil. -->
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icones/apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="VD Services">
<link rel="preload" href="/polices/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/polices/source-serif-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/polices/polices.css">
<style>
__THEME__
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:var(--ground);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.6;
  -webkit-font-smoothing:antialiased;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
h1,h2,h3{font-family:var(--display);font-weight:600;margin:0}
p{margin:0}
a{color:var(--accent-ink)}
button,input,select,textarea{font:inherit;color:inherit}
.app{max-width:520px;margin-inline:auto;padding:0 16px 40px}
.bande{height:4px;display:flex;margin:0 -16px 0}
.bande i{flex:1}
.bande i:nth-child(1){background:var(--urg)}
.bande i:nth-child(2){background:var(--dep)}
.bande i:nth-child(3){background:var(--pro)}
.bande i:nth-child(4){background:var(--ene)}
.screen{padding:20px 0 0;min-height:60vh}

/* ----- la coquille de l'application -----
   Installee sur l'ecran d'accueil, la page n'a plus de barre
   d'adresse : elle occupe l'ecran, et doit se comporter comme une
   application — pas de rebond elastique en haut de liste, pas de
   surlignage bleu au toucher, pas de selection de texte sur un
   bouton qu'on maintient une demi-seconde de trop. */
html{height:100%}
body{min-height:100dvh;overscroll-behavior-y:none}
button,.opt,.tile,.chip,.cta{-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.opt,.cta,.tile,.chip{-webkit-user-select:none;user-select:none}
@media (display-mode:standalone){
  /* la barre d'adresse est partie : on reprend sa place, et le lien de
     retour vers le site n'a plus de sens dans une application */
  .app{padding-bottom:max(env(safe-area-inset-bottom,0px),24px)}
  .pied .hors-app{display:none}
}

/* ----- la banniere d'installation -----
   Elle n'apparait que si le telephone sait installer, et une seule
   fois : refusee, elle ne revient pas. */
.installer{position:fixed;left:0;right:0;bottom:0;z-index:30;display:none;
  gap:12px;align-items:center;background:var(--surface);border-top:1px solid var(--line);
  box-shadow:0 -8px 24px -18px rgba(0,0,0,.5);
  padding:12px 16px calc(12px + env(safe-area-inset-bottom,0px))}
.installer.on{display:flex}
.installer p{flex:1;font-size:.86rem;line-height:1.35;color:var(--ink-2)}
.installer p b{display:block;font-family:var(--display);font-weight:600;color:var(--ink);font-size:.94rem}
.installer button{border:0;border-radius:9px;padding:11px 15px;font-family:var(--display);
  font-weight:600;font-size:.9rem;background:var(--accent);color:var(--surface);cursor:pointer}
.installer button.non{background:none;color:var(--ink-3);padding:11px 4px;font-weight:400}
.pied{margin-top:30px;padding-top:16px;border-top:1px solid var(--line);font-size:.74rem;color:var(--ink-3);line-height:1.5}
.pied a{color:var(--ink-3)}
.recap{font-family:var(--mono);font-size:.74rem;line-height:1.6;background:var(--surface);border:1px solid var(--line);
  border-radius:10px;padding:13px;white-space:pre-wrap;overflow-wrap:anywhere;text-align:left;margin-top:14px;
  max-height:240px;overflow-y:auto}
__ECRAN__
/* ces trois-là passent après l'écran repris du prototype, pour le surcharger */
.ok .mark-att{background:var(--accent-soft);border-color:var(--accent);color:var(--accent-ink)}
.ok .mark-err{background:var(--dep-soft);border-color:var(--dep);color:var(--dep)}
.cta.sec{background:none;color:var(--ink);border:1px solid var(--line-strong);margin-top:10px}
</style>
</head>
<body>
<div class="app">
  <div class="bande"><i></i><i></i><i></i><i></i></div>
  <div class="screen" id="screen"></div>
  <p class="pied">
    <strong>VD SERVICES</strong> — consultation, pilotage, coordination et assistance.
    Mandelieu-la-Napoule, secteur Fréjus – Nice.
    Vos coordonnées ne servent qu'au traitement de cette demande et ne sont transmises qu'à l'entreprise retenue.
    Conservation trois ans. <a class="hors-app" href="/">Retour au site</a>
  </p>
</div>

<script>
/* -------------------------------------------------------------------------
   À RENSEIGNER AVANT LA MISE EN LIGNE
   endpoint      : adresse qui reçoit la demande (fonction Vercel, Formspree,
                   Make, n8n…). Tant qu'elle est vide, la demande part par la
                   messagerie du visiteur, et la page le dit franchement.
   mail          : adresse de repli, utilisée dans ce cas.
   tel           : votre ligne, pour les rappels et les boutons « appeler ».
   telAstreinte  : numéro affiché en urgence. telSecond : le second contact.
                   Tant que le réseau d'astreinte n'est pas constitué, les
                   deux pointent sur votre ligne : en urgence, mieux vaut
                   sonner chez vous que dans le vide.
   ------------------------------------------------------------------------- */
/* libellés des corps de métier tels qu'ils apparaissent dans la plateforme :
   l'écran dit « Eau, fuite, WC » au demandeur, le récapitulatif dit « Plomberie ». */
var METIERS={plomberie:"Plomberie",electricite:"Électricité",chauffage:"Chauffage",
  clim:"Climatisation, VMC",serrurerie:"Serrurerie",couverture:"Couverture, étanchéité",
  peinture:"Peinture",platrerie:"Plâtrerie",carrelage:"Carrelage, sols",menuiserie:"Menuiserie",
  verts:"Espaces verts",menage:"Ménage, nettoyage",autre:"Autre"};
var CONFIG={
  /* La base. La clé ci-dessous est la clé PUBLIQUE : elle est faite pour
     partir dans le navigateur de chaque visiteur, et ce sont les règles
     du SQL qui protègent. Elle n'autorise qu'une chose, déposer une
     demande ; elle ne permet d'en relire aucune. */
  base:"https://xunxejadiyaodhwbjqrn.supabase.co",
  cle:"sb_publishable_wkNhgamhbc4wzJ-L_aR73g_hlTHCdIl",
  mail:"vdpy05@gmail.com",
  tel:"+33646843082",
  telAstreinte:"+33646843082",
  telSecond:"+33646843082"
};

__CONSTS__

var S,step,REF,ENVOI,RECAP,RESCODE,FICHIERS=[],lastStep=null;
/* le prototype mesurait le temps de remplissage : sans objet ici */
function startClock(){}
function stopClock(){}
function bump(){}
function paint(){}

function param(n){
  try{return new URLSearchParams(location.search).get(n)||""}catch(e){return ""}
}
function init(){
  S={intent:null,defi:false,projet:null,trades:[],presta:[],gestes:[],entite:null,organisme:"",service:"",fonction:"",nature:null,site:"",nbDevis:null,montant:null,dateLimite:"",pieces:[],refInterne:"",logement:null,anciennete:null,occupation:null,usage:null,personnes:null,revenus:null,chauffage:null,dpe:null,devisSigne:null,lieu:null,statut:null,residence:"",adresse:"",precision:"",ag:null,delai:null,budget:null,description:"",nom:"",tel:"",email:"",photo:false,creneau:null,consent:false};
  step="intent";REF="";ENVOI="";RECAP="";FICHIERS=[];
  RESCODE=param("res");
  if(RESCODE)S.residence=RESCODE.replace(/-/g," ").replace(/\\b\\w/g,function(c){return c.toUpperCase()});
  var b=param("besoin")||param("i");
  if(["urgence","depannage","projet","energie","public"].indexOf(b)>=0){
    S.intent=b;step=b==="public"?"entite":"trade";
  }
  render();
}

__MOTEUR__

/* ---------- référence, récapitulatif et envoi ---------- */
function reference(){
  var d=new Date(),p=function(n){return String(n).padStart(2,"0")};
  var lettre={urgence:"U",depannage:"D",projet:"P",energie:"E",public:"C"}[S.intent]||"X";
  return "VD-"+String(d.getFullYear()).slice(2)+p(d.getMonth()+1)+p(d.getDate())+"-"+lettre
    +Math.random().toString(36).slice(2,5).toUpperCase();
}
function lib(o,k){return k&&o[k]?o[k]:""}
function recapitulatif(){
  var L=[],a=function(k,v){if(v)L.push(k+" : "+v)};
  L.push("DEMANDE "+REF);
  L.push("");
  a("Nature",lib({urgence:"Urgence",depannage:"Dépannage",projet:"Projet de travaux",
    energie:"Travaux énergétiques financés",public:"Consultation publique"},S.intent));
  a("Corps de métier",S.trades.map(function(id){return METIERS[id]||id}).join(", "));
  if(S.projet)a("Projet",(PROJETS.filter(function(x){return x.id===S.projet})[0]||{}).l);
  a("Prestations",S.presta.map(function(k){return k.split("|")[1]}).join(", "));
  a("Lieu",lib(LIEUX,S.lieu));
  a("Demandeur",S.statut?(STATUTS.filter(function(x){return x.id===S.statut})[0]||{}).l:"");
  a("Résidence",S.residence);
  a("Adresse",[S.adresse,S.precision].filter(Boolean).join(" — "));
  if(S.intent==="public"){
    a("Organisme",[lib(ENTITES,S.entite),S.organisme,S.service].filter(Boolean).join(" — "));
    a("Fonction",S.fonction);
    a("Nature du besoin",lib(NATURES,S.nature));
    a("Site",S.site);
    a("Devis demandés",S.nbDevis);
    a("Montant estimé",lib(MONTANTS,S.montant));
    a("Remise des offres",S.dateLimite);
    a("Pièces exigées",S.pieces.join(", "));
    a("Référence interne",S.refInterne);
  }
  if(S.intent==="energie"){
    a("Gestes visés",S.gestes.map(function(g){
      var x=GESTES.filter(function(y){return y.id===g})[0];return x?x.l:g}).join(", "));
    a("Logement",[lib(LOGEMENTS,S.logement),lib(ANCIENS,S.anciennete),lib(USAGES,S.usage)].filter(Boolean).join(" — "));
    a("Occupation",lib(OCCUPS,S.occupation));
    a("Foyer",[S.personnes?S.personnes+" personne(s)":"",lib(REVENUS,S.revenus)].filter(Boolean).join(" — "));
    a("Chauffage",[lib(CHAUFFAGES,S.chauffage),S.dpe?"DPE "+lib(DPES,S.dpe):""].filter(Boolean).join(" — "));
    a("Devis déjà signé",S.devisSigne);
  }
  a("Échéance",[lib(DELAIS,S.delai),S.budget||"",S.ag?"vote AG : "+S.ag:""].filter(Boolean).join(" — "));
  a("Description",S.description);
  a("Créneau souhaité",lib(CRENEAUX,S.creneau));
  a("Photos jointes",FICHIERS.length?String(FICHIERS.length):"");
  L.push("");
  a("Nom",S.nom);
  a("Téléphone",S.tel);
  a("E-mail",S.email);
  if(RESCODE)a("QR code",RESCODE);
  L.push("");
  L.push("Envoyé depuis le formulaire VD Services le "+new Date().toLocaleString("fr-FR")+".");
  return L.join("\\n");
}
function charge(){
  var o={};
  Object.keys(S).forEach(function(k){o[k]=S[k]});
  o.ref=REF;o.resCode=RESCODE;o.recu=new Date().toISOString();
  o.recapitulatif=RECAP;o.source=param("depuis")||"qr";
  return o;
}
function lienMail(){
  return "mailto:"+CONFIG.mail
    +"?subject="+encodeURIComponent("Demande "+REF+" — "+(S.nom||"")+" "+(S.residence||S.adresse||""))
    +"&body="+encodeURIComponent(RECAP);
}
/* ---------- écriture dans la base ----------
   Pas de bibliothèque : l'API de Supabase se parle en HTTP ordinaire.
   Une page de moins à charger sur un téléphone en 4G dans une cave. */
function entetes(extra){
  var h={"apikey":CONFIG.cle,"Authorization":"Bearer "+CONFIG.cle};
  if(extra)Object.keys(extra).forEach(function(k){h[k]=extra[k]});
  return h;
}
function uuid(){
  if(window.crypto&&crypto.randomUUID)return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g,function(c){
    var r=Math.random()*16|0;return (c==="x"?r:(r&0x3|0x8)).toString(16);
  });
}
function ligneDemande(id){
  return {
    id:id, ref:REF, recu:new Date().toISOString(),
    intent:S.intent, trades:S.trades, presta:S.presta, gestes:S.gestes, projet:S.projet,
    lieu:S.lieu, statut_demandeur:S.statut,
    residence:S.residence, res_code:RESCODE||null,
    adresse:S.adresse, ville:"", precision_lieu:S.precision,
    nom:S.nom, tel:S.tel, email:S.email, description:S.description,
    delai:S.delai, budget:S.budget, ag:S.ag, creneau:S.creneau,
    extra:{entite:S.entite,organisme:S.organisme,service:S.service,fonction:S.fonction,
      nature:S.nature,site:S.site,nbDevis:S.nbDevis,montant:S.montant,dateLimite:S.dateLimite,
      pieces:S.pieces,refInterne:S.refInterne,logement:S.logement,anciennete:S.anciennete,
      occupation:S.occupation,usage:S.usage,personnes:S.personnes,revenus:S.revenus,
      chauffage:S.chauffage,dpe:S.dpe,devisSigne:S.devisSigne},
    source:param("depuis")||"qr",
    etat:"nouvelle", exemple:false,
    journal:[{t:new Date().toISOString(),texte:"Demande déposée depuis le formulaire."}]
  };
}
function deposerPhotos(id){
  if(!FICHIERS.length)return Promise.resolve();
  return Promise.all(FICHIERS.slice(0,6).map(function(f,i){
    var ext=(f.name.split(".").pop()||"jpg").toLowerCase().replace(/[^a-z0-9]/g,"");
    var chemin=id+"/"+(i+1)+"."+ext;
    return fetch(CONFIG.base+"/storage/v1/object/photos/"+chemin,
        {method:"POST",headers:entetes({"Content-Type":f.type||"image/jpeg"}),body:f})
      .then(function(r){
        if(!r.ok)throw new Error("photo "+r.status);
        return fetch(CONFIG.base+"/rest/v1/photos",{method:"POST",
          headers:entetes({"Content-Type":"application/json","Prefer":"return=minimal"}),
          body:JSON.stringify({demande_id:id,moment:"avant",chemin:chemin,
            nom:f.name,taille:f.size,type_mime:f.type})});
      });
  }));
}
function envoyer(){
  REF=reference();RECAP=recapitulatif();
  if(!CONFIG.base||!CONFIG.cle){ENVOI="mail";step="done";render();return}
  step="envoi";render();
  var id=uuid(),fini=false;
  function fin(etat){if(fini)return;fini=true;clearTimeout(stop);ENVOI=etat;step="done";render()}
  var stop=setTimeout(function(){fin("erreur")},20000);
  fetch(CONFIG.base+"/rest/v1/demandes",{method:"POST",
      headers:entetes({"Content-Type":"application/json","Prefer":"return=minimal"}),
      body:JSON.stringify(ligneDemande(id))})
    .then(function(r){
      if(!r.ok)return r.text().then(function(t){throw new Error(r.status+" "+t)});
      /* la demande est passée : les photos ne doivent plus la faire échouer */
      return deposerPhotos(id).catch(function(e){console.warn("photos",e)});
    })
    .then(function(){fin("ok")})
    .catch(function(e){console.warn("depot",e);fin("erreur")});
}
/* Quelle que soit l'issue, le visiteur doit pouvoir repartir vers le site :
   sans cela, la page du QR code est un cul-de-sac. */
var RETOUR_ACCUEIL="<a class='cta sec' href='/' style='margin-top:22px'>Retour \u00e0 la page d'accueil</a>";
function ecranFinal(){
  var suite={urgence:"Nous vous rappelons dans les minutes qui viennent.",
    depannage:"Nous vous rappelons aujourd'hui, intervention sous 72 heures.",
    energie:"Nous vous rappelons sous 48 heures avec le point sur les aides mobilisables.",
    public:"Nous vous rappelons sous 48 heures et nous lançons la consultation auprès des entreprises du secteur."}[S.intent]
    ||"Nous vous rappelons sous 48 heures pour convenir d'une visite.";
  if(ENVOI==="ok"){
    return '<div class="ok"><div class="mark">\\u2713</div><p class="q">Demande enregistrée</p>'
      +'<p class="qs">'+suite+'</p><span class="ref">réf. '+esc(REF)+'</span>'
      +'<button class="cta sec" data-copier="1">Copier le récapitulatif</button>'
      +'<p class="note">Gardez cette référence, elle suffit à retrouver votre dossier.</p>'
      +RETOUR_ACCUEIL+'</div>';
  }
  if(ENVOI==="erreur"){
    return '<div class="ok"><div class="mark mark-err">!</div><p class="q">L\\'envoi n\\'a pas abouti</p>'
      +'<p class="qs">Rien n\\'est perdu : envoyez-la par message, ou appelez.</p>'
      +'<a class="cta" href="'+esc(lienMail())+'">Envoyer par e-mail</a>'
      +'<a class="cta sec" href="tel:'+esc(CONFIG.tel)+'">Appeler VD Services</a>'
      +'<button class="cta sec" data-copier="1">Copier le récapitulatif</button>'
      +'<div class="recap" id="recap">'+esc(RECAP)+'</div>'
      +RETOUR_ACCUEIL+'</div>';
  }
  return '<div class="ok"><div class="mark mark-att">\\u2709</div><p class="q">Dernière étape : envoyez-la</p>'
    +'<p class="qs">Votre demande est prête. Touchez le bouton, votre messagerie s\\'ouvre avec le récapitulatif déjà écrit. '
    +'Il ne reste qu\\'à l\\'envoyer'+(S.photo?", et à y joindre vos photos":"")+'.</p>'
    +'<a class="cta" href="'+esc(lienMail())+'">Envoyer ma demande</a>'
    +'<a class="cta sec" href="tel:'+esc(CONFIG.tel)+'">Préférer un appel</a>'
    +'<button class="cta sec" data-copier="1">Copier le récapitulatif</button>'
    +'<span class="ref">réf. '+esc(REF)+'</span>'
    +'<div class="recap" id="recap">'+esc(RECAP)+'</div>'
    +'<p class="note">'+suite+'</p>'
    +RETOUR_ACCUEIL+'</div>';
}
function copier(){
  var t=RECAP;
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(t).then(fait,manuel);
  }else manuel();
  function fait(){toast("Récapitulatif copié")}
  function manuel(){
    var z=document.getElementById("recap");
    if(z&&window.getSelection){
      var r=document.createRange();r.selectNodeContents(z);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
      toast("Sélectionné : copiez avec le menu du téléphone");
    }else toast("Copie impossible sur ce navigateur");
  }
}
function toast(m){
  var d=document.createElement("p");
  d.className="note";d.textContent=m;d.style.textAlign="center";
  var z=document.getElementById("screen");
  if(z)z.appendChild(d);
  setTimeout(function(){d.remove()},2600);
}

/* ---------- interactions ---------- */
document.getElementById("screen").addEventListener("click",function(e){
  var b=e.target.closest("button, a");
  if(!b)return;
  if(b.dataset.copier){e.preventDefault();copier();return}
  if(b.tagName==="A")return;
  if(b.disabled)return;
  var d=b.dataset;
  if(d.go==="done"){envoyer();return}
  if(d.intent){S.intent=d.intent;S.trades=[];S.presta=[];S.gestes=[];S.projet=null;step=d.intent==="public"?"entite":"trade"}
  else if(d.projet){
    var pr=PROJETS.filter(function(x){return x.id===d.projet})[0];
    S.projet=pr.id;S.trades=pr.t.slice();S.presta=[];step="where";
  }
  else if(d.trade){
    if(S.intent==="projet"||S.intent==="public"){
      var i=S.trades.indexOf(d.trade);
      if(i>=0)S.trades.splice(i,1);else S.trades.push(d.trade);
    }else{S.trades=[d.trade];step=S.intent==="urgence"?"call":"where"}
  }
  else if(d.presta){
    var ip=S.presta.indexOf(d.presta);
    if(ip>=0)S.presta.splice(ip,1);else S.presta.push(d.presta);
  }
  else if(d.addtrade){if(S.trades.indexOf(d.addtrade)<0)S.trades.push(d.addtrade)}
  else if(d.geste){
    var ig=S.gestes.indexOf(d.geste);
    if(ig>=0)S.gestes.splice(ig,1);else S.gestes.push(d.geste);
    S.trades=[];
    S.gestes.forEach(function(gid){
      var g=GESTES.filter(function(x){return x.id===gid})[0];
      if(g)g.t.forEach(function(t){if(S.trades.indexOf(t)<0)S.trades.push(t)});
    });
  }
  else if(d.defi){S.defi=!S.defi}
  else if(d.entite){S.entite=d.entite;S.statut="pro";S.lieu="commun"}
  else if(d.fonction){S.fonction=S.fonction===d.fonction?"":d.fonction}
  else if(d.nature){S.nature=d.nature}
  else if(d.nbdevis){S.nbDevis=d.nbdevis}
  else if(d.montant){S.montant=d.montant}
  else if(d.piece){
    var ip2=S.pieces.indexOf(d.piece);
    if(ip2>=0)S.pieces.splice(ip2,1);else S.pieces.push(d.piece);
  }
  else if(d.logement){S.logement=d.logement;S.lieu=d.logement==="copro"?"commun":"privatif"}
  else if(d.anciennete){S.anciennete=d.anciennete}
  else if(d.occupation){S.occupation=d.occupation;
    S.statut={occupant:"occupant",bailleur:"bailleur",locataire:"locataire",syndicat:"syndic"}[d.occupation]||null}
  else if(d.usage){S.usage=d.usage}
  else if(d.personnes){S.personnes=d.personnes}
  else if(d.revenus){S.revenus=d.revenus}
  else if(d.chauffage){S.chauffage=d.chauffage}
  else if(d.dpe){S.dpe=d.dpe}
  else if(d.devis){S.devisSigne=d.devis}
  else if(d.lieu){S.lieu=d.lieu}
  else if(d.statut){S.statut=S.statut===d.statut?null:d.statut}
  else if(d.ag){S.ag=d.ag}
  else if(d.delai){S.delai=d.delai}
  else if(d.budget){S.budget=S.budget===d.budget?null:d.budget}
  else if(d.photo){S.photo=!S.photo}
  else if(d.creneau){S.creneau=d.creneau}
  else if(d.go){step=d.go}
  else return;
  render();
});
document.getElementById("screen").addEventListener("change",function(e){
  if(e.target.id!=="f-photo")return;
  FICHIERS=[].slice.call(e.target.files||[]).slice(0,6);
  S.photo=FICHIERS.length>0;
  render();
});
document.getElementById("screen").addEventListener("input",function(e){
  var t=e.target;
  if(t.dataset.set){
    S[t.dataset.set]=t.value;
    var cta=document.querySelector("#screen .cta[data-go]");
    if(cta){
      /* La meme regle que le rendu, et non une copie : cette copie-ci
         ne connaissait que trois ecrans sur dix, et taper son adresse
         sur « Travaux energetiques finances » ou sur le parcours des
         entites publiques desactivait le bouton a chaque touche. */
      cta.disabled = !peutAvancer();
    }
  }
  if(t.dataset.consent){
    S.consent=t.checked;
    var c=document.querySelector("#screen .cta[data-go]");
    if(c)c.disabled=!okContact();
  }
});
init();

/* ---------- l'application ----------
   Le service worker garde la derniere version sous la main : dans un
   hall sans reseau, le formulaire s'ouvre quand meme. */
if("serviceWorker" in navigator){
  window.addEventListener("load",function(){
    navigator.serviceWorker.register("/sw.js").catch(function(){});
  });
}

/* L'invitation a installer. Android previent par un evenement, iOS ne
   previent de rien : la seule facon honnete est de dire ou se trouve
   le bouton, et de ne le dire qu'une fois. */
(function(){
  var REFUS="vds-install-refuse";
  var deja=false;
  try{deja=localStorage.getItem(REFUS)==="1"}catch(e){}
  var installee=window.matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
  if(deja||installee)return;

  var barre=document.createElement("div");
  barre.className="installer";
  document.body.appendChild(barre);

  function fermer(){
    barre.classList.remove("on");
    try{localStorage.setItem(REFUS,"1")}catch(e){}
  }
  function montrer(html,action){
    barre.innerHTML=html;
    var oui=barre.querySelector("[data-oui]"),non=barre.querySelector("[data-non]");
    if(oui&&action)oui.addEventListener("click",action);
    if(non)non.addEventListener("click",fermer);
    barre.classList.add("on");
  }

  var invite=null;
  window.addEventListener("beforeinstallprompt",function(ev){
    ev.preventDefault();invite=ev;
    montrer("<p><b>Installer VD Services</b>Pour le retrouver sur votre écran d'accueil, sans passer par le navigateur.</p>"
      +'<button class="non" data-non>Plus tard</button><button data-oui>Installer</button>',
      function(){
        barre.classList.remove("on");
        invite.prompt();
        invite.userChoice.then(function(){try{localStorage.setItem(REFUS,"1")}catch(e){}});
      });
  });
  window.addEventListener("appinstalled",function(){
    try{localStorage.setItem(REFUS,"1")}catch(e){}
    barre.classList.remove("on");
  });

  /* iOS : pas d'evenement, pas d'API. Une phrase, et on n'insiste pas. */
  var iOS=/iphone|ipad|ipod/i.test(navigator.userAgent);
  var safari=iOS&&!/crios|fxios|edgios/i.test(navigator.userAgent);
  if(safari){
    setTimeout(function(){
      if(barre.classList.contains("on"))return;
      montrer("<p><b>Gardez-le sous la main</b>Bouton Partager, puis « Sur l'écran d'accueil ».</p>"
        +'<button class="non" data-non>Fermer</button>',null);
    },2500);
  }
})();
</script>
</body>
</html>
'''

page = (page.replace("__THEME__", theme)
            .replace("__ECRAN__", ecran)
            .replace("__CONSTS__", consts)
            .replace("__MOTEUR__", moteur))

os.makedirs("site/formulaire", exist_ok=True)
io.open("site/formulaire/index.html", "w", encoding="utf-8").write(page)
# Le compte rendu se fait ici, a cote de l'ecriture qu'il decrit : plus
# bas, « page » a deja servi a autre chose, et le rapport annoncait la
# longueur de la derniere page traduite sous le nom du formulaire
# francais.
print("site/formulaire/index.html  ", len(page), "car.")

# ---------------------------------------------------------------------
#  Le formulaire dans les autres langues
#  Traduire la page d'accueil sans traduire le formulaire reviendrait a
#  promettre un service qu'on ne rend pas : un visiteur anglophone
#  cliquerait sur « Tell us what you need » et tomberait en francais.
# ---------------------------------------------------------------------
for code in LANGUES:
    lg = langue(code)
    forme, manquants = lg.traduire(page)
    forme = forme.replace('<html lang="fr">', '<html lang="%s">' % code, 1)
    forme = forme.replace('<a class="hors-app" href="/">',
                          '<a class="hors-app" href="%s">' % lg.prefixe)
    forme = forme.replace('<link rel="manifest" href="/manifest.webmanifest">',
                          '<link rel="manifest" href="%s/manifest.webmanifest">' % lg.prefixe)
    dossier = os.path.join("site", lg.prefixe.strip("/"), lg.chemin_form)
    if not os.path.isdir(dossier):
        os.makedirs(dossier)
    io.open(os.path.join(dossier, "index.html"), "w", encoding="utf-8").write(forme)
    print("site%s/%s/index.html        " % (lg.prefixe, lg.chemin_form), len(forme), "car. ·",
          len(lg.employes), "fragments traduits")
    if manquants:
        print("   !! %d fragment(s) sans traduction :" % len(manquants))
        for m in manquants[:14]:
            print("      .", m[:86])

    # Le manifeste de la langue : meme application, autre porte d'entree.
    # Sans lui, un anglophone installerait une icone qui ouvre le
    # formulaire francais.
    mf = json.load(io.open("site/manifest.webmanifest", encoding="utf-8"))
    mf["id"] = "%s/%s" % (lg.prefixe, lg.chemin_form)
    mf["start_url"] = mf["id"]
    mf["lang"] = code
    for champ in ("name", "short_name", "description"):
        mf[champ] = lg.mot(mf[champ])
    for r in mf.get("shortcuts", []):
        r["url"] = r["url"].replace("/formulaire", "%s/%s" % (lg.prefixe, lg.chemin_form))
        for champ in ("name", "short_name", "description"):
            r[champ] = lg.mot(r[champ])
    io.open(os.path.join("site", lg.prefixe.strip("/"), "manifest.webmanifest"),
            "w", encoding="utf-8").write(json.dumps(mf, ensure_ascii=False, indent=2) + "\n")

# --- page d'accueil : même contenu, lien du formulaire en relatif ----------
acc = io.open("docs/site-accueil.html", encoding="utf-8").read()
old = 'var FORMULAIRE="https://claude.ai/artifact/S1hvTF1fVn4QCeM41UTFoo";'
assert acc.count(old) == 1, "le lien du formulaire a changé dans docs/site-accueil.html"
acc = acc.replace(old, 'var FORMULAIRE="/formulaire";')
acc = acc.replace(
  "/* Adresse du formulaire de demande. \u00c0 remplacer par l'adresse d\u00e9finitive\n   le jour de la mise en ligne, par exemple https://vd-services.fr/demande */",
  "/* Adresse du formulaire de demande, servi par le m\u00eame domaine. */")

i = acc.index("</style>") + len("</style>")
tete, corps = acc[:i], acc[i:]
head = (u'<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        u'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        u'<meta name="theme-color" content="#17222E">\n'
        u'<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n<link rel="icon" href="/favicon.ico" sizes="32x32">\n'
        u'<meta name="description" content="VD Services, Mandelieu-la-Napoule. Vous d\u00e9crivez le probl\u00e8me, '
        u'nous choisissons l\u2019entreprise, nous n\u00e9gocions les devis et nous suivons les travaux. '
        u'Secteur Fr\u00e9jus \u2013 Nice.">\n'
        u'<meta name="robots" content="index,follow">\n'
        u'<meta property="og:title" content="VD Services \u2014 urgence, d\u00e9pannage, travaux : on s\u2019en occupe.">\n'
        u'<meta property="og:description" content="Vous d\u00e9crivez le probl\u00e8me, nous choisissons l\u2019entreprise et nous suivons les travaux. De Fr\u00e9jus \u00e0 Nice.">\n'
        u'<meta property="og:type" content="website">\n'
        u'<link rel="alternate" hreflang="fr" href="https://vd-services.fr/">\n'
        u'<link rel="alternate" hreflang="en" href="https://vd-services.fr/en">\n'
        u'<link rel="alternate" hreflang="x-default" href="https://vd-services.fr/">\n'
        + tete + u'\n</head>\n<body>')

# Le document avant toute retouche de langue : c'est lui qu'on traduit.
# La typographie francaise ne s'applique qu'a la version francaise — une
# espace fine devant un point d'interrogation est une regle francaise, et
# elle empecherait le dictionnaire de reconnaitre ses propres cles.
# ---------------------------------------------------------------------
#  Les chantiers montres en avant / apres
#  La liste vit dans docs/chantiers.json et non dans la page : on ajoute
#  un chantier sans toucher au HTML. Vide, la section reste cachee.
#
#  La construction echoue si une photo annoncee manque. Mieux vaut un
#  build qui s'arrete qu'une image cassee sur le site : la premiere se
#  voit tout de suite, la seconde se voit pendant des semaines.
# ---------------------------------------------------------------------
CHAMPS = ("titre", "lieu", "nature", "avant", "apres", "altAvant", "altApres")
chantiers = json.load(io.open("docs/chantiers.json", encoding="utf-8"))["chantiers"]
for c in chantiers:
    manque = [k for k in CHAMPS if not c.get(k)]
    if manque:
        raise SystemExit("chantiers.json : il manque %s a « %s »"
                         % (", ".join(manque), c.get("titre", "?")))
    for cle in ("avant", "apres"):
        chemin = c[cle]
        if not chemin.startswith("/photos/"):
            raise SystemExit("chantiers.json : %s doit commencer par /photos/ (%s)"
                             % (cle, chemin))
        sur_disque = os.path.join("site", chemin.lstrip("/"))
        if not os.path.isfile(sur_disque):
            raise SystemExit("chantiers.json : la photo %s n'existe pas.\n"
                             "   Deposez l'originale dans photos-sources/ puis lancez\n"
                             "   python3 outils/photos-chantiers.py" % sur_disque)

vieux = "var CHANTIERS=[];"
if corps.count(vieux) != 1:
    raise SystemExit("la liste des chantiers a change de forme dans docs/site-accueil.html")
corps = corps.replace(vieux, "var CHANTIERS=%s;" % json.dumps(
    [{k: c[k] for k in CHAMPS} for c in chantiers], ensure_ascii=False), 1)
print("site/photos/                 ", len(chantiers), "chantier(s) en avant / apres")

brut = head + corps
acc = typographier(brut) + u"\n</body>\n</html>\n"
io.open("site/index.html", "w", encoding="utf-8").write(acc)
print("site/index.html             ", len(acc), "car.")

# ---------------------------------------------------------------------
#  Les autres langues
#  Une page a part, a son adresse, indexable — pas un bouton qui
#  remplace le texte a la volee : un moteur de recherche lit la page
#  telle qu'elle est servie, et un visiteur doit pouvoir envoyer le lien.
# ---------------------------------------------------------------------
for code in LANGUES:
    lg = langue(code)
    page, manquants = lg.traduire(brut)
    page = page.replace('<html lang="fr">', '<html lang="%s">' % code, 1)
    page = page.replace('var FORMULAIRE="/formulaire";',
                        'var FORMULAIRE="%s/%s";' % (lg.prefixe, lg.chemin_form))
    page = page.replace('<a class="marque" href="/"', '<a class="marque" href="%s"' % lg.prefixe)
    # La demonstration est filmee ecran par ecran dans chaque langue : la
    # version anglaise ne peut pas montrer un formulaire francais.
    for ext in ("jpg", "mp4"):
        avant = "/video/formulaire.%s" % ext
        apres = "/video/formulaire-%s.%s" % (code, ext)
        if avant not in page:
            raise SystemExit("la video %s a change de nom dans docs/site-accueil.html" % avant)
        page = page.replace(avant, apres)
    # la langue courante change de cote dans le selecteur
    page = page.replace('<a href="/" hreflang="fr" aria-current="true">',
                        '<a href="/" hreflang="fr" aria-current="false">')
    page = page.replace('<a href="%s" hreflang="%s" aria-current="false">' % (lg.prefixe, code),
                        '<a href="%s" hreflang="%s" aria-current="true">' % (lg.prefixe, code))
    # le drapeau du bouton ferme devient celui de la langue courante
    deb = page.index('<summary aria-label=')
    fin = page.index('</summary>', deb)
    apres = page[page.index('aria-current="true">', fin):]
    dessin = apres[apres.index('<svg'):apres.index('</svg>') + len('</svg>')]
    page = (page[:deb] + page[deb:fin].split('<svg')[0] + dessin
            + '<span class="nom">' + lg.nom + '</span>' + page[fin:])

    dossier = os.path.join("site", lg.prefixe.strip("/"))
    if not os.path.isdir(dossier):
        os.makedirs(dossier)
    io.open(os.path.join(dossier, "index.html"), "w", encoding="utf-8").write(
        page + u"\n</body>\n</html>\n")
    print("site%s/index.html            " % lg.prefixe, len(page), "car. ·",
          len(lg.employes), "fragments traduits")
    if manquants:
        print("   !! %d fragment(s) sans traduction :" % len(manquants))
        for m in manquants[:14]:
            print("      .", m[:86])


# ---------------------------------------------------------------------
#  Ce qui n'a servi nulle part : une phrase retiree du site dont la
#  traduction traine encore dans le dictionnaire.
# ---------------------------------------------------------------------
for code, lg in DICTIONNAIRES.items():
    reste = lg.inemployes()
    if reste:
        print("%s : %d entree(s) du dictionnaire jamais utilisee(s)" % (code, len(reste)))
        for m in reste[:10]:
            print("   .", m[:86])


# ---------------------------------------------------------------------
#  Le plan du site
#  Ecrit ici et non a la main : chaque langue ajoutee s'y inscrit toute
#  seule. Un plan tenu a la main finit par annoncer des pages mortes et
#  taire les vivantes, ce qui est pire que pas de plan du tout.
#
#  Les liens « alternate » disent a un moteur que ces pages sont la meme
#  chose dans deux langues, et non deux pages qui se font concurrence.
# ---------------------------------------------------------------------
SITE = "https://vd-services.fr"
aujourdhui = datetime.date.today().isoformat()

# chaque entree : (adresse, priorite, {code: adresse}) pour les alternatives
pages = [("/", "1.0", "accueil"), ("/formulaire", "0.9", "formulaire")]
for code in LANGUES:
    lg = langue(code)
    pages.append((lg.prefixe, "0.8", "accueil"))
    pages.append(("%s/%s" % (lg.prefixe, lg.chemin_form), "0.7", "formulaire"))

# les traductions d'une meme page, rangees par role
familles = {"accueil": {"fr": "/"}, "formulaire": {"fr": "/formulaire"}}
for code in LANGUES:
    lg = langue(code)
    familles["accueil"][code] = lg.prefixe
    familles["formulaire"][code] = "%s/%s" % (lg.prefixe, lg.chemin_form)

lignes = [u'<?xml version="1.0" encoding="UTF-8"?>',
          u'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
          u'        xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for adresse, priorite, role in pages:
    lignes.append(u"  <url>")
    lignes.append(u"    <loc>%s%s</loc>" % (SITE, adresse))
    for code, autre in sorted(familles[role].items()):
        lignes.append(u'    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>'
                      % (code, SITE, autre))
    lignes.append(u'    <xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>'
                  % (SITE, familles[role]["fr"]))
    lignes.append(u"    <lastmod>%s</lastmod>" % aujourdhui)
    lignes.append(u"    <priority>%s</priority>" % priorite)
    lignes.append(u"  </url>")
lignes.append(u"</urlset>")
io.open("site/sitemap.xml", "w", encoding="utf-8").write(u"\n".join(lignes) + u"\n")
print("site/sitemap.xml             ", len(pages), "adresses")
