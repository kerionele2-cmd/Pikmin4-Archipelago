"""Dependencies shared by the launcher and the AP world."""
import re

CREATURE_NAMES = ('ActorSpawner', 'Amembo', 'Arikui', 'Awadako', 'Baby', 'BabyCrow', 'BigChappy', 'BigFireTank', 'BigFrog', 'BigEgg', 'BigIceTank', 'BigKingChappy', 'BigUjinko', 'BikkuriGiku', 'BikkuriKinoko', 'Billy', 'BokeNameko', 'Chappy', 'DamagumoCannon', 'Demejako', 'DiscoDamagumo', 'Dodoro', 'DodoroEgg', 'DokuNameko', 'Dorombo', 'Egg', 'ElecMushi', 'ElecOtakara', 'ElecSenbei', 'FireChappy', 'FireOtakara', 'FireTank', 'Frog', 'Futakuchi', 'FutakuchiAdult', 'GasKogane', 'GasOtakara', 'HageDamagumo', 'Hambo', 'Hanachirashi', 'Hari', 'Hariuo', 'IceChappy', 'IceFrog', 'IceKochappy', 'IceMar', 'IceOtakara', 'IceSenbei', 'IceTank', 'Iwakko', 'Kaburi', 'Kajiokoshi', 'Kanitama', 'KareHambo', 'Kemekuji', 'KingChappy', 'KinoKajiokoshi', 'KinoKochappy', 'Kochappy', 'Kogane', 'Kogani', 'KumaChappy', 'KumaKochappy', 'Kurage', 'Kurione', 'Mar', 'MarigumoNet', 'MarigumoNet_Low', 'MaroFrog', 'MiniMochi', 'MitsuMochi', 'Miulin', 'Namazu', 'NightBaby', 'NightChappy', 'NightFireChappy', 'NightFrog', 'NightKaburi', 'NightKareHambo', 'NightKochappy', 'NightMar', 'NightTobiKaburi', 'NightTobinko', 'NiseBoss', 'NiseZako', 'Nomi', 'NumaSuitori', 'OoKogane', 'OoKurage', 'OoPanModoki', 'Otama', 'PanModoki', 'Patroller', 'RedShijimi', 'Rusher', 'Sakadachi', 'Sarai', 'Shako', 'Shippo', 'ShippoZako', 'SnakeCrow', 'Suitori', 'TamagoMushi', 'TenKochappy', 'TentenChappy', 'ThrowEater', 'TobiKaburi', 'Tobinko', 'Tobiuo', 'UjinkoA', 'UjinkoB', 'WaterOtakara', 'WaterTank', 'WhiteShijimi', 'YakiSenbei', 'Yamashinju', 'YellowShijimi', 'YukiFutakuchi', 'YukiFutakuchiAdult', 'Yukimushi')

BOSS_NAMES = ('BigFrog', 'BigKingChappy', 'BokeNameko', 'DamagumoCannon', 'Demejako', 'DiscoDamagumo', 'Dodoro', 'DodoroEgg', 'DokuNameko', 'FutakuchiAdult', 'HageDamagumo', 'Hari', 'KingChappy', 'Mar', 'MitsuMochi', 'NiseBoss', 'OoPanModoki', 'Sakadachi', 'Shippo', 'SnakeCrow', 'YukiFutakuchiAdult', 'Yukimushi')
NIGHT_NAMES = ('Arikui', 'Baby', 'BigChappy', 'BigKingChappy', 'Chappy', 'Dodoro', 'DodoroEgg', 'HageDamagumo', 'IceChappy', 'IceKochappy', 'IceMar', 'Kajiokoshi', 'KareHambo', 'Kemekuji', 'KingChappy', 'KinoKajiokoshi', 'KinoKochappy', 'Kochappy', 'KumaChappy', 'KumaKochappy', 'Namazu', 'NightBaby', 'NightChappy', 'NightFireChappy', 'NightFrog', 'NightKaburi', 'NightKareHambo', 'NightKochappy', 'NightMar', 'NightTobiKaburi', 'NightTobinko', 'Rusher', 'TenKochappy', 'TentenChappy', 'UjinkoB')

STAT_RANGES = {
    "creatureWeightMultiplier": "Peso de criaturas",
    "healthMultiplier": "Salud de criaturas",
    "creatureSparkliumMultiplier": "Sparklium de criaturas",
    "treasureWeightMultiplier": "Peso de tesoros",
    "sproutMultiplier": "Brotes",
    "shopMultiplier": "Precios de tienda",
    "shopUnlockMultiplier": "Requisitos de tienda",
    "freezeMultiplier": "Acumulación de hielo",
    "freezeDamageMultiplier": "Daño al congelar",
    "purpleDirectHitMultiplier": "Impacto púrpura",
    "poisonDamageMultiplier": "Daño de veneno",
}


def runner_settings(values):
    """Translate the AP's scalar bounds to the map generator's ranges."""
    result = dict(values)
    for key in STAT_RANGES:
        result[key] = [result.pop(key + "Min"), result.pop(key + "Max")]
    result["weights"] = result.pop("creatureWeights", {})
    return result


