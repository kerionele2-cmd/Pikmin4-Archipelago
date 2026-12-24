"""Derive optional AP checks from the map settings."""


def automatic_checks(settings):
    creatures = settings["randCreatures"] or settings["randEnemyDrops"]
    objects = settings["randObjects"]
    portals = settings["randPortals"]
    return {
        "encounter_checks": bool(creatures),
        "breakable_checks": bool(objects or settings["randObjectDrops"] or settings["randMaterialPiles"]),
        "mechanism_checks": bool(objects or portals),
        "discovery_checks": bool(objects),
        "exploration_checks": bool(objects or portals or settings["randMaterialPiles"]),
        "wild_pikmin_checks": bool(settings["randDisabled"] or settings["randStartingOnion"]
                                   or settings["randAllOnions"]),
    }
