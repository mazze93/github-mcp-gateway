import { describe, expect, it } from "vitest";
import wranglerText from "../wrangler.jsonc?raw";

/**
 * Production-runtime guards that the test runtime cannot exercise.
 *
 * @cloudflare/vitest-plugin adds compatibility flags of its own to the worker
 * the tests run in (for Vitest 5 it ensures `enable_weak_ref`). A runtime
 * check such as `typeof WeakRef` therefore passes whether or not the deployed
 * Worker has the feature. v1.2.0 shipped that way: agents 0.37 needs WeakRef,
 * every authenticated /mcp request in production threw error 1101, and the
 * whole suite stayed green. These tests read wrangler.jsonc as text instead.
 */

function compatDate(): string {
	const match = wranglerText.match(/"compatibility_date"\s*:\s*"(\d{4}-\d{2}-\d{2})"/);
	if (!match) throw new Error("compatibility_date not found in wrangler.jsonc");
	return match[1];
}

function compatFlags(): string[] {
	const match = wranglerText.match(/"compatibility_flags"\s*:\s*\[([^\]]*)\]/);
	if (!match) throw new Error("compatibility_flags not found in wrangler.jsonc");
	return [...match[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]);
}

describe("wrangler.jsonc production compatibility", () => {
	it("exposes WeakRef to the deployed Worker (agents >= 0.37 needs it)", () => {
		// enable_weak_ref defaults on from 2025-05-05.
		const flags = compatFlags();
		const enabled = !flags.includes("no_weak_ref")
			&& (flags.includes("enable_weak_ref") || compatDate() >= "2025-05-05");
		expect(enabled, `date=${compatDate()} flags=${flags.join(",")}`).toBe(true);
	});

	it("keeps both halves of the CIMD gate and nodejs_compat", () => {
		expect(compatFlags()).toEqual(expect.arrayContaining(["nodejs_compat", "global_fetch_strictly_public"]));
	});
});
