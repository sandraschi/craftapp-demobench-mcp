import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Mosaic from "../components/Mosaic";
import { api, type Run, shortTitle, stampOf } from "../lib/api";

type View = "cards" | "list";
type Kind = "latest" | "all" | "failed";

const PAGE = 48;
const open = (r: Run) => `/depot/${r.app}/${r.demo}/${r.run_id}`;

export default function Depot() {
	const [runs, setRuns] = useState<Run[]>([]);
	const [query, setQuery] = useState("");
	const [kind, setKind] = useState<Kind>("latest");
	const [limit, setLimit] = useState(PAGE);
	const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
	const [view, setView] = useState<View>(() => {
		try {
			return localStorage.getItem("democraft.depot.view") === "list"
				? "list"
				: "cards";
		} catch {
			return "cards";
		}
	});

	useEffect(() => {
		api<{ runs: Run[] }>("/api/runs")
			.then((j) => {
				setRuns(j.runs);
				setState("ready");
			})
			.catch(() => setState("failed"));
	}, []);

	function pick(next: View) {
		setView(next);
		try {
			localStorage.setItem("democraft.depot.view", next);
		} catch {
			/* private window: the choice just does not stick */
		}
	}

	const needle = query.trim().toLowerCase();
	const found = runs.filter(
		(r) =>
			(kind === "all" ||
				(kind === "latest" ? r.latest : r.success === false)) &&
			`${r.app}/${r.demo} ${r.name ?? ""} ${r.title ?? ""} ${r.topic ?? ""}`
				.toLowerCase()
				.includes(needle),
	);
	const shown = found.slice(0, limit);
	const kinds: [Kind, string, number][] = [
		["latest", "Newest of each demo", runs.filter((r) => r.latest).length],
		["all", "Every run", runs.length],
		["failed", "Failed", runs.filter((r) => r.success === false).length],
	];

	return (
		<div data-testid="depot-page">
			<h1 className="text-4xl font-semibold tracking-[-0.03em]">Depot</h1>
			<p className="mt-2 max-w-[60ch] text-muted">
				Every run keeps its files, its steps and how it ended. Nothing is
				overwritten.
			</p>
			<div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
				<fieldset className="flex flex-wrap gap-2">
					<legend className="sr-only">Which runs</legend>
					{kinds.map(([id, label, n]) => (
						<button
							key={id}
							type="button"
							data-testid={`depot-${id}`}
							aria-pressed={kind === id}
							onClick={() => {
								setKind(id);
								setLimit(PAGE);
							}}
							className={`chip ${kind === id ? "chip-on" : ""}`}
						>
							{label}
							<span className="ml-1.5 opacity-65">{n}</span>
						</button>
					))}
				</fieldset>
				<input
					type="search"
					aria-label="Find a run"
					data-testid="depot-search"
					value={query}
					onChange={(e) => {
						setQuery(e.target.value);
						setLimit(PAGE);
					}}
					placeholder="App, demo or topic"
					className="field w-64"
				/>
				<span data-testid="depot-count" className="text-[15px] text-muted">
					{found.length} of {runs.length} runs
				</span>
				<fieldset className="flex gap-1 sm:ml-auto">
					<legend className="sr-only">Layout</legend>
					{(["cards", "list"] as const).map((v) => (
						<button
							key={v}
							type="button"
							data-testid={`depot-view-${v}`}
							aria-pressed={view === v}
							onClick={() => pick(v)}
							className={`chip ${view === v ? "chip-on" : ""}`}
						>
							{v === "cards" ? "Pictures" : "List"}
						</button>
					))}
				</fieldset>
			</div>

			{state !== "ready" && (
				<p className="mt-8 text-muted" role="status">
					{state === "loading"
						? "Loading runs..."
						: "The backend did not answer. Start it with start.bat, then reload this page."}
				</p>
			)}
			{state === "ready" && found.length === 0 && (
				<p className="mt-8 text-muted">
					{runs.length
						? "No run matches."
						: "No runs yet. Every demo you run lands here, failures included."}
				</p>
			)}

			{view === "cards" ? (
				<div className="mt-8">
					<Mosaic
						runs={shown}
						linkFor={open}
						caption={(r) => `${shortTitle(r)}, ${stampOf(r)}`}
						testid="depot-grid"
						tileId="depot-card"
					/>
				</div>
			) : (
				<div className="mt-6 overflow-x-auto">
					<table className="w-full text-left text-[15px]">
						<thead className="text-sm text-muted">
							<tr>
								<th className="py-2 pr-4 font-medium">Run</th>
								<th className="py-2 pr-4 font-medium">Started</th>
								<th className="py-2 pr-4 font-medium">Topic</th>
								<th className="py-2 pr-4 text-right font-medium">Files</th>
								<th className="py-2 font-medium">Ended</th>
							</tr>
						</thead>
						<tbody>
							{shown.map((r) => (
								<tr
									key={`${r.app}/${r.demo}/${r.run_id}`}
									data-testid="depot-row"
									className="border-t border-line"
								>
									<td className="py-2.5 pr-4">
										<Link
											to={open(r)}
											className="font-semibold hover:underline"
										>
											{r.name ?? r.app}
										</Link>{" "}
										<span className="text-muted">{shortTitle(r)}</span>
									</td>
									<td className="py-2.5 pr-4 whitespace-nowrap text-muted">
										{stampOf(r)}
									</td>
									<td className="py-2.5 pr-4 text-muted">{r.topic}</td>
									<td className="py-2.5 pr-4 text-right tabular-nums">
										{r.artifacts}
									</td>
									<td className="py-2.5">
										{r.success === false ? (
											<span className="text-fail">failed</span>
										) : r.success ? (
											<span className="text-pass">worked</span>
										) : (
											<span className="text-muted">not recorded</span>
										)}
									</td>
								</tr>
							))}
						</tbody>
					</table>
				</div>
			)}
			{found.length > limit && (
				<button
					type="button"
					data-testid="depot-more"
					onClick={() => setLimit((n) => n + PAGE)}
					className="btn-quiet mt-9"
				>
					Show {Math.min(PAGE, found.length - limit)} more
				</button>
			)}
		</div>
	);
}
