"""일위대가 소요량 계산 규칙 (포스코 표준품셈 공통적용기준 1.39~1.40, 플랜트배관 W6311 변동자료).

  소요량 = 공량 × (1 + ΣA [+ ΣF]) × (1 + ΣB) × (1 + ΣC)   — 같은 군은 더하고 다른 군은 곱한다.
  - A: 모든 노무 (A01 FITTING, A02 기계실, A03 매설, A04 비파괴, A05 두께)
  - F: 플랜트배관(W6311·W6312·W6351·W6352)은 F01 → 용접공(용접식), F02 → 배관공(나사식).
       그 외 코드는 F → 용접공 (2015 일위대가·명세서로 검증).
  - B: 철거·이설 (곱),  C: 작업환경 (곱)
"""
import re


def multiplier(factors, res_name, code=""):
    name = res_name or ""
    welder, piper = "용접" in name, "배관공" in name
    pipe = bool(re.match(r"W63(1[12]|5[12])", code or ""))
    a = b = c = 1.0
    for k, v in factors.items():
        if v is None:
            continue
        if k[0] == "A":
            a += v
        elif k[0] == "F":
            if (piper if (pipe and k == "F02") else welder):
                a += v
        elif k[0] == "B":
            b += v
        elif k[0] == "C":
            c += v
    return a * b * c


def required_qty(base_qty, factors, res_name, code=""):
    return base_qty * multiplier(factors, res_name, code)
