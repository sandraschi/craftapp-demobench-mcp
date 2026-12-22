import { ChevronDown, ExternalLink, Search, Terminal } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
	Link,
	NavLink,
	Outlet,
	useLocation,
	useNavigate,
} from "react-router-dom";
import { api } from "../lib/api";
import { useBackend } from "../store/backend";

const MAIN = [
	{ to: "/", label: "Gallery", testid: "nav-dashboard" },
	{ to: "/apps", label: "Apps", testid: "nav-apps" },
	{ to: "/hands-in", label: "Hands-in", testid: "nav-hands-in" },
	{ to: "/flows", label: "Flows", testid: "nav-flows" },
	{ to: "/depot", label: "Depot", testid: "nav-depot" },
	{ to: "/help", label: "Help", testid: "nav-help" },
];
const MORE = [
	{ to: "/studio", label: "Studio", testid: "nav-studio" },
	{ to: "/chat", label: "Chat", testid: "nav-chat" },
	{ to: "/tools", label: "Tools", testid: "nav-tools" },
	{ to: "/skills", label: "Skills", testid: "nav-skills" },
	{ to: "/settings", label: "Settings", testid: "nav-settings" },
	{ to: "/logs", label: "Logs", testid: "nav-logs" },
];

export function MockBadge() {
	return (
		<span
			data-testid="mock-badge"
			title="Not installed on this machine: install it to run the demos"
			className="rounded bg-warn/15 px-1.5 py-0.5 text-xs font-semibold tracking-normal text-warn"
		>
			MOCK
		</span>
	);
}

function navClass({ isActive }: { isActive: boolean }) {
	return `py-2.5 text-[15px] whitespace-nowrap ${
		isActive ? "text-white" : "text-muted hover:text-white"
	}`;
}

interface Hit {
	label: string;
	hint: string;
	to: string;
}

