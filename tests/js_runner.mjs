// Reads {items, box, minSupport} JSON on stdin, prints the JS packer's answer.
import { bestHeuristic, lowerBound } from "../demo/packer.js";
let data = "";
process.stdin.on("data", (c) => (data += c));
process.stdin.on("end", () => {
  const { items, box, minSupport } = JSON.parse(data);
  const r = bestHeuristic(items, box, true, minSupport);
  r.lower_bound = lowerBound(items, box);
  process.stdout.write(JSON.stringify(r));
});
