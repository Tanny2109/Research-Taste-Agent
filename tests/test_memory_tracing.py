from research_taste_agent.memory import ProjectMemory
from research_taste_agent.storage import DataStore
from research_taste_agent.tracing import TraceLogger


def test_project_memory_stores_missing_material_request(tmp_path) -> None:
    memory = ProjectMemory(DataStore(tmp_path))

    record = memory.add(
        workspace_id="demo",
        kind="missing_material",
        text="Upload the benchmark table for P1.",
        source_ids=["P1"],
    )

    assert record.memory_id.startswith("mem_")
    assert memory.list("demo")[0].text == "Upload the benchmark table for P1."


def test_trace_logger_appends_events(tmp_path) -> None:
    logger = TraceLogger(DataStore(tmp_path))

    event = logger.log(
        workspace_id="demo",
        event_type="guardrail_decision",
        payload={"passed": False, "violations": ["missing_citation"]},
    )

    assert event.trace_id.startswith("trace_")
    assert logger.list("demo")[0].payload["violations"] == ["missing_citation"]
