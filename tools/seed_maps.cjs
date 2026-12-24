// Headless adapter for DandoriDesktop 69df427. No Electron UI, IPC or plugins.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const root = path.resolve(__dirname, "..");
const engine = path.join(root, "external", "DandoriDesktop", "src");
const modules = path.join(root, "build", "dandori-runner", "node_modules");
const esbuild = require(path.join(modules, "esbuild"));
const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const data = p => fs.readFileSync(p, "utf8").replace(/\r\n/g, "\n");

function section(s, from, to) {
    const a = s.indexOf(from), b = s.indexOf(to, a);
    if (a === -1 || b === -1) throw Error("Dandori incompatible · " + from);
    return s.slice(a, b);
}

function adapter(file) {
    const s = data(file);
    const imports = s.split("\n").filter(x => /^import .* from '(fs|path|crypto|\.\/genEditing.*|\.\/utils|\.\/utils\/bytes|\.\/api\/types|\.\/utils\/logger)'/.test(x));
    let read = section(s, "export const readMapData =", "\n/****")
        .replace("if (webContents && !", "if (e.code !== 'ENOENT' || !")
        .replace(/webContents\.send\(Messages.ERROR, .+Failed reading teki data.*;/, "throw e;")
        .replaceAll("catch (e) { logger.error(e.stack); }", "catch (e) { throw e; }")
        .replace("return features;\n};", "remember(features); return features;\n};");
    const save = section(s, "export const saveMaps =", "const writeAGL =")
        .replace("outputArray.push(regenerateAGLEntity(actor, aglData))", "outputArray.push(convert(actor, aglData))");
    return imports.join("\n") + "\n" + section(s, "const getMapPath =", "\n/****") + read + save +
        data(path.join(__dirname, "seed_io.js"));
}

function modify(file) {
    return data(file)
        .replace("parseFloat((Math.random() * (max - min + 1)", "parseFloat((Math.random() * (max - min)")
        .replace("randomMarkers[InfoType.Onion].push(hubFlarlic);", "if (config.startingFlarlics > 0) $&")
        // Dropped treasure checks have no reliable position binding. Keep their identity.
        .replace("const randTreasure = randomiseTreasure(map);", "const randTreasure = name;");
}

async function run() {
    const result = await esbuild.build({
        entryPoints: [path.join(engine, "genEditing/randomiser.js")],
        platform: "node", format: "cjs", bundle: true, write: false, nodePaths: [modules], logLevel:"error",
        plugins: [{ name: "ap", setup(build) {
            build.onResolve({filter: /^electron$/}, () => ({path:"electron", namespace:"shim"}));
            build.onLoad({filter: /.*/, namespace:"shim"}, () => ({contents:"export const BrowserWindow = {}"}));
            build.onLoad({filter: /[\\/]src[\\/]main\.js$/}, a => ({contents:adapter(a.path), resolveDir:engine}));
            build.onLoad({filter: /[\\/]genEditing[\\/]randomiser\.js$/}, a => ({contents:modify(a.path), resolveDir:path.dirname(a.path)}));
            build.onLoad({filter: /[\\/]api[\\/]loadPlugins\.js$/}, () => ({contents:"export const readPlugins = () => []"}));
            build.onLoad({filter: /[\\/]utils[\\/]logger\.js$/}, () => ({contents:"export default {info(){},warn(){},error(...a){console.error(...a)}}"}));
        }}]
    });
    // Reproducible stream private to this process. ddId is temporary and never serialized.
    let state = createHash("sha256").update(job.seed).digest().readUInt32LE(0);
    Math.random = () => {
        state = (state + 0x6D2B79F5) | 0;
        let z = Math.imul(state ^ (state >>> 15), 1 | state);
        z ^= z + Math.imul(z ^ (z >>> 7), 61 | z);
        return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
    };
    console.log = () => {};
    const mod = {exports:{}};
    new Function("module", "exports", "require", "job", result.outputFiles[0].text)(mod, mod.exports, require, job);
    const failure = await mod.exports.randomiser(job.settings);
    if (failure) throw failure.e || Error(failure.failed);
}
run().catch(err => { console.error(err); process.exitCode = 1; });
