from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any


JsonDict = dict[str, Any]


ENGINE_VERSION = "A1_structure_evidence_engine_v0.2"
A2_ELIGIBLE_ROLES = {"active_near_trigger", "active_retest", "relaunch"}
ACTIVE_POOL_NAMES = {"active_near_trigger_pool", "active_retest_pool"}


def enrich_structure_evidence_row(row: JsonDict) -> JsonDict:
    item = dict(row)
    event_date = _event_date(item)
    trigger_age_days = _age_days(item.get("as_of_date"), event_date)
    current_close = _current_close(item)
    key_level = _key_level(item)
    distance_pct = _distance_pct(item, current_close, key_level)
    sanity = _price_basis_sanity(item, current_close, key_level, distance_pct)
    score_breakdown = _score_breakdown(item, trigger_age_days, distance_pct, sanity)
    structure_role, model_role, extension_state = _structure_role(item, trigger_age_days, distance_pct, sanity)
    pool_name = _pool_name(structure_role)
    eligible, reason = _a2_eligible(item, structure_role, trigger_age_days, distance_pct, sanity, score_breakdown)

    item.update(
        {
            "a1_engine_version": ENGINE_VERSION,
            "event_date": event_date,
            "trigger_age_days": trigger_age_days,
            "key_level": _round(key_level),
            "current_close": _round(current_close),
            "current_distance_from_key_level_pct": _round(distance_pct),
            "extension_state": extension_state,
            "data_sanity_status": sanity["status"],
            "data_sanity_flags": sanity["flags"],
            "price_basis": sanity["price_basis"],
            "price_basis_sanity_gate": sanity,
            "structure_role": structure_role,
            "model_role": model_role,
            "a1_output_pool": pool_name,
            "active_scope_gate": {
                "pool": pool_name,
                "structure_role": structure_role,
                "trigger_age_days": trigger_age_days,
                "distance_from_key_level_pct": _round(distance_pct),
                "rule_version": ENGINE_VERSION,
            },
            "score_breakdown": score_breakdown,
            "original_score": row.get("score"),
            "score": score_breakdown["final_score"],
            "final_score": score_breakdown["final_score"],
            "a2_eligible": eligible,
            "a2_eligibility_reason": reason,
            "evidence_atoms": list(item.get("supporting_evidence") or []),
            "counter_evidence": list(item.get("opposing_evidence") or []) + list(item.get("invalid_evidence") or []),
        }
    )
    if not eligible:
        item["allowed_downstream_usage"] = ["A1_historical_structure_context", "chart_evidence_audit", "manual_review"]
    else:
        item["allowed_downstream_usage"] = ["A2_structure_resonance_candidate", "chart_evidence_audit", "ledger_validation"]
    item["forbidden_downstream_usage"] = _dedupe(
        list(item.get("forbidden_downstream_usage") or [])
        + [
            "stock_recommendation",
            "buy_signal",
            "sell_signal",
            "target_price",
            "return_promise",
            "confirmed_mainline_by_a1",
            "first_axis_trigger_by_a1",
        ]
    )
    if pool_name == "invalid_or_data_error_pool":
        item["formal_report_allowed"] = False
    return item


