// Included in the headless main module by seed_maps.cjs.
const config = {gameDir:job.source};
const TEKI = 'Teki', OBJECTS = 'Objects';
let rawData = {}, originals = new Map();
const getFileData = async file => JSON.parse(protectNumbers(await promises.readFile(file, "utf8")));

function remember(features) {
    originals.clear();
    for (const actors of Object.values(features)) {
        for (const actor of actors) originals.set(actor.ddId, JSON.stringify(actor));
    }
}
function convert(actor, original) {
    const id = original.ddId;
    const result = originals.get(id) === JSON.stringify(actor) ? original : regenerateAGLEntity(actor, original);
    return {...result, ddId:id};
}
function write(file, value) {
    const dest = join(job.output, file.slice(config.gameDir.length));
    mkdirSync(require("path").dirname(dest), {recursive:true});
    const json = JSON.stringify(value, (k,v) => {
        if (typeof v === "number" && !Number.isFinite(v)) throw Error("Número inválido en " + k);
        return v;
    }, 1);
    writeFileSync(dest, unprotectNumbers(json));
}
function writeAGL(original, actors, map, agl) {
    if (map.startsWith("Night") && agl === AGLs.Objects_Perm) return;
    const file = getAGLPath(map, agl);
    if (!original) throw Error("Falta " + file);
    const before = original.Content[0].ActorGeneratorList;
    const indices = new Map(before.map((a, i) => [a.ddId, i]));
    const index = a => indices.get(a.ddId) ?? before.length;
    actors.sort((a, b) => index(a) - index(b));
    if (actors.every((a,i) => before[i] && JSON.stringify(a) === JSON.stringify(before[i])) && actors.length === before.length) return;
    for (const a of actors) delete a.ddId;
    write(file, actors);
}
const configPath = f => join(config.gameDir, f.folder, f.name + ".json");
export const getConfigData = async f => (await getFileData(configPath(f))).Content[1].Rows;
export const saveConfigs = async (_, f, rows) => write(configPath(f), rows);
