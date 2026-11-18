// k6 open-model load with a sequence of constant-rate phases.
//
// PHASES is a JSON list of {"rate": <requests/s>, "seconds": <duration>} given via -e.
// TARGET is the base URL; PATHS a comma-separated list of request paths (round-robin).
//
// Ground truth: the scenario controller reconstructs the achieved per-second request
// rate from k6's own JSON output (--out json), independently of Prometheus.
import http from "k6/http";

const phases = JSON.parse(__ENV.PHASES || '[{"rate": 10, "seconds": 60}]');
const target = __ENV.TARGET || "http://front-end:8079";
const paths = (__ENV.PATHS || "/catalogue").split(",");
const maxVuFactor = Number(__ENV.MAX_VU_FACTOR || 8);

const scenarios = {};
let offset = 0;
phases.forEach((phase, index) => {
  if (phase.rate > 0) {
    scenarios[`phase_${index}`] = {
      executor: "constant-arrival-rate",
      rate: phase.rate,
      timeUnit: "1s",
      duration: `${phase.seconds}s`,
      startTime: `${offset}s`,
      preAllocatedVUs: Math.max(20, phase.rate * 2),  // avoid start-time bunching after stalls
      maxVUs: Math.max(100, phase.rate * maxVuFactor),  // latency scenarios raise this (slow responses hold VUs)
      gracefulStop: "0s",
    };
  }
  offset += phase.seconds;
});

export const options = {
  scenarios,
  discardResponseBodies: true,
  summaryTrendStats: ["avg", "p(50)", "p(95)", "p(99)", "max"],
};

let counter = 0;
export default function () {
  const path = paths[counter++ % paths.length];
  http.get(`${target}${path}`, { timeout: "10s" });
}
