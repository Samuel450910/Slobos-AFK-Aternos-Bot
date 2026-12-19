// Render PVE motion templates to transparent ProRes 4444 .mov (alpha) or .png stills.
//   node render.mjs <TemplateId> '<props json | props.json>' <out.mov|out.png> [--frame N]
//   node render.mjs --batch jobs.json      (jobs = [{id, props, out, frame?}, ...]; one bundle for all)
// props may include width/height/fps/seconds (canvas of the edit) + the template's own props.
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
let jobs;
if (argv[0] === '--batch') {
	jobs = JSON.parse(fs.readFileSync(argv[1], 'utf8'));
} else {
	const [id, propsArg, out, ...rest] = argv;
	if (!id || !out) {
		console.error("usage: node render.mjs <TemplateId> '<props json>' <out.mov|out.png> [--frame N] | --batch jobs.json");
		process.exit(2);
	}
	const props = propsArg ? JSON.parse(fs.existsSync(propsArg) ? fs.readFileSync(propsArg, 'utf8') : propsArg) : {};
	const fi = rest.indexOf('--frame');
	jobs = [{id, props, out, frame: fi >= 0 ? Number(rest[fi + 1]) : undefined}];
}
const browserExecutable = process.env.PVE_CHROME || ['/opt/pw-browsers/chromium_headless_shell', '/opt/pw-browsers/chromium']
	.find((p) => fs.existsSync(p));
const chromiumOptions = {gl: 'swangle'}; // software WebGL: works headless without a GPU (Title3D)

const outDir = fs.mkdtempSync(path.join(os.tmpdir(), 'pve-remotion-'));
const serveUrl = await bundle({entryPoint: path.join(here, 'src', 'index.ts'), publicDir: path.join(here, 'public'),
	outDir, onProgress: () => {}});
const results = [];
try {
	for (const j of jobs) {
		const inputProps = j.props || {};
		const composition = await selectComposition({serveUrl, id: j.id, inputProps, browserExecutable, chromiumOptions});
		fs.mkdirSync(path.dirname(path.resolve(j.out)), {recursive: true});
		if (j.out.endsWith('.png')) {
			const frame = j.frame ?? Math.floor(composition.durationInFrames / 2);
			await renderStill({composition, serveUrl, output: j.out, inputProps, frame, imageFormat: 'png', browserExecutable, chromiumOptions});
		} else {
			await renderMedia({
				composition, serveUrl, inputProps, outputLocation: j.out, browserExecutable, chromiumOptions,
				codec: 'prores', proResProfile: '4444', pixelFormat: 'yuva444p10le', imageFormat: 'png',
				muted: true, concurrency: Math.max(1, Math.min(4, os.cpus().length)), logLevel: 'error',
			});
		}
		results.push({ok: true, id: j.id, out: j.out, width: composition.width, height: composition.height,
			fps: composition.fps, frames: composition.durationInFrames});
	}
} finally {
	fs.rmSync(outDir, {recursive: true, force: true});
}
console.log(JSON.stringify(results));
