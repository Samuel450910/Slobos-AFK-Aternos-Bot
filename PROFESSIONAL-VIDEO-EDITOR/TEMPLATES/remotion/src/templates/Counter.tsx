// Animated counter: eased count-up with a pop on arrival (reference 17cc ~7.7 s: number counting up).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {hex, prog, unit, useFont} from '../lib';

export type CounterProps = {
	to: number;
	from?: number;
	prefix?: string;
	suffix?: string;
	label?: string;
	color?: string;
	font?: string;
	x?: number;
	y?: number;
	decimals?: number;
	countFrames?: number;
};

const fmt = (v: number, d: number) =>
	v.toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d});

export const Counter: React.FC<CounterProps> = ({
	to,
	from = 0,
	prefix = '',
	suffix = '',
	label = '',
	color = '3CFF6E',
	font = 'Montserrat Black',
	x = 0.5,
	y = 0.42,
	decimals = 0,
	countFrames = 28,
}) => {
	const f = useCurrentFrame();
	const {width: W, height: H, durationInFrames} = useVideoConfig();
	const fam = useFont(font);
	const u = unit(W, H);
	const inn = prog(f, 0, 8, 'back.out(2)');
	const c = prog(f, 2, countFrames, 'expo.out');
	const arrive = prog(f, 2 + countFrames * 0.7, 8, 'elastic.out(1.1, 0.45)');
	const o = prog(f, durationInFrames - 8, 8, 'power2.in');
	const v = from + (to - from) * c;
	const pop = 1 + 0.12 * Math.sin(Math.PI * Math.min(1, arrive));
	const col = hex(color);
	return (
		<AbsoluteFill>
			<div
				style={{
					position: 'absolute',
					left: x * W,
					top: y * H,
					transform: `translate(-50%, -50%) scale(${(0.6 + 0.4 * inn) * pop * (1 - 0.3 * o)})`,
					opacity: 1 - o,
					textAlign: 'center',
				}}
			>
				<div
					style={{
						fontFamily: fam,
						fontSize: 150 * u,
						color: col,
						lineHeight: 1,
						WebkitTextStroke: `${6 * u}px #000`,
						paintOrder: 'stroke fill',
						textShadow: `0 0 ${24 * u}px ${col}88, 0 ${6 * u}px ${12 * u}px #000C`,
						fontVariantNumeric: 'tabular-nums',
						whiteSpace: 'nowrap',
					}}
				>
					{prefix}
					{fmt(v, decimals)}
					{suffix}
				</div>
				{label ? (
					<div style={{fontFamily: fam, fontSize: 46 * u, color: '#fff', marginTop: 8 * u,
						textShadow: `0 ${3 * u}px ${8 * u}px #000C`, opacity: prog(f, 10, 10)}}>
						{label}
					</div>
				) : null}
			</div>
		</AbsoluteFill>
	);
};
