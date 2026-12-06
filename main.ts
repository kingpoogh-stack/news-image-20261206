// news-image-20261206 — copy the rendered front page into the output dir.
//
// Node 22, standard library only. Reads entry.png next to this file,
// verifies it is a 1024x1024 PNG no larger than 1 MiB, then writes it to
// $MAKEFUN_OUTPUT_DIR/entry.png (or /output when the variable is unset)
// and prints the checks it ran.

import { copyFile, mkdir, readFile, stat } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_BYTES = 1024 * 1024;
const EXPECTED_WIDTH = 1024;
const EXPECTED_HEIGHT = 1024;

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
const target = join(resolve(outDir), "entry.png");

function pngDimensions(buf: Buffer): { width: number; height: number } {
  const signature = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < 24 || !buf.subarray(0, 8).equals(signature)) {
    throw new Error("entry.png is not a PNG file");
  }
  if (buf.toString("ascii", 12, 16) !== "IHDR") {
    throw new Error("entry.png has no IHDR chunk where expected");
  }
  return {
    width: buf.readUInt32BE(16),
    height: buf.readUInt32BE(20),
  };
}

async function run(): Promise<void> {
  const bytes = await readFile(source);
  const { width, height } = pngDimensions(bytes);

  const checks: Array<[string, boolean, string]> = [
    ["bytes<=1048576", bytes.length <= MAX_BYTES, `${bytes.length}`],
    ["width==1024", width === EXPECTED_WIDTH, `${width}`],
    ["height==1024", height === EXPECTED_HEIGHT, `${height}`],
  ];
  for (const [name, ok, value] of checks) {
    console.log(`check ${name}: ${ok ? "pass" : "FAIL"} (${value})`);
    if (!ok) throw new Error(`self-check failed: ${name} = ${value}`);
  }

  await mkdir(resolve(outDir), { recursive: true });
  await copyFile(source, target);
  const done = await stat(target);
  console.log(`copied ${source} -> ${target} (${done.size} bytes)`);
}

run().catch((err: unknown) => {
  console.error(`error: ${err instanceof Error ? err.message : err}`);
  process.exit(1);
});
