"""Streamlit demo UI."""

from __future__ import annotations

import os

import httpx
import streamlit as st

API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")


def main() -> None:
    st.set_page_config(page_title="SC Knowledge RAG", layout="wide")
    st.title("Supply Chain Knowledge RAG")
    st.caption("PMC SOP / lead-time / MOQ Q&A with citations")

    question = st.text_input(
        "问题",
        value="安全库存低于阈值谁触发补货？",
    )
    mode = st.selectbox("检索模式", options=["hybrid", "vector"], index=0)

    if st.button("提问", type="primary") and question.strip():
        with st.spinner("检索并生成中..."):
            try:
                response = httpx.post(
                    f"{API_BASE}/ask_sync",
                    json={"message": question, "mode": mode},
                    timeout=180.0,
                )
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPError as exc:
                st.error(f"API 调用失败: {exc}")
                return

        st.subheader("回答")
        if data.get("refused"):
            st.warning(data["answer"])
        else:
            st.write(data["answer"])

        st.caption(
            f"mode={data.get('retrieval_mode')} · "
            f"latency={data.get('latency_ms', 0):.0f}ms · "
            f"sources={data.get('sources')}"
        )

        st.subheader("引用")
        for cite in data.get("citations") or []:
            with st.expander(f"[{cite['id']}] {cite['source']} · score={cite['score']:.3f}"):
                st.write(cite["snippet"])

        col1, col2 = st.columns(2)
        with col1:
            if st.button("有用 👍"):
                _feedback(question, data["answer"], "up")
        with col2:
            if st.button("无用 👎"):
                _feedback(question, data["answer"], "down")


def _feedback(question: str, answer: str, rating: str) -> None:
    try:
        httpx.post(
            f"{API_BASE}/feedback",
            json={"question": question, "answer": answer, "rating": rating},
            timeout=30.0,
        ).raise_for_status()
        st.success("已记录反馈")
    except httpx.HTTPError as exc:
        st.error(f"反馈失败: {exc}")


main()
