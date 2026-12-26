"use strict";

const form = document.querySelector("#wiki-form");
const question = document.querySelector("#wiki-input");
const output = document.querySelector("#wiki-answer");
const statusLine = document.querySelector("#wiki-status");
const answerText = document.querySelector("#wiki-text");
const usedTools = document.querySelector("#wiki-tools");
const usedDocs = document.querySelector("#wiki-docs");
const submit = form.querySelector("button");

document.querySelectorAll("[data-wiki-example]").forEach((button) => {
  button.addEventListener("click", () => {
    question.value = button.dataset.wikiExample;
    question.focus();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const value = question.value.trim();
  if (!value || submit.disabled) return;
  output.hidden = true;
  statusLine.textContent = "";
  if (!/^https?:$/.test(location.protocol)) {
    statusLine.textContent = "질문 기능은 python3 server.py로 실행한 사이트에서 사용할 수 있어요.";
    return;
  }
  submit.disabled = true;
  form.setAttribute("aria-busy", "true");
  statusLine.textContent = "답변을 준비하고 있어요…";
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: value})
    });
    if (!(response.headers.get("Content-Type") || "").includes("application/json")) {
      throw new Error("이 페이지를 python3 server.py로 실행한 뒤 다시 시도해 주세요.");
    }
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "답변을 가져오지 못했어요.");
    answerText.textContent = result.answer;
    usedTools.textContent = result.tools.join(", ") || "없음";
    usedDocs.textContent = result.sources.join(", ") || "없음";
    output.hidden = false;
    statusLine.textContent = "";
  } catch (error) {
    statusLine.textContent = error instanceof TypeError ? "로컬 서버에 연결할 수 없어요." : error.message;
  } finally {
    submit.disabled = false;
    form.removeAttribute("aria-busy");
  }
});
