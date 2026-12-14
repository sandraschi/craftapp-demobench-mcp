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
		"The page for demos worth watching. A run streams its steps, and you can replay it with play, pause and a speed slider while the files appear.",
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
		"outbox/<app>/<demo>/ under the repo - see the Depot page.",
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
			<h1 className="text-2xl font-bold">Help</h1>
			<p className="mt-2 text-sm text-muted">
				This page runs demos of the Craft apps installed on this computer. Pick
				an app, press run, and watch each step and file appear. Every demo is a
				real run of the app's own command-line engine, never a mock-up.
			</p>
			<h2 className="mt-4 font-semibold">First demo in 3 steps</h2>
			<ol className="mt-1 list-decimal pl-5 text-sm text-muted">
				<li>
					Check the backend line above reads 11246/11245 - if it says
					unreachable, start the backend.
				</li>
				<li>Open any installed Craft app in the sidebar (no MOCK badge).</li>
				<li>
					Press Run demo #1 and read the artifacts. Every attempt, including
					failures, lands in the Depot page.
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
