"""Dandori Desktop 1.9.6 randomiser settings exposed by the launcher."""
import re

try:
    from .dandori_rules import prepare_settings, STAT_RANGES
except ImportError:
    from dandori_rules import prepare_settings, STAT_RANGES

GROUPS = {
    "Criaturas": (
        ("randCreatures", "Aleatorizar enemigos", True, "Sustituye criaturas por otras."),
        ("randEnemyDrops", "Aleatorizar caídas de enemigos", True, "Cambia los objetos que dejan los enemigos."),
        ("allCreaturesDrop", "Todos dejan algo", True, "Añade caídas a criaturas que no las tenían."),
        ("creatureDropChance", "Probabilidad de caída (%)", 100, "Probabilidad al añadir caídas."),
        ("randGenerateNums", "Aleatorizar cantidades", True, "Cambia la cantidad generada por actor."),
        ("randGenerateNumLimit", "Límite de cantidad", 4, "Máximo de entidades generadas por actor."),
        ("randBossGenerateNums", "Aleatorizar cantidad de jefes", True, "Permite variar las cantidades de jefes."),
        ("randBossGenerateNumLimit", "Límite de jefes", 2, "Máximo de jefes por actor."),
        ("retainSpawners", "Conservar generadores", True, "Conserva los generadores y cambia su contenido."),
        ("retainNonBosses", "Separar enemigos comunes", False, "Los comunes se sustituyen por comunes."),
        ("retainBosses", "Separar jefes", True, "Los jefes se sustituyen por jefes."),
        ("allBosses", "Solo jefes", False, "Usa jefes como candidatos de criaturas."),
        ("retainWildPikmin", "Conservar Pikmin salvajes", True, "Mantiene sus tipos originales."),
        ("bossesCanDrop", "Permitir jefes en caídas", True, "Incluye jefes en el conjunto de caídas."),
        ("bossDropChance", "Probabilidad de jefes (%)", 25, "Probabilidad de incluir jefes en ese conjunto."),
        ("noOverworldSnowfake", "Excluir Snowfake de superficie", True, "Evita su aparición al aire libre."),
        ("asInfiniteChance", "Generadores infinitos (%)", 40, "Probabilidad de generación infinita."),
        ("asLimit", "Límite de generador", 5, "Cantidad máxima del generador."),
        ("asIntervalLimit", "Intervalo máximo", 30, "Segundos máximos entre generaciones."),
    ),
    "Tesoros": (
        ("randTreasures", "Aleatorizar tesoros", True, "Sustituye tesoros por otros."),
        ("retainOSTOnions", "Conservar cebollas de Olimar", True, "Mantiene las primeras cebollas amarilla y azul de Olimar."),
        ("randMaterialPiles", "Material extra", 0, "Variación máxima del material de cada pila. Admite valores negativos."),
    ),
    "Objetos": (
        ("randPortals", "Aleatorizar portales", True, "Cambia los destinos de las entradas."),
        ("randOverworldOnly", "Solo portales exteriores", True, "Limita los cambios de portal a la superficie."),
        ("randDisabled", "Aleatorizar Pikmin excluidos", False, "Cambia los tipos permitidos en las cuevas."),
        ("retainExits", "Conservar salidas", True, "La salida vuelve a la entrada correspondiente."),
        ("randObjects", "Aleatorizar objetos secundarios", True, "Cambia objetos no esenciales."),
        ("forceCaves", "Forzar cambios en cuevas", False, "Incluye objetos de cuevas. Puede afectar las rutas."),
        ("objectsLfL", "Objetos por objetos", True, "Conserva la categoría de objeto al sustituir."),
        ("hazardsLfL", "Riesgos por riesgos", False, "Restringe los cambios entre riesgos del suelo."),
        ("excludeGates", "Excluir puertas", True, "Conserva las puertas."),
        ("gatesDrop", "Puertas con caídas", False, "Permite caídas de puertas. Dandori advierte de posibles fallos."),
        ("randObjectDrops", "Aleatorizar caídas de objetos", True, "Cambia caídas existentes."),
        ("allObjectsDrop", "Todos los objetos dejan algo", True, "Añade caídas a objetos sin ellas."),
        ("objectDropChance", "Probabilidad de caída (%)", 100, "Probabilidad al añadir caídas de objetos."),
        ("objectsKeepGenerateNum", "Conservar cantidades de objetos", True, "Mantiene la cantidad al convertir objetos en criaturas."),
        ("randStartingOnion", "Aleatorizar cebolla inicial", True, "Cambia el tipo inicial de Pikmin."),
        ("randAllOnions", "Aleatorizar otras cebollas", True, "Cambia otros tipos de cebolla en su posición."),
        ("startingFlarlics", "Flarlic iniciales", 3, "Cantidad de Flarlic iniciales en el puesto."),
    ),
    "General": (
        ("randMaxDrops", "Cantidad máxima por caída", 3, "Máximo de unidades de cada tipo por caída."),
        ("dropLimitMax", "Tipos máximos por caída", 2, "Máximo de tipos diferentes por caída."),
        ("randomiseNight", "Aleatorizar noche", True, "Usa el conjunto nocturno para las entidades nocturnas."),
        ("rebirthInterval", "Intervalo de reaparición", 5, "Días hasta que reaparecen grupos."),
        ("randIntFunction", "Función aleatoria", "even", "Even distribuye uniformemente. LowWeighted favorece cantidades bajas."),
    ),
}

GROUPS["Estadísticas"] = tuple(
    (key + bound, label + " · " + caption, 100, "Límite del porcentaje aleatorio aplicado por entidad.")
    for key, label in STAT_RANGES.items()
    for bound, caption in (("Min", "mín."), ("Max", "máx."))
) + (("creatureWeights", "Pesos de criaturas", {}, "Frecuencia relativa por criatura. Un peso de cero la excluye."),)

DEFAULTS = {key: default for entries in GROUPS.values() for key, _, default, _ in entries}


def option_name(key):
    return "dandori_" + re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def yaml_options(values):
    result = {"dandori_preset": True}
    for key, value in prepare_settings(validate(values), DEFAULTS).items():
        if key == "randIntFunction":
            value = "low_weighted" if value == "lowWeighted" else "even"
        result[option_name(key)] = value
    return result


def validate(values):
    if not isinstance(values, dict):
        raise ValueError("El preset debe ser un objeto JSON.")
    result = dict(DEFAULTS)
    for key, value in values.items():
        if key not in DEFAULTS:
            continue
        default = DEFAULTS[key]
        if type(value) is not type(default):
            raise ValueError(f"Valor incorrecto para {key}.")
        if type(value) is int:
            low = -999 if key == "randMaterialPiles" else 0
            high = (200 if key.endswith(("MultiplierMin", "MultiplierMax")) else
                    100 if key in ("creatureDropChance", "bossDropChance", "asInfiniteChance", "objectDropChance") else 999)
            if not low <= value <= high:
                raise ValueError(f"{key} debe estar entre {low} y {high}.")
        if key == "randIntFunction" and value not in ("even", "lowWeighted"):
            raise ValueError("Función aleatoria desconocida.")
        result[key] = value
    return result
