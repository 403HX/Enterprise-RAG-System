from datetime import datetime
from time import perf_counter

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.cache import build_answer_cache_key, get_json, increment_counter, set_json
from app.core.config import settings
from app.models import ChatMessage, ChatSession, GenerationLog, KnowledgeBase, RetrievalLog
from app.rag.openai_client import get_openai_client
from app.rag.prompt_builder import build_answer_prompt
from app.rag.retriever import retrieve
from app.schemas.chat import AskResponse, MessageRead, ReferenceItem, SessionRead
from app.services.kb_service import kb_service
from app.services.runtime_config_service import runtime_config_service


class ChatService:
    def ask(self, db: Session, current_user, payload) -> AskResponse:
        session, references, prompt, retrieval_meta = self.prepare_chat(db, current_user, payload)
        start = perf_counter()
        answer, cached = self._get_or_generate_answer(db, payload.kb_id, prompt)
        latency_ms = 0 if cached else int((perf_counter() - start) * 1000)

        self._create_retrieval_log(
            db=db,
            session_id=session.id,
            user_id=current_user.id,
            kb_id=payload.kb_id,
            question=payload.question,
            retrieval_meta=retrieval_meta,
        )
        self.save_messages(db, session.id, payload.question, answer, references)
        self._maybe_refresh_summary(db, session.id)
        self._create_generation_log(
            db=db,
            session_id=session.id,
            user_id=current_user.id,
            kb_id=payload.kb_id,
            question=payload.question,
            answer=answer,
            latency_ms=latency_ms,
            cache_hit=cached,
            status="success",
            error_message=None,
        )

        return AskResponse(
            session_id=session.id,
            answer=answer,
            cache_hit=cached,
            references=[ReferenceItem(**item) for item in references],
            created_at=datetime.utcnow(),
        )

    def prepare_chat(self, db: Session, current_user, payload):
        kb = db.get(KnowledgeBase, payload.kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not kb_service.can_read_kb(db, current_user, kb):
            raise ValueError("无权访问该知识库")

        retrieval_config = runtime_config_service.get_retrieval_config(db)
        prompt_config = runtime_config_service.get_prompt_config(db)
        session = self._get_or_create_session(db, current_user.id, payload.kb_id, payload.session_id, payload.question)
        references, retrieval_cache_hit = retrieve(db, payload.kb_id, payload.question, retrieval_config["top_k"])
        history = self._build_history(db, session.id, prompt_config["summary_keep_recent"])
        prompt = build_answer_prompt(
            payload.question,
            references,
            history,
            system_prompt_override=prompt_config["system_prompt"],
            summary=session.summary,
        )
        retrieval_meta = self._build_retrieval_meta(payload.question, references, retrieval_cache_hit)
        return session, references, prompt, retrieval_meta

    def create_session(self, db: Session, current_user, kb_id: int, title: str | None):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb or not kb_service.can_read_kb(db, current_user, kb):
            raise ValueError("知识库不存在")
        session = ChatSession(user_id=current_user.id, kb_id=kb_id, title=title or "新会话")
        db.add(session)
        db.commit()
        db.refresh(session)
        return SessionRead.model_validate(session)

    def list_sessions(self, db: Session, current_user, kb_id: int | None = None) -> list[SessionRead]:
        stmt = select(ChatSession).where(ChatSession.user_id == current_user.id)
        if kb_id is not None:
            stmt = stmt.where(ChatSession.kb_id == kb_id)
        sessions = db.scalars(stmt.order_by(ChatSession.updated_at.desc())).all()
        return [SessionRead.model_validate(item) for item in sessions]

    def get_messages(self, db: Session, current_user, session_id: int) -> list[MessageRead]:
        session = self._get_owned_session(db, current_user.id, session_id)
        if not session:
            raise ValueError("会话不存在")

        messages = db.scalars(
            select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc())
        ).all()
        return [MessageRead.model_validate(item) for item in messages]

    def update_session(self, db: Session, current_user, session_id: int, title: str | None, summary: str | None):
        session = self._get_owned_session(db, current_user.id, session_id)
        if not session:
            raise ValueError("会话不存在")
        if title is not None:
            session.title = title
        if summary is not None:
            session.summary = summary
        session.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(session)
        return SessionRead.model_validate(session)

    def clear_session(self, db: Session, current_user, session_id: int) -> SessionRead:
        session = self._get_owned_session(db, current_user.id, session_id)
        if not session:
            raise ValueError("会话不存在")
        db.execute(delete(ChatMessage).where(ChatMessage.session_id == session_id))
        session.summary = None
        session.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(session)
        return SessionRead.model_validate(session)

    def delete_session(self, db: Session, current_user, session_id: int) -> None:
        session = self._get_owned_session(db, current_user.id, session_id)
        if not session:
            raise ValueError("会话不存在")

        db.execute(delete(ChatMessage).where(ChatMessage.session_id == session_id))
        db.delete(session)
        db.commit()

    def save_messages(self, db: Session, session_id: int, question: str, answer: str, references: list[dict]) -> None:
        db.add(ChatMessage(session_id=session_id, role="user", content=question))
        db.add(ChatMessage(session_id=session_id, role="assistant", content=answer, references_json=references))
        session = db.get(ChatSession, session_id)
        if session:
            if not session.title or session.title == "新会话":
                session.title = question[:50]
            session.updated_at = datetime.utcnow()
        db.commit()

    def stream_completion(self, db: Session, messages: list[dict]):
        model_name = self._resolve_chat_model(db)
        if not settings.openai_api_key:
            raise RuntimeError("未配置 OPENAI_API_KEY")
        client = get_openai_client()
        return client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=0.2,
            stream=True,
        )

    def create_stream_logs(
        self,
        db: Session,
        *,
        session_id: int,
        user_id: int,
        kb_id: int,
        question: str,
        answer: str,
        references: list[dict],
        retrieval_meta: dict,
        latency_ms: int,
        cache_hit: bool,
        status: str,
        error_message: str | None,
    ) -> None:
        self._create_retrieval_log(
            db=db,
            session_id=session_id,
            user_id=user_id,
            kb_id=kb_id,
            question=question,
            retrieval_meta=retrieval_meta,
        )
        self.save_messages(db, session_id, question, answer, references)
        if status == "success":
            self._maybe_refresh_summary(db, session_id)
        self._create_generation_log(
            db=db,
            session_id=session_id,
            user_id=user_id,
            kb_id=kb_id,
            question=question,
            answer=answer,
            latency_ms=latency_ms,
            cache_hit=cache_hit,
            status=status,
            error_message=error_message,
        )

    def _get_or_create_session(self, db: Session, user_id: int, kb_id: int, session_id: int | None, question: str):
        if session_id:
            session = self._get_owned_session(db, user_id, session_id)
            if session:
                return session

        session = ChatSession(user_id=user_id, kb_id=kb_id, title=question[:50] or "新会话")
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def _get_owned_session(self, db: Session, user_id: int, session_id: int):
        return db.scalar(select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id))

    def _build_history(self, db: Session, session_id: int, keep_recent: int) -> list[dict]:
        rows = db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(keep_recent)
        ).all()
        return [{"role": item.role, "content": item.content} for item in reversed(rows)]

    def _maybe_refresh_summary(self, db: Session, session_id: int) -> None:
        prompt_config = runtime_config_service.get_prompt_config(db)
        trigger = prompt_config["summary_trigger_messages"]
        keep_recent = prompt_config["summary_keep_recent"]
        message_count = db.scalar(select(func.count()).select_from(ChatMessage).where(ChatMessage.session_id == session_id)) or 0
        if message_count < trigger:
            return

        older_messages = db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(max(message_count - keep_recent, 0))
        ).all()
        if not older_messages:
            return

        session = db.get(ChatSession, session_id)
        if not session:
            return

        source = "\n".join(f"{item.role}: {item.content}" for item in older_messages)
        summary_prompt = [
            {
                "role": "system",
                "content": (
                    "你是会话摘要助手。请把历史对话压缩成简洁摘要，保留用户目标、关键事实、已给出的结论、"
                    "未解决的问题。不要添加原文没有的信息。"
                ),
            },
            {
                "role": "user",
                "content": f"已有摘要：\n{session.summary or '无'}\n\n需要压缩的历史对话：\n{source}",
            },
        ]
        session.summary = self._generate_answer(db, summary_prompt)
        session.updated_at = datetime.utcnow()
        db.commit()

    def _build_retrieval_meta(self, question: str, references: list[dict], cache_hit: bool) -> dict:
        keyword_hits = sum(1 for item in references if item.get("source") in {"keyword", "hybrid"})
        vector_hits = sum(1 for item in references if item.get("source") in {"vector", "hybrid"})
        return {
            "question": question,
            "vector_hits": vector_hits,
            "keyword_hits": keyword_hits,
            "final_hits": len(references),
            "latency_ms": 0,
            "cache_hit": cache_hit,
        }

    def _create_retrieval_log(self, db: Session, *, session_id: int, user_id: int, kb_id: int, question: str, retrieval_meta: dict):
        db.add(
            RetrievalLog(
                session_id=session_id,
                user_id=user_id,
                kb_id=kb_id,
                query_text=question,
                vector_hits=retrieval_meta["vector_hits"],
                keyword_hits=retrieval_meta["keyword_hits"],
                final_hits=retrieval_meta["final_hits"],
                latency_ms=retrieval_meta["latency_ms"],
                cache_hit=retrieval_meta.get("cache_hit", False),
                status=retrieval_meta.get("status", "success"),
                error_message=retrieval_meta.get("error_message"),
            )
        )

    def create_rate_limited_logs(
        self,
        db: Session,
        *,
        user_id: int,
        kb_id: int,
        question: str,
        error_message: str,
    ) -> None:
        retrieval_meta = {
            "vector_hits": 0,
            "keyword_hits": 0,
            "final_hits": 0,
            "latency_ms": 0,
            "cache_hit": False,
            "status": "rate_limited",
            "error_message": error_message,
        }
        self._create_retrieval_log(
            db=db,
            session_id=None,
            user_id=user_id,
            kb_id=kb_id,
            question=question,
            retrieval_meta=retrieval_meta,
        )
        self._create_generation_log(
            db=db,
            session_id=None,
            user_id=user_id,
            kb_id=kb_id,
            question=question,
            answer="",
            latency_ms=0,
            cache_hit=False,
            status="rate_limited",
            error_message=error_message,
        )
        db.commit()

    def _create_generation_log(
        self,
        db: Session,
        *,
        session_id: int,
        user_id: int,
        kb_id: int,
        question: str,
        answer: str,
        latency_ms: int,
        cache_hit: bool,
        status: str,
        error_message: str | None,
    ):
        db.add(
            GenerationLog(
                session_id=session_id,
                user_id=user_id,
                kb_id=kb_id,
                question_text=question,
                answer_text=answer,
                model_name=self._resolve_chat_model(db),
                latency_ms=latency_ms,
                cache_hit=cache_hit,
                status=status,
                error_message=error_message,
            )
        )

    def get_cached_answer(self, db: Session, kb_id: int, prompt: list[dict]) -> str | None:
        retrieval_config = runtime_config_service.get_retrieval_config(db)
        if not retrieval_config["use_answer_cache"]:
            return None
        cache_key = build_answer_cache_key(kb_id=kb_id, model_name=self._resolve_chat_model(db), prompt=prompt)
        cached = get_json(cache_key)
        if isinstance(cached, dict) and isinstance(cached.get("answer"), str):
            increment_counter("answer_cache_hits")
            return cached["answer"]
        return None

    def cache_answer(self, db: Session, kb_id: int, prompt: list[dict], answer: str) -> None:
        retrieval_config = runtime_config_service.get_retrieval_config(db)
        if not retrieval_config["use_answer_cache"]:
            return
        cache_key = build_answer_cache_key(kb_id=kb_id, model_name=self._resolve_chat_model(db), prompt=prompt)
        set_json(cache_key, {"answer": answer}, int(retrieval_config["answer_cache_ttl_seconds"]))
        increment_counter("answer_cache_writes")

    def _get_or_generate_answer(self, db: Session, kb_id: int, prompt: list[dict]) -> tuple[str, bool]:
        cached = self.get_cached_answer(db, kb_id, prompt)
        if cached is not None:
            return cached, True

        answer = self._generate_answer(db, prompt)
        self.cache_answer(db, kb_id, prompt, answer)
        return answer, False

    def _generate_answer(self, db: Session, messages: list[dict]) -> str:
        model_name = self._resolve_chat_model(db)
        if not settings.openai_api_key:
            raise RuntimeError("未配置 OPENAI_API_KEY")
        client = get_openai_client()
        response = client.chat.completions.create(model=model_name, messages=messages, temperature=0.2)
        return response.choices[0].message.content or "未检索到足够依据"

    def _resolve_chat_model(self, db: Session) -> str:
        model = runtime_config_service.get_active_model(db, "chat")
        return model.model_name if model else settings.chat_model


chat_service = ChatService()
