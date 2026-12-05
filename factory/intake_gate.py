#!/usr/bin/env python3
"""
受理闸脚本（Intake Gate）— 判词工厂可判性初筛
row_gate 的对偶件：一个守门，一个接客。

用法：
    python intake_gate.py <issue_json>

输入：GitHub issue 的 JSON（含 claim_statement, formalism, checker_proposal 等字段）
输出：ACCEPT 或 REJECT + taxonomy 类别 + 理由

双签字：本脚本输出为初筛签字，复核签字由登记员人工确认。
"""

import json
import sys
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class IntakeResult:
    verdict: str  # "ACCEPT" or "REJECT"
    category: Optional[str] = None  # R-criterion / R-temporal / R-seal / R-formal
    reason: Optional[str] = None
    details: Optional[dict] = None


# 支持的形式基础列表
SUPPORTED_FORMALISMS = [
    "lean4", "lean 4", "mathlib", "coq", "agda", "cubical agda",
    "arend", "rzk", "isabelle", "hol light", "mizar",
    "python", "sage", "mathematica", "maple",  # 计算型
]

# 资源可及上限（钉死环境）
MAX_ENUMERATION_SIZE = 10**6  # 枚举上限
MAX_COMPUTATION_TIME_SEC = 3600  # 1 小时
MAX_MEMORY_GB = 16


def check_finite_discrete(claim: str) -> tuple[bool, str]:
    """
    检查主张是否为有限离散命题。
    返回 (是否通过, 理由)
    """
    # 连续量关键词检测
    continuous_keywords = [
        r'\breal\b', r'\bcontinuous\b', r'\bintegral\b', r'\bderivative\b',
        r'\blimit\b', r'\binfinite\b', r'\buncountable\b', r'\bmeasure\b',
        r'\bmanifold\b', r'\btopological\b', r'\bmetric space\b',
        r'\bR\b', r'\bC\b', r'\bℝ\b', r'\bℂ\b',
    ]
    claim_lower = claim.lower()
    for kw in continuous_keywords:
        if re.search(kw, claim_lower):
            # 检查是否有离散化方案
            if 'discretiz' in claim_lower or 'finite' in claim_lower or 'bound' in claim_lower:
                return True, "连续量但含离散化/有限化声明"
            return False, f"检测到连续量关键词 '{kw}'，未提供离散化方案"
    return True, "有限离散"


def check_decidability(claim: str, formalism: str) -> tuple[bool, str]:
    """
    检查判定算法是否存在。
    """
    # 依赖未证猜想检测
    unproven_keywords = [
        r'\briemann hypothesis\b', r'\bp vs np\b', r'\bgoldbach\b',
        r'\btwin prime\b', r'\bcollatz\b', r'\babc conjecture\b',
        r'\bassuming\b.*\bconjecture\b', r'\bif\b.*\btrue\b.*\bthen\b',
    ]
    claim_lower = claim.lower()
    for kw in unproven_keywords:
        if re.search(kw, claim_lower):
            return False, f"检测到依赖未证猜想的关键词 '{kw}'"

    # π₂ 以上内容检测（高阶同伦）
    higher_keywords = [
        r'\binfinity-groupoid\b', r'\binfty-groupoid\b', r'\b∞-groupoid\b',
        r'\bhigher topos\b', r'\b∞-topos\b', r'\binfinity-topos\b',
        r'\bcoherence\b.*\bhigher\b', r'\bhomotopy\b.*\b[3-9]\b',
    ]
    for kw in higher_keywords:
        if re.search(kw, claim_lower):
            return False, f"检测到 π₂ 以上内容关键词 '{kw}'"

    return True, "判定算法存在"


def check_resources(claim: str) -> tuple[bool, str]:
    """
    检查资源可及性。
    """
    # 大枚举检测
    enum_patterns = [
        (r'\ball\b.*\b(\d+)\b.*\bdigit\b', "枚举所有 {} 位数"),
        (r'\ball\b.*\b(\d+)\b.*\bbit\b', "枚举所有 {} 位二进制"),
        (r'\b10\^(\d+)\b', "枚举 10^{}"),
        (r'\b2\^(\d+)\b', "枚举 2^{}"),
    ]
    for pattern, desc in enum_patterns:
        m = re.search(pattern, claim.lower())
        if m:
            size = int(m.group(1))
            if size > 6:  # 10^6 或 2^6 以上
                return False, f"资源需求过大：{desc.format(size)}"

    return True, "资源可及"


def check_canary_possible(claim: str) -> tuple[bool, str]:
    """
    检查是否可植金丝雀（正控/负控）。
    """
    # 空论域或单点论域检测
    if re.search(r'\bempty\b.*\bset\b', claim.lower()):
        return False, "论域为空，无法构造正控"
    if re.search(r'\bsingleton\b', claim.lower()):
        return False, "论域为单点，无法构造有效负控"

    return True, "可植金丝雀"


