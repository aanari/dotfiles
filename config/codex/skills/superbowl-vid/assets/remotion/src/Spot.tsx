import React from 'react';
import { AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, Series, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import filmJson from '../film.json';

// A short product spot, tall (1080x1920): a cold open with two spoken-life lines as text, a row of beats, an end card.
// Each beat is the real-life moment full frame with the action's name in Title Case, then the REAL product large in a
// panel with a camera that follows the taps, then the moment again with one short payoff line.
// Everything about a particular film is in film.json; nothing here names a product. Every product pixel comes from a
// screen recording in public/ and is never redrawn or stretched. Ticks, titles and payoff lines are our own graphics.
// No sound comes from this file: every clip is muted, and the sound track is built by mix.sh and joined afterwards.

type Cam = { cx: number; cy: number; z: number };
type Key = { f: number } & Cam;
type Shot = { from: number; to: number; rec?: number; img?: string; src?: string };
type Pulse = { at: number; x: number; y: number; w: number; h: number };
type Line = { at: number; text: string; dim?: boolean };
export type Beat = {
  id: string; // letters, digits and hyphens only: it becomes the composition id Beat-<id>
  frames: number;
  footage: string; // the real-life clip, in public/
  skip?: number; // frames of the footage to skip at its head
  fit?: { scale: number; origin: string }; // to crop black bars or a stray sign out of the footage
  title: string[]; // what the person is doing, Title Case, one or two lines
  rec: string; // the screen recording this beat's shots read from, unless a shot names its own
  panelIn: number; // frame the product panel rises
  panelOut: number; // frame it leaves; the last shot must run to panelOut + 8
  shots: Shot[]; // rec = seconds into the recording where the shot starts; img = a still (hold the final state)
  keys: Key[]; // camera keyframes in the recording's own pixels; a cut is two keys one frame apart
  taps?: { at: number; x: number; y: number }[]; // a finger mark, in the recording's own pixels
  pulses?: Pulse[]; // a soft outline around something that just changed by itself (not a tap)
  ticks?: { at: number; text: string }[]; // results that land one after another once the panel has left
  payoffAt?: number; // default: 4 frames after the panel leaves
  payoff: string[]; // one short sentence, one or two lines
  chip?: { src: string; w: number; h: number }; // a small real crop of the product shown under the payoff
  sound?: string; // for the audio check only: music+natural (default), music, natural, silence
};
export type Film = {
  fps: number; width: number; height: number;
  brand: { name: string; color: string; icon: string };
  recording: { w: number; h: number };
  opening: { frames: number; footage: string; lines: Line[]; cut?: { at: number; resumeFrom: number } };
  beats: Beat[];
  end: { frames: number; lines: Line[]; nameAt: number };
};
export const film = filmJson as unknown as Film;

// The layout below is tuned for 1080x1920. The panel is LARGE on purpose: it covers the lower two thirds of the frame,
// so footage is composed with its subject in the upper third and something calm below.
const FONT = '"Avenir Next", "SF Pro Display", -apple-system, "Helvetica Neue", sans-serif';
const INK = '#06202c';
const COLOR = film.brand.color;
const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;
const ease = Easing.bezier(0.3, 0, 0.2, 1);
const tint = (a: number) => { const n = parseInt(COLOR.replace('#', ''), 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`; };

const REC = film.recording;
const VIEW = { w: 1000, h: 1130 }; // the window onto the recording
const BAR = 108; // the title bar on top of the panel
const PANEL = { x: 40, y: film.height - 64 - (BAR + VIEW.h), w: VIEW.w, h: BAR + VIEW.h };
const TICK = { x: 150, w: 780, h: 116, top: 640, pitch: 136 };
const shadow = '0 50px 110px rgba(3, 22, 34, 0.5), 0 8px 22px rgba(3, 22, 34, 0.25)';
const cover: React.CSSProperties = { width: film.width, height: film.height, objectFit: 'cover' };

// What the camera looks at, in the recording's own pixels. z is screen pixels per recording pixel: keep it near
// 0.86 to 1.0 so the product's own text stays large and nothing is ever scaled up past its recorded size by much.
const camAt = (keys: Key[], f: number): Cam => {
  if (f <= keys[0].f) return keys[0];
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1];
    const b = keys[i];
    if (f <= b.f) {
      const t = b.f - a.f <= 1 ? (f >= b.f ? 1 : 0) : ease((f - a.f) / (b.f - a.f));
      return { cx: a.cx + (b.cx - a.cx) * t, cy: a.cy + (b.cy - a.cy) * t, z: a.z + (b.z - a.z) * t };
    }
  }
  return keys[keys.length - 1];
};

const BeatView: React.FC<{ b: Beat }> = ({ b }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const titleIn = spring({ frame: frame - 4, fps, config: { damping: 18, stiffness: 110, mass: 0.9 } });
  const titleOut = interpolate(frame, [b.panelIn - 2, b.panelIn + 5], [1, 0], clamp);
  const panelIn = spring({ frame: frame - b.panelIn, fps, config: { damping: 20, stiffness: 110, mass: 1 } });
  const panelOut = interpolate(frame, [b.panelOut, b.panelOut + 8], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
  const showPanel = frame >= b.panelIn && frame < b.panelOut + 8;
  const cam = camAt(b.keys, frame);
  const left = VIEW.w / 2 - cam.cx * cam.z;
  const top = VIEW.h / 2 - cam.cy * cam.z;
  const media: React.CSSProperties = { position: 'absolute', left, top, width: REC.w * cam.z, height: REC.h * cam.z };

  const closeScrim = interpolate(frame, [b.panelOut, b.panelOut + 12], [0, 1], clamp);
  const line = (at: number) => spring({ frame: frame - at, fps, config: { damping: 18, stiffness: 120, mass: 0.9 } });
  const chip = spring({ frame: frame - (b.panelOut + 7), fps, config: { damping: 16, stiffness: 130, mass: 0.8 } });
  const payoffTop = b.chip ? 1262 : 1370;
  const payoffAt = b.payoffAt ?? b.panelOut + 4;
  const title = b.title.join(' ');

  return (
    <AbsoluteFill style={{ backgroundColor: INK, fontFamily: FONT }}>
      <OffthreadVideo muted src={staticFile(b.footage)} startFrom={b.skip ?? 0} style={{ ...cover, transform: b.fit ? `scale(${b.fit.scale})` : undefined, transformOrigin: b.fit ? b.fit.origin : undefined }} />

      {/* scrims: a little at the top for the brand, at the bottom for the title, over everything while the panel is up */}
      <AbsoluteFill style={{ background: 'linear-gradient(to bottom, rgba(4,26,38,0.30) 0%, rgba(4,26,38,0) 14%)' }} />
      <AbsoluteFill style={{ background: 'linear-gradient(to bottom, rgba(4,26,38,0) 55%, rgba(4,26,38,0.6) 100%)', opacity: interpolate(frame, [0, 10], [0, 1], clamp) * titleOut }} />
      <AbsoluteFill style={{ backgroundColor: 'rgba(4,26,38,0.28)', opacity: panelIn * (1 - panelOut) }} />
      <AbsoluteFill style={{ background: 'linear-gradient(to bottom, rgba(4,26,38,0) 50%, rgba(4,26,38,0.58) 70%, rgba(4,26,38,0.82) 100%)', opacity: closeScrim }} />
      {b.ticks ? <AbsoluteFill style={{ backgroundColor: 'rgba(4,26,38,0.22)', opacity: closeScrim }} /> : null}

      {/* the name of what the person is doing, large over the moment */}
      <div style={{ position: 'absolute', left: 64, right: 40, top: 1420, color: '#fff', fontWeight: 700, fontSize: 126, lineHeight: 1.04, letterSpacing: -3.8, textShadow: '0 6px 30px rgba(3,22,34,0.55)', opacity: titleIn * titleOut, transform: `translateY(${(1 - titleIn) * 50}px)` }}>
        {b.title.map((t) => (<div key={t}>{t}</div>))}
      </div>

      {showPanel ? (
        <div style={{ position: 'absolute', left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h, borderRadius: 56, overflow: 'hidden', background: '#fff', boxShadow: shadow, transform: `translateY(${(1 - panelIn) * 1400 + panelOut * 1400}px)` }}>
          {/* the same name stays on the panel, so a viewer who looked away still knows what this screen is */}
          <div style={{ position: 'absolute', left: 0, top: 0, width: PANEL.w, height: BAR, background: COLOR, color: '#fff', display: 'flex', alignItems: 'center', paddingLeft: 44, fontSize: title.length > 27 ? 50 : 56, fontWeight: 700, letterSpacing: -1.4, whiteSpace: 'nowrap' }}>
            {title}
          </div>
          <div style={{ position: 'absolute', left: 0, top: BAR, width: VIEW.w, height: VIEW.h, overflow: 'hidden', background: '#fff' }}>
            {b.shots.map((s) => (
              <Sequence key={s.from} from={s.from} durationInFrames={s.to - s.from} layout="none">
                {s.img ? <Img src={staticFile(s.img)} style={media} /> : <OffthreadVideo muted src={staticFile(s.src ?? b.rec)} startFrom={Math.round((s.rec ?? 0) * fps)} style={media} />}
              </Sequence>
            ))}
            {(b.pulses ?? []).map((p) => {
              const o = interpolate(frame, [p.at, p.at + 4, p.at + 16, p.at + 24], [0, 1, 1, 0], clamp);
              const grow = interpolate(frame, [p.at, p.at + 6], [14, 0], clamp);
              return <div key={`p${p.at}`} style={{ position: 'absolute', left: left + p.x * cam.z - 10 - grow, top: top + p.y * cam.z - 8 - grow, width: p.w * cam.z + 20 + grow * 2, height: p.h * cam.z + 16 + grow * 2, borderRadius: 26, border: `6px solid ${COLOR}`, boxShadow: `0 0 0 8px ${tint(0.14)}`, opacity: o }} />;
            })}
            {(b.taps ?? []).map((t) => {
              const o = interpolate(frame, [t.at - 2, t.at + 1, t.at + 9], [0, 1, 0], clamp);
              const size = interpolate(frame, [t.at - 2, t.at + 9], [90, 210], clamp);
              return <div key={t.at} style={{ position: 'absolute', left: left + t.x * cam.z - size / 2, top: top + t.y * cam.z - size / 2, width: size, height: size, borderRadius: '50%', background: 'rgba(255,255,255,0.5)', border: '4px solid rgba(255,255,255,0.95)', boxShadow: `0 0 0 2px ${tint(0.25)}`, opacity: o }} />;
            })}
          </div>
        </div>
      ) : null}

      {/* what got done, one tick after another: our own graphics, not product screens */}
      {(b.ticks ?? []).map((t, i) => {
        const s = spring({ frame: frame - t.at, fps, config: { damping: 15, stiffness: 150, mass: 0.8 } });
        const check = spring({ frame: frame - (t.at + 3), fps, config: { damping: 11, stiffness: 190, mass: 0.6 } });
        return (
          <div key={t.text} style={{ position: 'absolute', left: TICK.x, top: TICK.top + i * TICK.pitch, width: TICK.w, height: TICK.h, borderRadius: TICK.h / 2, background: '#fff', boxShadow: shadow, display: 'flex', alignItems: 'center', opacity: interpolate(s, [0, 0.35], [0, 1], clamp), transform: `translateY(${(1 - s) * 60}px) scale(${0.94 + 0.06 * s})` }}>
            <div style={{ marginLeft: 20, width: 76, height: 76, borderRadius: 38, background: COLOR, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${check})` }}>
              <svg width="42" height="42" viewBox="0 0 42 42"><path d="M9 22 L18 31 L34 12" fill="none" stroke="#fff" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </div>
            <div style={{ marginLeft: 26, fontSize: 58, fontWeight: 700, letterSpacing: -1.4, color: INK, whiteSpace: 'nowrap' }}>{t.text}</div>
          </div>
        );
      })}

      <div style={{ position: 'absolute', left: 40, right: 40, top: payoffTop, textAlign: 'center', color: '#fff', fontWeight: 700, fontSize: 104, lineHeight: 1.1, letterSpacing: -2.6, textShadow: '0 4px 26px rgba(3,22,34,0.5)' }}>
        {b.payoff.map((t, i) => (
          <div key={t} style={{ opacity: line(payoffAt + i * 7), transform: `translateY(${(1 - line(payoffAt + i * 7)) * 34}px)` }}>{t}</div>
        ))}
      </div>
      {b.chip ? (
        <div style={{ position: 'absolute', left: (film.width - (b.chip.w + 32)) / 2, top: 1612, width: b.chip.w + 32, height: b.chip.h + 28, borderRadius: 38, background: '#f4f4f6', boxShadow: shadow, overflow: 'hidden', opacity: interpolate(chip, [0, 0.4], [0, 1], clamp), transform: `translateY(${(1 - chip) * 70}px) scale(${0.96 + 0.04 * chip})` }}>
          <Img src={staticFile(b.chip.src)} style={{ position: 'absolute', left: 16, top: 14, width: b.chip.w, height: b.chip.h }} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// The cold open: one locked-off shot and two lines everyone has said, as text (nobody speaks). opening.cut jumps
// over a part of the shot (a glitch, dead time): frames 0 to cut.at play, then the shot resumes at cut.resumeFrom.
// Let the second line land two frames after the cut, so the cut reads as the beat of the answer.
const Opening: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = film.opening;
  const up = (at: number) => spring({ frame: frame - at, fps, config: { damping: 18, stiffness: 120, mass: 0.9 } });
  const text: React.CSSProperties = { color: '#fff', fontWeight: 700, fontSize: 108, lineHeight: 1.04, letterSpacing: -3.2, whiteSpace: 'nowrap', textShadow: '0 6px 30px rgba(3,22,34,0.6)' };
  return (
    <AbsoluteFill style={{ backgroundColor: INK, fontFamily: FONT }}>
      {o.cut ? (
        <>
          <Sequence from={0} durationInFrames={o.cut.at} layout="none">
            <OffthreadVideo muted src={staticFile(o.footage)} startFrom={0} style={cover} />
          </Sequence>
          <Sequence from={o.cut.at} durationInFrames={o.frames - o.cut.at} layout="none">
            <OffthreadVideo muted src={staticFile(o.footage)} startFrom={o.cut.resumeFrom} style={cover} />
          </Sequence>
        </>
      ) : (
        <OffthreadVideo muted src={staticFile(o.footage)} style={cover} />
      )}
      <AbsoluteFill style={{ background: 'linear-gradient(to bottom, rgba(4,26,38,0) 58%, rgba(4,26,38,0.5) 78%, rgba(4,26,38,0.72) 100%)' }} />
      {o.lines.map((l, i) => (
        <div key={l.text} style={{ position: 'absolute', left: 64, right: 40, top: 1500 + i * 140, ...text, opacity: up(l.at), transform: `translateY(${(1 - up(l.at)) * 40}px)` }}>{l.text}</div>
      ))}
    </AbsoluteFill>
  );
};

// The end card answers the opening: its first line again (dim), the answer, then the name. No web address.
const EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const e = film.end;
  const up = (at: number) => spring({ frame: frame - at, fps, config: { damping: 18, stiffness: 110, mass: 0.9 } });
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR, fontFamily: FONT, color: '#fff', alignItems: 'center' }}>
      <Img src={staticFile(film.brand.icon)} style={{ position: 'absolute', top: 520, width: 300, height: 300, opacity: up(2), transform: `scale(${0.9 + 0.1 * up(2)})` }} />
      <div style={{ position: 'absolute', top: 930, left: 40, right: 40, textAlign: 'center', fontWeight: 700, fontSize: 100, lineHeight: 1.12, letterSpacing: -2.6 }}>
        {e.lines.map((l) => (
          <div key={l.text} style={{ opacity: (l.dim ? 0.78 : 1) * up(l.at), transform: `translateY(${(1 - up(l.at)) * 30}px)` }}>{l.text}</div>
        ))}
      </div>
      <div style={{ position: 'absolute', top: 1330, fontWeight: 600, fontSize: 48, opacity: 0.9 * up(e.nameAt) }}>{film.brand.name}</div>
    </AbsoluteFill>
  );
};

