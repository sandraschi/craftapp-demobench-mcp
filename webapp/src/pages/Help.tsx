import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useBackend } from "../store/backend";

const FAQS = [
	[
		"Does this click through the Craft app's window?",
		"Almost never. Each demo runs the app's own command-line program, the same engine the window uses. Hands-in demos also bring the window to the front so you can watch, but the CLI does the work. The one exception is the DevCraft GUI tour, which opens the real window and clicks through it step by step (it needs the optional GUI extra).",
	],
	[
		"What does a MOCK badge mean?",
		"That Craft app is not installed on this computer, so nothing is run for it. Install it from getartcraft.com and the badge goes away.",
	],
	[
		"What is Hands-in?",
		"The player for demos worth watching: the picture on one side, the steps on the other. Run a demo and it fills in live, or play back the last run without running it again.",
	],
	[
		"Do demos need accounts?",
		"Demo #1s never do. Some advanced engine features need ArtCraft tokens and stay marked MOCK until configured.",
	],
	[
		"Ollama is down - do demos still run?",
		"Yes. You still get every demo output; only the AI-written caption is skipped.",
	],
	[
		"Where are my outputs?",
		"In the Depot, with the steps and how each run ended. On disk: outbox/<app>/<demo>/.",
	],
	[
		"A demo step failed - is that normal?",
		"It can be. The Craft page shows the engine's real error message - read it, fix what's named, retry.",
	],
];

export default function Help() {
	const { apps } = useBackend();
	const [apiPorts, setApiPorts] = useState("11246/11245");
	useEffect(() => {
		api("/api/health")
			.then(() => setApiPorts("11246/11245"))
			.catch(() => setApiPorts("backend unreachable"));
	}, []);
	return (
		<div data-testid="help-page">
			<h1 className="text-4xl font-semibold tracking-[-0.03em]">Help</h1>
			<p className="mt-2 text-sm text-muted">
				The bench runs demos of the Craft apps installed on this computer. Pick
				an app, press run, and watch each step and file appear. Every demo is a
				real run of the app's own command-line engine, never a mock-up.
			</p>
			<h2 className="mt-4 font-semibold">First demo in 3 steps</h2>
			<ol className="mt-1 list-decimal pl-5 text-sm text-muted">
				<li>
					Check the line at the bottom of the page: if it says the backend is
					not reachable, run start.bat.
				</li>
				<li>Open Apps and pick one that is installed (no MOCK badge).</li>
				<li>
					Press Run it now and watch the steps. Every attempt, including
					failures, lands in the Depot.
				</li>
			</ol>
			<h2 className="mt-4 font-semibold">Craft apps on this computer</h2>
			<table className="mt-2 w-full text-sm">
				<tbody>
					{apps.map((a) => (
						<tr key={a.key} className="border-t border-line">
							<td className="py-1">{a.name}</td>
							<td>{a.installed ? "installed" : "MISSING - see onboarding"}</td>
						</tr>
					))}
				</tbody>
			</table>
			<h2 className="mt-4 font-semibold">API / ports</h2>
			<p className="text-sm text-muted">
				Backend :11246 (/api/*, /mcp), frontend :11245. CORS: localhost only.{" "}
				{apiPorts}.
			</p>
			<h2 className="mt-4 font-semibold">Error fix</h2>
			<p className="text-sm text-muted">
				wrappee_missing: install the app. needs_account: configure tokens.
				needs_input: follow the recovery path. timeout: split ranges. Full
				catalog: docs/TROUBLESHOOTING.md.
			</p>
			<h2 className="mt-4 font-semibold">FAQ</h2>
			{FAQS.map(([q, a]) => (
				<details
					key={q}
					className="mt-2 rounded-md border border-line p-2 text-sm"
				>
					<summary className="cursor-pointer">{q}</summary>
					<p className="mt-1 text-muted">{a}</p>
				</details>
			))}
		</div>
	);
}
