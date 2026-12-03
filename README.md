# Randos raquettes

Sorties raquettes autour du Rosay : carte IGN, tracés, temps, météo 7 jours, BERA, carnet de sorties, localisation, carte hors-ligne. Installable sur téléphone.

- **Adresse** : https://quentin42qm.github.io/randos-raquettes/ (GitHub Pages, branche `main`)
- **Installer sur le téléphone** : ouvrir l'adresse, puis « Ajouter à l'écran d'accueil ».
- **Icônes** : `node render-icons.js`
- **Données** : stockées uniquement dans le navigateur (localStorage).
- **Météo** : Open-Meteo, modèles Météo-France (AROME/ARPEGE) en priorité, ECMWF au-delà de J+4, ICON en contrôle. Fiabilité de chaque jour = échéance + accord entre les modèles. Actualisée à l'ouverture, au retour du réseau et toutes les heures ; hors réseau, l'âge réel de la prévision est affiché (en-tête `x-fetched` posé par `sw.js`).
- **Sorties** : `randos.json` (127 sorties dont 106 itinéraires raquettes balisés des offices de tourisme, avec tracé officiel, distance, D+/D−, profil, durée annoncée, topo, accès, variantes liées).

## Mettre à jour la liste des sorties

`tools/build_randos.py` assemble `randos.json` à partir :
- des fiches officielles récupérées sur hautesavoiemontblanc-tourisme.com (base Apidae, `tools/sheet.py`, `tools/fetch1.py`), legrandbornand.com, combloux.com et megeve-tourisme.fr (`tools/iris.py`, GPX officiels via `tools/gpx.py`) ;
- des sorties AllTrails retenues à la main (`tools/curated.json`).

Pour chaque tracé : altitudes IGN (RGE ALTI) tous les ~25 m, D+/D− lissés, temps de route depuis le chalet par l'itinéraire voiture IGN (divisé par 1,7, l'IGN étant très pessimiste en montagne), doublons retirés, variantes détectées quand deux tracés se recouvrent.

```
python3 -I tools/build_randos.py <dossier_des_fiches_brutes> randos.json
```
Après une mise à jour, augmenter le numéro de `CACHE` dans `sw.js`.
