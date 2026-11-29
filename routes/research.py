import json
import re
import time
from collections import defaultdict
from flask import Blueprint, Response, jsonify, request, send_file, stream_with_context

from services.db_service import (
    DatabaseError,
    delete_report_by_id,
    get_all_reports,
    get_report_by_id,
    save_research_report,
)
from services.pdf_service import generate_report_pdf
from workflow.research_workflow import (
    AGENT_ORDER,
    run_research_workflow,
    stream_research_workflow,
)

research_bp = Blueprint("research", __name__, url_prefix="/api")

VALID_DEPTHS = {"quick", "standard", "detailed"}
MIN_TOPIC_LENGTH = 3
MAX_TOPIC_LENGTH = 500
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60
_request_log: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit():
    """Enforce a simple per-IP rate limit on research generation endpoints."""
    client_ip = request.remote_addr or "unknown"
    now = time.time()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    recent = [ts for ts in _request_log[client_ip] if ts > cutoff]
    if len(recent) >= RATE_LIMIT_MAX_REQUESTS:
        _request_log[client_ip] = recent
        return jsonify({
            "status": "error",
            "error": "Too many research requests. Please wait a minute before trying again.",
        }), 429
    recent.append(now)
    _request_log[client_ip] = recent
    return None


def _validate_research_payload(payload):
    """Validate incoming JSON payload and return (topic, depth, error_response)."""
    if not isinstance(payload, dict):
        return None, None, (jsonify({
            "status": "error",
            "error": "Request body must be valid JSON.",
        }), 400)

    raw_topic = payload.get("topic")
    raw_depth = payload.get("depth", "standard")

    topic = raw_topic.strip() if isinstance(raw_topic, str) else ""
    depth = raw_depth.strip().lower() if isinstance(raw_depth, str) else ""

    if not topic:
        return None, None, (jsonify({
            "status": "error",
            "error": "Please enter a research topic.",
        }), 400)

    if len(topic) < MIN_TOPIC_LENGTH:
        return None, None, (jsonify({
            "status": "error",
            "error": f"Research topic must be at least {MIN_TOPIC_LENGTH} characters long.",
        }), 400)

    if len(topic) > MAX_TOPIC_LENGTH:
        return None, None, (jsonify({
            "status": "error",
            "error": f"Research topic must be {MAX_TOPIC_LENGTH} characters or fewer.",
        }), 400)

    if depth not in VALID_DEPTHS:
        return None, None, (jsonify({
            "status": "error",
            "error": "Invalid research depth. Choose Quick, Standard, or Detailed.",
        }), 400)

    return topic, depth, None


def _safe_save_report(topic: str, depth: str, report: str, sources: list[dict]) -> dict:
    """Save report to MongoDB without failing the research response if DB is unavailable."""
    try:
        saved = save_research_report(topic=topic, depth=depth, report=report, sources=sources)
        return {
            "id": saved["id"],
            "created_at": saved["created_at"],
            "db_saved": True,
            "db_error": None,
        }
    except DatabaseError as exc:
        return {
            "id": None,
            "created_at": "",
            "db_saved": False,
            "db_error": str(exc),
        }


