// Callout: a ring pops on the target point, a line draws out to a label that slides in. Used to point at
// a detail (HUD element, object, item) — gameplay/documentary.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {hex, prog, unit, useFont} from '../lib';

export type CalloutProps = {
	label: string;
	tx?: number; // target point (fractions of the canvas)
	ty?: number;
	lx?: number; // label anchor
	ly?: number;
	color?: string;
	font?: string;
};

export const Callout: React.FC<CalloutProps> = ({
	label,
	tx = 0.62,
	ty = 0.42,
	lx = 0.3,
	ly = 0.25,
	color = 'FFE600',
	font = 'Poppins Black',
}) => {
	const f = useCurrentFrame();
	const {width: W, height: H, durationInFrames} = useVideoConfig();
	const fam = useFont(font);
	const u = unit(W, H);
	const ring = prog(f, 0, 10, 'back.out(2.5)');
	const line = prog(f, 6, 10, 'power2.inOut');
	const lab = prog(f, 13, 10, 'back.out(1.8)');
	const o = prog(f, durationInFrames - 10, 10, 'power2.in');
	const [x1, y1, x2, y2] = [tx * W, ty * H, lx * W, ly * H];
	const len = Math.hypot(x2 - x1, y2 - y1);
	const c = hex(color);
	const pulse = 1 + 0.06 * Math.sin(f / 4);
	return (
		<AbsoluteFill style={{opacity: 1 - o}}>
			<svg width={W} height={H} style={{position: 'absolute'}}>
				<circle cx={x1} cy={y1} r={38 * u * ring * pulse} fill="none" stroke={c} strokeWidth={7 * u}
					style={{filter: `drop-shadow(0 0 ${8 * u}px ${c})`}} />
				<circle cx={x1} cy={y1} r={7 * u * ring} fill={c} />
				<line x1={x1} y1={y1} x2={x2} y2={y2} stroke={c} strokeWidth={6 * u} strokeLinecap="round"
					strokeDasharray={len} strokeDashoffset={len * (1 - line)}
					style={{filter: `drop-shadow(0 ${2 * u}px ${4 * u}px #000A)`}} />
			</svg>
			<div
				style={{
					position: 'absolute',
					left: x2,
					top: y2,
					transform: `translate(-50%, -110%) scale(${lab})`,
					background: c,
					color: '#111',
					fontFamily: fam,
					fontSize: 44 * u,
					padding: `${8 * u}px ${22 * u}px`,
					borderRadius: 14 * u,
					whiteSpace: 'nowrap',
					boxShadow: `0 ${6 * u}px ${18 * u}px #0009`,
				}}
			>
				{label}
			</div>
		</AbsoluteFill>
	);
};
