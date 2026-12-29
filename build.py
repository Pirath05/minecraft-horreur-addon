#!/usr/bin/env python3
import json
import random
import shutil
import struct
import uuid
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).parent
BUILD = ROOT / "build"
BP = BUILD / "horreur_BP"
RP = BUILD / "horreur_RP"
DIST = ROOT / "dist"
NS = "horreur"
VERSION = [1, 0, 0]
ENGINE = [1, 21, 90]
TEX = 128


def part(bone, origin, size, pivot, color=None):
    return {"bone": bone, "origin": origin, "size": size, "pivot": pivot, "color": color}


MONSTERS = {
    "veilleur": {
        "fr": "Le Veilleur", "en": "The Watcher",
        "health": 40, "damage": 8, "speed": 0.36, "weight": 20, "box": (0.7, 2.8),
        "color": (14, 12, 16), "eyes": (240, 240, 240), "mouth": None,
        "parts": [
            part("body", [-3, 22, -2], [6, 14, 4], [0, 36, 0]),
            part("head", [-3, 36, -3], [6, 8, 6], [0, 36, 0]),
            part("rightLeg", [-3, 0, -1], [2, 22, 2], [-2, 22, 0]),
            part("leftLeg", [1, 0, -1], [2, 22, 2], [2, 22, 0]),
            part("rightArm", [-5, 10, -1], [2, 26, 2], [-4, 35, 0]),
            part("leftArm", [3, 10, -1], [2, 26, 2], [4, 35, 0]),
        ],
    },
    "rampant": {
        "fr": "Le Rampant", "en": "The Crawler",
        "health": 16, "damage": 4, "speed": 0.38, "weight": 40, "box": (0.9, 0.8),
        "color": (150, 128, 112), "eyes": (200, 20, 20), "mouth": (60, 0, 0),
        "parts": [
            part("body", [-4, 5, -5], [8, 5, 12], [0, 8, 0]),
            part("head", [-4, 6, -12], [8, 7, 7], [0, 9, -5]),
            part("rightArm", [-8, 0, -4], [3, 9, 3], [-5, 8, -3]),
            part("leftArm", [5, 0, -4], [3, 9, 3], [5, 8, -3]),
            part("rightLeg", [-8, 0, 4], [3, 9, 3], [-5, 8, 5]),
            part("leftLeg", [5, 0, 4], [3, 9, 3], [5, 8, 5]),
        ],
    },
    "pleureuse": {
        "fr": "La Pleureuse", "en": "The Weeper",
        "health": 24, "damage": 5, "speed": 0.26, "weight": 15, "box": (0.6, 1.95),
        "color": (205, 208, 204), "eyes": (5, 5, 5), "mouth": (20, 0, 0),
        "parts": [
            part("body", [-4, 2, -2], [8, 22, 4], [0, 24, 0]),
            part("head", [-4, 24, -4], [8, 8, 8], [0, 24, 0]),
            part("head", [-5, 14, 2], [10, 19, 3], [0, 24, 0], (10, 8, 8)),
            part("head", [-5, 32, -5], [10, 1, 10], [0, 24, 0], (10, 8, 8)),
            part("rightArm", [-6, 10, -1], [2, 14, 2], [-5, 23, 0]),
            part("leftArm", [4, 10, -1], [2, 14, 2], [5, 23, 0]),
        ],
    },
    "boucher": {
        "fr": "Le Boucher", "en": "The Butcher",
        "health": 80, "damage": 12, "speed": 0.2, "weight": 6, "box": (1.2, 2.4),
        "color": (112, 70, 62), "eyes": (255, 170, 0), "mouth": (30, 0, 0),
        "parts": [
            part("body", [-8, 12, -5], [16, 18, 10], [0, 30, 0]),
            part("body", [-6, 12, -6], [12, 14, 1], [0, 30, 0], (130, 120, 105)),
            part("head", [-4, 30, -5], [8, 8, 8], [0, 30, 0]),
            part("rightLeg", [-7, 0, -3], [6, 12, 6], [-4, 12, 0]),
            part("leftLeg", [1, 0, -3], [6, 12, 6], [4, 12, 0]),
            part("rightArm", [-14, 9, -3], [6, 21, 6], [-9, 28, 0]),
            part("leftArm", [8, 9, -3], [6, 21, 6], [9, 28, 0]),
        ],
    },
}


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def save_png(path, pixels):
    height, width = len(pixels), len(pixels[0])
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in pixels)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def layout(parts):
    x = y = row = 0
    result = []
    for p in parts:
        w, h, d = p["size"]
        bw, bh = 2 * (w + d), d + h
        if x + bw > TEX:
            x, y, row = 0, y + row, 0
        if y + bh > TEX:
            raise ValueError("texture trop petite")
        result.append((p, (x, y)))
        x += bw
        row = max(row, bh)
    return result


