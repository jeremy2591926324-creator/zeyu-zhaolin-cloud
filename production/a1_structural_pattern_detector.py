from __future__ import annotations

from typing import Any

import pandas as pd


JsonDict = dict[str, Any]


ALLOWED_USAGE = ["A_chain_observe", "9A_supporting_structure_evidence"]
FORBIDDEN_USAGE = [
    "buy_signal",
    "sell_signal",
    "decision_scan",
    "primary_threshold",
    "confirmed_trend",
    "target_price",
    "return_promise",
]


DEFAULT_CONFIG: JsonDict = {
    "platform": {
        "min_days": 25,
        "max_days": 70,
        "width_pct_max": 16,
        "width_pct_strict": 10,
        "breakout_close_buffer_pct": 1.0,
        "retest_tolerance_pct": 3.0,
    },
    "volume": {
        "breakout_ratio_min": 1.3,
        "mild_expansion_ratio_min": 1.1,
        "contraction_ratio_max": 0.9,
    },
    "sidu_chishui": {
        "canonical_version": "sidu_chishui_main_river_reference_active_mature_v2026_06_16",
        "deprecated_legacy_cluster_logic": True,
        "allow_legacy_sidu_detector": False,
        "output_only_main_river_layer": True,
        "min_history": 220,
        "min_daily_bars": 420,
        "min_weekly_bars": 60,
        "max_weekly_bars": 720,
        "pivot_radius": 2,
        "pressure_tolerance_pct": 5.0,
        "zone_gap_weeks": 5,
        "max_overshoot_pct": 120.0,
        "river_return_tolerance_pct": 8.0,
        "min_spacing_weeks": 6,
        "max_cluster_weeks": 520,
        "max_candidate_river_levels": 32,
        "reference_lookback_weeks": 420,
        "require_reference_zone": True,
        "min_reference_to_active_gap_weeks": 12,
        "min_reference_zone_weeks": 8,
        "min_reference_amplitude_pct": 28.0,
        "min_reference_high_vs_river_pct": 8.0,
        "min_structure_weeks": 26,
        "pre_base_lookback_weeks": 220,
        "min_post_reference_settlement_weeks": 24,
        "min_post_reference_base_depth_pct": 18.0,
        "min_base_to_first_attack_weeks": 8,
        "max_active_attack_zone_weeks": 52,
        "min_numbered_attack_overshoot_pct": -2.0,
        "min_major_early_attack_overshoot_pct": 12.0,
        "min_major_early_attack_count": 2,
        "max_final_attack_to_confirmation_weeks": 16,
        "min_first_impulse_score": 70.0,
        "min_attack_quality_score": 50.0,
        "require_base_before_first_attack": True,
        "min_structure_height_pct": 18.0,
        "min_structure_height_atr": 2.5,
        "min_crossing_amplitude_pct": 8.0,
        "min_crossing_amplitude_atr": 1.5,
        "min_large_crossing_count": 2,
        "large_crossing_amplitude_pct": 12.0,
        "min_pullback_depth_pct": 6.0,
        "breakout_buffer_pct": 1.0,
        "breakout_atr_min": 0.5,
        "breakout_volume_min": 1.1,
        "breakout_volume_max": 2.8,
        "require_mature_confirmation": True,
        "retest_tolerance_pct": 4.0,
        "relaunch_buffer_pct": 1.0,
        "relaunch_volume_min": 1.0,
        "max_retest_days": 160,
        "retest_relaunch_max_days": 160,
        "max_breakout_days_after_attack": 220,
        "require_outcome_confirmation_for_formal_a1": False,
        "outcome_min_days": 20,
        "outcome_window_days": 160,
        "outcome_gain_min_pct": 12.0,
        "outcome_hold_above_river_ratio_min": 0.55,
        "extension_from_B_max_pct": 18.0,
        "hold_days": 5,
        "hold_above_breakout_days": 5,
        "indicator_confirm_min": 2,
    },
    "second_long_march": {
        "min_daily_bars": 220,
        "min_weekly_bars": 60,
        "first_leg_gain_pct_min": 30,
        "first_leg_days_min": 60,
        "first_leg_weeks_min": 12,
        "rest_days_min": 40,
        "rest_weeks_min": 8,
        "rest_volume_ratio_max": 1.0,
        "trend_reclaim_min_hits": 3,
        "breakout_buffer_pct": 1.0,
        "volume_ratio_min": 1.2,
        "volume_ratio_max": 2.0,
        "rsi14_confirm_min": 55,
        "hold_above_breakout_days": 3,
    },
    "third_wave": {
        "wave1_gain_pct_min": 18,
        "retracement_min": 0.382,
        "retracement_max": 0.7,
        "breakout_buffer_pct": 0.5,
        "volume_ratio_min": 1.3,
    },
    "second_platform_breakout": {
        "first_breakout_required": True,
        "retest_required": True,
        "second_breakout_required": True,
        "volume_ratio_min": 1.3,
        "close_above_platform_buffer_pct": 0.5,
    },
    "output_policy": {
        "observe_hard_evidence_min": 3,
        "watch_hard_evidence_min": 4,
        "assist_hard_evidence_min": 3,
        "invalid_evidence_risk_min": 2,
        "raw_hit_hard_evidence_max": 2,
    },
}


