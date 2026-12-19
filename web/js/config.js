// Evidence Check: site configuration.
//
// API_BASE is where the live-check API runs (src/api.py). Leave it empty and the site works
// as a hosted demo on the recorded Kestrel Cloud run only.
// After deploying, set it to the API's origin, for example:
//   export const API_BASE = "https://your-workspace--evidence-check-api.modal.run";
//
// For local testing you can also open app.html?api=http://localhost:8000 instead of editing this file.
export const API_BASE = "";