export default function AppLayout() {
	const [logsOpen, setLogsOpen] = useState(false);
	const [paletteOpen, setPaletteOpen] = useState(false);
	const [query, setQuery] = useState("");
	const [logs, setLogs] = useState<
		{ ts: string; source: string; message: string }[]
	>([]);
	const { apps, health, status, refresh } = useBackend();
	const loc = useLocation();
	const nav = useNavigate();
	const inputRef = useRef<HTMLInputElement>(null);
	const moreRef = useRef<HTMLDetailsElement>(null);

	useEffect(() => {
		refresh();
	}, [refresh]);
	// biome-ignore lint/correctness/useExhaustiveDependencies: a new page starts at its top, menu closed
	useEffect(() => {
		if (moreRef.current) moreRef.current.open = false;
		window.scrollTo({ top: 0 });
	}, [loc.pathname]);
	useEffect(() => {
		const onKey = (e: KeyboardEvent) => {
			if (e.ctrlKey && e.key === "l") {
				e.preventDefault();
				setLogsOpen((v) => !v);
			}
			if ((e.ctrlKey || e.metaKey) && e.key === "k") {
				e.preventDefault();
				setPaletteOpen(true);
			}
			if (e.key === "Escape") setPaletteOpen(false);
		};
		window.addEventListener("keydown", onKey);
		return () => window.removeEventListener("keydown", onKey);
	}, []);
	useEffect(() => {
		if (logsOpen)
			api<{ logs: { ts: string; source: string; message: string }[] }>(
				"/api/logs?limit=100",
			)
				.then((j) => setLogs(j.logs ?? []))
				.catch(() => {});
	}, [logsOpen]);
	useEffect(() => {
		if (paletteOpen) {
			setQuery("");
			window.setTimeout(() => inputRef.current?.focus(), 0);
		}
	}, [paletteOpen]);

	const hits = useMemo<Hit[]>(() => {
		const all: Hit[] = [
			...[...MAIN, ...MORE].map((n) => ({
				label: n.label,
				hint: "page",
				to: n.to,
			})),
			...apps.map((a) => ({
				label: a.name,
				hint: a.clone_of,
				to: `/craft/${a.key}`,
			})),
			...apps.flatMap((a) =>
				a.demos.map((d) => ({
					label: d.title.replace(/^Demo \d+: /, ""),
					hint: a.name,
					to: `/craft/${a.key}?demo=${d.id}`,
				})),
			),
		];
		const q = query.trim().toLowerCase();
		return (
			q
				? all.filter((h) => `${h.label} ${h.hint}`.toLowerCase().includes(q))
				: all
		).slice(0, 12);
	}, [apps, query]);

	const inMore = MORE.some((n) => n.to === loc.pathname);

	return (
		<div className="flex min-h-screen flex-col">
			<header
				data-testid="topbar"
				className="page-x flex flex-wrap items-center gap-x-8 gap-y-1 bg-black py-3"
			>
				<Link to="/" className="text-[19px] font-semibold tracking-tight">
					demobench
				</Link>
				<nav
					aria-label="Main"
					className="flex flex-wrap items-center gap-x-6 max-md:order-last max-md:w-full max-md:gap-x-4.5 max-sm:gap-x-3.5"
				>
					{MAIN.map((n) => (
						<NavLink
							key={n.to}
							to={n.to}
							end={n.to === "/"}
							data-testid={n.testid}
							className={(s) =>
								`${navClass(s)} ${n.to === "/help" ? "max-sm:hidden" : ""}`
							}
						>
							{n.label}
						</NavLink>
					))}
					<details ref={moreRef} className="relative">
						<summary
							data-testid="nav-more"
							className={`flex cursor-pointer list-none items-center gap-1 ${navClass({ isActive: inMore })}`}
						>
							More <ChevronDown size={15} aria-hidden="true" />
						</summary>
						<div className="absolute top-full z-30 flex min-w-44 flex-col rounded-lg bg-raised p-1.5 shadow-2xl max-md:right-0">
							<NavLink
								to="/help"
								className="rounded-md px-3 py-2.5 text-[15px] hover:bg-line sm:hidden"
							>
								Help
							</NavLink>
							{MORE.map((n) => (
								<NavLink
									key={n.to}
									to={n.to}
									data-testid={n.testid}
									className={({ isActive }) =>
										`rounded-md px-3 py-2.5 text-[15px] hover:bg-line ${isActive ? "text-white" : "text-paper"}`
									}
								>
									{n.label}
								</NavLink>
							))}
						</div>
					</details>
				</nav>
				<button
					type="button"
					data-testid="topbar-search"
					onClick={() => setPaletteOpen(true)}
					className="ml-auto flex h-11 items-center gap-2.5 rounded-lg bg-bench px-3.5 text-left text-[15px] text-muted hover:bg-raised lg:w-72"
				>
					<Search size={17} aria-hidden="true" />
					<span className="max-lg:sr-only">Find an app or demo</span>
					<kbd className="ml-auto font-sans text-xs max-lg:hidden">Ctrl K</kbd>
				</button>
			</header>
			<main
				className={
					loc.pathname === "/"
						? "flex-1"
						: "page-x mx-auto w-full max-w-[1440px] flex-1 pt-10 pb-20"
				}
			>
				<Outlet />
			</main>
			<footer className="page-x flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-line py-4 text-sm text-muted">
				<span className="flex items-center gap-2">
					<span
						data-testid="backend-dot"
						aria-hidden="true"
						className={`inline-block h-2 w-2 rounded-full ${
							health ? "bg-pass" : status === "down" ? "bg-fail" : "bg-muted"
						}`}
					/>
					{health
						? `Version ${health.version ?? "unknown"}, ${health.installed} of ${health.apps} apps installed`
						: status === "down"
							? "Backend not reachable"
							: "Connecting..."}
				</span>
				<span>Made in Vienna</span>
				<button
					type="button"
					data-testid="topbar-logs"
					onClick={() => setLogsOpen((v) => !v)}
					className="ml-auto flex items-center gap-2 py-1.5 hover:text-paper"
				>
					<Terminal size={15} aria-hidden="true" /> Logs
				</button>
				<a
					data-testid="topbar-popout"
					href={`${loc.pathname}${loc.search}`}
					target="_blank"
					rel="noreferrer"
					className="flex items-center gap-2 py-1.5 hover:text-paper"
				>
					<ExternalLink size={15} aria-hidden="true" /> New window
				</a>
			</footer>

			{paletteOpen && (
				<div className="fixed inset-0 z-40 flex items-start justify-center pt-[14vh]">
					<button
						type="button"
						aria-label="Close"
						onClick={() => setPaletteOpen(false)}
						className="absolute inset-0 cursor-default bg-black/60 backdrop-blur-sm"
					/>
					<div
						data-testid="palette"
						role="dialog"
						aria-label="Jump to"
						className="relative w-[min(560px,92vw)] overflow-hidden rounded-lg border border-line bg-surface shadow-2xl"
					>
						<input
							ref={inputRef}
							value={query}
							onChange={(e) => setQuery(e.target.value)}
							onKeyDown={(e) => {
								if (e.key === "Enter" && hits[0]) {
									nav(hits[0].to);
									setPaletteOpen(false);
								}
							}}
							placeholder="SolidCraft, bookmarks, macro..."
							className="w-full border-b border-line bg-transparent px-4 py-3 text-sm outline-none placeholder:text-muted"
						/>
						<ul className="max-h-80 overflow-y-auto py-1">
							{hits.map((h) => (
								<li key={`${h.to}-${h.label}`}>
									<button
										type="button"
										onClick={() => {
											nav(h.to);
											setPaletteOpen(false);
										}}
										className="flex w-full items-baseline justify-between gap-3 px-4 py-2 text-left text-sm hover:bg-raised"
									>
										<span className="truncate">{h.label}</span>
										<span className="shrink-0 text-xs text-muted">
											{h.hint}
										</span>
									</button>
								</li>
							))}
							{!hits.length && (
								<li className="px-4 py-3 text-sm text-muted">
									Nothing matches "{query}".
								</li>
							)}
						</ul>
					</div>
				</div>
			)}

			{logsOpen && (
				<div
					data-testid="logs-modal"
					className="fixed right-4 bottom-16 z-30 max-h-[70vh] w-[min(440px,92vw)] overflow-auto rounded-lg border border-line bg-surface/95 p-3 text-sm shadow-2xl backdrop-blur"
				>
					<p className="mb-2 font-medium">Logs</p>
					{logs.map((l) => (
						<p
							key={`${l.ts}-${l.source}-${l.message.slice(0, 32)}`}
							className="font-mono text-xs text-muted"
						>
							[{l.ts}] {l.source}: {l.message}
						</p>
					))}
					{!logs.length && <p className="text-muted">No log entries yet.</p>}
				</div>
			)}
		</div>
	);
}