class A1StructuralPatternDetector:
    def __init__(self, config: JsonDict | None = None):
        self.config = _normalize_config(config or {})

    def detect(
        self,
        *,
        qfq_bars: pd.DataFrame,
        raw_bars: pd.DataFrame,
        feature: JsonDict,
        as_of_date: str,
        run_id: str,
        sector_support: str = "unavailable",
        fund_support: str = "unavailable",
        ladder_support: str = "unavailable",
    ) -> JsonDict:
        patterns = [
            self._detect_sidu(feature, qfq_bars, raw_bars),
            self._detect_second_long_march(feature, qfq_bars, raw_bars),
            self._detect_third_wave(feature, qfq_bars, raw_bars),
            self._detect_second_platform_breakout(feature, qfq_bars, raw_bars),
        ]
        detections: list[JsonDict] = []
        raw_hits: list[JsonDict] = []
        observe_candidates: list[JsonDict] = []
        watch: list[JsonDict] = []
        assist: list[JsonDict] = []
        risk_elevated: list[JsonDict] = []
        rejected: list[JsonDict] = []
        tasks: list[JsonDict] = []
        for pattern in patterns:
            item = self._wrap(
                pattern,
                feature,
                as_of_date,
                run_id,
                sector_support=sector_support,
                fund_support=fund_support,
                ladder_support=ladder_support,
            )
            status = item["a1_status"]
            if status == "raw_hit":
                raw_hits.append(item)
            elif status == "rejected":
                rejected.append(item)
            elif status == "observe":
                observe_candidates.append(item)
                detections.append(item)
            elif status == "watch":
                watch.append(item)
                detections.append(item)
            elif status == "assist":
                assist.append(item)
                detections.append(item)
            elif status == "risk_elevated":
                risk_elevated.append(item)
                detections.append(item)
            else:
                detections.append(item)
            if status in {"watch", "assist"}:
                tasks.append(
                    {
                        "target_code": item["target_code"],
                        "target_name": item["target_name"],
                        "model_id": item["model_id"],
                        "model_name": item["model_name"],
                        "next_validation": item["next_validation"],
                        "failure_conditions": item["failure_conditions"],
                    }
                )
        return {
            "detections": detections,
            "raw_hits": raw_hits,
            "wide_layer": {
                "raw_hits": raw_hits,
                "observe_candidates": observe_candidates,
                "wide_layer_note": "内部召回池：仅用于留痕和复核，不进入默认工作台主视图。",
            },
            "strict_layer": {
                "watch": watch,
                "assist": assist,
                "risk_elevated": risk_elevated,
                "rejected": rejected,
                "strict_layer_note": "确认观察池：只表示结构验证优先级，仍不构成买卖建议。",
            },
            "rejected_patterns": rejected,
            "next_day_validation_tasks": tasks,
        }

    def detect_model(
        self,
        model_id: str,
        *,
        qfq_bars: pd.DataFrame,
        raw_bars: pd.DataFrame,
        feature: JsonDict,
        as_of_date: str,
        run_id: str,
        sector_support: str = "unavailable",
        fund_support: str = "unavailable",
        ladder_support: str = "unavailable",
    ) -> JsonDict:
        detectors = {
            "sidu_chishui": self._detect_sidu,
            "second_long_march": self._detect_second_long_march,
            "third_wave": self._detect_third_wave,
            "second_platform_breakout": self._detect_second_platform_breakout,
        }
        if model_id not in detectors:
            raise ValueError(f"unsupported A1 model_id: {model_id}")
        pattern = detectors[model_id](feature, qfq_bars, raw_bars)
        return self._wrap(
            pattern,
            feature,
            as_of_date,
            run_id,
            sector_support=sector_support,
            fund_support=fund_support,
            ladder_support=ladder_support,
        )

    def _detect_sidu(self, feature: JsonDict, qfq_bars: pd.DataFrame | None = None, raw_bars: pd.DataFrame | None = None) -> JsonDict:
        analysis = _analyze_sidu_chishui(qfq_bars, feature, self.config["sidu_chishui"])
        feature.update(analysis.get("feature_updates", {}))
        hard = analysis.get("hard", [])
        soft = analysis.get("soft", [])
        invalid = analysis.get("invalid", [])
        missing_required = _base_missing(feature) + analysis.get("missing_required", [])
        missing_optional = analysis.get("missing_optional", [])

        pattern = self._classify_pattern(
            "sidu_chishui",
            "四渡赤水 / 主河岸层成型",
            hard,
            soft,
            invalid,
            missing_required,
            missing_optional,
            subjective_cap=True,
        )
        if self.config["sidu_chishui"].get("require_mature_confirmation", True) and not feature.get("sidu_mature_confirmation"):
            legacy_disabled = feature.get("sidu_structure_status") == "deprecated_legacy_blocked"
            pattern.update(
                {
                    "stage": "failed",
                    "confidence": "low",
                    "a1_status": "rejected",
                    "wide_layer_status": "not_emitted",
                    "strict_layer_status": "rejected",
                    "false_positive_type": "legacy_sidu_disabled" if legacy_disabled else "unmature_sidu_structure",
                    "stage_reason": (
                        "四渡赤水当前只认主河岸层：旧战场参照区不计数，弱触线不计数，"
                        "必须在右侧主河岸区域级试探后完成突破站稳或回踩又起。"
                        if legacy_disabled
                        else "四渡赤水只保留成型结构：必须在第三/第四次后完成突破站稳，或回踩河岸线后再起；当前只有结构相似，不进入候选。"
                    ),
                    "reject_reason": (
                        "四渡赤水只允许主河岸层口径：未满足右侧区域级试探后的成型确认。"
                        if legacy_disabled
                        else "未满足 sidu_mature_confirmation：第三/第四次后没有完成突破站稳或回踩又起。"
                    ),
                }
            )
            if "sidu_mature_breakout_or_retest_relaunch" not in pattern["missing_required_features"]:
                pattern["missing_required_features"] = _dedupe(pattern["missing_required_features"] + ["sidu_mature_breakout_or_retest_relaunch"])
                pattern["missing_fields"] = sorted(set(pattern["missing_fields"] + ["sidu_mature_breakout_or_retest_relaunch"]))
            pattern["opposing_evidence"] = _dedupe(
                pattern.get("invalid_evidence", [])
                + (
                    ["未满足主河岸层成型口径：不输出四渡赤水候选。"]
                    if legacy_disabled
                    else ["未成型：第三/第四次后未完成突破站稳或回踩又起，不输出四渡赤水候选。"]
                )
            )
            pattern["upgrade_requirements"] = [
                "按主河岸层口径重新接入：旧战场/紫色参照区只作背景，不参与计数。",
                "右侧主河岸线区域级三/四次有效试探后，必须突破站稳或回踩又起。",
                "弱触线、过渡噪音、小级别支撑线不得作为第3/第4渡。",
            ]
        return pattern

    def _detect_second_long_march(self, feature: JsonDict, qfq_bars: pd.DataFrame | None = None, raw_bars: pd.DataFrame | None = None) -> JsonDict:
        analysis = _analyze_second_long_march(qfq_bars, feature, self.config["second_long_march"])
        feature.update(analysis.get("feature_updates", {}))
        hard = analysis.get("hard", [])
        soft = analysis.get("soft", [])
        invalid = analysis.get("invalid", [])
        missing_required = _base_missing(feature) + analysis.get("missing_required", [])
        missing_optional = analysis.get("missing_optional", [])
        return self._classify_pattern("second_long_march", "二次长征 / 趋势中断后的二次启程确认", hard, soft, invalid, missing_required, missing_optional)

    def _detect_third_wave(self, feature: JsonDict, qfq_bars: pd.DataFrame | None = None, raw_bars: pd.DataFrame | None = None) -> JsonDict:
        cfg = self.config["third_wave"]
        hard: list[str] = []
        soft: list[str] = []
        invalid: list[str] = []
        missing_required = _base_missing(feature)
        missing_optional: list[str] = []
        gain = _num(feature.get("wave1_gain_pct"))
        retracement = _num(feature.get("wave2_retracement_ratio"))
        wave1_low = _num(feature.get("wave1_low"))
        wave2_low = _num(feature.get("wave2_low"))
        wave1_high = _num(feature.get("wave1_high"))
        close = _num(feature.get("last_close"))
        volume_ratio = _num(feature.get("volume_ratio"))

        if gain is not None and gain >= float(cfg["wave1_gain_pct_min"]):
            hard.append(
                f"第一浪启动段：{feature.get('wave1_start_date')} low={_fmt(wave1_low)} 至 {feature.get('wave1_high_date')} high={_fmt(wave1_high)}，wave1_gain_pct={gain:.2f}%"
            )
        else:
            missing_required.append("third_wave_wave1_gain")

        if retracement is not None and float(cfg["retracement_min"]) <= retracement <= float(cfg["retracement_max"]):
            hard.append(f"第二浪回撤比例：wave2_retracement_ratio={retracement:.3f}，区间={cfg['retracement_min']}~{cfg['retracement_max']}")
        else:
            missing_required.append("third_wave_retracement_ratio")

        if wave1_low is not None and wave2_low is not None and wave2_low > wave1_low:
            hard.append(f"第二浪未破第一浪起点：wave2_low={_fmt(wave2_low)} > wave1_low={_fmt(wave1_low)}")
        elif wave1_low is not None and wave2_low is not None:
            invalid.append(f"第二浪跌破第一浪起点：wave2_low={_fmt(wave2_low)} <= wave1_low={_fmt(wave1_low)}")
        else:
            missing_required.append("third_wave_wave2_low")

        breakout_level = wave1_high * (1 + float(cfg["breakout_buffer_pct"]) / 100) if wave1_high is not None else None
        if close is not None and breakout_level is not None and close >= breakout_level:
            hard.append(f"突破第一浪高点：last_close={_fmt(close)} >= wave1_high*buffer={_fmt(breakout_level)}")
        else:
            missing_required.append("third_wave_break_wave1_high")

        if volume_ratio is not None and volume_ratio >= float(cfg["volume_ratio_min"]):
            hard.append(f"突破量能：volume_ratio={volume_ratio:.2f}，阈值>={cfg['volume_ratio_min']}")
        else:
            missing_required.append("third_wave_breakout_volume")

        if feature.get("ma_alignment") == "bullish":
            hard.append(f"均线顺排：ma_alignment=bullish，ma10={_fmt(feature.get('ma10'))}，ma20={_fmt(feature.get('ma20'))}，ma60={_fmt(feature.get('ma60'))}")
        elif feature.get("ma_alignment") == "mixed":
            soft.append(f"均线混合：ma_alignment=mixed，不能作为硬证据")
        else:
            invalid.append(f"均线偏弱：ma_alignment={feature.get('ma_alignment')}，ma20={_fmt(feature.get('ma20'))}，ma60={_fmt(feature.get('ma60'))}")

        return self._classify_pattern("third_wave", "大三浪", hard, soft, invalid, missing_required, missing_optional, subjective_cap=True)

    def _detect_second_platform_breakout(self, feature: JsonDict, qfq_bars: pd.DataFrame | None = None, raw_bars: pd.DataFrame | None = None) -> JsonDict:
        cfg = self.config["second_platform_breakout"]
        hard: list[str] = []
        soft: list[str] = []
        invalid: list[str] = []
        missing_required = _base_missing(feature)
        missing_optional: list[str] = []
        platform_cfg = self.config["platform"]
        width = _num(feature.get("platform_width_pct"))
        days = int(feature.get("platform_days") or 0)
        high = _num(feature.get("platform_high"))
        close = _num(feature.get("last_close"))
        volume_ratio = _num(feature.get("volume_ratio"))

        if width is not None and high and width <= float(platform_cfg["width_pct_max"]) and days >= int(platform_cfg["min_days"]):
            hard.append(
                f"平台基座：{feature.get('platform_start_date')}~{feature.get('platform_end_date')}，days={days}，platform_high={_fmt(high)}，platform_width_pct={width:.2f}%"
            )
        else:
            missing_required.append("second_platform_base")

        if feature.get("first_breakout_date"):
            hard.append(
                f"首次突破：first_breakout_date={feature.get('first_breakout_date')}，first_breakout_close={_fmt(feature.get('first_breakout_close'))}，first_breakout_volume_ratio={_fmt(feature.get('first_breakout_volume_ratio'))}"
            )
        elif cfg.get("first_breakout_required", True):
            missing_required.append("second_platform_first_breakout")

        if feature.get("retest_date"):
            hard.append(f"突破后回踩：retest_date={feature.get('retest_date')}，retest_low={_fmt(feature.get('retest_low'))}")
        elif cfg.get("retest_required", True):
            missing_required.append("second_platform_retest")

        if feature.get("second_breakout_date"):
            hard.append(f"二次突破：second_breakout_date={feature.get('second_breakout_date')}，second_breakout_close={_fmt(feature.get('second_breakout_close'))}")
        elif cfg.get("second_breakout_required", True):
            missing_required.append("second_platform_second_breakout")

        breakout_level = high * (1 + float(cfg["close_above_platform_buffer_pct"]) / 100) if high is not None else None
        if close is not None and breakout_level is not None and close >= breakout_level:
            hard.append(f"当前收盘仍在平台上沿上方：last_close={_fmt(close)} >= platform_high*buffer={_fmt(breakout_level)}")
        else:
            missing_required.append("second_platform_current_close_above_level")

        if volume_ratio is not None and volume_ratio >= float(cfg["volume_ratio_min"]):
            hard.append(f"二次突破量能：volume_ratio={volume_ratio:.2f}，阈值>={cfg['volume_ratio_min']}")
        else:
            missing_required.append("second_platform_breakout_volume")

        if int(feature.get("fake_breakout_count") or 0) >= 2:
            invalid.append(f"假突破过多：fake_breakout_count={feature.get('fake_breakout_count')}，二次突破需更严格验证")
        if feature.get("ma_alignment") in {"mixed", "bullish"}:
            soft.append(f"均线未构成硬反证：ma_alignment={feature.get('ma_alignment')}，ma20={_fmt(feature.get('ma20'))}，ma60={_fmt(feature.get('ma60'))}")

        return self._classify_pattern("second_platform_breakout", "二次平台突破 / 确认突破", hard, soft, invalid, missing_required, missing_optional)

    def _classify_pattern(
        self,
        model_id: str,
        model_name: str,
        hard: list[str],
        soft: list[str],
        invalid: list[str],
        missing_required: list[str],
        missing_optional: list[str],
        subjective_cap: bool = False,
    ) -> JsonDict:
        hard = _dedupe(hard)
        soft = _dedupe(soft)
        invalid = _dedupe(invalid)
        missing_required = _dedupe(missing_required)
        missing_optional = _dedupe(missing_optional)
        hard_count = len(hard)
        soft_count = len(soft)
        invalid_count = len(invalid)
        policy = self.config["output_policy"]
        score = max(0, min(100, hard_count * 18 + soft_count * 4 - invalid_count * 15 - len(missing_required) * 6))

        if hard_count == 0:
            status = "rejected"
            stage = "failed"
        elif hard_count <= int(policy["raw_hit_hard_evidence_max"]):
            status = "raw_hit"
            stage = "early"
        elif invalid_count >= int(policy["invalid_evidence_risk_min"]):
            status = "risk_elevated"
            stage = "forming"
        elif missing_required:
            status = "observe"
            stage = "forming"
        elif hard_count >= int(policy["watch_hard_evidence_min"]) and invalid_count == 0:
            status = "watch"
            stage = "strict_watch"
        elif hard_count >= int(policy["assist_hard_evidence_min"]):
            status = "assist"
            stage = "strict_assist"
        else:
            status = "raw_hit"
            stage = "early"

        if status in {"rejected", "raw_hit"}:
            confidence = "low"
        elif status == "watch" and hard_count >= 5 and not subjective_cap:
            confidence = "high"
        else:
            confidence = "medium"
        if subjective_cap and confidence == "high":
            confidence = "medium"

        return {
            "model_id": model_id,
            "model_name": model_name,
            "stage": stage,
            "confidence": confidence,
            "score": score,
            "hard_evidence": hard,
            "soft_evidence": soft,
            "invalid_evidence": invalid,
            "opposing_evidence": invalid or _default_opposing(status, missing_required),
            "missing_fields": sorted(set(missing_required + missing_optional)),
            "missing_required_features": missing_required,
            "missing_optional_features": missing_optional,
            "a1_status": status,
            "wide_layer_status": "raw_hit" if status == "raw_hit" else "observe" if status == "observe" else "passed_to_strict",
            "strict_layer_status": status if status in {"watch", "assist", "risk_elevated", "rejected"} else "not_ready",
            "false_positive_type": _false_positive_type(status, hard_count, invalid_count, missing_required),
            "stage_reason": _stage_reason(status, stage, hard_count, soft_count, invalid_count, missing_required),
            "upgrade_requirements": _upgrade_requirements(model_id, missing_required, missing_optional, status),
            "reject_reason": _reject_reason(status, hard_count, invalid_count, missing_required),
        }

    def _wrap(
        self,
        pattern: JsonDict,
        feature: JsonDict,
        as_of_date: str,
        run_id: str,
        *,
        sector_support: str,
        fund_support: str,
        ladder_support: str,
    ) -> JsonDict:
        status = pattern["a1_status"]
        wrapped = {
            "as_of_date": as_of_date,
            "run_id": run_id,
            "target_type": "stock",
            "target_code": feature.get("code"),
            "target_name": feature.get("name") or "",
            "model_id": pattern["model_id"],
            "model_name": pattern["model_name"],
            "rejected_model": pattern["model_name"] if status == "rejected" else None,
            "stage": pattern["stage"],
            "confidence": pattern["confidence"],
            "score": pattern["score"],
            "hard_evidence_count": len(pattern["hard_evidence"]),
            "soft_evidence_count": len(pattern["soft_evidence"]),
            "invalid_evidence_count": len(pattern.get("invalid_evidence") or []),
            "supporting_evidence": pattern["hard_evidence"] + pattern["soft_evidence"],
            "opposing_evidence": pattern["opposing_evidence"],
            "invalid_evidence": pattern.get("invalid_evidence", []),
            "missing_fields": pattern["missing_fields"],
            "missing_required_features": pattern.get("missing_required_features", []),
            "missing_optional_features": pattern.get("missing_optional_features", []),
            "failure_conditions": _failure_conditions(pattern["model_id"]),
            "next_validation": _next_validation(pattern["model_id"], status),
            "sector_support": sector_support,
            "fund_support": fund_support,
            "ladder_support": ladder_support,
            "a1_status": status,
            "wide_layer_status": pattern.get("wide_layer_status"),
            "strict_layer_status": pattern.get("strict_layer_status"),
            "specific_entry_point": _specific_entry_point(pattern["model_id"]),
            "volume_price_confirmation": _volume_price_confirmation(pattern, feature),
            "fund_confirmation": "unavailable：A1 独立烟测不读取方向资金；正式主链可由 capital_flow/sector_flow 补充。",
            "sector_confirmation": "unavailable：A1 独立烟测不读取板块强度；正式主链可由 sector_ladder/lifecycle 补充。",
            "narrative_confirmation": "auxiliary_only：A1 不用新闻/研报直接确认结构。",
            "main_force_hint": _main_force_hint(pattern, feature),
            "risk_counter_evidence": pattern.get("invalid_evidence", []) + pattern.get("missing_required_features", [])[:5],
            "exit_condition": _exit_condition(pattern["model_id"]),
            "replay_plan": _replay_plan(pattern["model_id"], status),
            "false_positive_type": pattern.get("false_positive_type"),
            "stage_reason": pattern.get("stage_reason"),
            "upgrade_requirements": pattern.get("upgrade_requirements", []),
            "reject_reason": pattern.get("reject_reason"),
            "analysis_window_rows": int(feature.get("analysis_window_rows") or 0),
            "raw_analysis_window_rows": int(feature.get("raw_analysis_window_rows") or 0),
            "daily_window": int(feature.get("daily_window") or 0),
            "model_read_window": int(feature.get("model_read_window") or feature.get("analysis_window_rows") or 0),
            "model_effective_window_rows": int(feature.get("model_effective_window_rows") or feature.get("analysis_window_rows") or 0),
            "model_read_window_met": bool(feature.get("model_read_window_met")),
            "model_daily_window_met": bool(feature.get("model_daily_window_met")),
            "model_history_depth_status": feature.get("model_history_depth_status"),
            "weekly_window": int(feature.get("weekly_window") or 0),
            "weekly_window_rows": int(feature.get("weekly_window_rows") or 0),
            "allowed_downstream_usage": ALLOWED_USAGE,
            "forbidden_downstream_usage": FORBIDDEN_USAGE,
        }
        if pattern.get("model_id") == "sidu_chishui":
            wrapped.update({key: value for key, value in feature.items() if str(key).startswith("sidu_")})
        return wrapped


