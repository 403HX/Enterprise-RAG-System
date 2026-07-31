def build_answer_prompt(
    question: str,
    contexts: list[dict],
    history: list[dict] | None = None,
    system_prompt_override: str | None = None,
    summary: str | None = None,
) -> list[dict]:
    context_text = "\n\n".join(
        f"[{idx + 1}] 文档: {item['file_name'] or item['document_id']}\n片段: {item['content']}"
        for idx, item in enumerate(contexts)
    )
    if not context_text:
        context_text = "未检索到足够依据。"

    system_prompt = (
        system_prompt_override.strip()
        if system_prompt_override and system_prompt_override.strip()
        else (
            "你是企业内部知识库问答助手。"
            "只能基于提供的检索片段回答。"
            "如果依据不足，明确说“未检索到足够依据”。"
            "回答要简洁、准确，优先给结论，再补充依据。"
        )
    )

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if summary:
        messages.append({"role": "system", "content": f"以下是本会话较早历史的摘要，用于理解上下文：\n{summary}"})
    if history:
        messages.extend(history)

    user_prompt = f"问题：{question}\n\n检索片段：\n{context_text}"
    messages.append({"role": "user", "content": user_prompt})
    return messages
