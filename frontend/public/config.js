// Settings read by the web app when the page loads, before the app starts.
// The Docker image rewrites this file from its environment variables at start-up,
// so one built image works for every university and both ways of running.
// Empty values fall back to the VITE_* values the app was built with.
window.__SIS_CONFIG__ = {};