def _normalize_config(config: JsonDict) -> JsonDict:
    merged = _deep_merge(DEFAULT_CONFIG, config)
    thresholds = config.get("thresholds") if isinstance(config.get("thresholds"), dict) else {}
    if thresholds:
        merged["platform"]["width_pct_max"] = thresholds.get("platform_width_pct_max", merged["platform"]["width_pct_max"])
        merged["platform"]["width_pct_strict"] = thresholds.get("platform_width_pct_strict", merged["platform"]["width_pct_strict"])
        merged["platform"]["breakout_close_buffer_pct"] = thresholds.get("breakout_close_buffer_pct", merged["platform"]["breakout_close_buffer_pct"])
        merged["volume"]["breakout_ratio_min"] = thresholds.get("volume_ratio_breakout_min", merged["volume"]["breakout_ratio_min"])
        merged["sidu_chishui"]["pressure_tolerance_pct"] = thresholds.get("sidu_pressure_tolerance_pct", merged["sidu_chishui"]["pressure_tolerance_pct"])
        merged["second_long_march"]["first_leg_gain_pct_min"] = thresholds.get(
            "second_long_march_first_leg_gain_min",
            merged["second_long_march"].get("first_leg_gain_pct_min", 30),
        )
        merged["third_wave"]["wave1_gain_pct_min"] = thresholds.get("third_wave_first_leg_gain_min", merged["third_wave"]["wave1_gain_pct_min"])
        merged["third_wave"]["retracement_min"] = thresholds.get("retracement_min", merged["third_wave"]["retracement_min"])
        merged["third_wave"]["retracement_max"] = thresholds.get("retracement_max", merged["third_wave"]["retracement_max"])
    return merged


def _analyze_sidu_chishui(qfq_bars: pd.DataFrame | None, feature: JsonDict, cfg: JsonDict) -> JsonDict:
    work = _clean_model_bars(qfq_bars)
    updates: JsonDict = {
        "sidu_model_version": cfg.get("canonical_version", "sidu_chishui_main_river_reference_active_mature_v2026_06_16"),
        "sidu_structure_status": "main_river_detector_pending",
        "sidu_mature_confirmation": False,
        "sidu_mature_confirmation_type": "unavailable",
        "sidu_output_scope": "main_river_layer_only",
    }
    return _analyze_sidu_main_river_mature(work, feature, cfg, updates)


