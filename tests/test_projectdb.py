from pathlib import Path

from quantumforge.projectdb import ProjectDatabase, project_database_path


def test_project_database_tracks_runs_and_reviews(tmp_path: Path):
    database = ProjectDatabase(project_database_path(tmp_path))
    project = database.create_project("MnAs", tmp_path, "Magnetostructural benchmark")
    run_id = database.add_run(
        project_id=project.id,
        method="monte_carlo_heisenberg_spherical",
        classification="teaching_model",
        validation_state="demonstration",
        status="completed",
        configuration_hash="abc123",
        run_path=tmp_path / "runs" / "r1",
        summary={"Tc_K": 280},
        run_id="r1",
    )
    review_id = database.add_review(
        project_id=project.id,
        run_id=run_id,
        gate="Exchange mapping",
        decision="approved",
        reviewer="Student supervisor",
        rationale="Four independent configurations and residual analysis were checked.",
    )
    assert review_id > 0
    assert database.project_for_root(tmp_path).name == "MnAs"
    runs = database.list_runs(project.id)
    assert runs[0]["summary"]["Tc_K"] == 280
