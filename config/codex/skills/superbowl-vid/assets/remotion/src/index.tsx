import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { film, filmFrames, Spot, BeatAlone, Open, End } from './Spot';

// Spot is the film. Beat-<id>, Open and End render one part alone, which is how a part is worked on:
//   remotion render src/index.tsx Beat-plan out/beat-plan.mp4 --muted
const size = { fps: film.fps, width: film.width, height: film.height };

const Root: React.FC = () => (
  <>
    <Composition id="Spot" component={Spot} durationInFrames={filmFrames} {...size} />
    {film.beats.map((b) => (
      <Composition key={b.id} id={`Beat-${b.id}`} component={BeatAlone} defaultProps={{ id: b.id }} durationInFrames={b.frames} {...size} />
    ))}
    <Composition id="Open" component={Open} durationInFrames={film.opening.frames} {...size} />
    <Composition id="End" component={End} durationInFrames={film.end.frames} {...size} />
  </>
);

registerRoot(Root);
