# Horreur – Add-on Minecraft Bedrock

Un add-on qui transforme les nuits de Minecraft en survival horror : nouveaux monstres, brouillard, jauge de peur et nuits rouges.

> Compatible **Minecraft Bedrock** (Windows, Android, iOS, consoles selon l'import de fichiers). Ne fonctionne pas sur Java Edition.

## Contenu

| Monstre | PV | Dégâts | Particularité |
|---|---|---|---|
| Le Veilleur | 40 | 8 | Se fige quand on le regarde |
| Le Rampant | 16 | 4 | Rapide, bondit sur sa proie |
| La Pleureuse | 24 | 5 | Son cri aveugle et ralentit |
| Le Boucher | 80 | 12 | Lent, ses coups ralentissent |

Les valeurs sont celles de base et peuvent varier avec la difficulté.

- **Jauge de peur** : elle monte la nuit, sous terre et près des monstres. À 100 %, gare à vous.
- **Nuit rouge** : toutes les 4 nuits, brouillard sanglant et vagues de monstres.
- **Ambiance** : brouillard nocturne, bruits aléatoires, battements de cœur, jumpscares.
- **Amulette de protection** : réduit la peur et empêche le Veilleur de surgir dans votre dos.

### Recette de l'amulette

| | | |
|---|---|---|
| | Ficelle | |
| Lingot d'or | Os | Lingot d'or |
| | Lingot d'or | |

## Installation

1. Téléchargez `horreur.mcaddon` (onglet *Releases*) ou générez-le.
2. Ouvrez le fichier : Minecraft l'importe automatiquement.
3. Dans les paramètres du monde, activez le **pack de comportement** et le **pack de ressources**.
4. Jouez en difficulté Facile ou plus.

## Compilation

Nécessite Python 3.8+, sans aucune dépendance.

```bash
python build.py
```

Le résultat est créé dans `dist/horreur.mcaddon`.

## Commandes (triches activées)

| Commande | Effet |
|---|---|
| `/scriptevent horreur:nuit` | Lance les effets de la nuit rouge pendant 3 minutes |
| `/scriptevent horreur:jumpscare` | Déclenche un jumpscare |
| `/scriptevent horreur:off` | Désactive la peur et les événements |
| `/scriptevent horreur:on` | Les réactive |
| `/summon horreur:veilleur` | Invoque un monstre (`rampant`, `pleureuse`, `boucher`) |

## Structure

```
build.py          génère les monstres, textures, modèles et le paquet
scripts/main.js   logique de jeu
```

Pour modifier un monstre, éditez le dictionnaire `MONSTERS` dans `build.py`.

## Avertissement

Contient des jumpscares, des sons forts et des flashs rouges.

Projet non officiel, non affilié à Mojang ni à Microsoft.