def _analyze_sidu_main_river_mature(work: pd.DataFrame, feature: JsonDict, cfg: JsonDict, updates: JsonDict) -> JsonDict:
    hard: list[str] = []
    soft: list[str] = []
    invalid: list[str] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []
    updates.update(
        {
            "sidu_structure_status": "main_river_scan_pending",
            "sidu_mature_confirmation": False,
            "sidu_mature_confirmation_type": "unavailable",
            "sidu_output_scope": "main_river_layer_only",
            "sidu_deprecated_legacy_blocked": True,
        }
    )
    min_daily = int(cfg.get("min_daily_bars", cfg.get("min_history", 420)))
    if work.empty or len(work) < min_daily:
        updates["sidu_structure_status"] = "insufficient_daily_history"
        missing_required.append("sidu_min_daily_bars")
        return {
            "hard": hard,
            "soft": soft,
            "invalid": invalid,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "feature_updates": updates,
        }

    try:
        from scripts.backtest_a1_sidu_chishui_mature import detect_mature_sidu_events
    except Exception as exc:  # pragma: no cover - protects daily runner from optional calibration import failures.
        updates["sidu_structure_status"] = "main_river_detector_unavailable"
        missing_required.append("sidu_latest_main_river_detector_required")
        invalid.append(f"主河岸层四渡检测器不可用：{type(exc).__name__}。旧版检测已废止，不回退旧口径。")
        return {
            "hard": hard,
            "soft": soft,
            "invalid": invalid,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "feature_updates": updates,
        }

    daily = work.copy()
    daily["trade_date"] = pd.to_datetime(daily["trade_date"], errors="coerce")
    daily = daily.dropna(subset=["trade_date"]).sort_values("trade_date").reset_index(drop=True)
    code = str(feature.get("code") or "")
    name = str(feature.get("name") or "")
    params = {
        "min_daily_bars": min_daily,
        "max_weekly_bars": int(cfg.get("max_weekly_bars", 720)),
        "pivot_radius": int(cfg.get("pivot_radius", 2)),
        "pressure_tolerance_pct": float(cfg.get("pressure_tolerance_pct", 5.0)),
        "zone_gap_weeks": int(cfg.get("zone_gap_weeks", 5)),
        "max_overshoot_pct": float(cfg.get("max_overshoot_pct", 120.0)),
        "river_return_tolerance_pct": float(cfg.get("river_return_tolerance_pct", 8.0)),
        "min_spacing_weeks": int(cfg.get("min_spacing_weeks", 6)),
        "max_cluster_weeks": int(cfg.get("max_cluster_weeks", 520)),
        "max_candidate_river_levels": int(cfg.get("max_candidate_river_levels", 32)),
        "reference_lookback_weeks": int(cfg.get("reference_lookback_weeks", 420)),
        "require_reference_zone": bool(cfg.get("require_reference_zone", True)),
        "min_reference_to_active_gap_weeks": int(cfg.get("min_reference_to_active_gap_weeks", 12)),
        "min_reference_zone_weeks": int(cfg.get("min_reference_zone_weeks", 8)),
        "min_reference_amplitude_pct": float(cfg.get("min_reference_amplitude_pct", 28.0)),
        "min_reference_high_vs_river_pct": float(cfg.get("min_reference_high_vs_river_pct", 8.0)),
        "min_structure_weeks": int(cfg.get("min_structure_weeks", 26)),
        "pre_base_lookback_weeks": int(cfg.get("pre_base_lookback_weeks", 220)),
        "min_post_reference_settlement_weeks": int(cfg.get("min_post_reference_settlement_weeks", 24)),
        "min_post_reference_base_depth_pct": float(cfg.get("min_post_reference_base_depth_pct", 18.0)),
        "min_base_to_first_attack_weeks": int(cfg.get("min_base_to_first_attack_weeks", 8)),
        "max_active_attack_zone_weeks": int(cfg.get("max_active_attack_zone_weeks", 52)),
        "min_numbered_attack_overshoot_pct": float(cfg.get("min_numbered_attack_overshoot_pct", -2.0)),
        "min_major_early_attack_overshoot_pct": float(cfg.get("min_major_early_attack_overshoot_pct", 12.0)),
        "min_major_early_attack_count": int(cfg.get("min_major_early_attack_count", 2)),
        "max_final_attack_to_confirmation_weeks": int(cfg.get("max_final_attack_to_confirmation_weeks", 16)),
        "min_first_impulse_score": float(cfg.get("min_first_impulse_score", 55.0)),
        "min_attack_quality_score": float(cfg.get("min_attack_quality_score", 18.0)),
        "require_base_before_first_attack": bool(cfg.get("require_base_before_first_attack", True)),
        "min_structure_height_pct": float(cfg.get("min_structure_height_pct", 18.0)),
        "min_pullback_depth_pct": float(cfg.get("min_pullback_depth_pct", 6.0)),
        "breakout_buffer_pct": float(cfg.get("breakout_buffer_pct", 1.0)),
        "hold_days": int(cfg.get("hold_days", cfg.get("hold_above_breakout_days", 5))),
        "retest_tolerance_pct": float(cfg.get("retest_tolerance_pct", 4.0)),
        "relaunch_buffer_pct": float(cfg.get("relaunch_buffer_pct", 1.0)),
        "max_retest_days": int(cfg.get("max_retest_days", cfg.get("retest_relaunch_max_days", 160))),
        "max_breakout_days_after_attack": int(cfg.get("max_breakout_days_after_attack", 0)),
        "require_outcome_confirmation": bool(cfg.get("require_outcome_confirmation_for_formal_a1", False)),
        "outcome_min_days": int(cfg.get("outcome_min_days", 20)),
        "outcome_window_days": int(cfg.get("outcome_window_days", 160)),
        "outcome_gain_min_pct": float(cfg.get("outcome_gain_min_pct", 12.0)),
        "outcome_hold_above_river_ratio_min": float(cfg.get("outcome_hold_above_river_ratio_min", 0.55)),
        "max_events_per_code": 1,
    }
    try:
        events = detect_mature_sidu_events(code, name, daily, **params)
    except Exception as exc:  # pragma: no cover - keep A1 robust if a sample has malformed bars.
        updates["sidu_structure_status"] = "main_river_detector_error"
        missing_required.append("sidu_main_river_detector_success")
        invalid.append(f"主河岸层四渡检测异常：{type(exc).__name__}。旧版检测已废止，不回退旧口径。")
        return {
            "hard": hard,
            "soft": soft,
            "invalid": invalid,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "feature_updates": updates,
        }
    if not events:
        updates["sidu_structure_status"] = "no_main_river_mature_event"
        missing_required.append("sidu_main_river_mature_event")
        invalid.append(
            "未找到成型主河岸层：必须有旧战场/参照区作背景，右侧主河岸区域级三/四次有效试探，"
            "且第三/第四次后完成突破站稳或回踩又起。弱触线、过渡噪音和旧参照区均不计数。"
        )
        return {
            "hard": hard,
            "soft": soft,
            "invalid": invalid,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "feature_updates": updates,
        }

    event = events[0]
    event_type = str(getattr(event, "event_type", "unknown"))
    attack_dates = list(getattr(event, "attack_dates", []) or [])
    attack_highs = list(getattr(event, "attack_highs", []) or [])
    attack_zone_ranges = list(getattr(event, "attack_zone_ranges", []) or [])
    attack_quality_scores = list(getattr(event, "attack_quality_scores", []) or [])
    pullback_dates = list(getattr(event, "pullback_dates", []) or [])
    pullback_lows = list(getattr(event, "pullback_lows", []) or [])
    pullback_depths = list(getattr(event, "pullback_depths_pct", []) or [])
    transition_noise = list(getattr(event, "transition_noise_replaced_ranges", []) or [])
    updates.update(
        {
            "sidu_structure_status": f"mature_{event_type}",
            "sidu_mature_confirmation": True,
            "sidu_mature_confirmation_type": event_type,
            "sidu_event_date": getattr(event, "event_date", None),
            "sidu_event_score": _round(getattr(event, "score", None)),
            "sidu_macro_priority_score": _round(getattr(event, "macro_priority_score", None)),
            "sidu_layer_role": getattr(event, "layer_role", "main_river_layer"),
            "sidu_view_scope": getattr(event, "view_scope", "reference_then_active_crossing_view"),
            "sidu_reference_zone_range": getattr(event, "reference_zone_range", None),
            "sidu_reference_zone_high": _round(getattr(event, "reference_zone_high", None)),
            "sidu_reference_zone_low": _round(getattr(event, "reference_zone_low", None)),
            "sidu_reference_zone_weeks": getattr(event, "reference_zone_weeks", 0),
            "sidu_reference_zone_amplitude_pct": _round(getattr(event, "reference_zone_amplitude_pct", None)),
            "sidu_reference_high_vs_river_pct": _round(getattr(event, "reference_high_vs_river_pct", None)),
            "sidu_reference_to_active_gap_weeks": getattr(event, "reference_to_active_gap_weeks", None),
            "sidu_active_zone_range": getattr(event, "active_zone_range", None),
            "sidu_post_reference_settlement_range": getattr(event, "post_reference_settlement_range", None),
            "sidu_post_reference_settlement_weeks": getattr(event, "post_reference_settlement_weeks", None),
            "sidu_post_reference_base_depth_pct": _round(getattr(event, "post_reference_base_depth_pct", None)),
            "sidu_breakout_line": _round(getattr(event, "river_line", None)),
            "sidu_pressure_band_low": _round(getattr(event, "pressure_band_low", None)),
            "sidu_pressure_band_high": _round(getattr(event, "pressure_band_high", None)),
            "sidu_pressure_band_width_pct": _round(getattr(event, "pressure_width_pct", None)),
            "sidu_pressure_attack_count": getattr(event, "attack_count", None),
            "sidu_pressure_high_dates": attack_dates,
            "sidu_pressure_highs": [_round(value) for value in attack_highs],
            "sidu_attack_zone_ranges": attack_zone_ranges,
            "sidu_attack_zone_weeks": list(getattr(event, "attack_zone_weeks", []) or []),
            "sidu_attack_quality_scores": [_round(value) for value in attack_quality_scores],
            "sidu_attack_overshoot_pct": [_round(value) for value in list(getattr(event, "attack_overshoot_pct", []) or [])],
            "sidu_first_impulse_score": _round(getattr(event, "first_impulse_score", None)),
            "sidu_first_impulse_volume_ratio": _round(getattr(event, "first_impulse_volume_ratio", None)),
            "sidu_first_impulse_lift_pct": _round(getattr(event, "first_impulse_lift_pct", None)),
            "sidu_first_impulse_prior_below_ratio": _round(getattr(event, "first_impulse_prior_below_ratio", None)),
            "sidu_pullback_low_dates": pullback_dates,
            "sidu_pullback_lows": [_round(value) for value in pullback_lows],
            "sidu_pullback_depths_pct": [_round(value) for value in pullback_depths],
            "sidu_base_low": _round(getattr(event, "base_low", None)),
            "sidu_base_low_date": getattr(event, "base_low_date", None),
            "sidu_base_before_first_attack": getattr(event, "base_before_first_attack", None),
            "sidu_base_to_first_attack_weeks": getattr(event, "base_to_first_attack_weeks", None),
            "sidu_structure_height_pct": _round(getattr(event, "structure_height_pct", None)),
            "sidu_structure_weeks": getattr(event, "structure_weeks", None),
            "sidu_breakout_date": getattr(event, "breakout_date", None),
            "sidu_breakout_close": _round(getattr(event, "breakout_close", None)),
            "sidu_breakout_volume_ratio": _round(getattr(event, "breakout_volume_ratio", None)),
            "sidu_retest_relaunch": event_type == "retest_relaunch",
            "sidu_retest_date": getattr(event, "retest_date", None),
            "sidu_retest_low": _round(getattr(event, "retest_low", None)),
            "sidu_relaunch_date": getattr(event, "relaunch_date", None),
            "sidu_relaunch_close": _round(getattr(event, "relaunch_close", None)),
            "sidu_relaunch_volume_ratio": _round(getattr(event, "relaunch_volume_ratio", None)),
            "sidu_confirmation_zone_used_as_final_attack": bool(getattr(event, "confirmation_zone_used_as_final_attack", False)),
            "sidu_transition_noise_replaced_ranges": transition_noise,
            "sidu_final_attack_to_confirmation_weeks": getattr(event, "final_attack_to_confirmation_weeks", None),
            "sidu_outcome_status": getattr(event, "outcome_status", None),
            "sidu_outcome_days_observed": getattr(event, "outcome_days_observed", None),
            "sidu_outcome_max_gain_from_river_pct": _round(getattr(event, "outcome_max_gain_from_river_pct", None)),
            "sidu_outcome_hold_above_river_ratio": _round(getattr(event, "outcome_hold_above_river_ratio", None)),
        }
    )
    current_close = _num(daily.iloc[-1].get("close")) if not daily.empty else None
    river_line = _num(updates.get("sidu_breakout_line"))
    confirmation_close = _num(updates.get("sidu_relaunch_close")) or _num(updates.get("sidu_breakout_close")) or river_line
    event_date = pd.to_datetime(updates.get("sidu_event_date"), errors="coerce")
    if pd.isna(event_date):
        days_since_event = None
    else:
        days_since_event = int((daily["trade_date"] > event_date).sum())
    distance_from_river = _pct_gap(current_close, river_line)
    extension_from_confirmation = _pct_gap(current_close, confirmation_close)
    updates.update(
        {
            "sidu_current_close": _round(current_close),
            "sidu_days_since_confirmation": days_since_event,
            "sidu_current_distance_from_river_pct": _round(distance_from_river),
            "sidu_extension_from_confirmation_pct": _round(extension_from_confirmation),
            "sidu_near_validation_state": _sidu_near_validation_state(
                current_close=current_close,
                river_line=river_line,
                days_since_event=days_since_event,
                distance_from_river_pct=distance_from_river,
                extension_from_confirmation_pct=extension_from_confirmation,
            ),
        }
    )

    hard.append(
        "主河岸层成型："
        f"event_date={updates['sidu_event_date']}，type={event_type}，river_line={_fmt(updates['sidu_breakout_line'])}，"
        f"attack_count={updates['sidu_pressure_attack_count']}，score={_fmt(updates['sidu_event_score'])}"
    )
    hard.append(
        "旧战场只作参照不计数："
        f"reference_zone={updates['sidu_reference_zone_range']}，weeks={updates['sidu_reference_zone_weeks']}，"
        f"amplitude_pct={_fmt(updates['sidu_reference_zone_amplitude_pct'])}，"
        f"reference_high_vs_river_pct={_fmt(updates['sidu_reference_high_vs_river_pct'])}"
    )
    hard.append(
        "右侧主河岸计数区："
        f"active_zone={updates['sidu_active_zone_range']}，attack_dates={attack_dates}，"
        f"attack_zones={attack_zone_ranges}"
    )
    hard.append(
        "第1渡具备动能："
        f"first_impulse_score={_fmt(updates['sidu_first_impulse_score'])}，"
        f"volume_ratio={_fmt(updates['sidu_first_impulse_volume_ratio'])}，"
        f"lift_pct={_fmt(updates['sidu_first_impulse_lift_pct'])}，"
        f"prior_below_ratio={_fmt(updates['sidu_first_impulse_prior_below_ratio'])}"
    )
    hard.append(
        "洗盘不死："
        f"pullback_lows={updates['sidu_pullback_lows']}，pullback_depths_pct={updates['sidu_pullback_depths_pct']}，"
        f"base_low={_fmt(updates['sidu_base_low'])}({updates['sidu_base_low_date']})，"
        f"post_reference_base_depth_pct={_fmt(updates['sidu_post_reference_base_depth_pct'])}"
    )
    hard.append(
        "第三/第四次后确认："
        f"breakout_date={updates['sidu_breakout_date']}，breakout_close={_fmt(updates['sidu_breakout_close'])}，"
        f"breakout_volume_ratio={_fmt(updates['sidu_breakout_volume_ratio'])}，"
        f"retest={updates['sidu_retest_date']}@{_fmt(updates['sidu_retest_low'])}，"
        f"relaunch={updates['sidu_relaunch_date']}@{_fmt(updates['sidu_relaunch_close'])}"
    )
    if updates["sidu_confirmation_zone_used_as_final_attack"]:
        hard.append(
            "确认区接管最后一渡："
            f"final_attack_to_confirmation_weeks={updates['sidu_final_attack_to_confirmation_weeks']}，"
            f"transition_noise_replaced_ranges={transition_noise}"
        )
    if updates.get("sidu_outcome_status") == "passed":
        soft.append(
            "历史走出结果已兑现："
            f"days_observed={updates['sidu_outcome_days_observed']}，"
            f"max_gain_from_river_pct={_fmt(updates['sidu_outcome_max_gain_from_river_pct'])}，"
            f"hold_above_river_ratio={_fmt(updates['sidu_outcome_hold_above_river_ratio'])}"
        )
    else:
        soft.append(
            "当前只确认主河岸结构成型；后验结果仍按后续阶段复盘，不把它写成交易结论。"
        )
    if updates.get("sidu_days_since_confirmation") is not None:
        soft.append(
            "近端复核状态："
            f"days_since_confirmation={updates.get('sidu_days_since_confirmation')}，"
            f"distance_from_river_pct={_fmt(updates.get('sidu_current_distance_from_river_pct'))}，"
            f"extension_from_confirmation_pct={_fmt(updates.get('sidu_extension_from_confirmation_pct'))}，"
            f"state={updates.get('sidu_near_validation_state')}"
        )
    return {
        "hard": hard,
        "soft": soft,
        "invalid": invalid,
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "feature_updates": updates,
    }


