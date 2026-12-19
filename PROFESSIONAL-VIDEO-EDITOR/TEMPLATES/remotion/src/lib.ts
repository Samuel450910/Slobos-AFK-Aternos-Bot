// Shared helpers: GSAP eases sampled per frame (deterministic, Remotion-safe), fonts, colours.
import gsap from 'gsap';
import {continueRender, delayRender, interpolate, staticFile} from 'remotion';

export const ease = (name: string) => gsap.parseEase(name) as (t: number) => number;

/** progress 0..1 of [start, start+dur] frames, eased with a GSAP ease string */
export const prog = (frame: number, start: number, dur: number, e = 'power3.out') => {
	const t = interpolate(frame, [start, start + Math.max(1, dur)], [0, 1], {
		extrapolateLeft: 'clamp',
		extrapolateRight: 'clamp',
	});
	return ease(e)(t);
};

export const FONT_FILES: Record<string, string> = {
	'Montserrat Black': 'Montserrat-Black.ttf',
	'Montserrat ExtraBold': 'Montserrat-ExtraBold.ttf',
	'Poppins Black': 'Poppins-Black.ttf',
	'Poppins SemiBold': 'Poppins-SemiBold.ttf',
	Anton: 'Anton-Regular.ttf',
	'Bebas Neue': 'BebasNeue-Regular.ttf',
	Bangers: 'Bangers-Regular.ttf',
	'Luckiest Guy': 'LuckiestGuy-Regular.ttf',
	'DM Serif Display': 'DMSerifDisplay-Regular.ttf',
	'Special Elite': 'SpecialElite-Regular.ttf',
	Creepster: 'Creepster-Regular.ttf',
	'Permanent Marker': 'PermanentMarker-Regular.ttf',
};

/** Layout unit: 1 = 1px on a 1080p 16:9 frame. On vertical frames text must read on a phone, so the
 *  unit follows the width (a 9:16 1080x1920 frame gives ~1.42, i.e. bigger type than the short side). */
export const unit = (W: number, H: number) => (H > W ? W / 760 : H / 1080);

const promises = new Map<string, Promise<void>>();
/** Promise that resolves once the OFL font is registered (for canvas drawing, e.g. Title3D). */
export const loadFont = (family: string): Promise<void> => {
	if (promises.has(family)) return promises.get(family)!;
	const file = FONT_FILES[family];
	const p = file
		? new FontFace(family, `url(${staticFile(`fonts/${file}`)})`).load().then((f) => {
				document.fonts.add(f);
			})
		: Promise.resolve();
	promises.set(family, p);
	return p;
};

const loaded = new Set<string>();
/** Load an OFL font from /public/fonts (symlink to PROFESSIONAL-VIDEO-EDITOR/FONTS) before the first frame. */
export const useFont = (family: string) => {
	if (loaded.has(family) || typeof document === 'undefined') return family;
	loaded.add(family);
	const file = FONT_FILES[family];
	if (!file) return family;
	const handle = delayRender(`font ${family}`);
	loadFont(family)
		.then(() => continueRender(handle))
		.catch((err) => {
			console.error(err);
			continueRender(handle);
		});
	return family;
};

export const hex = (c: string) => (c.startsWith('#') ? c : `#${c}`);
