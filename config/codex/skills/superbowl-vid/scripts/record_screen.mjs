#!/usr/bin/env node
// record_screen.mjs --steps steps.json --name app-list [--out public] [--size 390x844] [--scale 3] [--fps 30]
//
// Records the REAL product doing one thing, at a real phone's size and sharpness, with the time and place of every
// tap written down so the film's camera and tap marks can be set from numbers instead of guesses.
// Run it from the film project's folder (it uses that folder's playwright: npm i -D playwright), against a local
// copy of the product filled with made-up data. It writes into --out:
//   <name>.mp4        the phone screen, constant frame rate, every pixel as the product drew it
//   <name>-last.png   the last frame, to hold as a still at the end of a beat
//   <name>.json       size, length, taps (what, t, x, y, box) and marks (what, t); t is seconds from the clip's
//                     start, positions are in the recording's own pixels (the numbers film.json wants)
//
// steps.json is a list, done in order. Before "start" nothing is recorded (open the page, sign in as a made-up user):
//   {"goto": "http://localhost:3000/list"}       {"click": "text=Sign in"}
//   {"fill": "#email", "text": "cook@example.test"}    {"fill": "#password", "env": "SPOT_TEST_PASSWORD"}
//   {"start": true}                               recording begins
//   {"tap": "role=button[name='Add']", "what": "Add"}   a finger tap, logged
//   {"type": "oat milk", "what": "typing"}        typed a key at a time into the focused field, as a person would
//   {"scroll": 600}                               a smooth scroll down by that many screen points (negative: up)
//   {"waitFor": "text=Added"}    {"wait": 800}    wait for something to show; wait some milliseconds
//   {"mark": "answer complete"}                   note a moment worth cutting to
//   {"stop": true}                                recording ends (also at the end of the list)
// Selectors are Playwright's. A value read with "env" is never printed or saved.
//
// Why it is built this way: Chrome's screencast only sends a frame when the picture changes, each with the time it
// was drawn, so the clip holds each real frame until the next one's time and stillness costs nothing. Chrome must be
// started with --force-device-scale-factor, or the frames come at one third of the size whatever else is asked for.
import { createRequire } from "node:module";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync, rmSync, openSync, readSync, closeSync } from "node:fs";
import { writeFile } from "node:fs/promises";
import { spawn, execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = process.argv.slice(2);
const opt = { out: "public", size: "390x844", scale: "3", fps: "30" };
for (let i = 0; i < argv.length; i += 2) opt[argv[i].replace(/^--/, "")] = argv[i + 1];
if (!argv.length || argv.includes("--help") || argv.includes("-h") || !opt.steps || !opt.name) {
  console.log(readFileSync(new URL(import.meta.url), "utf8").split("\n").slice(1, 26).map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
  process.exit(2);
}
const [W, H] = opt.size.split("x").map(Number), DSF = Number(opt.scale), FPS = Number(opt.fps);
const steps = JSON.parse(readFileSync(opt.steps, "utf8"));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => Date.now() / 1000;

let chromium;
try { ({ chromium } = createRequire(path.join(process.cwd(), "x.js"))("playwright")); }
catch { console.error("playwright is not installed in this folder (npm i -D playwright), or this is not the film project's folder"); process.exit(2); }

const launch = async () => {
  let last;
  for (const channel of ["chrome", undefined]) {
    try { return await chromium.launch({ channel, args: [`--force-device-scale-factor=${DSF}`] }); } catch (e) { last = e; }
  }
  throw last;
};
const browser = await launch();
const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DSF, colorScheme: "light", isMobile: true, hasTouch: true });
// Chrome paints its own pale box over whatever a finger taps; it is not part of the product, so it is turned off.
await context.addInitScript(() => {
  const add = () => { if (!document.head || document.getElementById("no-tap-flash")) return; const s = document.createElement("style"); s.id = "no-tap-flash"; s.textContent = "*{-webkit-tap-highlight-color:transparent!important}"; document.head.appendChild(s); };
  add(); document.addEventListener("DOMContentLoaded", add);
});
const page = await context.newPage();
const errors = []; page.on("pageerror", (e) => errors.push(String(e.message).slice(0, 160)));
const shot = await context.newCDPSession(page), input = await context.newCDPSession(page);

const dir = mkdtempSync(path.join(tmpdir(), "record-screen-"));
const rec = { on: false, start: 0, stop: 0, frames: [], writes: [], taps: [], marks: [] };
shot.on("Page.screencastFrame", (f) => {
  shot.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  if (!rec.on) return;
  const file = path.join(dir, `f-${String(rec.frames.length + 1).padStart(5, "0")}.png`);
  rec.writes.push(writeFile(file, Buffer.from(f.data, "base64")));
  rec.frames.push({ file, t: f.metadata.timestamp });
});
const start = async () => {
  rec.on = true;
  await shot.send("Page.startScreencast", { format: "png", everyNthFrame: 1 });
  for (let i = 0; i < 100 && !rec.frames.length; i++) await sleep(20);
  rec.start = now(); await sleep(400);
};
const stop = async () => {
  if (!rec.on) return;
  await sleep(600); rec.on = false; rec.stop = now();
  await shot.send("Page.stopScreencast").catch(() => {}); await Promise.all(rec.writes);
};
const tap = async (selector, what) => {
  const loc = page.locator(selector).first(); await loc.waitFor({ state: "visible", timeout: 15000 });
  await loc.scrollIntoViewIfNeeded(); await sleep(150);
  const b = await loc.boundingBox(), x = b.x + b.width / 2, y = b.y + b.height / 2;
  rec.taps.push({ what: what || selector, t: now(), x, y, box: [b.x, b.y, b.width, b.height] });
  await input.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: Math.round(x), y: Math.round(y) }] });
  await sleep(90); // a finger: down, a short hold, up
  await input.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
};