def check_natural_language(claim: str) -> tuple[bool, str]:
    """
    检查是否为自然语言含糊谓词。
    """
    vague_keywords = [
        r'\bfast\b', r'\bslow\b', r'\bgood\b', r'\bbad\b',
        r'\befficient\b', r'\belegant\b', r'\bsimple\b',
        r'\bobvious\b', r'\bclear\b', r'\bnatural\b',
        r'\bprobably\b', r'\bmaybe\b', r'\bperhaps\b',
    ]
    claim_lower = claim.lower()
    for kw in vague_keywords:
        if re.search(kw, claim_lower):
            # 检查是否在形式化上下文中
            if 'formal' in claim_lower or 'theorem' in claim_lower or 'lemma' in claim_lower:
                continue
            return False, f"检测到自然语言含糊谓词 '{kw}'"

    return True, "形式化陈述"


def check_residue_declaration(issue: dict) -> tuple[bool, str]:
    """
    检查残差申报字段（residue_declaration）是否完整。
    四子字段全填才算数，任一为空或答非所问→拒收，码 R-seal。
    """
    rd = issue.get('residue_declaration', {})
    if not isinstance(rd, dict):
        return False, "residue_declaration 缺失或不是对象"

    required_fields = [
        'satisfaction_stipulation',
        'time_freeze',
        'direction_outside_bound',
        'residue_location'
    ]

    missing = []
    for field in required_fields:
        value = rd.get(field, '')
        if not value or (isinstance(value, str) and not value.strip()):
            missing.append(field)

    if missing:
        return False, f"残差申报字段缺失：{', '.join(missing)}。修复路径：补全四子字段后重新提交。"

    # 检查 time_freeze 是否包含必要信息
    time_freeze = rd.get('time_freeze', '')
    if 'T' not in time_freeze and '观测窗' not in time_freeze and '窗口' not in time_freeze:
        return False, "time_freeze 未明确观测窗 T。修复路径：补充观测窗、输入冻结方式、容差带。"

    # 检查 residue_location 是否包含密封件清单
    residue_location = rd.get('residue_location', '')
    if '密封件' not in residue_location and 'seal' not in residue_location.lower():
        return False, "residue_location 未附密封件清单。修复路径：补充密封件清单（实现层/切片切口/无）。"

    return True, "残差申报完整"


def intake_gate(issue: dict) -> IntakeResult:
    """
    受理闸主函数。
    """
    claim = issue.get('claim_statement', '')
    formalism = issue.get('formalism', '').lower()
    checker = issue.get('checker_proposal', '')

    # 0. 残差申报前置检查（R-seal）
    ok, reason = check_residue_declaration(issue)
    if not ok:
        return IntakeResult(verdict="REJECT", category="R-seal", reason=reason)

    # 1. 形式基础检查
    if not any(f in formalism for f in SUPPORTED_FORMALISMS):
        return IntakeResult(
            verdict="REJECT",
            category="R-formal",
            reason=f"不支持的形式基础：{formalism}。支持：{', '.join(SUPPORTED_FORMALISMS[:5])}...",
            details={"formalism": formalism}
        )

    # 2. 有限离散检查
    ok, reason = check_finite_discrete(claim)
    if not ok:
        return IntakeResult(verdict="REJECT", category="R-seal", reason=reason + "。修复路径：补离散化方案。")

    # 3. 可判定性检查
    ok, reason = check_decidability(claim, formalism)
    if not ok:
        if "未证猜想" in reason:
            return IntakeResult(verdict="REJECT", category="R-formal", reason=reason)
        elif "π₂" in reason:
            return IntakeResult(verdict="REJECT", category="R-formal", reason=reason)
        else:
            return IntakeResult(verdict="REJECT", category="R-formal", reason=reason)

    # 4. 资源可及检查
    ok, reason = check_resources(claim)
    if not ok:
        return IntakeResult(verdict="REJECT", category="R-formal", reason=reason)

    # 5. 金丝雀可植性检查
    ok, reason = check_canary_possible(claim)
    if not ok:
        return IntakeResult(verdict="REJECT", category="R-formal", reason=reason)

    # 6. 自然语言检查
    ok, reason = check_natural_language(claim)
    if not ok:
        return IntakeResult(verdict="REJECT", category="R-criterion", reason=reason)

    # 全部通过
    return IntakeResult(
        verdict="ACCEPT",
        details={
            "formalism": formalism,
            "checker_proposal": checker,
            "checks_passed": [
                "residue_declaration",
                "finite_discrete",
                "decidability",
                "resources",
                "canary_possible",
                "formal_statement"
            ]
        }
    )


def main():
    if len(sys.argv) < 2:
        print("Usage: python intake_gate.py <issue_json>")
        sys.exit(1)

    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        issue = json.load(f)

    result = intake_gate(issue)

    output = {
        "verdict": result.verdict,
        "category": result.category,
        "reason": result.reason,
        "details": result.details,
        "note": "模型内充分，非真值裁判" if result.verdict == "REJECT" else None
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))

    # 退出码：0=ACCEPT, 1=REJECT
    sys.exit(0 if result.verdict == "ACCEPT" else 1)


if __name__ == "__main__":
    main()
