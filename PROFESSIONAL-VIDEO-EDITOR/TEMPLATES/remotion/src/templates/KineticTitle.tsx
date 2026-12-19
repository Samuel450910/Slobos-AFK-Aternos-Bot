// Kinetic title: words enter one by one (pop with overshoot, blur-in or slide-up), optional glow, clean exit.
// Reference: title cards with blur-in + glow and the "pop" word entries (REFERENCE_STYLE_BIBLE §3.4).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {hex, prog, useFont} from '../lib';

export type KineticTitleProps = {
	text: string;
	font?: string;
	color?: string;
	accent?: string; // colour of words wrapped in *asterisks*
	size?: number; // fraction of the canvas height
	entry?: 'pop' | 'blur_in' | 'slide_up';
	glow?: boolean;
	stagger?: number; // frames between words
	y?: number; // vertical centre, fraction of height
	uppercase?: boolean;
};

export const KineticTitle: React.FC<KineticTitleProps> = ({
	text,
	font = 'Bebas Neue',
	color = 'FFFFFF',
	accent = 'FFE600',
	size = 0.12,
	entry = 'pop',
	glow = true,
	stagger = 3,
	y = 0.5,
	uppercase = true,
}) => {
	const frame = useCurrentFrame();
	const {height, width, durationInFrames} = useVideoConfig();
	const family = useFont(font);
	const words = (uppercase ? text.toUpperCase() : text).split(/\s+/).filter(Boolean);
	const outStart = durationInFrames - 9;
	const out = prog(frame, outStart, 9, 'power2.in');
	const px = Math.round(height * size * (height > width ? 0.78 : 1));
	return (
		<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
			<div
				style={{
					position: 'absolute',
					top: `${y * 100}%`,
					transform: `translateY(-50%) scale(${1 + 0.06 * out})`,
					width: '88%',
					display: 'flex',
					flexWrap: 'wrap',
					justifyContent: 'center',
					gap: `0 ${px * 0.25}px`,
					opacity: 1 - out,
					filter: out > 0 ? `blur(${out * 10}px)` : undefined,
				}}
			>
				{words.map((w, i) => {
					const isAccent = /^\*.*\*$/.test(w);
					const word = w.replace(/\*/g, '');
					const start = 2 + i * stagger;
					const p = prog(frame, start, entry === 'pop' ? 9 : 12, entry === 'pop' ? 'back.out(2.2)' : 'expo.out');
					const visible = frame >= start;
					const scale = entry === 'pop' ? 0.55 + 0.45 * p : 1;
					const dy = entry === 'slide_up' ? (1 - p) * px * 0.6 : 0;
					const blur = entry === 'blur_in' ? (1 - p) * 18 : 0;
					const col = hex(isAccent ? accent : color);
					return (
						<span
							key={i}
							style={{
								fontFamily: family,
								fontSize: px,
								lineHeight: 1.05,
								color: col,
								opacity: visible ? Math.min(1, p * 1.4) : 0,
								transform: `translateY(${dy}px) scale(${scale})`,
								display: 'inline-block',
								filter: blur ? `blur(${blur}px)` : undefined,
								WebkitTextStroke: `${Math.max(2, px * 0.035)}px #000`,
								paintOrder: 'stroke fill',
								textShadow: glow
									? `0 0 ${px * 0.18}px ${col}AA, 0 0 ${px * 0.45}px ${col}55, 0 ${px * 0.05}px ${px * 0.08}px #000C`
									: `0 ${px * 0.05}px ${px * 0.08}px #000C`,
							}}
						>
							{word}
						</span>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};
