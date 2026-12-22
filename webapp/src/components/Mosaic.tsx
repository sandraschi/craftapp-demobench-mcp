import { Link } from "react-router-dom";
import { apiBase, filesOf, type Run, reasonOf, shortTitle } from "../lib/api";

/** Width to height, kept within what a row can carry. */
export function ratioOf(run: Run): number {
	if (!run.cover) return run.success === false ? 1.41 : 1;
	const r = run.cover.width / Math.max(run.cover.height, 1);
	return Math.min(2.4, Math.max(0.72, r));
}

/** Pictures in full rows, each at its own shape. A failed run is a red tile that says why. */
export default function Mosaic({
	runs,
	linkFor,
	caption,
	testid = "mosaic",
	tileId,
}: {
	runs: Run[];
	linkFor: (run: Run) => string;
	caption?: (run: Run) => string;
	testid?: string;
	tileId?: string;
}) {
	return (
		<div data-testid={testid} className="flex flex-wrap gap-x-3.5 gap-y-7">
			{runs.map((run) => {
				const ratio = ratioOf(run);
				const failed = run.success === false;
				const whole = run.cover && run.cover.width / run.cover.height > 2.4;
				return (
					<Link
						key={`${run.app}/${run.demo}/${run.run_id}`}
						to={linkFor(run)}
						data-testid={tileId}
						className="group block min-w-0"
						style={{ flex: `${ratio} 1 ${Math.round(ratio * 240)}px` }}
					>
						{failed || !run.cover ? (
							<span
								className={`flex w-full flex-col justify-between rounded-[3px] p-5 ${
									failed ? "bg-fail-ground" : "bg-surface"
								}`}
								style={{ aspectRatio: ratio }}
							>
								<span
									className={`line-clamp-5 text-xl leading-tight font-medium tracking-tight text-balance ${
										failed ? "text-fail-ink" : "text-paper"
									}`}
								>
									{failed ? reasonOf(run) : shortTitle(run)}
								</span>
								<span
									className={`text-sm ${failed ? "text-fail" : "text-muted"}`}
								>
									{failed
										? "Failed its last run"
										: `${filesOf(run.artifacts)}, no picture`}
								</span>
							</span>
						) : (
							<img
								src={`${apiBase()}${run.cover.url}`}
								alt={`${run.name ?? run.app}: ${shortTitle(run)}`}
								loading="lazy"
								className={`block w-full rounded-[3px] bg-[#0f1115] transition-[filter] group-hover:brightness-110 ${whole ? "object-contain" : "object-cover"}`}
								style={{ aspectRatio: ratio }}
							/>
						)}
						<span className="mt-2.5 flex items-baseline gap-2.5 text-[15px]">
							<span className="whitespace-nowrap font-semibold">
								{run.name ?? run.app}
							</span>
							<span className="truncate text-muted group-hover:text-paper">
								{caption ? caption(run) : shortTitle(run)}
							</span>
						</span>
					</Link>
				);
			})}
			{/* Takes up the rest of the last row, so its pictures keep their size. */}
			<span aria-hidden="true" style={{ flex: "1000 1 0px" }} />
		</div>
	);
}
