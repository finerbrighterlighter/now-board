// Build settings for the Wrangler bundler that `cf` runs (experimental file, cf docs "How cf runs your project").
import { defineWranglerConfig } from "wrangler/experimental-config";

export default defineWranglerConfig({
	assetsDirectory: "./dist",
});