def build_a1_output_pools(detections: list[JsonDict], raw_hits: list[JsonDict], rejected: list[JsonDict]) -> JsonDict:
    rows = [row for row in detections if isinstance(row, dict)]
    pools: dict[str, list[JsonDict]] = {
        "active_near_trigger_pool": [],
        "active_retest_pool": [],
        "stage_watch_pool": [],
        "historical_record_pool": [],
        "invalid_or_data_error_pool": [],
    }
    for row in rows:
        pool_name = str(row.get("a1_output_pool") or "historical_record_pool")
        pools.setdefault(pool_name, []).append(row)
    a2_eligible = [row for row in rows if row.get("a2_eligible") is True]
    historical_context = [
        row
        for row in rows
        if row.get("a1_output_pool") in {"stage_watch_pool", "historical_record_pool"}
        and row.get("data_sanity_status") != "data_sanity_error"
    ]
    invalid = list(pools.get("invalid_or_data_error_pool", []))
    output_pool_counts = {key: len(value) for key, value in pools.items()}
    model_distribution = Counter(str(row.get("model_id") or "unknown") for row in rows)
    a2_model_distribution = Counter(str(row.get("model_id") or "unknown") for row in a2_eligible)
    return {
        "engine_version": ENGINE_VERSION,
        "a1_output_pools": pools,
        "output_pool_counts": output_pool_counts,
        "active_structure_evidence_pool": pools["active_near_trigger_pool"] + pools["active_retest_pool"],
        "a2_eligible_evidence_pool": a2_eligible,
        "historical_structure_context_pool": historical_context,
        "invalid_or_data_error_pool": invalid,
        "a2_eligible_count": len(a2_eligible),
        "historical_structure_context_count": len(historical_context),
        "invalid_or_data_error_count": len(invalid),
        "model_distribution": dict(model_distribution),
        "a2_eligible_model_distribution": dict(a2_model_distribution),
        "forbidden_claims": [
            "A1 不产生机会判断。",
            "A1 不产生主线判断。",
            "A1 不产生买点、卖点、目标价或收益承诺。",
            "历史结构不得污染今日判决。",
        ],
        "a2_gate_rule": {
            "structure_role": sorted(A2_ELIGIBLE_ROLES),
            "trigger_age_days_max": 30,
            "distance_from_key_level_pct_max": 25,
            "final_score_min": 65,
            "data_sanity_status": "pass",
        },
    }


def is_a2_eligible_structure(row: JsonDict) -> bool:
    if "a2_eligible" in row:
        return row.get("a2_eligible") is True
    return False


def _event_date(item: JsonDict) -> Any:
    model_id = item.get("model_id")
    if model_id == "sidu_chishui":
        return (
            item.get("sidu_relaunch_date")
            or item.get("sidu_event_date")
            or item.get("sidu_breakout_date")
            or item.get("trigger_date")
        )
    if model_id == "second_platform_breakout":
        return item.get("second_breakout_date") or item.get("retest_date") or item.get("first_breakout_date") or item.get("trigger_date")
    if model_id == "third_wave":
        return item.get("breakout_date") or item.get("wave1_high_date") or item.get("trigger_date")
    if model_id == "second_long_march":
        return item.get("breakout_date") or item.get("consolidation_end_date") or item.get("trigger_date")
    return item.get("trigger_date") or item.get("breakout_date")


