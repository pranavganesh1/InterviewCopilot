"""Downgrade coverage the model cannot support with a quote from the answer."""


def _norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def _quotes_answer(strength: str, answer: str) -> bool:
    words = _norm(strength).split()
    hay = _norm(answer)
    if len(words) < 6 or not hay:
        return False
    return any(" ".join(words[index : index + 6]) in hay for index in range(len(words) - 5))


def cap_unsupported_coverage(evaluation, answer: str):
    from app.agents.interviewer import AnswerEvaluation

    if not isinstance(evaluation, AnswerEvaluation):
        evaluation = AnswerEvaluation.model_validate(evaluation)
    if evaluation.coverage not in {"excellent", "good"}:
        return evaluation
    if any(_quotes_answer(item, answer) for item in evaluation.strengths):
        return evaluation
    downgraded = "good" if evaluation.coverage == "excellent" else "partial"
    gaps = list(evaluation.gaps)
    if "claims not evidenced in answer" not in gaps:
        gaps.append("claims not evidenced in answer")
    return evaluation.model_copy(update={"coverage": downgraded, "gaps": gaps})
