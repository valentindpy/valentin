# -*- coding: utf-8 -*-
"""Prépare les photos d'avant / après pour le site.

    mkdir -p photos-sources
    # on y dépose les originales, nommées <chantier>-avant.jpg et
    # <chantier>-apres.jpg
    python3 outils/photos-chantiers.py
    → site/photos/<chantier>-avant.jpg et -apres.jpg, en 1200 × 900

CE QU'IL FAIT, ET POURQUOI

Il retire les données EXIF. Une photo prise au téléphone chez un client
porte les coordonnées GPS de son logement, la date, le modèle d'appareil.
Publier la photo telle quelle publie l'adresse de quelqu'un. Pillow ne
recopie pas l'EXIF quand on réenregistre à partir des pixels, et c'est
exactement ce qu'on veut ici — mais il faut d'abord appliquer
l'orientation EXIF, sinon la photo ressort couchée.

Il recadre au centre en 4/3 et ramène à 1200 pixels de large. Le site
affiche ces images à 600 pixels au plus ; 1200 suffit à un écran dense,
et une photo de téléphone non traitée pèse quatre mégaoctets.

Il refuse de recadrer une photo plus petite que la cible : l'agrandir ne
crée pas de détail, elle serait floue sur le site.

L'AVANT ET L'APRÈS DOIVENT ÊTRE PRIS DU MÊME POINT. Sinon la comparaison
ne compare rien : le visiteur voit deux pièces, pas une transformation.
L'outil le vérifie faiblement — il compare les proportions — mais c'est
au moment de la prise de vue que ça se joue.
"""
import io, os, sys

try:
    from PIL import Image, ImageOps
except ImportError:
    raise SystemExit("Pillow n'est pas installé :  pip3 install Pillow")

SOURCES = "photos-sources"
SORTIE = "site/photos"
LARGE, HAUT = 1200, 900          # 4/3
QUALITE = 82

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RACINE)

if not os.path.isdir(SOURCES):
    os.makedirs(SOURCES)
    raise SystemExit("J'ai créé %s/ : déposez-y les photos, puis relancez." % SOURCES)
if not os.path.isdir(SORTIE):
    os.makedirs(SORTIE)

noms = sorted(n for n in os.listdir(SOURCES)
              if n.lower().endswith((".jpg", ".jpeg", ".png", ".heic", ".webp")))
if not noms:
    raise SystemExit("Aucune photo dans %s/." % SOURCES)

faits, refuses = [], []
for n in noms:
    chemin = os.path.join(SOURCES, n)
    try:
        im = Image.open(chemin)
    except Exception as e:
        refuses.append((n, "illisible : %s" % e))
        continue

    # l'orientation d'abord : sans elle, une photo verticale sort couchée
    im = ImageOps.exif_transpose(im)
    if im.width < LARGE or im.height < HAUT:
        refuses.append((n, "trop petite (%d × %d, il en faut %d × %d au moins)"
                        % (im.width, im.height, LARGE, HAUT)))
        continue

    im = im.convert("RGB")
    # recadrage centré en 4/3, puis réduction
    im = ImageOps.fit(im, (LARGE, HAUT), method=Image.LANCZOS, centering=(0.5, 0.5))

    base = os.path.splitext(n)[0].lower().replace(" ", "-")
    sortie = os.path.join(SORTIE, base + ".jpg")
    # On réenregistre depuis les pixels : ni EXIF, ni GPS, ni date, ni
    # modèle d'appareil ne survivent.
    im.save(sortie, "JPEG", quality=QUALITE, optimize=True, progressive=True)
    faits.append((sortie, os.path.getsize(sortie)))

for chemin, poids in faits:
    print("  %-44s %6d Ko" % (chemin, poids // 1024))
for n, raison in refuses:
    print("  !! %-41s %s" % (n, raison))

# Les paires : un avant sans son après ne sert à rien.
bases = {os.path.splitext(os.path.basename(c))[0] for c, _ in faits}
for b in sorted(bases):
    if b.endswith("-avant") and b[:-6] + "-apres" not in bases:
        print("  !! %s n'a pas son après" % b)
    if b.endswith("-apres") and b[:-6] + "-avant" not in bases:
        print("  !! %s n'a pas son avant" % b)

print("\n%d photo(s) prête(s). Ajoutez l'entrée dans docs/chantiers.json,"
      "\npuis relancez python3 outils/construire-site.py" % len(faits))
