# Guide utilisateur

## 1. À qui s'adresse cet outil

Cet éditeur permet de modifier des **sauvegardes PS5 déjà déchiffrées** dans un
cadre technique contrôlé, avec pour premier jeu **Dragon Ball Z: Kakarot**. Il
n'effectue pas lui-même le déchiffrement ni la re-signature de la console :
récupérez d'abord une sauvegarde déchiffrée avec les outils appropriés côté
console.

> ⚠️ Faites toujours une copie de vos sauvegardes avant toute manipulation.
> L'outil crée un backup automatique, mais une copie manuelle reste prudente.

## 2. Installation

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[gui]"
```

## 3. Interface graphique

Lancer :

```bash
ps5-save-editor-gui
```

1. **Fichier → Ouvrir…** : sélectionnez votre sauvegarde. Le jeu est détecté
   automatiquement et les métadonnées s'affichent (moteur, classe, nombre de
   propriétés, détection du jeu).
2. Les **champs éditables** apparaissent, regroupés par catégorie (Ressources,
   Progression, Statistiques…). Un champ marqué *propriété absente* signifie que
   le schéma doit être recalibré pour votre version de sauvegarde.
3. Modifiez les valeurs, puis cliquez **Appliquer les modifications saisies**.
   Les valeurs invalides (hors bornes, mauvais type) sont refusées avec un
   message explicite.
4. **Édition → Annuler / Rétablir** pour revenir en arrière.
5. **Édition → Vérifier l'intégrité** contrôle que la sauvegarde peut être
   réécrite sans perte.
6. **Fichier → Exporter…** : choisissez un fichier de sortie. Un **backup
   horodaté** de la source est créé automatiquement.

## 4. Ligne de commande

Pour l'automatisation ou l'usage sans interface graphique :

```bash
# Générer une sauvegarde d'exemple pour tester l'outil
ps5-save-editor make-sample demo.sav

# Voir les métadonnées et le jeu détecté
ps5-save-editor info demo.sav

# Lister tous les champs éditables et leurs valeurs actuelles
ps5-save-editor fields demo.sav

# Lire une valeur
ps5-save-editor get demo.sav PlayerData.Zeni

# Modifier une ou plusieurs valeurs et exporter (backup auto)
ps5-save-editor set demo.sav PlayerData.Zeni=999999 PartyLeader.Level=150 -o modifie.sav

# Vérifier l'intégrité
ps5-save-editor integrity demo.sav
```

Options utiles de `set` / `export` :

- `-o, --output` : fichier de sortie (par défaut, refuse d'écraser la source).
- `--overwrite-source` : autoriser explicitement l'écrasement de la source.
- `--no-backup` : ne pas créer de backup (déconseillé).

## 5. Où sont stockés journaux et backups ?

- Journal des opérations : `~/.local/share/ps5-save-editor/logs/journal.jsonl`
- Backups automatiques : à côté du fichier source (`*.AAAAMMJJ-HHMMSS.bak`).

## 6. Messages d'erreur fréquents

| Message | Cause | Solution |
|---|---|---|
| « Aucun conteneur GVAS trouvé » | Sauvegarde chiffrée ou format inattendu | Déchiffrer côté console d'abord |
| « propriété absente de la sauvegarde » | Chemin du schéma non calibré pour cette version | Recalibrer le schéma du plugin |
| « Validation échouée » | Valeur hors bornes ou mauvais type | Saisir une valeur valide |
| « Refus d'écraser la sauvegarde source » | Export vers le fichier source | Choisir un autre fichier ou `--overwrite-source` |
