import json
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import enforce_chat_rate_limit
from app.schemas.chat import AskRequest, AskResponse, MessageRead, SessionCreate, SessionRead, SessionUpdate
from app.services.chat_service import chat_service

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, request: Request, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        enforce_chat_rate_limit(request=request, user_id=current_user.id, db=db)
        return chat_service.ask(db, current_user, payload)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            chat_service.create_rate_limited_logs(
                db,
                user_id=current_user.id,
                kb_id=payload.kb_id,
                question=payload.question,
                error_message=str(exc.detail),
            )
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/ask/stream")
def ask_stream(
    payload: AskRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        enforce_chat_rate_limit(request=request, user_id=current_user.id, db=db)
        session, references, prompt, retrieval_meta = chat_service.prepare_chat(db, current_user, payload)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            chat_service.create_rate_limited_logs(
                db,
                user_id=current_user.id,
                kb_id=payload.kb_id,
                question=payload.question,
                error_message=str(exc.detail),
            )
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    session_id = session.id
    user_id = current_user.id
    kb_id = payload.kb_id
    question = payload.question

    def event_stream():
        answer_parts: list[str] = []
        meta = {
            "session_id": session_id,
            "references": references,
            "retrieval_cache_hit": bool(retrieval_meta.get("cache_hit", False)),
        }
        yield f"event: meta\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"

        start = perf_counter()
        try:
            cached_answer = chat_service.get_cached_answer(db, kb_id, prompt)
            if cached_answer is not None:
                answer = cached_answer.strip() or "未检索到足够依据"
                yield f"event: delta\ndata: {json.dumps({'content': answer}, ensure_ascii=False)}\n\n"
                chat_service.create_stream_logs(
                    db=db,
                    session_id=session_id,
                    user_id=user_id,
                    kb_id=kb_id,
                    question=question,
                    answer=answer,
                    references=references,
                    retrieval_meta=retrieval_meta,
                    latency_ms=0,
                    cache_hit=True,
                    status="success",
                    error_message=None,
                )
                yield f"event: done\ndata: {json.dumps({'answer': answer, 'cache_hit': True}, ensure_ascii=False)}\n\n"
                return

            stream = chat_service.stream_completion(db, prompt)
            for chunk in stream:
                delta = chunk.choices[0].delta.content or ""
                if not delta:
                    continue
                answer_parts.append(delta)
                yield f"event: delta\ndata: {json.dumps({'content': delta}, ensure_ascii=False)}\n\n"

            answer = "".join(answer_parts).strip() or "未检索到足够依据"
            latency_ms = int((perf_counter() - start) * 1000)
            chat_service.cache_answer(db, kb_id, prompt, answer)
            chat_service.create_stream_logs(
                db=db,
                session_id=session_id,
                user_id=user_id,
                kb_id=kb_id,
                question=question,
                answer=answer,
                references=references,
                retrieval_meta=retrieval_meta,
                latency_ms=latency_ms,
                cache_hit=False,
                status="success",
                error_message=None,
            )
            yield f"event: done\ndata: {json.dumps({'answer': answer, 'cache_hit': False}, ensure_ascii=False)}\n\n"
        except RuntimeError as exc:
            yield f"event: error\ndata: {json.dumps({'message': str(exc)}, ensure_ascii=False)}\n\n"
        except Exception as exc:  # noqa: BLE001
            latency_ms = int((perf_counter() - start) * 1000)
            chat_service.create_stream_logs(
                db=db,
                session_id=session_id,
                user_id=user_id,
                kb_id=kb_id,
                question=question,
                answer="",
                references=references,
                retrieval_meta=retrieval_meta,
                latency_ms=latency_ms,
                cache_hit=False,
                status="failed",
                error_message=str(exc),
            )
            yield f"event: error\ndata: {json.dumps({'message': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/sessions", response_model=SessionRead)
def create_session(payload: SessionCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return chat_service.create_session(db, current_user, payload.kb_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/sessions", response_model=list[SessionRead])
def list_sessions(kb_id: int | None = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return chat_service.list_sessions(db, current_user, kb_id)


@router.get("/sessions/{session_id}/messages", response_model=list[MessageRead])
def get_messages(session_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return chat_service.get_messages(db, current_user, session_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/sessions/{session_id}", response_model=SessionRead)
def update_session(
    session_id: int,
    payload: SessionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return chat_service.update_session(db, current_user, session_id, payload.title, payload.summary)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/clear", response_model=SessionRead)
def clear_session(session_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        return chat_service.clear_session(db, current_user, session_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        chat_service.delete_session(db, current_user, session_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"success": True}
