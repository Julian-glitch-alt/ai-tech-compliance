// Evidence Check: site configuration.
//
// API_BASE is where the live-check API runs (src/api.py). Leave it empty and the site works
// as a hosted demo on the recorded Kestrel Cloud run only.
// After deploying, set it to the API's origin, for example:
//   export const API_BASE = "https://your-workspace--evidence-check-api.modal.run";
//
// For local testing you can also open app.html?api=http://localhost:8000 instead of editing this file.
// On the deployed site (HTTPS), the same origin forwards /api/* to the API (worker/index.js).
// Served locally over plain HTTP, the site runs the recorded demo unless ?api= is given.
export const API_BASE = globalThis.location?.protocol === "https:" ? globalThis.location.origin : "";
