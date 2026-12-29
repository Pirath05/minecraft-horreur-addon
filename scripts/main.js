import { world, system } from "@minecraft/server";

const NS = "horreur";
const MONSTRES = ["veilleur", "rampant", "pleureuse", "boucher"].map((n) => `${NS}:${n}`);
const AMBIANCE = ["ambient.cave", "mob.endermen.stare", "mob.ghast.moan", "mob.zombie.wood", "random.door_close"];
const PERIODE_NUIT_ROUGE = 4;

const peurs = new Map();
const brouillard = new Map();
let nuitRougeForcee = 0;

const hasard = (min, max) => min + Math.random() * (max - min);
const choix = (liste) => liste[Math.floor(Math.random() * liste.length)];
const actif = () => world.getDynamicProperty(`${NS}:off`) !== true;
const estNuit = () => world.getTimeOfDay() >= 13000 && world.getTimeOfDay() < 23000;
const estNuitRouge = () =>
  system.currentTick < nuitRougeForcee || (estNuit() && world.getDay() % PERIODE_NUIT_ROUGE === PERIODE_NUIT_ROUGE - 1);

function distance(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

function possedeAmulette(joueur) {
  const sac = joueur.getComponent("minecraft:inventory")?.container;
  if (!sac) return false;
  for (let i = 0; i < sac.size; i++) {
    if (sac.getItem(i)?.typeId === `${NS}:amulette`) return true;
  }
  return false;
}

function sousTerre(joueur) {
  if (joueur.dimension.id !== "minecraft:overworld") return false;
  try {
    const haut = joueur.dimension.getTopmostBlock({ x: joueur.location.x, z: joueur.location.z });
    return !!haut && haut.y > joueur.location.y + 8;
  } catch {
    return false;
  }
}

function monstresProches(joueur, rayon) {
  return joueur.dimension
    .getEntities({ location: joueur.location, maxDistance: rayon })
    .filter((e) => MONSTRES.includes(e.typeId));
}

function trouverPlace(dimension, centre, min, max, direction) {
  for (let essai = 0; essai < 12; essai++) {
    const angle = direction === undefined ? hasard(0, Math.PI * 2) : direction + hasard(-0.6, 0.6);
    const rayon = hasard(min, max);
    const x = Math.floor(centre.x + Math.cos(angle) * rayon);
    const z = Math.floor(centre.z + Math.sin(angle) * rayon);
    for (let dy = 5; dy >= -5; dy--) {
      const y = Math.floor(centre.y) + dy;
      try {
        const sol = dimension.getBlock({ x, y: y - 1, z });
        const pieds = dimension.getBlock({ x, y, z });
        const corps = dimension.getBlock({ x, y: y + 1, z });
        const tete = dimension.getBlock({ x, y: y + 2, z });
        if (sol && !sol.isAir && !sol.isLiquid && pieds?.isAir && corps?.isAir && tete?.isAir) {
          return { x: x + 0.5, y, z: z + 0.5 };
        }
      } catch {
        break;
      }
    }
  }
  return undefined;
}

function apparaitre(joueur, type, min, max, derriere = false) {
  let direction;
  if (derriere) {
    const vue = joueur.getViewDirection();
    direction = Math.atan2(-vue.z, -vue.x);
  }
  const place = trouverPlace(joueur.dimension, joueur.location, min, max, direction);
  if (!place) return undefined;
  try {
    return joueur.dimension.spawnEntity(type, place);
  } catch {
    return undefined;
  }
}

function jumpscare(joueur) {
  joueur.camera.fade({
    fadeColor: { red: 0.25, green: 0, blue: 0 },
    fadeTime: { fadeInTime: 0.05, holdTime: 0.3, fadeOutTime: 0.8 },
  });
  joueur.onScreenDisplay.setTitle("§4§lDERRIÈRE TOI", { fadeInDuration: 0, stayDuration: 25, fadeOutDuration: 10 });
  joueur.playSound("mob.ghast.scream", { volume: 1, pitch: 0.6 });
  joueur.addEffect("darkness", 80, { showParticles: false });
}

function gererBrouillard(joueur, voulu) {
  if (brouillard.get(joueur.id) === voulu) return;
  joueur.runCommand(`fog @s remove ${NS}`);
  if (voulu) joueur.runCommand(`fog @s push ${NS}:${voulu} ${NS}`);
  brouillard.set(joueur.id, voulu);
}

function cycleJoueur(joueur) {
  const surface = joueur.dimension.id === "minecraft:overworld";
  const obscur = surface && (estNuit() || sousTerre(joueur));
  const rouge = surface && estNuitRouge();
  const protege = possedeAmulette(joueur);
  const proches = monstresProches(joueur, 20).length;

  let peur = peurs.get(joueur.id) ?? 0;
  peur += obscur ? 1 : -4;
  peur += proches * 3;
  if (rouge) peur += 2;
  if (protege) peur -= 3;
  peur = Math.max(0, Math.min(100, peur));

  gererBrouillard(joueur, rouge ? "nuit_rouge" : surface && estNuit() ? "brouillard" : undefined);

  if (peur >= 100) {
    jumpscare(joueur);
    if (!protege) apparaitre(joueur, `${NS}:veilleur`, 4, 8, true);
    peur = 45;
  } else if (peur >= 70) {
    joueur.playSound("mob.warden.heartbeat", { volume: 1 });
  }

  if (obscur && Math.random() < 0.06) {
    joueur.playSound(choix(AMBIANCE), { volume: 0.7, pitch: hasard(0.5, 0.9) });
  }
  if (obscur && !protege && Math.random() < 0.008 && proches < 3) {
    apparaitre(joueur, `${NS}:veilleur`, 14, 22, true);
  }
  if (rouge && proches < 6 && Math.random() < 0.15) {
    apparaitre(joueur, choix(MONSTRES), 12, 24);
  }

  peurs.set(joueur.id, peur);
  if (peur > 0) {
    const barres = Math.round(peur / 10);
    joueur.onScreenDisplay.setActionBar(`§7Peur §4${"▮".repeat(barres)}§8${"▯".repeat(10 - barres)}`);
  }
}

function estRegarde(entite, joueur) {
  const oeil = joueur.getHeadLocation();
  const cible = { x: entite.location.x, y: entite.location.y + 1.8, z: entite.location.z };
  const d = distance(oeil, cible);
  if (d > 32 || d < 0.1) return false;
  const vers = { x: (cible.x - oeil.x) / d, y: (cible.y - oeil.y) / d, z: (cible.z - oeil.z) / d };
  const vue = joueur.getViewDirection();
  if (vue.x * vers.x + vue.y * vers.y + vue.z * vers.z < 0.8) return false;
  const mur = joueur.dimension.getBlockFromRay(oeil, vers, { maxDistance: d, includePassableBlocks: false });
  return !mur;
}

function cycleMonstres() {
  for (const joueur of world.getAllPlayers()) {
    for (const monstre of monstresProches(joueur, 32)) {
      if (!monstre.isValid) continue;
      const d = distance(joueur.location, monstre.location);
      if (monstre.typeId === `${NS}:veilleur` && estRegarde(monstre, joueur)) {
        monstre.addEffect("slowness", 8, { amplifier: 20, showParticles: false });
        monstre.addEffect("weakness", 8, { amplifier: 20, showParticles: false });
        monstre.clearVelocity();
      } else if (monstre.typeId === `${NS}:pleureuse` && d < 8 && Math.random() < 0.02) {
        joueur.playSound("mob.ghast.scream", { pitch: 1.6 });
        joueur.addEffect("darkness", 100, { showParticles: false });
        joueur.addEffect("slowness", 60, { amplifier: 1 });
      } else if (monstre.typeId === `${NS}:rampant` && d > 3 && d < 8 && Math.random() < 0.05) {
        monstre.applyImpulse({
          x: ((joueur.location.x - monstre.location.x) / d) * 0.7,
          y: 0.35,
          z: ((joueur.location.z - monstre.location.z) / d) * 0.7,
        });
      }
    }
  }
}

system.runInterval(() => {
  if (!actif()) return;
  for (const joueur of world.getAllPlayers()) cycleJoueur(joueur);
}, 20);

system.runInterval(() => {
  if (actif()) cycleMonstres();
}, 4);

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  if (damageSource.damagingEntity?.typeId !== `${NS}:boucher`) return;
  if (hurtEntity.isValid) hurtEntity.addEffect("slowness", 60, { amplifier: 2 });
});

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  peurs.set(player.id, 0);
  brouillard.delete(player.id);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  peurs.delete(playerId);
  brouillard.delete(playerId);
});

system.afterEvents.scriptEventReceive.subscribe(({ id, sourceEntity }) => {
  if (id === `${NS}:off`) {
    world.setDynamicProperty(`${NS}:off`, true);
    for (const joueur of world.getAllPlayers()) gererBrouillard(joueur, undefined);
  }
  if (id === `${NS}:on`) world.setDynamicProperty(`${NS}:off`, false);
  if (id === `${NS}:nuit`) {
    nuitRougeForcee = system.currentTick + 20 * 180;
    world.sendMessage("§4La nuit rouge commence...");
  }
  const joueur = world.getAllPlayers().find((p) => p.id === sourceEntity?.id);
  if (id === `${NS}:jumpscare` && joueur) jumpscare(joueur);
});
