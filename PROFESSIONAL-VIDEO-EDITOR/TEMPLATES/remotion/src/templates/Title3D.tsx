// 3D title (three.js via @remotion/three): the text is extruded as a stack of canvas-textured layers
// (works with any OFL font, no typeface JSON needed), swings in with a camera push and a light sweep.
// For true geometric extrusion with real lighting use SCRIPTS/blender/title3d.py.
import {ThreeCanvas} from '@remotion/three';
import React, {useEffect, useMemo, useState} from 'react';
import {continueRender, delayRender, useCurrentFrame, useVideoConfig} from 'remotion';
import * as THREE from 'three';
import {hex, loadFont, prog} from '../lib';

export type Title3DProps = {
	text: string;
	font?: string;
	face?: string; // front colour (top of gradient)
	face2?: string; // front colour (bottom of gradient)
	side?: string; // extrusion colour
	depth?: number; // number of layers
	size?: number; // world units of text height
};

const textCanvas = (text: string, family: string, colA: string, colB: string | null) => {
	const px = 220;
	const c = document.createElement('canvas');
	const ctx = c.getContext('2d')!;
	ctx.font = `${px}px "${family}"`;
	const w = Math.ceil(ctx.measureText(text).width + px * 0.4);
	c.width = w;
	c.height = Math.ceil(px * 1.4);
	ctx.font = `${px}px "${family}"`;
	ctx.textAlign = 'center';
	ctx.textBaseline = 'middle';
	if (colB) {
		const g = ctx.createLinearGradient(0, px * 0.2, 0, px * 1.2);
		g.addColorStop(0, colA);
		g.addColorStop(1, colB);
		ctx.fillStyle = g;
	} else {
		ctx.fillStyle = colA;
	}
	ctx.fillText(text, w / 2, c.height / 2);
	const t = new THREE.CanvasTexture(c);
	t.colorSpace = THREE.SRGBColorSpace;
	t.anisotropy = 8;
	return {tex: t, aspect: w / c.height};
};

export const Title3D: React.FC<Title3DProps> = ({
	text,
	font = 'Anton',
	face = 'FFFFFF',
	face2 = 'FFC94D',
	side = '7A3B00',
	depth = 26,
	size = 1.2,
}) => {
	const frame = useCurrentFrame();
	const {width, height, durationInFrames} = useVideoConfig();
	const family = font;
	const [ready, setReady] = useState(false);
	const [handle] = useState(() => delayRender('3d text font'));
	useEffect(() => {
		loadFont(family).finally(() => {
			setReady(true);
			continueRender(handle);
		});
	}, [family, handle]);

	const layers = useMemo(() => {
		if (!ready) return null;
		const front = textCanvas(text.toUpperCase(), family, hex(face), hex(face2));
		const sideT = textCanvas(text.toUpperCase(), family, '#ffffff', null);
		const shine = textCanvas(text.toUpperCase(), family, '#ffffff', null);
		return {front, sideT, shine};
	}, [ready, text, family, face, face2]);

	const inn = prog(frame, 0, 26, 'expo.out');
	const out = prog(frame, durationInFrames - 10, 10, 'power2.in');
	const rotY = -0.75 + 0.57 * inn + 0.04 * Math.sin(frame / 30); // rests slightly turned: depth stays visible
	const rotX = 0.18 * (1 - inn) + 0.03 * Math.sin(frame / 41);
	const camZ = 9 - 3 * inn + 6 * out;
	const sweep = prog(frame, 14, 24, 'power2.inOut');
	if (!layers) return null;
	// fit: at the resting camera distance (6) the text may use 82% of the visible width
	const visW = 2 * 6 * Math.tan((15 * Math.PI) / 180) * (width / height);
	const fit = Math.min(1, (0.82 * visW) / (size * layers.front.aspect));
	const h = size * fit;
	const w = h * layers.front.aspect;
	const step = 0.012;
	return (
		<ThreeCanvas width={width} height={height} linear flat camera={{fov: 30, position: [0, 0, camZ]}}
			gl={{alpha: true, premultipliedAlpha: false, antialias: true}}>
			<group rotation={[rotX, rotY, 0]} scale={1 - out * 0.2}>
				{Array.from({length: depth}, (_, i) => {
					const shade = 1 - (i / depth) * 0.55;
					const c = new THREE.Color(hex(side)).multiplyScalar(shade);
					return (
						<mesh key={i} position={[0, 0, -(i + 1) * step]}>
							<planeGeometry args={[w, h]} />
							<meshBasicMaterial map={layers.sideT.tex} color={c} transparent alphaTest={0.45} />
						</mesh>
					);
				})}
				<mesh position={[0, 0, 0]}>
					<planeGeometry args={[w, h]} />
					<meshBasicMaterial map={layers.front.tex} transparent alphaTest={0.45} />
				</mesh>
				{/* light sweep: additive white band clipped by the glyphs */}
				<mesh position={[0, 0, 0.002]}>
					<planeGeometry args={[w, h]} />
					<shaderMaterial
						transparent
						blending={THREE.AdditiveBlending}
						depthWrite={false}
						uniforms={{tex: {value: layers.shine.tex}, p: {value: -0.3 + 1.6 * sweep}}}
						vertexShader={'varying vec2 vUv; void main(){vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}'}
						fragmentShader={
							'uniform sampler2D tex; uniform float p; varying vec2 vUv;' +
							'void main(){ float a = texture2D(tex, vUv).a; float d = abs((vUv.x + vUv.y*0.35) - p);' +
							' float band = smoothstep(0.12, 0.0, d); gl_FragColor = vec4(vec3(1.0), a*band*0.85); }'
						}
					/>
				</mesh>
			</group>
		</ThreeCanvas>
	);
};
