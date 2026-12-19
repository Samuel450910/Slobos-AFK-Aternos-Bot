// Time-skip card ("3 HORAS DEPOIS..."): full-frame card that slams in with a tilt, holds with a slight
// drift, and whips out. Reference: comedic time-skip cards (Bangers style, REFERENCE_STYLE_BIBLE §3.4).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {hex, prog, unit, useFont} from '../lib';

export type TimeSkipCardProps = {
	text: string;
	sub?: string;
	bg?: string;
	bg2?: string;
	color?: string;
	font?: string;
};

export const TimeSkipCard: React.FC<TimeSkipCardProps> = ({
	text,
	sub = '',
	bg = '2B1B5A',
	bg2 = 'B65CFF',
	color = 'FFE600',
	font = 'Bangers',
}) => {
	const f = useCurrentFrame();
	const {width: W, height: H, durationInFrames} = useVideoConfig();
	const fam = useFont(font);
	const u = unit(W, H);
	const inn = prog(f, 0, 8, 'back.out(1.6)');
	const o = prog(f, durationInFrames - 7, 7, 'expo.in');
	const drift = 1 + 0.03 * (f / durationInFrames);
	const rays = Array.from({length: 18}, (_, i) => i);
	return (
		<AbsoluteFill
			style={{
				background: `radial-gradient(circle at 50% 50%, ${hex(bg2)} 0%, ${hex(bg)} 70%)`,
				transform: `translateX(${o * 110}%)`,
				opacity: Math.min(1, inn * 2),
				overflow: 'hidden',
			}}
		>
			<svg width={W} height={H} style={{position: 'absolute', opacity: 0.18, transform: `rotate(${f * 0.6}deg) scale(1.6)`}}>
				{rays.map((i) => {
					const a = (i / rays.length) * Math.PI * 2;
					const b = a + Math.PI / rays.length;
					const R = Math.hypot(W, H);
					return (
						<polygon key={i} fill="#fff"
							points={`${W / 2},${H / 2} ${W / 2 + R * Math.cos(a)},${H / 2 + R * Math.sin(a)} ${W / 2 + R * Math.cos(b)},${H / 2 + R * Math.sin(b)}`} />
					);
				})}
			</svg>
			<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', flexDirection: 'column'}}>
				<div
					style={{
						fontFamily: fam,
						fontSize: Math.min(140 * u, (W * 0.84) / Math.max(4, Math.max(...text.split(' ').map((w) => w.length)) * 0.52)),
						maxWidth: '84%',
						color: hex(color),
						transform: `rotate(${-4 + 4 * inn}deg) scale(${(0.4 + 0.6 * inn) * drift})`,
						WebkitTextStroke: `${8 * u}px #000`,
						paintOrder: 'stroke fill',
						textShadow: `${8 * u}px ${10 * u}px 0 #000`,
						textAlign: 'center',
						lineHeight: 1,
						
					}}
				>
					{text}
				</div>
				{sub ? (
					<div style={{fontFamily: fam, fontSize: 56 * u, color: '#fff', marginTop: 20 * u,
						opacity: prog(f, 6, 8), WebkitTextStroke: `${4 * u}px #000`, paintOrder: 'stroke fill'}}>
						{sub}
					</div>
				) : null}
			</AbsoluteFill>
		</AbsoluteFill>
	);
};