def paint(name, monster, placed):
    rng = random.Random(name)
    img = [[(0, 0, 0, 0)] * TEX for _ in range(TEX)]

    def dot(x, y, color, noise=0):
        n = rng.randint(-noise, noise)
        img[y][x] = tuple(max(0, min(255, c + n)) for c in color) + (255,)

    head_done = False
    for p, (u, v) in placed:
        w, h, d = p["size"]
        base = p["color"] or monster["color"]
        for y in range(v, v + d + h):
            for x in range(u, u + 2 * (w + d)):
                if y < v + d and not u + d <= x < u + d + 2 * w:
                    continue
                stain = rng.random()
                color = (90, 8, 8) if stain < 0.04 else base
                dot(x, y, color, 10)
        if p["bone"] == "head" and not head_done:
            head_done = True
            fx, fy = u + d, v + d
            for ex in (1, w - 3):
                for dx in range(2):
                    dot(fx + ex + dx, fy + 2, monster["eyes"])
                    dot(fx + ex + dx, fy + 3, monster["eyes"] if dx else (90, 0, 0))
            if monster["mouth"]:
                for dx in range(2, w - 2):
                    for dy in range(h - 3, h - 1):
                        dot(fx + dx, fy + dy, monster["mouth"])
                    if dx % 2 == 0:
                        dot(fx + dx, fy + h - 3, (220, 215, 190))
    save_png(RP / "textures" / "entity" / f"{name}.png", img)


def geometry(name, placed):
    bones = {}
    for p, uv in placed:
        bone = bones.setdefault(p["bone"], {"name": p["bone"], "pivot": p["pivot"], "cubes": []})
        bone["cubes"].append({"origin": p["origin"], "size": p["size"], "uv": list(uv)})
    save_json(RP / "models" / "entity" / f"{name}.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.{NS}.{name}",
                "texture_width": TEX, "texture_height": TEX,
                "visible_bounds_width": 4, "visible_bounds_height": 4,
                "visible_bounds_offset": [0, 1.5, 0],
            },
            "bones": list(bones.values()),
        }],
    })


def behavior(name, m):
    width, height = m["box"]
    save_json(BP / "entities" / f"{name}.json", {
        "format_version": "1.21.0",
        "minecraft:entity": {
            "description": {
                "identifier": f"{NS}:{name}",
                "is_spawnable": True, "is_summonable": True,
            },
            "components": {
                "minecraft:type_family": {"family": ["monster", NS, "mob"]},
                "minecraft:health": {"value": m["health"], "max": m["health"]},
                "minecraft:attack": {"damage": m["damage"]},
                "minecraft:movement": {"value": m["speed"]},
                "minecraft:collision_box": {"width": width, "height": height},
                "minecraft:movement.basic": {},
                "minecraft:jump.static": {},
                "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True},
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
                "minecraft:despawn": {"despawn_from_distance": {}},
                "minecraft:behavior.float": {"priority": 0},
                "minecraft:behavior.hurt_by_target": {"priority": 1},
                "minecraft:behavior.nearest_attackable_target": {
                    "priority": 2,
                    "must_see": False,
                    "entity_types": [{
                        "filters": {"test": "is_family", "subject": "other", "value": "player"},
                        "max_dist": 32,
                    }],
                },
                "minecraft:behavior.melee_attack": {"priority": 3, "track_target": True},
                "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6},
                "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 16},
            },
        },
    })
    save_json(BP / "spawn_rules" / f"{name}.json", {
        "format_version": "1.8.0",
        "minecraft:spawn_rules": {
            "description": {"identifier": f"{NS}:{name}", "population_control": "monster"},
            "conditions": [{
                "minecraft:spawns_on_surface": {},
                "minecraft:spawns_underground": {},
                "minecraft:brightness_filter": {"min": 0, "max": 7, "adjust_for_weather": True},
                "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
                "minecraft:weight": {"default": m["weight"]},
                "minecraft:herd": {"min_size": 1, "max_size": 1},
                "minecraft:biome_filter": {"test": "has_biome_tag", "operator": "!=", "value": "mushroom_island"},
            }],
        },
    })


