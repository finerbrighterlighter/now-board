// now.htunteza.com on the Cloudflare edge. Deploy from this folder: `npx cf deploy` (see README.md).
import { bindings, defineConfig, triggers } from "cf/config";

export default defineConfig(({ mode }) => {
	// Mode "offline": a test Worker whose origin does not resolve, so it always serves the last good copies.
	// Deploy it only for a test, then delete it (README.md). The production Worker has no test switch.
	const offline = mode === "offline";
	return {
		worker: {
			name: offline ? "now-edge-offline" : "now-edge",
			entrypoint: "./worker.js",
			compatibilityDate: "2026-12-18",
			// Preview host. Step 5 of the plan moves now.htunteza.com/* to this Worker as a route, not a custom domain.
			domains: [offline ? "now-edge-offline.htunteza.com" : "now-edge.htunteza.com"],
			workersDev: false,
			// Step 5 (2026-12-19, owner: "Go ahead"): now.htunteza.com/* runs this Worker as a route. A route, not a custom
			// domain, so the fetch to ORIGIN (the same host) goes to the oslo Caddy. Rollback: remove this line, deploy.
			triggers: offline ? [] : [triggers.fetch({ pattern: "now.htunteza.com/*", zone: "htunteza.com" })],
			assets: {
				// Keep the URLs of today: /hall.html stays /hall.html (the default would send a 307 to /hall).
				// With "none" the assets do not serve "/", so worker.js serves index.html for it.
				htmlHandling: "none",
				notFoundHandling: "none",
				// Only the data files run the script; the pages are served without a Worker invocation. Keep the list equal to
				// DATA in worker.js (tests/worker.test.mjs checks it).
				runWorkerFirst: ["/board.json", "/events.json", "/status.json", "/now.json", "/openalex.json", "/github.json"],
			},
			env: {
				ASSETS: bindings.assets(),
				ORIGIN: bindings.text(offline ? "https://offline.invalid" : "https://now.htunteza.com"),
			},
		},
	};
});