def _sidu_near_validation_state(
    *,
    current_close: float | None,
    river_line: float | None,
    days_since_event: int | None,
    distance_from_river_pct: float | None,
    extension_from_confirmation_pct: float | None,
) -> str:
    if current_close is None or river_line is None or river_line <= 0:
        return "near_validation_unavailable"
    if current_close < river_line:
        return "record_only_below_main_river"
    if days_since_event is None:
        return "near_validation_date_unavailable"
    if days_since_event > 20:
        return "record_only_historical_confirmed"
    distance = distance_from_river_pct if distance_from_river_pct is not None else 999.0
    extension = extension_from_confirmation_pct if extension_from_confirmation_pct is not None else 999.0
    if distance <= 12 and extension <= 12:
        return "near_A_validation"
    if distance <= 18 and extension <= 15:
        return "near_B_validation"
    return "record_only_recent_but_extended"


def _analyze_second_long_march(qfq_bars: pd.DataFrame | None, feature: JsonDict, cfg: JsonDict) -> JsonDict:
    work = _clean_model_bars(qfq_bars)
    hard: list[str] = []
    soft: list[str] = []
    invalid: list[str] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []
    updates: JsonDict = {"second_long_march_model_version": "2026-06-trend-restart"}
    min_daily = int(cfg.get("min_daily_bars", 220))
    min_weekly = int(cfg.get("min_weekly_bars", 60))
    if work.empty or len(work) < min_daily:
        missing_required.append("second_long_march_min_daily_bars")
        return {"hard": hard, "soft": soft, "invalid": invalid, "missing_required": missing_required, "missing_optional": missing_optional, "feature_updates": updates}
    weekly = _to_weekly_model(work)
    if len(weekly) < min_weekly:
        missing_required.append("second_long_march_min_weekly_bars")
        return {"hard": hard, "soft": soft, "invalid": invalid, "missing_required": missing_required, "missing_optional": missing_optional, "feature_updates": updates}
    weekly = weekly.tail(int(feature.get("weekly_window") or 120) or 120).reset_index(drop=True)
    first = _find_first_leg_for_second_long_march(weekly, cfg)
    if not first:
        missing_required.append("second_long_march_valid_first_leg")
        return {"hard": hard, "soft": soft, "invalid": invalid, "missing_required": missing_required, "missing_optional": missing_optional, "feature_updates": updates}
    l0_idx = first["l0_idx"]
    h1_idx = first["h1_idx"]
    l0 = first["l0"]
    h1 = first["h1"]
    gain = first["gain_pct"]
    hard.append(f"第一段趋势成立：L0={_fmt(l0)}({weekly.loc[l0_idx, 'trade_date']}) → H1={_fmt(h1)}({weekly.loc[h1_idx, 'trade_date']})，gain_pct={gain:.2f}%，duration_weeks={h1_idx - l0_idx}")

    rest = weekly.iloc[h1_idx + 1 :]
    if len(rest) < int(cfg.get("rest_weeks_min", 8)):
        missing_required.append("second_long_march_rest_zone_8w")
        updates.update(_second_long_march_updates(weekly, work, first, None, None))
        return {"hard": hard, "soft": soft, "invalid": invalid, "missing_required": missing_required, "missing_optional": missing_optional, "feature_updates": updates}
    rest_low_idx = int(rest["low"].idxmin())
    rest_low = _num(weekly.loc[rest_low_idx, "low"])
    rest_high = _num(rest["high"].max())
    rest_volume_ratio = _ratio(_num(rest["volume"].mean()), _num(weekly.iloc[l0_idx : h1_idx + 1]["volume"].mean()))
    if rest_low is not None and rest_low > l0:
        hard.append(f"中途休整未破趋势根部：C_low={_fmt(rest_low)}({weekly.loc[rest_low_idx, 'trade_date']}) > L0={_fmt(l0)}")
    else:
        invalid.append(f"趋势根部被破坏：C_low={_fmt(rest_low)} <= L0={_fmt(l0)}")
    if rest_volume_ratio is not None and rest_volume_ratio <= float(cfg.get("rest_volume_ratio_max", 1.0)):
        hard.append(f"休整量能收缩：rest_volume_ratio={rest_volume_ratio:.2f}，阈值<={cfg.get('rest_volume_ratio_max', 1.0)}")
    else:
        missing_required.append("second_long_march_rest_volume_contraction")

    back_half = rest.iloc[len(rest) // 2 :]
    l2_idx = int(back_half["low"].idxmin()) if not back_half.empty else rest_low_idx
    l2 = _num(weekly.loc[l2_idx, "low"])
    updates.update(_second_long_march_updates(weekly, work, first, rest_high, l2_idx))
    hard.append(f"二次启程低点：L2={_fmt(l2)}({weekly.loc[l2_idx, 'trade_date']})，位于休整后半段")

    trend_hits = _trend_reclaim_hits(feature)
    updates["second_long_march_trend_reclaim_hits"] = trend_hits
    if len(trend_hits) >= int(cfg.get("trend_reclaim_min_hits", 3)):
        hard.append(f"二次站回趋势轨道：hits={len(trend_hits)}，{','.join(trend_hits)}")
    else:
        missing_required.append("second_long_march_trend_track_reclaim")
        if trend_hits:
            soft.append(f"趋势轨道部分修复：hits={len(trend_hits)}，{','.join(trend_hits)}")

    weekly_pressure = max([value for value in [_num(feature.get("w_ma20")), _num(feature.get("w_ma30"))] if value is not None] or [0])
    breakout_line = max([value for value in [rest_high, weekly_pressure] if value is not None and value > 0] or [0])
    updates["second_long_march_breakout_line_components"] = {
        "rest_zone_upper": _round(rest_high),
        "weekly_ma_pressure": _round(weekly_pressure) if weekly_pressure else None,
        "chip_upper_pressure": None,
        "chip_source": "unavailable",
    }
    updates["breakout_level"] = _round(breakout_line)
    close = _num(feature.get("last_close"))
    breakout_required = breakout_line * (1 + float(cfg.get("breakout_buffer_pct", 1.0)) / 100) if breakout_line else None
    if close is not None and breakout_required and close >= breakout_required:
        hard.append(f"突破休整压制：last_close={_fmt(close)} >= B={_fmt(breakout_line)} * buffer，B_components={updates['second_long_march_breakout_line_components']}")
    else:
        missing_required.append("second_long_march_breakout_B")

    volume_ratio = _num(feature.get("volume_ratio"))
    if volume_ratio is not None and float(cfg.get("volume_ratio_min", 1.2)) <= volume_ratio <= float(cfg.get("volume_ratio_max", 2.0)):
        hard.append(f"突破量能温和放大：volume_ratio={volume_ratio:.2f}，区间={cfg.get('volume_ratio_min', 1.2)}~{cfg.get('volume_ratio_max', 2.0)}")
    elif volume_ratio is not None and volume_ratio > float(cfg.get("volume_ratio_max", 2.0)):
        invalid.append(f"单日量能过热：volume_ratio={volume_ratio:.2f}，超过上限={cfg.get('volume_ratio_max', 2.0)}")
    else:
        missing_required.append("second_long_march_breakout_volume")

    hold = _recent_hold_above_level(work, breakout_line, int(cfg.get("hold_above_breakout_days", 3)))
    updates["second_long_march_hold_above_B"] = hold
    if hold:
        hard.append(f"突破后站稳：最近 {cfg.get('hold_above_breakout_days', 3)} 个交易日收盘未跌回 B={_fmt(breakout_line)}")
    else:
        missing_required.append("second_long_march_hold_above_B")

    indicator_hits = _daily_indicator_hits(feature, rsi_floor=float(cfg.get("rsi14_confirm_min", 55)))
    if len(indicator_hits) >= 2:
        hard.append("二次启程指标确认：" + "，".join(indicator_hits))
    else:
        missing_required.append("second_long_march_indicator_confirmation")
        if indicator_hits:
            soft.append("指标部分配合：" + "，".join(indicator_hits))
    if feature.get("weekly_context_status") == "fail":
        invalid.append("周线压力未释放：weekly_context_status=fail")
    elif feature.get("weekly_context_status") in {"pass", "strong", "neutral"}:
        soft.append(f"周线未构成硬反压：weekly_context_status={feature.get('weekly_context_status')}")
    return {"hard": hard, "soft": soft, "invalid": invalid, "missing_required": missing_required, "missing_optional": missing_optional, "feature_updates": updates}


def _base_missing(feature: JsonDict) -> list[str]:
    missing = list(feature.get("missing_fields") or [])
    if feature.get("last_close") is None:
        missing.append("last_close")
    if feature.get("volume_ratio") is None:
        missing.append("volume_ratio")
    return missing


def _next_validation(model_id: str, status: str) -> list[str]:
    if status == "rejected":
        return ["当前为 rejected，不进入验证任务；若后续补齐必需特征再重新识别。"]
    if status == "raw_hit":
        return ["当前仅内部相似留痕：只保留在 debug/raw_hits，不进入正式验证任务。"]
    if status == "observe":
        return ["当前仅为内部观察样本：只说明存在局部结构相似，需补齐确认观察条件后才进入重点跟踪/辅助候选。"]
    common = [
        "观察下一交易日/阶段收盘是否仍站在关键结构位上方。",
        "观察量能是否继续高于二十日均量，而不是单日放量后快速衰减。",
        "观察若冲高回落，是否能在三日内回收关键区间。",
    ]
    model_extra = {
        "sidu_chishui": ["只验证成型后的延续：继续收在主河岸线/允许带上方，或回踩主河岸线不破后再起；跌回主河岸线下方则不再视作四渡成型。"],
        "second_long_march": ["观察突破休整压制 B 后是否能持续站在 B 上方，并完成趋势轨道的二次承接。"],
        "third_wave": ["观察突破第一浪高点后是否有量价扩张和回踩不破。"],
        "second_platform_breakout": ["观察二次站上平台后是否连续收在关键位上方。"],
    }
    return common + model_extra.get(model_id, [])


def _failure_conditions(model_id: str) -> list[str]:
    if model_id == "sidu_chishui":
        return [
            "跌回主河岸线/允许带下方且三日内无法收回。",
            "跌破最后一段回踩确认区或主动承接区，说明第三/第四次后的再起失效。",
            "突破后量能衰竭或放量过热转为长上影，说明主河岸冲关失败。",
            "MACD/RSI/均线动能转弱，第三/第四次后的承接消失。",
        ]
    common = [
        "有效跌破关键平台或前高支撑且三日内无法收回。",
        "放量后无法继续上攻并转为连续走弱。",
        "结构证据只剩单日波动，缺少量能、平台或波段配合。",
    ]
    extra = {
        "sidu_chishui": ["突破后跌回主河岸线/允许带下方且无法收回。", "跌破最后一段回踩确认区或主动承接区，主河岸层失效。"],
        "second_long_march": ["跌回休整压制 B 下方且三日内无法收回，或重新跌破 L2，二次启程失败。"],
        "third_wave": ["跌破第一浪起点，或突破前高后快速跌回。"],
        "second_platform_breakout": ["二次突破无量，或重新跌回平台下沿。"],
    }
    return common + extra.get(model_id, [])


def _stage_reason(status: str, stage: str, hard_count: int, soft_count: int, invalid_count: int, missing_required: list[str]) -> str:
    if status == "watch":
        return f"重点跟踪：硬证据 {hard_count} 条、软证据 {soft_count} 条，必需特征已齐，进入阶段验证。"
    if status == "assist":
        return f"辅助候选：硬证据 {hard_count} 条，具备确认点雏形，但仍需外部资金/板块或后续承接补强。"
    if status == "risk_elevated":
        return f"硬证据 {hard_count} 条，但 invalid_evidence={invalid_count}，只能风险抬升观察。"
    if status == "raw_hit":
        return f"仅有 {hard_count} 条相似硬证据，只做内部留痕，不进入正式识别结果。"
    if status == "rejected":
        return f"拒绝硬套模型：hard={hard_count}，missing_required={len(missing_required)}，stage={stage}。"
    return f"内部观察样本：硬证据 {hard_count} 条，但仍缺 {len(missing_required)} 个确认观察必需特征。"


def _upgrade_requirements(model_id: str, missing_required: list[str], missing_optional: list[str], status: str) -> list[str]:
    if status == "watch":
        return ["已进入验证任务，下一步看 next_validation 是否兑现。"]
    if status == "assist":
        return ["需要补板块强度、方向资金或下一阶段承接，才能从 assist 提升为 watch。"]
    if status == "raw_hit":
        return ["内部相似留痕不进入正式识别；需补足至少 3 条硬证据且必需特征齐全。"]
    base = {
        "sidu_chishui": ["补出长周期底盘/回落根据地、同一河岸线三/四次有效试探、洗盘不死，并在第三/第四次后完成突破站稳或回踩又起；未成型不进入候选。"],
        "second_long_march": ["补出第一段趋势、中途休整缩量、L2 二次启程低点、趋势轨道收复、突破 B 后站稳与量能确认。"],
        "third_wave": ["补出第一浪、第二浪回撤、突破第一浪高点和突破量能。"],
        "second_platform_breakout": ["补出首次突破、回踩、二次突破和量能确认。"],
    }
    gaps = [f"补齐必需缺口：{item}" for item in missing_required[:6]]
    optional = [f"补齐辅助缺口：{item}" for item in missing_optional[:3]]
    return base.get(model_id, []) + gaps + optional


def _reject_reason(status: str, hard_count: int, invalid_count: int, missing_required: list[str]) -> str | None:
    if status != "rejected":
        return None
    if hard_count == 0:
        return "没有形成模型必需的硬结构证据。"
    if missing_required:
        return f"必需特征缺失，拒绝正式命中：{','.join(missing_required[:8])}。"
    if invalid_count >= 2:
        return f"反证过多：invalid_evidence_count={invalid_count}。"
    return "硬证据不足，避免把普通震荡包装成四结构模型。"


def _false_positive_type(status: str, hard_count: int, invalid_count: int, missing_required: list[str]) -> str:
    if status == "raw_hit":
        return "raw_similarity_only"
    if status != "rejected":
        return "not_applicable"
    if hard_count == 0:
        return "no_structural_similarity"
    if missing_required:
        return "missing_required_features"
    if invalid_count >= 2:
        return "opposing_structure"
    return "insufficient_hard_evidence"


def _specific_entry_point(model_id: str) -> str:
    mapping = {
        "sidu_chishui": "长周期底盘/回落根据地中，同一河岸线三/四次试探且洗盘不死，第三/第四次后完成突破站稳或回踩又起的成型点。",
        "second_long_march": "第一段趋势后中途休整，L2 二次启程，重新站回趋势轨道，并突破休整压制 B 后站稳/回踩确认。",
        "third_wave": "1 浪完成、2 浪缩量回踩不破，随后放量突破 2 浪/1 浪高点。",
        "second_platform_breakout": "首次突破后回踩平台，缩量企稳，再次放量突破并站稳平台上沿。",
    }
    return mapping.get(model_id, "结构确认点未定义。")


def _volume_price_confirmation(pattern: JsonDict, feature: JsonDict) -> str:
    volume = _num(feature.get("volume_ratio"))
    sidu_volume = _num(feature.get("sidu_breakout_volume_ratio"))
    close = _num(feature.get("last_close"))
    platform_high = _num(feature.get("platform_high"))
    wave1_high = _num(feature.get("wave1_high"))
    sidu_breakout = _num(feature.get("sidu_breakout_line"))
    refs = [
        f"last_close={_fmt(close)}",
        f"volume_ratio={_fmt(volume)}",
    ]
    if pattern.get("model_id") == "sidu_chishui":
        refs.append(f"sidu_breakout_line={_fmt(sidu_breakout)}")
        refs.append(f"sidu_breakout_volume_ratio={_fmt(sidu_volume)}")
    else:
        if platform_high is not None:
            refs.append(f"platform_high={_fmt(platform_high)}")
        if wave1_high is not None:
            refs.append(f"wave1_high={_fmt(wave1_high)}")
    if pattern.get("a1_status") in {"watch", "assist"}:
        return "partly_confirmed：" + "，".join(refs)
    return "not_confirmed：" + "，".join(refs)


def _main_force_hint(pattern: JsonDict, feature: JsonDict) -> str:
    status = pattern.get("a1_status")
    if pattern.get("model_id") == "sidu_chishui":
        pressure = f"{_fmt(feature.get('sidu_pressure_band_low'))}~{_fmt(feature.get('sidu_pressure_band_high'))}"
        lows = feature.get("sidu_pullback_lows") or []
        if status in {"watch", "assist"}:
            return f"结构层面显示同一主河岸线反复被区域级试探，且第三/第四次后已完成突破站稳或回踩又起；主河岸允许带={pressure}，洗盘回落={lows}，确认方式={feature.get('sidu_mature_confirmation_type')}。"
        if status == "observe":
            return f"四渡赤水已禁止输出未成型观察样本；若出现该状态，说明检测流程需复核。主河岸允许带={pressure}，洗盘回落={lows}。"
        return "未满足第三/第四次后突破站稳或回踩又起，不推演四渡赤水成型。"
    fake = int(feature.get("fake_breakout_count") or 0) + int(feature.get("fake_breakdown_count") or 0)
    recover = int(feature.get("recover_count") or 0)
    if status in {"watch", "assist"}:
        return f"结构层面显示资金可能在关键位反复测试后选择方向；fake_breaks={fake}，recover={recover}。"
    if status == "observe":
        return f"只看到局部结构相似，尚不能推演主力确认；fake_breaks={fake}，recover={recover}。"
    return "没有足够结构事实推演主力意图。"


def _exit_condition(model_id: str) -> list[str]:
    mapping = {
        "sidu_chishui": ["跌回主河岸线/允许带下方并三日内无法收回。", "跌破最后一段回踩确认区或主动承接区，主河岸层失效。"],
        "second_long_march": ["跌回休整压制 B 下方且三日内无法收回。", "重新跌破 L2 或趋势轨道修复失败，二次启程失效。"],
        "third_wave": ["跌破 2 浪低点或第一浪起点。", "突破高点后快速跌回且量能放大。"],
        "second_platform_breakout": ["二次突破后重新跌回平台下沿。", "回踩平台失败且无法再站回上沿。"],
    }
    return mapping.get(model_id, ["结构关键位失效。"])


def _replay_plan(model_id: str, status: str) -> list[str]:
    base = [
        "记录下一交易日是否满足收盘位置、量能、回踩和风险反证。",
        "若进入 watch/assist，后续按 T+1/T+3 复盘是否兑现。",
    ]
    if status in {"raw_hit", "observe"}:
        return ["先作为内部相似留痕，不评价确认观察点。"] + base
    if status == "risk_elevated":
        return ["优先复盘反证是否扩大，风险未解除前不升级。"] + base
    return base


def _default_opposing(status: str, missing_required: list[str]) -> list[str]:
    if status in {"rejected", "raw_hit"} and missing_required:
        return [f"缺少必需特征：{','.join(missing_required[:6])}"]
    return ["暂无强反证，但仍需次日/阶段验证。"]


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(str(item) for item in items if item))