def client(name, m):
    hexa = lambda c: "#%02x%02x%02x" % c
    save_json(RP / "entity" / f"{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"{NS}:{name}",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": f"textures/entity/{name}"},
                "geometry": {"default": f"geometry.{NS}.{name}"},
                "animations": {"walk": f"animation.{NS}.walk", "look": f"animation.{NS}.look"},
                "scripts": {"animate": ["walk", "look"]},
                "render_controllers": [f"controller.render.{NS}"],
                "spawn_egg": {"base_color": hexa(m["color"]), "overlay_color": hexa(m["eyes"])},
            },
        },
    })


def shared_assets():
    swing = "math.cos(query.modified_distance_moved * 38.17) * 45.0 * query.modified_move_speed"
    opposite = f"-({swing})"
    save_json(RP / "animations" / "horreur.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            f"animation.{NS}.walk": {"loop": True, "bones": {
                "rightLeg": {"rotation": [swing, 0, 0]},
                "leftLeg": {"rotation": [opposite, 0, 0]},
                "rightArm": {"rotation": [opposite, 0, 0]},
                "leftArm": {"rotation": [swing, 0, 0]},
            }},
            f"animation.{NS}.look": {"loop": True, "bones": {
                "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]},
            }},
        },
    })
    save_json(RP / "render_controllers" / "horreur.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {f"controller.render.{NS}": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
        }},
    })
    for name, color, start, end in (("brouillard", "#0b0d12", 6, 40), ("nuit_rouge", "#2a0303", 3, 26)):
        save_json(RP / "fogs" / f"{name}.json", {
            "format_version": "1.16.100",
            "minecraft:fog_settings": {
                "description": {"identifier": f"{NS}:{name}"},
                "distance": {"air": {
                    "fog_start": start, "fog_end": end,
                    "fog_color": color, "render_distance_type": "fixed",
                }},
            },
        })


def amulet():
    art = [
        "................", ".....cc..cc.....", "....c......c....", "....c......c....",
        ".....c....c.....", "......c..c......", ".......cc.......", "......gggg......",
        ".....ggggggg....", "....ggrrrrgg....", "....ggrwrrgg....", "....ggrrrrgg....",
        "....ggrrrrgg....", ".....gggggg.....", "......gggg......", "................",
    ]
    palette = {
        ".": (0, 0, 0, 0), "c": (130, 130, 140, 255), "g": (214, 170, 50, 255),
        "r": (150, 10, 20, 255), "w": (255, 200, 200, 255),
    }
    save_png(RP / "textures" / "items" / "amulette.png", [[palette[c] for c in row[:16]] for row in art])
    save_json(RP / "textures" / "item_texture.json", {
        "resource_pack_name": NS,
        "texture_name": "atlas.items",
        "texture_data": {f"{NS}_amulette": {"textures": "textures/items/amulette"}},
    })
    save_json(BP / "items" / "amulette.json", {
        "format_version": "1.21.90",
        "minecraft:item": {
            "description": {"identifier": f"{NS}:amulette", "menu_category": {"category": "equipment"}},
            "components": {"minecraft:icon": f"{NS}_amulette", "minecraft:max_stack_size": 1},
        },
    })
    save_json(BP / "recipes" / "amulette.json", {
        "format_version": "1.20.10",
        "minecraft:recipe_shaped": {
            "description": {"identifier": f"{NS}:amulette"},
            "tags": ["crafting_table"],
            "pattern": [" S ", "GBG", " G "],
            "key": {
                "S": {"item": "minecraft:string"},
                "G": {"item": "minecraft:gold_ingot"},
                "B": {"item": "minecraft:bone"},
            },
            "unlock": [{"item": "minecraft:bone"}],
            "result": {"item": f"{NS}:amulette"},
        },
    })