const Brand: React.FC = () => (
  <div style={{ position: 'absolute', left: 64, top: 84, display: 'flex', alignItems: 'center', gap: 18, fontFamily: FONT }}>
    <Img src={staticFile(film.brand.icon)} style={{ width: 64, height: 64, borderRadius: 15, boxShadow: '0 6px 18px rgba(3,22,34,0.3)' }} />
    <div style={{ fontSize: 34, fontWeight: 600, color: '#fff', letterSpacing: -0.4, textShadow: '0 2px 12px rgba(3,22,34,0.55)' }}>{film.brand.name}</div>
  </div>
);

const bodyFrames = film.opening.frames + film.beats.reduce((n, b) => n + b.frames, 0);
export const filmFrames = bodyFrames + film.end.frames;

export const Spot: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ backgroundColor: INK }}>
      <Series>
        <Series.Sequence durationInFrames={film.opening.frames}>
          <Opening />
        </Series.Sequence>
        {film.beats.map((b) => (
          <Series.Sequence key={b.id} durationInFrames={b.frames}>
            <BeatView b={b} />
          </Series.Sequence>
        ))}
        <Series.Sequence durationInFrames={film.end.frames}>
          <EndCard />
        </Series.Sequence>
      </Series>
      {/* the brand sits over the beats only: the opening has not earned it yet and the end card is the brand */}
      {frame >= film.opening.frames && frame < bodyFrames ? <Brand /> : null}
    </AbsoluteFill>
  );
};

// One part alone, for working on it without rendering the whole film.
export const BeatAlone: React.FC<{ id: string }> = ({ id }) => {
  const b = film.beats.find((x) => x.id === id);
  return b ? (<AbsoluteFill><BeatView b={b} /><Brand /></AbsoluteFill>) : null;
};
export const Open: React.FC = () => <Opening />;
export const End: React.FC = () => <EndCard />;