def _deep_merge(base: JsonDict, override: JsonDict) -> JsonDict:
    result: JsonDict = {
        key: _deep_merge(value, {}) if isinstance(value, dict) else value
        for key, value in base.items()
    }
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _num(value: Any) -> float | None:
    try:
        if pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _pct_gap(value: Any, base: Any) -> float | None:
    value = _num(value)
    base = _num(base)
    if value is None or base is None or base == 0:
        return None
    return (value - base) / base * 100


def _fmt(value: Any) -> str:
    number = _num(value)
    if number is None:
        return "NA"
    return f"{number:.4g}"


def _indexed_values(prefix: str, values: list[Any], dates: list[Any]) -> str:
    parts = []
    for idx, value in enumerate(values[:4], start=1):
        date = dates[idx - 1] if idx - 1 < len(dates) else None
        suffix = f"({date})" if date else ""
        parts.append(f"{prefix}{idx}={_fmt(value)}{suffix}")
    return "，".join(parts)


def _clean_model_bars(bars: pd.DataFrame | None) -> pd.DataFrame:
    if bars is None or bars.empty:
        return pd.DataFrame()
    work = bars.copy()
    work["trade_date"] = pd.to_datetime(work["trade_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    work = work.dropna(subset=["trade_date"]).sort_values("trade_date").reset_index(drop=True)
    for col in ["open", "high", "low", "close", "volume", "amount", "pct_chg", "turnover"]:
        if col not in work.columns:
            work[col] = None
        work[col] = pd.to_numeric(work[col], errors="coerce")
    return work.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)


def _to_weekly_model(daily_bars: pd.DataFrame) -> pd.DataFrame:
    if daily_bars is None or daily_bars.empty:
        return pd.DataFrame()
    bars = daily_bars.copy()
    bars["trade_date_dt"] = pd.to_datetime(bars["trade_date"], errors="coerce")
    bars = bars.dropna(subset=["trade_date_dt"]).sort_values("trade_date_dt").set_index("trade_date_dt")
    grouped = bars.resample("W-FRI")
    weekly = pd.DataFrame(
        {
            "trade_date": grouped["trade_date"].last(),
            "open": grouped["open"].first(),
            "high": grouped["high"].max(),
            "low": grouped["low"].min(),
            "close": grouped["close"].last(),
            "volume": grouped["volume"].sum(),
            "amount": grouped["amount"].sum(),
        }
    ).dropna(subset=["open", "high", "low", "close"])
    return weekly.reset_index(drop=True)


def _atr_model(bars: pd.DataFrame, window: int) -> pd.Series:
    if bars is None or bars.empty or len(bars) <= window:
        return pd.Series(dtype=float)
    high = pd.to_numeric(bars["high"], errors="coerce")
    low = pd.to_numeric(bars["low"], errors="coerce")
    close = pd.to_numeric(bars["close"], errors="coerce")
    prev_close = close.shift(1)
    true_range = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    return true_range.rolling(window).mean().round(4)


def _last_series(series: pd.Series) -> float | None:
    if series is None:
        return None
    clean = series.dropna()
    if clean.empty:
        return None
    return _num(clean.iloc[-1])


def _pivot_indices_model(work: pd.DataFrame, col: str, *, start: int = 0, radius: int = 2, kind: str = "high") -> list[int]:
    if work is None or work.empty or col not in work.columns:
        return []
    values = pd.to_numeric(work[col], errors="coerce")
    result: list[int] = []
    for idx in range(max(start, radius), len(work) - radius):
        value = values.iloc[idx]
        if pd.isna(value):
            continue
        around = pd.concat([values.iloc[idx - radius : idx], values.iloc[idx + 1 : idx + radius + 1]]).dropna()
        if around.empty:
            continue
        if kind == "low" and value <= around.min():
            result.append(idx)
        elif kind != "low" and value >= around.max():
            result.append(idx)
    return result


def _round(value: Any, digits: int = 4) -> float | None:
    number = _num(value)
    return round(number, digits) if number is not None else None


def _ratio(value: Any, base: Any) -> float | None:
    value_num = _num(value)
    base_num = _num(base)
    if value_num is None or base_num is None or base_num == 0:
        return None
    return round(value_num / base_num, 4)


def _row_volume_ratio(work: pd.DataFrame, idx: int, window: int = 20) -> float | None:
    if work is None or work.empty or idx < 0 or idx >= len(work):
        return None
    base = work.iloc[max(0, idx - window) : idx]["volume"].mean()
    return _ratio(work.iloc[idx].get("volume"), base)


def _upper_shadow_ratio(row: pd.Series) -> float:
    high = _num(row.get("high"))
    close = _num(row.get("close"))
    open_ = _num(row.get("open"))
    low = _num(row.get("low"))
    if high is None or close is None or open_ is None or low is None or high <= low:
        return 1.0
    body_top = max(open_, close)
    return round(max(0.0, high - body_top) / (high - low), 4)


def _holds_above_level(work: pd.DataFrame, breakout_idx: int, level: float, days: int) -> bool:
    if level <= 0:
        return False
    rows = work.iloc[breakout_idx : breakout_idx + max(1, days)]
    if len(rows) < days:
        return False
    return bool((rows["close"] >= level * 0.995).all())


def _find_sidu_retest_relaunch(work: pd.DataFrame, breakout_idx: int, level: float, cfg: JsonDict) -> JsonDict | None:
    if work is None or work.empty or level <= 0 or breakout_idx < 0 or breakout_idx >= len(work) - 1:
        return None
    tolerance = float(cfg.get("retest_tolerance_pct", 4.0)) / 100
    relaunch_buffer = float(cfg.get("relaunch_buffer_pct", 1.0)) / 100
    relaunch_volume_min = float(cfg.get("relaunch_volume_min", 1.0))
    max_days = int(cfg.get("retest_relaunch_max_days", 160))
    end_idx = min(len(work), breakout_idx + 1 + max(5, max_days))
    rows = work.iloc[breakout_idx + 1 : end_idx]
    if rows.empty:
        return None
    retest_idx: int | None = None
    retest_low: float | None = None
    lower_bound = level * (1 - tolerance)
    upper_bound = level * (1 + tolerance)
    for idx, row in rows.iterrows():
        low = _num(row.get("low"))
        close = _num(row.get("close"))
        if low is None or close is None:
            continue
        if low <= upper_bound and close >= lower_bound:
            retest_idx = int(idx)
            retest_low = low
            break
        if close < lower_bound:
            # A clean break back below the river line is a failed crossing, not a retest.
            return None
    if retest_idx is None:
        return None
    relaunch_required = level * (1 + relaunch_buffer)
    relaunch_rows = work.loc[retest_idx + 1 : end_idx - 1] if retest_idx + 1 < end_idx else work.iloc[0:0]
    for idx, row in relaunch_rows.iterrows():
        close = _num(row.get("close"))
        if close is None:
            continue
        previous_close = _num(work.loc[idx - 1, "close"]) if idx - 1 in work.index else None
        volume_ratio = _row_volume_ratio(work, int(idx))
        rising = previous_close is None or close >= previous_close
        volume_ok = volume_ratio is None or volume_ratio >= relaunch_volume_min
        if close >= relaunch_required and rising and volume_ok:
            return {
                "retest_date": str(work.loc[retest_idx, "trade_date"]),
                "retest_low": retest_low,
                "relaunch_date": str(row.get("trade_date")),
                "relaunch_close": close,
                "relaunch_volume_ratio": volume_ratio,
            }
    return None


def _recent_hold_above_level(work: pd.DataFrame, level: float, days: int) -> bool:
    if work is None or work.empty or not level or level <= 0:
        return False
    rows = work.tail(max(1, days))
    if len(rows) < days:
        return False
    return bool((rows["close"] >= level * 0.995).all())


def _daily_indicator_hits(feature: JsonDict, *, rsi_floor: float) -> list[str]:
    hits: list[str] = []
    macd_cross = str(feature.get("macd_cross_state") or "")
    macd_hist = str(feature.get("macd_hist_trend") or "")
    macd_zero = str(feature.get("macd_zero_axis_state") or "")
    if macd_cross in {"golden_cross", "dif_above_dea"} and macd_hist in {"expanding", "mixed"}:
        hits.append(f"MACD={macd_cross}/{macd_hist}/{macd_zero}")
    rsi14 = _num(feature.get("rsi14")) or _num(feature.get("rsi12")) or _num(feature.get("rsi6"))
    if rsi14 is not None and rsi_floor <= rsi14 < 85:
        hits.append(f"RSI14={rsi14:.2f}")
    ma_support = str(feature.get("ma_support_state") or "")
    ma_slope = str(feature.get("ma_slope_state") or "")
    if ma_support in {"bullish_support", "mostly_above_ma"} and ma_slope in {"upward", "mixed"}:
        hits.append(f"均线={ma_support}/{ma_slope}")
    return hits


def _find_first_leg_for_second_long_march(weekly: pd.DataFrame, cfg: JsonDict) -> JsonDict | None:
    min_weeks = int(cfg.get("first_leg_weeks_min", 12))
    min_gain = float(cfg.get("first_leg_gain_pct_min", 30))
    reserve_rest = int(cfg.get("rest_weeks_min", 8))
    if weekly is None or len(weekly) < min_weeks + reserve_rest + 5:
        return None
    best: JsonDict | None = None
    max_h1 = len(weekly) - reserve_rest - 1
    for l0_idx in range(0, max(1, max_h1 - min_weeks)):
        l0 = _num(weekly.loc[l0_idx, "low"])
        if l0 is None or l0 <= 0:
            continue
        h_part = weekly.iloc[l0_idx + min_weeks : max_h1 + 1]
        if h_part.empty:
            continue
        h1_idx = int(h_part["high"].idxmax())
        h1 = _num(weekly.loc[h1_idx, "high"])
        if h1 is None or h1 <= l0:
            continue
        gain = (h1 - l0) / l0 * 100
        if gain < min_gain:
            continue
        duration = h1_idx - l0_idx
        pulse_penalty = 0 if duration >= min_weeks else 10
        score = gain + duration * 0.2 - pulse_penalty
        if best is None or score > best["score"]:
            best = {"l0_idx": l0_idx, "h1_idx": h1_idx, "l0": l0, "h1": h1, "gain_pct": gain, "score": score}
    return best


def _second_long_march_updates(weekly: pd.DataFrame, daily: pd.DataFrame, first: JsonDict, rest_high: float | None, l2_idx: int | None) -> JsonDict:
    l0_idx = first["l0_idx"]
    h1_idx = first["h1_idx"]
    l2_value = _num(weekly.loc[l2_idx, "low"]) if l2_idx is not None and 0 <= l2_idx < len(weekly) else None
    rest = weekly.iloc[h1_idx + 1 :]
    rest_low = _num(rest["low"].min()) if not rest.empty else None
    return {
        "wave1_start_date": str(weekly.loc[l0_idx, "trade_date"]),
        "wave1_high_date": str(weekly.loc[h1_idx, "trade_date"]),
        "wave1_low": _round(first.get("l0")),
        "wave1_high": _round(first.get("h1")),
        "wave1_gain_pct": _round(first.get("gain_pct")),
        "wave2_low": _round(l2_value),
        "wave2_low_date": str(weekly.loc[l2_idx, "trade_date"]) if l2_idx is not None and 0 <= l2_idx < len(weekly) else None,
        "consolidation_start_date": str(weekly.iloc[h1_idx + 1]["trade_date"]) if h1_idx + 1 < len(weekly) else None,
        "consolidation_end_date": str(weekly.iloc[-1]["trade_date"]) if not weekly.empty else None,
        "consolidation_days": int(len(daily[daily["trade_date"] >= str(weekly.iloc[h1_idx]["trade_date"])])) if not daily.empty else 0,
        "consolidation_high": _round(rest_high),
        "consolidation_low": _round(rest_low),
        "consolidation_width_pct": _round(((rest_high - rest_low) / rest_low * 100) if rest_high and rest_low and rest_low > 0 else None),
    }


def _trend_reclaim_hits(feature: JsonDict) -> list[str]:
    hits: list[str] = []
    close = _num(feature.get("last_close"))
    if close is not None and _num(feature.get("ma20")) is not None and close > _num(feature.get("ma20")):
        hits.append("daily_close_above_MA20")
    if close is not None and _num(feature.get("ma60")) is not None and close > _num(feature.get("ma60")):
        hits.append("daily_close_above_MA60")
    if (_num(feature.get("d_ma20_slope")) or 0) > 0:
        hits.append("daily_MA20_slope_positive")
    w_close = _num(feature.get("w_close"))
    if w_close is not None and _num(feature.get("w_ma20")) is not None and w_close > _num(feature.get("w_ma20")):
        hits.append("weekly_close_above_MA20")
    if w_close is not None and _num(feature.get("w_ma30")) is not None and w_close > _num(feature.get("w_ma30")):
        hits.append("weekly_close_above_MA30")
    if str(feature.get("macd_cross_state")) in {"golden_cross", "dif_above_dea"} and str(feature.get("macd_hist_trend")) in {"expanding", "mixed"}:
        hits.append("daily_MACD_improving")
    return hits
