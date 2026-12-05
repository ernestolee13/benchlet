"""프롬프트 템플릿. generic 은 확장 형식용, legacy-seed 는 씨앗 5과제의 run.py 프롬프트를 그대로 재현한다(수용 기준 4).

극성 반전(flip)·셔플은 여기서 결정한다. 작성자는 모른다.
"""
from __future__ import annotations

import json
import random

from .client import LETTERS

# 템플릿 개정일. 결과 파일에 남겨 어느 프롬프트로 돌렸는지 구분한다. 2026-10-22: typed 이진 질문에 예/아니오 매핑 문장 추가
TEMPLATE_REV = "2026-10-22"


def shuffled_order(item: dict, template: str) -> list:
    """다지 선택지 제시 순서. generic 은 항목 id 시드로 결정론적 셔플, legacy 는 파일 순서(이미 셔플돼 있다)."""
    n = len(item["choices"])
    order = list(range(n))
    if template == "generic" and n > 2:
        random.Random(f"{item['id']}|{item['question'][:20]}").shuffle(order)
    return order


# ── generic ──────────────────────────────────────────────────────────────────
def generic_binary(item: dict, flip: bool) -> str:
    c0, c1 = item["choices"]
    a, b = (c1, c0) if flip else (c0, c1)
    return (f"{item['question']}\n\n---\n{item['input']}\n---\n\n"
            f"「{a}」이면 A, 「{b}」이면 B. 글자 하나만 답한다.")


def generic_choice(item: dict, order: list) -> str:
    opts = "\n".join(f"{LETTERS[i]}. {item['choices'][j]}" for i, j in enumerate(order))
    return f"{item['question']}\n\n---\n{item['input']}\n---\n\n{opts}\n\n글자 하나만 답한다."


def generic_label(item: dict) -> tuple:
    """선택지가 LETTERS 보다 많을 때. (system, user). 라벨 목록은 고정 순서(셔플하면 프롬프트 캐시가 깨진다)."""
    labels = "\n".join(item["choices"])
    system = f"{item['question']}\n\nAllowed labels (answer with exactly one, copied verbatim):\n{labels}"
    user = f"---\n{item['input']}\n---\n\n라벨 이름 하나만 답한다. Answer with one label name only."
    return system, user


def generic_jev(item: dict) -> tuple:
    """(state, questions, answer_key)

    이진은 noul(예/아니오 확률)로 묻는다. 질문만 주면 「예」가 어느 선택지인지 모델이 정해 버려서
    judge-pair(응답 A/B) 가 동전 던지기였고, halueval 처럼 질문 끝 절이 음성이면 Luna 가 술어를 거꾸로 읽었다
    (2026-10-22 실측: 매핑 문장을 붙이자 Jev judge-pair 48→76, Luna halueval 17→92). 로그확률 프롬프트의
    「{c0}이면 A, {c1}이면 B」와 같은 역할이다."""
    if item["type"] == "binary":
        c0, c1 = item["choices"]
        instr = f"{item['question']} 「{c0}」이면 예(true), 「{c1}」이면 아니오(false)다."
        return item["input"], {"q": {"type": "noul", "instructions": instr}}, "q"
    return item["input"], {"q": {"type": "choice", "instructions": item["question"],
                                 "criteria": {o: o for o in item["choices"]}}}, "q"


# ── legacy-seed (src/run.py 와 글자 단위로 같다) ─────────────────────────────
def legacy_binary(item: dict, flip: bool) -> str:
    lg = item["metadata"]["legacy"]
    t, st = lg["task"], lg["state"]
    if t == "editorial-norm":
        a, b = ("통과", "위반") if flip else ("위반", "통과")
        return (f"{lg['norm']}\n\n기업: {st['company']}\n분류: {st['category']}\n요약: {st['summary']}\n\n"
                f"{a}이면 A, {b}이면 B. 글자 하나만 답한다.")
    if t == "derivation-check":
        a, b = ("틀리다", "맞다") if flip else ("맞다", "틀리다")
        q = item["question"].split("\n\n")[0]
        return f"{q}\n\n요약: {st['summary']}\n주장: {st['claim']}\n\n{a}면 A, {b}면 B. 글자 하나만 답한다."
    if t == "option-fit":
        a, b = ("맞는다", "어긋난다") if flip else ("어긋난다", "맞는다")
        return (f"{lg['rule']}\n\n질문: {st['prompt']}\n선택지 A: {st['option_a']}\n선택지 B: {st['option_b']}\n\n"
                f"{a}면 A, {b}면 B. 글자 하나만 답한다.")
    if t == "guideline-compliance":
        a, b = ("준수", "위반") if flip else ("위반", "준수")
        return f"{lg['rule']}\n\n장면: {st['scene']}\n\n{a}면 A, {b}면 B. 글자 하나만 답한다."
    return generic_binary(item, flip)


def legacy_choice(item: dict, order: list) -> str:
    lg = item["metadata"]["legacy"]
    opts = "\n".join(f"{LETTERS[i]}. {item['choices'][j]}" for i, j in enumerate(order))
    if lg["task"] == "route-selection":
        return f"{lg['rule']}\n\n질의: {lg['state']['query']}\n\n{opts}\n\n글자 하나만 답한다."
    return generic_choice(item, order)


def legacy_jev(item: dict) -> tuple:
    lg = item["metadata"]["legacy"]
    q = item["question"].split("\n\n")[0]
    if item["type"] == "binary":
        instr = " ".join(x for x in (lg.get("norm"), lg.get("rule"), q) if x)
        return json.dumps(lg["state"], ensure_ascii=False), {"violation": {"type": "noul", "instructions": instr}}, "violation"
    return (json.dumps(lg["state"], ensure_ascii=False),
            {"choice_q": {"type": "choice", "instructions": (lg.get("rule") or "") + " " + q,
                          "criteria": {o: o for o in item["choices"]}}}, "choice_q")


def build(template: str):
    if template == "legacy-seed":
        return legacy_binary, legacy_choice, legacy_jev
    return generic_binary, generic_choice, generic_jev
