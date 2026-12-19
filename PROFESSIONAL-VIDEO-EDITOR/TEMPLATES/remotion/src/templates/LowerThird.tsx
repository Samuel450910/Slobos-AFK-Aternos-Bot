// Lower third: accent bar wipes in, name + role revealed through a mask, everything retracts on exit.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {hex, prog, unit, useFont} from '../lib';

export type LowerThirdProps = {
	name: string;
	role?: string;
	accent?: string;
	font?: string;
	subFont?: string;
	x?: number; // left edge, fraction of width
	y?: number; // top edge, fraction of height
};

export const LowerThird: React.FC<LowerThirdProps> = ({
	name,
	role = '',
	accent = 'FFC94D',
	font = 'Montserrat Black',
	subFont = 'Poppins SemiBold',
	x = 0.06,
	y = 0.74,
}) => {
	const f = useCurrentFrame();
	const {width, height, durationInFrames} = useVideoConfig();
	const fam = useFont(font);
	const sub = useFont(subFont);
	const u = unit(width, height);
	const bar = prog(f, 0, 10, 'expo.out');
	const nameIn = prog(f, 5, 12, 'expo.out');
	const roleIn = prog(f, 10, 12, 'expo.out');
	const o = prog(f, durationInFrames - 12, 12, 'expo.in');
	const name_px = 58 * u;
	const role_px = 32 * u;
	return (
		<AbsoluteFill>
			<div style={{position: 'absolute', left: x * width, top: y * height, display: 'flex', gap: 18 * u}}>
				<div
					style={{
						width: 10 * u,
						height: (name_px + role_px) * 1.35 * bar * (1 - o),
						background: hex(accent),
						borderRadius: 3 * u,
						boxShadow: `0 0 ${18 * u}px ${hex(accent)}88`,
					}}
				/>
				<div style={{overflow: 'hidden'}}>
					<div
						style={{
							fontFamily: fam,
							fontSize: name_px,
							color: '#fff',
							lineHeight: 1.1,
							transform: `translateX(${(-1 + nameIn) * 110 + o * -110}%)`,
							textShadow: `0 ${3 * u}px ${10 * u}px #000B`,
							whiteSpace: 'nowrap',
						}}
					>
						{name}
					</div>
					{role ? (
						<div
							style={{
								fontFamily: sub,
								fontSize: role_px,
								color: hex(accent),
								lineHeight: 1.25,
								transform: `translateX(${(-1 + roleIn) * 110 + o * -110}%)`,
								textShadow: `0 ${2 * u}px ${8 * u}px #000B`,
								whiteSpace: 'nowrap',
							}}
						>
							{role}
						</div>
					) : null}
				</div>
			</div>
		</AbsoluteFill>
	);
};
