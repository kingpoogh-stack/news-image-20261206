// news-image-20261206 entry (Node 22, standard library only).
//
// The entry is the entry.png beside this file: a 1024x1024 broadsheet
// drawn by compose.py from six verified press photos in photos/.
// This program copies it to the grader's output directory
// ($MAKEFUN_OUTPUT_DIR, or /output when unset) and reports on stderr
// if the picture is past the gate limits (1 MiB, 1024x1024), so a
// local run shows the problem before anything is submitted.
//
// Local check:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, statSync } from "node:fs";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const MAX_BYTES = 1048576;
const MAX_SIDE = 1024;

const source = new URL("./entry.png", import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const dest = join(outDir, "entry.png");

mkdirSync(outDir, { recursive: true });
copyFileSync(source, dest);

// Read back the copy and check the gate limits from its own bytes:
// PNG signature + IHDR width/height, or a JPEG frame header.
const bytes = readFileSync(dest);
const size = statSync(dest).size;
const problems: string[] = [];
if (size > MAX_BYTES) {
  problems.push(`entry.png is ${size} bytes (max ${MAX_BYTES})`);
}
const dims = pictureSize(bytes);
if (dims === null) {
  problems.push("entry.png is neither a PNG nor a JPEG");
} else if (dims.width > MAX_SIDE || dims.height > MAX_SIDE) {
  problems.push(
    `entry.png is ${dims.width}x${dims.height} pixels (max ${MAX_SIDE}x${MAX_SIDE})`,
  );
}
if (problems.length > 0) {
  for (const line of problems) console.error(`main.ts: ${line}`);
} else {
  const d = dims!;
  console.log(
    `main.ts: copied entry.png (${size} bytes, ${d.width}x${d.height}) to ${dest}`,
  );
}

/** Width and height from a PNG IHDR or a JPEG frame header, else null. */
function pictureSize(b: Uint8Array): { width: number; height: number } | null {
  const u16 = (at: number): number => (b[at]! << 8) | b[at + 1]!;
  const u32 = (at: number): number =>
    (((b[at]! << 24) | (b[at + 1]! << 16) | (b[at + 2]! << 8) | b[at + 3]!) >>> 0);
  const pngSig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (
    b.length >= 24 &&
    pngSig.every((v, i) => b[i] === v) &&
    String.fromCharCode(...b.subarray(12, 16)) === "IHDR"
  ) {
    return { width: u32(16), height: u32(20) };
  }
  if (b.length < 3 || b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return null;
  let at = 2;
  while (at + 9 <= b.length && b[at] === 0xff) {
    const marker = b[at + 1]!;
    if (marker === 0xff) at += 1;
    else if (marker === 0x01 || (marker >= 0xd0 && marker <= 0xd8)) at += 2;
    else if (
      marker >= 0xc0 &&
      marker <= 0xcf &&
      marker !== 0xc4 &&
      marker !== 0xc8 &&
      marker !== 0xcc
    ) {
      return { width: u16(at + 7), height: u16(at + 5) };
    } else if (marker === 0xd9 || marker === 0xda) return null;
    else at += 2 + u16(at + 2);
  }
  return null;
}