let failed = "";
try {
  for (const s of steps) {
    if (s.goto) { if (!/^(file:|https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|[^/]*\.(localhost|test))([:/]|$))/.test(s.goto)) console.log("NOTE: that is not a local address. Record made-up data only: whatever is on screen ends up in the film."); await page.goto(s.goto); await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {}); }
    else if (s.click) await page.locator(s.click).first().click();
    else if (s.fill) await page.locator(s.fill).first().fill(s.env ? (process.env[s.env] ?? "") : s.text);
    else if (s.start) await start();
    else if (s.tap) await tap(s.tap, s.what);
    else if (s.type !== undefined) { rec.marks.push({ what: `${s.what || "typing"} starts`, t: now() }); for (const ch of s.type) { await page.keyboard.type(ch); await sleep(45 + Math.random() * 50); } rec.marks.push({ what: `${s.what || "typing"} ends`, t: now() }); }
    else if (s.scroll !== undefined) { await page.evaluate((dy) => window.scrollBy({ top: dy, behavior: "smooth" }), s.scroll); await sleep(700); }
    else if (s.waitFor) await page.locator(s.waitFor).first().waitFor({ state: "visible", timeout: s.timeout || 60000 });
    else if (s.wait) await sleep(s.wait);
    else if (s.mark) rec.marks.push({ what: s.mark, t: now() });
    else if (s.stop) await stop();
    else throw new Error("unknown step " + JSON.stringify(Object.keys(s)));
  }
} catch (e) { failed = String(e.message || e).split("\n")[0]; }
await stop(); await browser.close();
if (failed) { console.error("STOPPED at a step: " + failed); rmSync(dir, { recursive: true, force: true }); process.exit(1); }
if (!rec.frames.length) { console.error("nothing was recorded: is there a {\"start\": true} step?"); process.exit(1); }

// Build the clip: a constant frame rate, each real frame held until the next one's time.
const size = (file) => { const fd = openSync(file, "r"), b = Buffer.alloc(8); readSync(fd, b, 0, 8, 16); closeSync(fd); return [b.readUInt32BE(0), b.readUInt32BE(4)]; };
const [fw, fh] = size(rec.frames[0].file);
const frames = rec.frames.filter((f) => f.t <= rec.stop && size(f.file).join() === [fw, fh].join()).sort((a, b) => a.t - b.t);
const ew = fw - (fw % 2), eh = fh - (fh % 2), total = Math.round((rec.stop - rec.start) * FPS);
mkdirSync(opt.out, { recursive: true });
const mp4 = path.join(opt.out, `${opt.name}.mp4`);
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "png", "-i", "-",
  "-vf", `crop=${ew}:${eh}:0:0,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p`, "-c:v", "libx264", "-preset", "medium", "-crf", "12",
  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-r", String(FPS), "-movflags", "+faststart", mp4], { stdio: ["pipe", "inherit", "inherit"] });
const done = new Promise((res) => ff.on("close", res));
let i = 0, held = -1, png = null;
for (let k = 0; k < total; k++) {
  const t = rec.start + k / FPS;
  while (i + 1 < frames.length && frames[i + 1].t <= t + 1e-6) i++;
  if (held !== i) { png = readFileSync(frames[i].file); held = i; }
  if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once("drain", r));
}
ff.stdin.end();
if ((await done) !== 0) { console.error("ffmpeg could not build the clip"); process.exit(1); }
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-sseof", "-0.2", "-i", mp4, "-update", "1", "-frames:v", "1", path.join(opt.out, `${opt.name}-last.png`)]);
rmSync(dir, { recursive: true, force: true });

const r3 = (x) => Math.round(x * 1000) / 1000;
const info = {
  file: `${opt.name}.mp4`, width: ew, height: eh, fps: FPS, seconds: r3(total / FPS), screen_points: `${W}x${H}`, scale: DSF, real_frames: frames.length,
  taps: rec.taps.map((t) => ({ what: t.what, t: r3(t.t - rec.start), x: Math.round(t.x * DSF), y: Math.round(t.y * DSF), box: t.box.map((v) => Math.round(v * DSF)) })),
  marks: rec.marks.map((m) => ({ what: m.what, t: r3(m.t - rec.start) })),
  page_errors: errors,
};
writeFileSync(path.join(opt.out, `${opt.name}.json`), JSON.stringify(info, null, 1) + "\n");
console.log(`${mp4}: ${info.seconds} s, ${ew}x${eh}, ${frames.length} real frames`);
for (const t of info.taps) console.log(`  tap  ${t.what} at ${t.t} s (${t.x}, ${t.y})`);
for (const m of info.marks) console.log(`  mark ${m.what} at ${m.t} s`);
if (ew !== W * DSF) console.log(`NOTE: frames are ${fw} px wide, not ${W * DSF}: the browser ignored the scale, so this clip is too soft to use.`);
if (errors.length) console.log("NOTE: the page reported errors: " + errors.join(" | "));
