import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ArtifactGrid from "../components/ArtifactGrid";
import Player from "../components/Player";
import {
	api,
	apiBase,
	filesOf,
	type Run,
	reasonOf,
	shortTitle,
	stampOf,
} from "../lib/api";
import { fromStep } from "../lib/useRun";

/** One run from the Depot, whichever day it is from. */
export default function RunPage() {
	const { app = "", demo = "", id = "" } = useParams();
	const [run, setRun] = useState<Run | null | undefined>(undefined);
	const [failed, setFailed] = useState(false);

	useEffect(() => {
		setRun(undefined);
		api<{ runs: Run[] }>("/api/runs")
			.then((j) =>
				setRun(
					j.runs.find(
						(r) => r.app === app && r.demo === demo && r.run_id === id,
					) ?? null,
				),
			)
			.catch(() => setFailed(true));
	}, [app, demo, id]);

	if (!run)
		return (
			<div data-testid="run-page">
				<h1 className="text-4xl font-semibold tracking-[-0.03em]">Run</h1>
				<p className="mt-3 text-muted">
					{failed
						? "The backend did not answer. Start it with start.bat, then reload this page."
						: run === undefined
							? "Loading the run..."
							: "This run is not in the Depot any more. A newer run may have moved it."}{" "}
					<Link to="/depot" className="text-paper underline underline-offset-4">
						Back to the Depot
					</Link>
				</p>
			</div>
		);

	const url = (f: string) => `${apiBase()}${run.base}/${f}`;
	return (
		<div data-testid="run-page">
			<p className="text-muted">
				<Link to="/depot" className="hover:text-paper">
					Depot
				</Link>
				{" / "}
				<Link to={`/craft/${run.app}`} className="hover:text-paper">
					{run.name ?? run.app}
				</Link>
			</p>
			<div className="mt-1 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
				<h1 className="max-w-[26ch] text-4xl font-semibold tracking-[-0.03em] text-balance">
					{shortTitle(run)}
				</h1>
				<Link
					to={`/hands-in?run=${run.app}/${run.demo}&go=1`}
					className="btn-solid"
				>
					Run it again
				</Link>
			</div>
			<p className="mt-3 text-[15px] text-muted">
				{stampOf(run)}
				{run.topic && `, on "${run.topic}"`}
				{run.success === false && (
					<span className="text-fail">. {reasonOf(run)}</span>
				)}
			</p>
			<div className="mt-6">
				<Player
					key={`${run.app}/${run.demo}/${run.run_id}`}
					steps={run.steps.map(fromStep)}
					base={run.base}
					cover={run.cover?.file}
					title={shortTitle(run)}
					emptyNote="This run is from before the bench kept a list of steps."
				/>
			</div>
			<h2 className="mt-12 text-2xl font-semibold tracking-[-0.02em]">
				{filesOf(run.artifacts)}
			</h2>
			{run.inputs.length > 0 && (
				<p className="mt-2 text-[15px] text-muted">
					Went in:{" "}
					{run.inputs.map((f) => (
						<a
							key={f}
							data-testid="depot-source"
							href={url(f)}
							target="_blank"
							rel="noreferrer"
							className="mr-3 text-paper underline underline-offset-4"
						>
							{f}
						</a>
					))}
				</p>
			)}
			<div className="mt-5">
				<ArtifactGrid files={run.files} urlFor={url} maxImages={24} />
				{run.artifacts > run.files.length && (
					<p className="mt-3 text-sm text-muted">
						The first {run.files.length} of {run.artifacts} are listed.
					</p>
				)}
			</div>
		</div>
	);
}