def _make_pdf_filename(topic: str) -> str:
    """Create a clean filename for downloaded PDF reports."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", topic).strip("_").lower()[:40]
    return f"researchmate_{slug or 'report'}.pdf"


@research_bp.route("/health", methods=["GET"])
def health_check():
    """Simple health check endpoint to verify the API is running."""
    return jsonify({"status": "ok"}), 200


@research_bp.route("/research", methods=["POST"])
def submit_research():
    """Run the full 5-agent LangGraph research workflow, save to DB, and return JSON."""
    rate_resp = _check_rate_limit()
    if rate_resp:
        return rate_resp

    topic, depth, error_resp = _validate_research_payload(request.get_json(silent=True))
    if error_resp:
        return error_resp

    final_state = run_research_workflow(topic=topic, depth=depth)

    if final_state.get("error"):
        return jsonify({
            "status": "error",
            "error": final_state["error"],
            "agent_statuses": final_state.get("agent_statuses", {}),
        }), final_state.get("error_code") or 500

    report = final_state.get("final_report", "")
    sources = final_state.get("sources", [])
    save_meta = _safe_save_report(topic, depth, report, sources)

    return jsonify({
        "status": "completed",
        "message": "Multi-agent research report generated successfully.",
        "data": {
            "id": save_meta["id"],
            "topic": topic,
            "depth": depth,
            "report": report,
            "sources": sources,
            "created_at": save_meta["created_at"],
            "db_saved": save_meta["db_saved"],
            "db_error": save_meta["db_error"],
            "agent_statuses": final_state.get("agent_statuses", {}),
        },
    }), 200


@research_bp.route("/research/stream", methods=["POST"])
def stream_research():
    """Stream real-time LangGraph agent execution status and final report as NDJSON."""
    rate_resp = _check_rate_limit()
    if rate_resp:
        return rate_resp

    topic, depth, error_resp = _validate_research_payload(request.get_json(silent=True))
    if error_resp:
        return error_resp

    @stream_with_context
    def generate():
        statuses = {agent: "pending" for agent in AGENT_ORDER}
        statuses[AGENT_ORDER[0]] = "running"
        yield json.dumps({"type": "status", "agent_statuses": statuses}) + "\n"

        final_report = ""
        sources = []

        for node_name, update in stream_research_workflow(topic=topic, depth=depth):
            if "agent_statuses" in update:
                statuses = dict(update["agent_statuses"])
            if update.get("sources"):
                sources = update["sources"]
            if update.get("final_report"):
                final_report = update["final_report"]
            if update.get("error"):
                yield json.dumps({
                    "type": "error",
                    "error": update["error"],
                    "agent_statuses": statuses,
                }) + "\n"
                return

            idx = AGENT_ORDER.index(node_name)
            if idx + 1 < len(AGENT_ORDER):
                next_agent = AGENT_ORDER[idx + 1]
                if statuses.get(next_agent) == "pending":
                    statuses[next_agent] = "running"

            yield json.dumps({
                "type": "status",
                "completed_agent": node_name,
                "agent_statuses": statuses,
            }) + "\n"

        if not final_report:
            yield json.dumps({
                "type": "error",
                "error": "Workflow finished without generating a final report.",
                "agent_statuses": statuses,
            }) + "\n"
            return

        save_meta = _safe_save_report(topic, depth, final_report, sources)

        yield json.dumps({
            "type": "completed",
            "message": "Multi-agent research report generated successfully.",
            "data": {
                "id": save_meta["id"],
                "topic": topic,
                "depth": depth,
                "report": final_report,
                "sources": sources,
                "created_at": save_meta["created_at"],
                "db_saved": save_meta["db_saved"],
                "db_error": save_meta["db_error"],
                "agent_statuses": statuses,
            },
        }) + "\n"

    return Response(generate(), mimetype="application/x-ndjson")


@research_bp.route("/history", methods=["GET"])
def list_history():
    """Return saved research reports from MongoDB."""
    try:
        reports = get_all_reports()
        return jsonify({"status": "ok", "data": reports}), 200
    except DatabaseError as exc:
        return jsonify({"status": "error", "error": str(exc)}), 503


@research_bp.route("/history/<report_id>", methods=["GET"])
def get_history_item(report_id: str):
    """Return a single saved research report by ID."""
    try:
        report = get_report_by_id(report_id)
    except DatabaseError as exc:
        return jsonify({"status": "error", "error": str(exc)}), 503

    if not report:
        return jsonify({"status": "error", "error": "Report not found."}), 404

    return jsonify({"status": "ok", "data": report}), 200


@research_bp.route("/history/<report_id>", methods=["DELETE"])
def delete_history_item(report_id: str):
    """Delete a saved research report by ID."""
    try:
        deleted = delete_report_by_id(report_id)
    except DatabaseError as exc:
        return jsonify({"status": "error", "error": str(exc)}), 503

    if not deleted:
        return jsonify({"status": "error", "error": "Report not found."}), 404

    return jsonify({"status": "deleted", "id": report_id}), 200


@research_bp.route("/history/<report_id>/pdf", methods=["GET"])
def download_saved_report_pdf(report_id: str):
    """Generate and download a PDF for a saved report in MongoDB."""
    try:
        report = get_report_by_id(report_id)
    except DatabaseError as exc:
        return jsonify({"status": "error", "error": str(exc)}), 503

    if not report:
        return jsonify({"status": "error", "error": "Report not found."}), 404

    pdf_buffer = generate_report_pdf(
        topic=report["topic"],
        depth=report["depth"],
        report_text=report["report"],
        sources=report.get("sources", []),
        created_at=report.get("created_at", ""),
    )
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=_make_pdf_filename(report["topic"]),
    )


@research_bp.route("/report/pdf", methods=["POST"])
def download_report_pdf():
    """Generate and download a PDF from submitted report data."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload.get("report"):
        return jsonify({"status": "error", "error": "Report content is required for PDF export."}), 400

    topic = str(payload.get("topic") or "Research Report").strip()
    depth = str(payload.get("depth") or "standard").strip()
    report_text = str(payload.get("report") or "")
    sources = payload.get("sources") if isinstance(payload.get("sources"), list) else []
    created_at = str(payload.get("created_at") or "")

    pdf_buffer = generate_report_pdf(
        topic=topic,
        depth=depth,
        report_text=report_text,
        sources=sources,
        created_at=created_at,
    )
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=_make_pdf_filename(topic),
    )