def _age_days(as_of_date: Any, event_date: Any) -> int | None:
    try:
        as_of = datetime.strptime(str(as_of_date)[:10], "%Y-%m-%d").date()
        event = datetime.strptime(str(event_date)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    return max(0, (as_of - event).days)


def _current_close(item: JsonDict) -> float | None:
    return _num(item.get("sidu_current_close")) or _num(item.get("current_close")) or _num(item.get("last_close")) or _num(item.get("confirmed_close"))


def _key_level(item: JsonDict) -> float | None:
    model_id = item.get("model_id")
    if model_id == "sidu_chishui":
        return _num(item.get("sidu_breakout_line")) or _num(item.get("sidu_pressure_band_high")) or _num(item.get("breakout_level"))
    if model_id == "second_platform_breakout":
        return _num(item.get("platform_high")) or _num(item.get("breakout_level"))
    if model_id == "third_wave":
        return _num(item.get("wave1_high")) or _num(item.get("breakout_level"))
    if model_id == "second_long_march":
        return _num(item.get("breakout_level")) or _num(item.get("consolidation_high"))
    return _num(item.get("breakout_level")) or _num(item.get("platform_high")) or _num(item.get("wave1_high"))


def _distance_pct(item: JsonDict, current_close: float | None, key_level: float | None) -> float | None:
    sidu_distance = _num(item.get("sidu_current_distance_from_river_pct"))
    if item.get("model_id") == "sidu_chishui" and sidu_distance is not None:
        return sidu_distance
    if current_close is None or key_level is None or key_level <= 0:
        return None
    return (current_close - key_level) / key_level * 100


def _price_basis_sanity(
    item: JsonDict,
    current_close: float | None,
    key_level: float | None,
    distance_pct: float | None,
) -> JsonDict:
    flags: list[str] = []
    status = "pass"
    ratio = None
    if current_close is None or key_level is None or key_level <= 0:
        return {
            "status": "missing_key_level",
            "flags": ["current_close_or_key_level_missing"],
            "current_close": _round(current_close),
            "key_level": _round(key_level),
            "current_to_key_ratio": None,
            "price_basis": "qfq_required",
        }
    ratio = current_close / key_level
    if distance_pct is not None and abs(distance_pct) > 300:
        status = "data_sanity_error"
        flags.append("distance_from_key_level_pct_gt_300")
    elif ratio > 5 or ratio < 0.2:
        status = "price_basis_mismatch"
        flags.append("current_close_key_level_ratio_abnormal")
    raw_close = _num(item.get("raw_last_close"))
    qfq_close = _num(item.get("last_close"))
    if raw_close is not None and qfq_close is not None and qfq_close > 0:
        raw_qfq_ratio = raw_close / qfq_close
        if status == "pass" and (raw_qfq_ratio > 5 or raw_qfq_ratio < 0.2):
            flags.append("raw_qfq_ratio_large_adjustment")
    return {
        "status": status,
        "flags": flags,
        "current_close": _round(current_close),
        "key_level": _round(key_level),
        "current_to_key_ratio": _round(ratio),
        "distance_from_key_level_pct": _round(distance_pct),
        "price_basis": "qfq_required",
    }


def _score_breakdown(
    item: JsonDict,
    trigger_age_days: int | None,
    distance_pct: float | None,
    sanity: JsonDict,
) -> JsonDict:
    hard = int(item.get("hard_evidence_count") or 0)
    soft = int(item.get("soft_evidence_count") or 0)
    invalid = int(item.get("invalid_evidence_count") or 0)
    formation_score = min(30, hard * 5 + min(5, soft))
    freshness_score = _freshness_score(trigger_age_days)
    position_score = _position_score(distance_pct)
    volume_score = _volume_score(item)
    retest_score = _retest_score(item)
    risk_penalty = min(30, invalid * 8 + (10 if item.get("a1_status") == "risk_elevated" else 0))
    data_penalty = _data_penalty(sanity)
    raw = formation_score + freshness_score + position_score + volume_score + retest_score - risk_penalty - data_penalty
    final_score = max(0, min(100, int(round(raw))))
    caps = []
    if trigger_age_days is not None and trigger_age_days > 60:
        final_score = min(final_score, 65)
        caps.append("trigger_age_days_gt_60_cap_65")
    if trigger_age_days is not None and trigger_age_days > 120:
        final_score = min(final_score, 55)
        caps.append("trigger_age_days_gt_120_cap_55")
    if distance_pct is not None and abs(distance_pct) > 50:
        final_score = min(final_score, 60)
        caps.append("distance_gt_50_cap_60")
    if distance_pct is not None and abs(distance_pct) > 80:
        final_score = min(final_score, 45)
        caps.append("distance_gt_80_cap_45")
    if item.get("model_id") == "second_long_march" or item.get("a1_status") not in {"watch", "assist"}:
        final_score = min(final_score, 60)
        caps.append("observe_or_debug_cap_60")
    if sanity.get("status") == "data_sanity_error":
        final_score = 0
        caps.append("data_sanity_error_zero")
    return {
        "formation_score": formation_score,
        "freshness_score": freshness_score,
        "position_score": position_score,
        "volume_score": volume_score,
        "retest_score": retest_score,
        "risk_penalty": risk_penalty,
        "data_penalty": data_penalty,
        "caps_applied": caps,
        "final_score": final_score,
    }


def _structure_role(
    item: JsonDict,
    trigger_age_days: int | None,
    distance_pct: float | None,
    sanity: JsonDict,
) -> tuple[str, str, str]:
    model_role = _model_role(item, trigger_age_days, distance_pct, sanity)
    if sanity.get("status") in {"data_sanity_error", "price_basis_mismatch"}:
        return "invalid_or_data_error", model_role, "data_or_price_basis_error"
    if distance_pct is not None and abs(distance_pct) > 80:
        return "extended_or_late", model_role, "extended_or_late"
    if item.get("model_id") == "second_long_march" or item.get("a1_status") not in {"watch", "assist"}:
        if trigger_age_days is not None and trigger_age_days > 60:
            return "historical_record", model_role, "historical_record"
        return "stage_watch", model_role, "observe_or_debug_not_active"
    if trigger_age_days is None:
        return "stage_watch", model_role, "event_date_unavailable"
    if item.get("model_id") == "sidu_chishui" and model_role == "sidu_relaunch" and trigger_age_days <= 30 and _distance_ok(distance_pct, 25):
        return "relaunch", model_role, "near_relaunch"
    if item.get("model_id") == "third_wave" and model_role == "third_wave_launch" and trigger_age_days <= 10 and _distance_ok(distance_pct, 25):
        return "active_near_trigger", model_role, "near_launch"
    if trigger_age_days <= 10 and _distance_ok(distance_pct, 25):
        return "active_near_trigger", model_role, "near_trigger"
    if trigger_age_days <= 30 and _distance_ok(distance_pct, 20):
        return "active_retest", model_role, "near_retest"
    if trigger_age_days <= 60:
        return "stage_watch", model_role, "stage_watch"
    return "historical_record", model_role, "historical_record"


def _model_role(item: JsonDict, trigger_age_days: int | None, distance_pct: float | None, sanity: JsonDict) -> str:
    model_id = item.get("model_id")
    if sanity.get("status") in {"data_sanity_error", "price_basis_mismatch"}:
        return f"{model_id}_data_error"
    if model_id == "sidu_chishui":
        if str(item.get("sidu_near_validation_state") or "").startswith("record_only_below"):
            return "sidu_failed"
        if distance_pct is not None and abs(distance_pct) > 80:
            return "sidu_extended_late"
        if item.get("sidu_retest_relaunch") or item.get("sidu_relaunch_date"):
            return "sidu_relaunch"
        if str(item.get("sidu_near_validation_state") or "") in {"near_A_validation", "near_B_validation"}:
            return "sidu_near_retest"
        if item.get("sidu_mature_confirmation"):
            return "sidu_historical_confirmed"
        return "sidu_failed"
    if model_id == "second_platform_breakout":
        if item.get("second_breakout_date") and trigger_age_days is not None and trigger_age_days <= 5:
            return "second_platform_second_breakout"
        if item.get("retest_date") and trigger_age_days is not None and trigger_age_days <= 30:
            return "second_platform_retest_hold"
        if item.get("first_breakout_date"):
            return "second_platform_first_breakout"
        return "second_platform_base"
    if model_id == "second_long_march":
        return "second_long_march_observe_debug"
    if model_id == "third_wave":
        if trigger_age_days is not None and trigger_age_days <= 10 and _distance_ok(distance_pct, 25):
            return "third_wave_launch"
        if distance_pct is not None and abs(distance_pct) > 50:
            return "third_wave_late_risk"
        if trigger_age_days is not None and trigger_age_days <= 30:
            return "third_wave_acceleration"
        return "third_wave_prelaunch"
    return str(model_id or "unknown_model")


def _pool_name(structure_role: str) -> str:
    if structure_role == "active_near_trigger":
        return "active_near_trigger_pool"
    if structure_role in {"active_retest", "relaunch"}:
        return "active_retest_pool"
    if structure_role == "stage_watch":
        return "stage_watch_pool"
    if structure_role == "invalid_or_data_error":
        return "invalid_or_data_error_pool"
    return "historical_record_pool"


def _a2_eligible(
    item: JsonDict,
    structure_role: str,
    trigger_age_days: int | None,
    distance_pct: float | None,
    sanity: JsonDict,
    score_breakdown: JsonDict,
) -> tuple[bool, str]:
    if item.get("model_id") == "second_long_march":
        return False, "second_long_march_downgraded_to_observe_debug_until_redefined"
    if item.get("model_id") == "third_wave" and _model_role(item, trigger_age_days, distance_pct, sanity) != "third_wave_launch":
        return False, "third_wave_only_launch_role_can_enter_a2"
    if item.get("model_id") == "sidu_chishui" and _model_role(item, trigger_age_days, distance_pct, sanity) not in {"sidu_near_retest", "sidu_relaunch"}:
        return False, "sidu_only_near_retest_or_relaunch_can_enter_a2"
    if structure_role not in A2_ELIGIBLE_ROLES:
        return False, f"structure_role_not_a2_eligible:{structure_role}"
    if trigger_age_days is None or trigger_age_days > 30:
        return False, "trigger_age_days_gt_30_or_missing"
    if distance_pct is None or abs(distance_pct) > 25:
        return False, "distance_from_key_level_gt_25_or_missing"
    if score_breakdown.get("final_score", 0) < 65:
        return False, "final_score_below_65"
    if sanity.get("status") != "pass":
        return False, f"data_sanity_not_pass:{sanity.get('status')}"
    if item.get("a1_status") not in {"watch", "assist"}:
        return False, "not_watch_or_assist"
    return True, "passed_a1_to_a2_structure_evidence_gate_v0_2"


def _freshness_score(age: int | None) -> int:
    if age is None:
        return 0
    if age <= 10:
        return 20
    if age <= 30:
        return 14
    if age <= 60:
        return 8
    if age <= 120:
        return 4
    return 0


def _position_score(distance: float | None) -> int:
    if distance is None:
        return 0
    value = abs(distance)
    if value <= 12:
        return 20
    if value <= 20:
        return 16
    if value <= 25:
        return 12
    if value <= 50:
        return 8
    if value <= 80:
        return 4
    return 0


def _volume_score(item: JsonDict) -> int:
    ratio = _num(item.get("sidu_breakout_volume_ratio")) or _num(item.get("volume_ratio"))
    if ratio is None:
        return 0
    if ratio >= 1.5:
        return 10
    if ratio >= 1.2:
        return 8
    if ratio >= 1.0:
        return 5
    if ratio >= 0.8:
        return 2
    return 0


def _retest_score(item: JsonDict) -> int:
    if item.get("sidu_retest_relaunch") or item.get("sidu_relaunch_date"):
        return 10
    if item.get("retest_date") or item.get("sidu_retest_date"):
        return 8
    if item.get("walked_out_status") == "Retest Confirmed":
        return 8
    return 0


def _data_penalty(sanity: JsonDict) -> int:
    status = sanity.get("status")
    if status == "data_sanity_error":
        return 100
    if status == "price_basis_mismatch":
        return 30
    if status == "missing_key_level":
        return 20
    return 0


def _distance_ok(distance: float | None, limit: float) -> bool:
    return distance is not None and abs(distance) <= limit


def _num(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _round(value: Any, digits: int = 4) -> float | None:
    number = _num(value)
    if number is None:
        return None
    return round(number, digits)


def _dedupe(values: list[Any]) -> list[Any]:
    output = []
    seen = set()
    for value in values:
        marker = str(value)
        if marker in seen:
            continue
        seen.add(marker)
        output.append(value)
    return output
