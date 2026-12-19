// All PVE motion templates. Size / fps / duration come from inputProps (render.mjs passes the
// canvas of the edit), so a template always matches the video it is composited on.
import React from 'react';
import {CalculateMetadataFunction, Composition} from 'remotion';
import {Callout} from './templates/Callout';
import {Counter} from './templates/Counter';
import {KineticTitle} from './templates/KineticTitle';
import {LowerThird} from './templates/LowerThird';
import {TimeSkipCard} from './templates/TimeSkipCard';
import {Title3D} from './templates/Title3D';

type Canvas = {width?: number; height?: number; fps?: number; seconds?: number};

const meta: CalculateMetadataFunction<Record<string, unknown> & Canvas> = ({props}) => {
	const fps = props.fps ?? 30;
	return {
		width: props.width ?? 1080,
		height: props.height ?? 1920,
		fps,
		durationInFrames: Math.max(1, Math.round((props.seconds ?? 2) * fps)),
	};
};

const common = {width: 1080, height: 1920, fps: 30, durationInFrames: 60, calculateMetadata: meta};

export const Root: React.FC = () => (
	<>
		<Composition id="KineticTitle" component={KineticTitle as React.FC<any>} {...common}
			defaultProps={{text: 'ISSO MUDOU *TUDO*', seconds: 2.2}} />
		<Composition id="LowerThird" component={LowerThird as React.FC<any>} {...common}
			defaultProps={{name: 'Nome Sobrenome', role: 'Cargo / contexto', seconds: 3.5}} />
		<Composition id="Callout" component={Callout as React.FC<any>} {...common}
			defaultProps={{label: 'Olha isso!', seconds: 2.2}} />
		<Composition id="Counter" component={Counter as React.FC<any>} {...common}
			defaultProps={{to: 1500, suffix: '+', label: 'inscritos', seconds: 2.2}} />
		<Composition id="TimeSkipCard" component={TimeSkipCard as React.FC<any>} {...common}
			defaultProps={{text: '3 HORAS DEPOIS...', seconds: 1.6}} />
		<Composition id="Title3D" component={Title3D as React.FC<any>} {...common}
			defaultProps={{text: 'EPISÓDIO 1', seconds: 2.5}} />
	</>
);