def availability(values):
    """Return explanations for settings whose parents are inactive."""
    reasons = {}

    def enabled(key):
        return bool(values.get(key)) and key not in reasons

    def require(keys, parents, reason):
        if not any(enabled(parent) for parent in parents):
            for key in keys:
                reasons[key] = reason

    require(("randOverworldOnly", "randDisabled", "retainExits"), ("randPortals",),
            "Activa Aleatorizar portales para usar este ajuste.")
    require(("forceCaves", "objectsLfL", "hazardsLfL", "excludeGates", "gatesDrop",
             "randObjectDrops", "allObjectsDrop", "objectsKeepGenerateNum", "randMaterialPiles"),
            ("randObjects",), "Activa Aleatorizar objetos para usar este ajuste.")
    require(("objectDropChance",), ("allObjectsDrop",),
            "Activa Todos los objetos dejan algo para usar este ajuste.")
    require(("retainOSTOnions",), ("randAllOnions",),
            "Activa Aleatorizar otras cebollas para usar este ajuste.")
    changes = ("randCreatures", "randObjects")
    require(("randEnemyDrops", "allCreaturesDrop", "randGenerateNums", "randBossGenerateNums",
             "retainSpawners", "retainNonBosses", "retainBosses", "allBosses",
             "retainWildPikmin", "bossesCanDrop", "noOverworldSnowfake",
             "asInfiniteChance", "asLimit", "asIntervalLimit"), changes,
            "Activa la aleatorización de criaturas u objetos para usar este ajuste.")
    require(("creatureDropChance",), ("allCreaturesDrop",),
            "Activa Todos dejan algo para usar este ajuste.")
    require(("randGenerateNumLimit",), ("randGenerateNums",),
            "Activa Aleatorizar cantidades para usar este límite.")
    require(("randBossGenerateNumLimit",), ("randBossGenerateNums",),
            "Activa Aleatorizar cantidad de jefes para usar este límite.")
    require(("bossDropChance",), ("bossesCanDrop",),
            "Activa Permitir jefes en caídas para usar esta probabilidad.")
    if enabled("allBosses"):
        reasons["retainNonBosses"] = "Se ignora cuando Solo jefes está activado."
        reasons["retainBosses"] = "Se ignora cuando Solo jefes está activado."
    return reasons


def prepare_settings(values, defaults):
    """Apply inactive settings and validate active numeric bounds."""
    result = dict(values)
    inactive = availability(result)
    for key in inactive:
        result[key] = False if type(defaults[key]) is bool else defaults[key]
    positive = ("randGenerateNumLimit", "randBossGenerateNumLimit", "asLimit", "asIntervalLimit",
                "randMaxDrops", "dropLimitMax")
    for key in positive:
        if key not in inactive and result[key] < 1:
            raise ValueError(f"{key} debe ser al menos 1.")
    if not 0 <= result["startingFlarlics"] <= 8:
        raise ValueError("Flarlic iniciales debe estar entre 0 y 8.")
    for key, label in STAT_RANGES.items():
        low, high = result[key + "Min"], result[key + "Max"]
        if not 0 <= low <= high <= 200:
            raise ValueError(f"{label} requiere límites entre 0 y 200, de menor a mayor.")
    weights = result["creatureWeights"]
    if not isinstance(weights, dict) or any(
        not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key)
        or type(value) is not int or not 0 <= value <= 100
        for key, value in weights.items()
    ):
        raise ValueError("Los pesos requieren nombres internos y valores enteros entre 0 y 100.")
    if any(key not in CREATURE_NAMES for key in weights):
        raise ValueError("Hay nombres de criaturas desconocidos.")
    if not any(weights.get(key, 1) for key in CREATURE_NAMES):
        raise ValueError("Debe quedar al menos una criatura con peso positivo.")
    if result["randCreatures"] and (result["allBosses"] or result["retainBosses"]):
        if not any(weights.get(key, 1) for key in BOSS_NAMES):
            raise ValueError("La configuración de jefes requiere al menos un jefe con peso positivo.")
    if result["randomiseNight"] and (result["randCreatures"] or result["randObjects"]):
        if not any(weights.get(key, 1) for key in NIGHT_NAMES):
            raise ValueError("La noche requiere al menos una criatura nocturna con peso positivo.")
    return result


def warnings(values, story_logic):
    messages = []
    if values["randPortals"]:
        messages.append("Los portales aleatorios pueden romper las rutas de la lógica AP.")
    if values["randDisabled"]:
        messages.append("Cambiar los Pikmin permitidos en cuevas puede bloquear rutas.")
    if values["forceCaves"]:
        messages.append("Los cambios forzados en cuevas pueden bloquear rutas.")
    if values["gatesDrop"]:
        messages.append("Las caídas de puertas pueden causar fallos del generador.")
    try:
        starting_flarlics = int(values["startingFlarlics"])
    except (ValueError, TypeError):
        starting_flarlics = 0
    if story_logic and (values["randStartingOnion"] or values["randAllOnions"] or starting_flarlics > 0):
        messages.append("Las cebollas o Flarlic iniciales aleatorios pueden diferir de la progresión AP.")
    return messages
