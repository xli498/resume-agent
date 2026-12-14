"""Resume Agent Web 入口。

- 粘贴简历与 JD
- 分析并展示事实账本、Claim Ledger、匹配结论、待确认问题、面试防御、深挖
- 用户确认后生成基于证据的简历
- 提供 Markdown 和 PDF 下载
"""
from __future__ import annotations

import ipaddress
import json
import secrets
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from workflow import apply_dig_answers, run_python_workflow
from pdf_export import render_pdf
from resume_ui import page


TASKS: dict[str, dict] = {}
TASKS_LOCK = threading.Lock()
TASK_TTL_SECONDS = 60 * 60
MAX_TASKS = 32


INDEX_HTML = page()


def _prune_tasks_locked() -> None:
    now = time.monotonic()
    for key in [k for k, v in TASKS.items() if now - v["created_at"] > TASK_TTL_SECONDS]:
        TASKS.pop(key, None)


def _json(handler: BaseHTTPRequestHandler, obj: dict, status: int = HTTPStatus.OK) -> None:
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # noqa: ANN002,ANN003
        pass

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/pdf":
            q = parse_qs(parsed.query)
            task_id = str((q.get("task_id") or [""])[0])
            pdf_bytes = _pdf_bytes(task_id)
            if not pdf_bytes:
                _json(self, {"error": "任务不存在或未生成"}, HTTPStatus.NOT_FOUND); return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", "attachment; filename=resume.pdf")
            self.send_header("Content-Length", str(len(pdf_bytes)))
            self.end_headers()
            self.wfile.write(pdf_bytes)
            return
        if path.startswith("/api/tasks/"):
            task_id = path.rsplit("/", 1)[-1]
            with TASKS_LOCK:
                _prune_tasks_locked()
                task = TASKS.get(task_id)
            if not task:
                _json(self, {"error": "任务不存在"}, HTTPStatus.NOT_FOUND)
            else:
                _json(self, _public_task(task))
            return
        if path in ("/", "/resume", "/resume/"):
            body = INDEX_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def _body(self) -> dict:
        if self.headers.get_content_type() != "application/json":
            raise ValueError("请求必须使用 application/json")
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            raise ValueError("请求体不能为空")
        if length > 2_000_000:
            raise ValueError("请求体过大")
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("请求体必须是 JSON 对象")
        return data

    def do_POST(self):  # noqa: N802
        try:
            data = self._body()
            path = urlparse(self.path).path
            if path == "/api/analyze":
                resume, jd, job_title, finance_mode = _analysis_fields(data)
                result = run_python_workflow(resume, jd, job_title=job_title, finance_mode=finance_mode)
                task_id = secrets.token_urlsafe(10)
                task = {"task_id": task_id, "status": "awaiting_confirmation", "created_at": time.monotonic(), "resume": resume, "jd": jd, "job_title": job_title, **result}
                with TASKS_LOCK:
                    _prune_tasks_locked()
                    if len(TASKS) >= MAX_TASKS:
                        oldest = min(TASKS, key=lambda key: TASKS[key]["created_at"])
                        TASKS.pop(oldest, None)
                    TASKS[task_id] = task
                _json(self, {"task_id": task_id, "status": task["status"], "analysis": result["analysis"], "fact_ledger": result["fact_ledger"], "interview_defense": result["interview_defense"], "dig_questions": result["dig_questions"], "match_coverage": result["match_coverage"], "ats_checks": result["ats_checks"], "ats_score": result["ats_score"]})
                return
            if path == "/api/dig":
                task_id = str(data.get("task_id", ""))
                qa_pairs = data.get("answers", [])
                with TASKS_LOCK:
                    _prune_tasks_locked()
                    task = TASKS.get(task_id)
                    if not task:
                        response = None
                    else:
                        dig = apply_dig_answers(task["resume"], task["claims"], qa_pairs)
                        task["claims"] = dig["claims"]
                        task["interview_defense"] = dig["interview_defense"]
                        response = {"task_id": task_id, "added": dig["added"],
                                    "claims": dig["claims"], "interview_defense": dig["interview_defense"],
                                    "claim_errors": dig["claim_errors"]}
                if response is None:
                    _json(self, {"error": "任务不存在"}, HTTPStatus.NOT_FOUND); return
                _json(self, response)
                return
            if path == "/api/pdf":
                task_id = str(data.get("task_id", ""))
                pdf_bytes = _pdf_bytes(task_id)
                if not pdf_bytes:
                    _json(self, {"error": "任务不存在或未生成"}, HTTPStatus.NOT_FOUND); return
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", "attachment; filename=resume.pdf")
                self.send_header("Content-Length", str(len(pdf_bytes)))
                self.end_headers()
                self.wfile.write(pdf_bytes)
                return
            if path == "/api/generate":
                task_id = str(data.get("task_id", ""))
                with TASKS_LOCK:
                    _prune_tasks_locked()
                    task = TASKS.get(task_id)
                    if not task:
                        response = None
                    elif task["status"] != "awaiting_confirmation":
                        response = {"error": "任务状态不允许生成"}
                    else:
                        task["status"] = "generated"
                        response = {"task_id": task_id, "status": task["status"], "final_resume": task["final_resume"]}
                if response is None:
                    _json(self, {"error": "任务不存在"}, HTTPStatus.NOT_FOUND); return
                if "error" in response:
                    _json(self, response, HTTPStatus.CONFLICT); return
                _json(self, response)
                return
            _json(self, {"error": "找不到接口"}, HTTPStatus.NOT_FOUND)
        except (ValueError, json.JSONDecodeError) as error:
            _json(self, {"error": str(error)}, HTTPStatus.BAD_REQUEST)
        except Exception:
            _json(self, {"error": "服务器内部错误"}, HTTPStatus.INTERNAL_SERVER_ERROR)


def _public_task(task: dict) -> dict:
    hidden = {"resume", "jd", "created_at"}
    if task.get("status") != "generated":
        hidden.add("final_resume")
    return {key: value for key, value in task.items() if key not in hidden}


def _pdf_bytes(task_id: str) -> bytes | None:
    with TASKS_LOCK:
        _prune_tasks_locked()
        task = TASKS.get(task_id)
        draft = task.get("final_resume") if task and task["status"] == "generated" else None
    return render_pdf(draft) if draft else None


def _analysis_fields(data: dict):
    resume, jd = data.get("resume"), data.get("jd")
    if not all(isinstance(v, str) and v.strip() for v in (resume, jd)):
        raise ValueError("简历和 JD 不能为空，且必须为文本")
    title = data.get("job_title")
    if title is not None and (not isinstance(title, str) or len(title.splitlines()) > 1):
        raise ValueError("职位名称须为单行文本")
    flag = data.get("finance_mode")
    if flag is not None and not isinstance(flag, bool):
        raise ValueError("金融模式须为布尔值")
    return resume.strip(), jd.strip(), (title or "").strip() or None, True if flag else None


def _require_loopback(host: str) -> None:
    try:
        if not ipaddress.ip_address(host).is_loopback:
            raise ValueError
    except ValueError as error:
        raise ValueError("本地 MVP 仅允许绑定 127.0.0.1 或 ::1") from error


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    _require_loopback(host)
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Resume Agent 已启动：http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