def texts():
    for lang, key, item in (("fr_FR", "fr", "Amulette de protection"), ("en_US", "en", "Protective Amulet")):
        lines = [f"item.{NS}:amulette={item}"]
        egg = "Œuf de " if lang == "fr_FR" else "Spawn "
        for name, m in MONSTERS.items():
            lines.append(f"entity.{NS}:{name}.name={m[key]}")
            lines.append(f"item.spawn_egg.entity.{NS}:{name}.name={egg}{m[key]}")
        for pack in (BP, RP):
            folder = pack / "texts"
            folder.mkdir(parents=True, exist_ok=True)
            pack_lines = ["pack.name=Horreur", "pack.description=Nuits de terreur et nouveaux monstres"]
            body = pack_lines + (lines if pack == RP else [])
            (folder / f"{lang}.lang").write_text("\n".join(body) + "\n", encoding="utf-8")
    for pack in (BP, RP):
        save_json(pack / "texts" / "languages.json", ["en_US", "fr_FR"])


def manifests():
    uid = lambda key: str(uuid.uuid5(uuid.NAMESPACE_URL, f"minecraft-horreur/{key}"))

    def manifest(key, modules, dependencies):
        return {
            "format_version": 2,
            "header": {
                "name": "pack.name", "description": "pack.description",
                "uuid": uid(key), "version": VERSION, "min_engine_version": ENGINE,
            },
            "modules": modules,
            "dependencies": dependencies,
        }

    save_json(BP / "manifest.json", manifest("bp", [
        {"type": "data", "uuid": uid("bp-data"), "version": VERSION},
        {"type": "script", "language": "javascript", "uuid": uid("bp-script"),
         "entry": "scripts/main.js", "version": VERSION},
    ], [
        {"uuid": uid("rp"), "version": VERSION},
        {"module_name": "@minecraft/server", "version": "2.0.0"},
    ]))
    save_json(RP / "manifest.json", manifest("rp", [
        {"type": "resources", "uuid": uid("rp-res"), "version": VERSION},
    ], []))


def package():
    DIST.mkdir(exist_ok=True)
    target = DIST / "horreur.mcaddon"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for pack in (BP, RP):
            for file in sorted(pack.rglob("*")):
                if file.is_file():
                    z.write(file, file.relative_to(BUILD).as_posix())
    return target


def main():
    shutil.rmtree(BUILD, ignore_errors=True)
    manifests()
    for name, m in MONSTERS.items():
        placed = layout(m["parts"])
        paint(name, m, placed)
        geometry(name, placed)
        behavior(name, m)
        client(name, m)
    shared_assets()
    amulet()
    texts()
    (BP / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "scripts" / "main.js", BP / "scripts" / "main.js")
    icon = [[(120, 8, 8, 255) if (x - 20) ** 2 + (y - 30) ** 2 < 36 or (x - 44) ** 2 + (y - 30) ** 2 < 36
             else (10, 8, 12, 255) for x in range(64)] for y in range(64)]
    save_png(BP / "pack_icon.png", icon)
    save_png(RP / "pack_icon.png", icon)
    print(f"Mod généré : {package()}")


if __name__ == "__main__":
    main()
