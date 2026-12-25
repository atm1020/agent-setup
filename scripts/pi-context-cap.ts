/**
 * Caps the context of one Pi session, for any model. Loaded only by scripts/mc.
 *
 * Pi compacts between turns once the context passes `contextWindow - reserveTokens`, then carries on
 * with the task. Lowering the window it sees, in this process only, makes that happen at the cap.
 * ctx.compact() is no substitute: it stops the running task.
 */
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";

const RESERVE = 16_384; // Pi's default reserveTokens

export default function (pi: ExtensionAPI) {
	pi.registerFlag("context-cap", { description: "Compact above this many tokens", type: "string" });

	const apply = (ctx: ExtensionContext) => {
		const cap = Number(pi.getFlag("context-cap"));
		const model = ctx.model;
		if (model && cap > 0 && model.contextWindow > cap + RESERVE) model.contextWindow = cap + RESERVE;
	};
	pi.on("session_start", (_event, ctx) => apply(ctx));
	pi.on("model_select", (_event, ctx) => apply(ctx));
	pi.on("before_agent_start", (_event, ctx) => apply(ctx));
	pi.on("turn_end", (_event, ctx) => apply(ctx));
}
