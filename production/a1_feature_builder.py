from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd


JsonDict = dict[str, Any]


DEFAULT_FEATURE_CONFIG = {
    "ma_windows": [5, 10, 20, 60, 120],
    "volume_ma_windows": [5, 20],
    "platform_window_min": 20,
    "platform_window_max": 60,
    "wave_window_max": 360,
    "enable_chip_profile_approx": False,
    "chip_profile_window": 120,
    "chip_profile_bins": 24,
    "breakout_close_buffer_pct": 1.0,
    "retest_tolerance_pct": 3.0,
    "enable_legacy_sidu_features": False,
}


class A1FeatureBuilder:
    def __init__(self, config: JsonDict | None = None):
        self.config = {**DEFAULT_FEATURE_CONFIG, **_normalize_feature_config(config or {})}
        self.config["enable_legacy_sidu_features"] = False
        self.config["allow_deprecated_legacy_sidu_features"] = False

    def build(
        self,
        qfq_bars: pd.DataFrame,
        raw_bars: pd.DataFrame,
        *,
        code: str,
        name: str | None,
        as_of_date: str,
        run_id: str,
        history_window: int,
    ) -> JsonDict:
        missing_fields: list[str] = []
        if qfq_bars is None or qfq_bars.empty:
            return self._empty(code, name, as_of_date, run_id, history_window, ["qfq_history"])
        qfq = _clean_bars(qfq_bars, as_of_date)
        raw = _clean_bars(raw_bars, as_of_date) if raw_bars is not None and not raw_bars.empty else pd.DataFrame()
        if len(qfq) < max(30, min(history_window, 60)):
            missing_fields.append("sufficient_qfq_history")
        if raw.empty:
            missing_fields.append("raw_history")
        feature: JsonDict = {
            "as_of_date": as_of_date,
            "run_id": run_id,
            "code": code,
            "name": name,
            "history_window": history_window,
            "analysis_window_rows": int(len(qfq)),
            "raw_analysis_window_rows": int(len(raw)) if not raw.empty else 0,
            "source_status": "real_partial" if missing_fields else "real",
            "missing_fields": missing_fields,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        close = qfq["close"]
        volume = qfq["volume"]
        amount = qfq["amount"]
        ma_windows = [int(window) for window in self.config.get("ma_windows", [5, 10, 20, 60, 120])]
        volume_ma_windows = [int(window) for window in self.config.get("volume_ma_windows", [5, 20])]
        for window in ma_windows:
            feature[f"ma{window}"] = _last(close.rolling(window).mean())
        for window in volume_ma_windows:
            feature[f"volume_ma{window}"] = _last(volume.rolling(window).mean())
            feature[f"amount_ma{window}"] = _last(amount.rolling(window).mean())
        feature["last_close"] = _last(close)
        feature["last_volume"] = _last(volume)
        feature["last_amount"] = _last(amount)
        feature["price_basis"] = "qfq"
        feature["raw_last_close"] = _last(raw["close"]) if not raw.empty and "close" in raw else None
        feature["raw_qfq_close_ratio"] = _ratio(feature.get("raw_last_close"), feature.get("last_close"))
        feature["volume_ratio"] = _ratio(feature["last_volume"], feature.get("volume_ma20"))
        feature["amount_ratio"] = _ratio(feature["last_amount"], feature.get("amount_ma20"))
        feature["atr14"] = _last(_atr(qfq, 14))
        feature["d_ma20_slope"] = self._ma_slope(close, 20)
        feature["d_ma60_slope"] = self._ma_slope(close, 60)
        feature["d_vol_ma20"] = feature.get("volume_ma20")
        feature["d_vol_ratio"] = feature.get("volume_ratio")
        feature.update(_recent_extremes(qfq, [20, 60, 120]))
        feature.update(self._rsi_features(close, missing_fields))
        feature.update(self._macd_features(close, missing_fields))
        swing = self._swing(qfq)
        feature.update(swing)
        feature["swing_skeleton"] = self._swing_skeleton(qfq)
        platform = self._platform(qfq)
        feature.update(platform)
        feature.update(self._wave_features(qfq))
        feature["retracement_ratio"] = self._retracement(feature)
        feature["range_compression"] = self._range_compression(qfq)
        feature.update(self._trial_counts(qfq, platform))
        feature.update(
            {
                **_empty_sidu_chishui_features(),
                "sidu_structure_status": "main_river_detector_authoritative",
                "sidu_model_version": "sidu_chishui_main_river_reference_active_mature_v2026_06_16",
                "sidu_output_scope": "main_river_layer_only",
            }
        )
        feature["trend_slope_20"] = self._slope(close, 20)
        feature["trend_slope_60"] = self._slope(close, 60)
        feature["ma_alignment"] = self._ma_alignment(feature)
        feature.update(self._ma_system_features(feature))
        feature.update(self._volume_price_features(qfq, feature))
        if self.config.get("enable_chip_profile_approx", False):
            feature.update(self._chip_profile_approx(qfq, missing_fields))
        else:
            feature.update(_empty_chip_profile("disabled_by_policy"))
        return feature

    def _empty(self, code: str, name: str | None, as_of_date: str, run_id: str, history_window: int, missing: list[str]) -> JsonDict:
        return {
            "as_of_date": as_of_date,
            "run_id": run_id,
            "code": code,
            "name": name,
            "history_window": history_window,
            "source_status": "failed",
            "missing_fields": missing,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }

    def _swing(self, bars: pd.DataFrame) -> JsonDict:
        window = bars.tail(min(len(bars), int(self.config.get("platform_window_max", 60)) * 2))
        if window.empty:
            return {"swing_high": None, "swing_high_date": None, "swing_low": None, "swing_low_date": None}
        high_idx = window["high"].idxmax()
        low_idx = window["low"].idxmin()
        return {
            "swing_high": _float(window.loc[high_idx, "high"]),
            "swing_high_date": str(window.loc[high_idx, "trade_date"]),
            "swing_low": _float(window.loc[low_idx, "low"]),
            "swing_low_date": str(window.loc[low_idx, "trade_date"]),
        }

    def _swing_skeleton(self, bars: pd.DataFrame) -> JsonDict:
        if bars is None or bars.empty or len(bars) < 20:
            return {
                "swing_points": [],
                "higher_lows_count": 0,
                "attack_count": 0,
                "pullback_depths_pct": [],
                "volume_attack_expand": False,
                "volume_pullback_contract": False,
            }
        work = bars.tail(min(len(bars), 180)).copy().reset_index(drop=True)
        for col in ["high", "low", "close", "volume"]:
            work[col] = pd.to_numeric(work[col], errors="coerce")
        radius = 2
        points: list[JsonDict] = []
        for idx in range(radius, len(work) - radius):
            left = work.iloc[idx - radius : idx + radius + 1]
            high = _float(work.loc[idx, "high"])
            low = _float(work.loc[idx, "low"])
            if high is not None and high == _float(left["high"].max()):
                points.append({"date": str(work.loc[idx, "trade_date"]), "type": "swing_high", "price": high, "idx": idx})
            if low is not None and low == _float(left["low"].min()):
                points.append({"date": str(work.loc[idx, "trade_date"]), "type": "swing_low", "price": low, "idx": idx})
        points.sort(key=lambda item: int(item.get("idx") or 0))
        compact: list[JsonDict] = []
        for point in points:
            if compact and compact[-1]["type"] == point["type"]:
                if point["type"] == "swing_high" and float(point["price"]) >= float(compact[-1]["price"]):
                    compact[-1] = point
                elif point["type"] == "swing_low" and float(point["price"]) <= float(compact[-1]["price"]):
                    compact[-1] = point
                continue
            compact.append(point)
        lows = [point for point in compact if point["type"] == "swing_low"]
        highs = [point for point in compact if point["type"] == "swing_high"]
        higher_lows_count = sum(
            1 for prev, cur in zip(lows, lows[1:]) if _float(cur.get("price")) is not None and _float(prev.get("price")) is not None and float(cur["price"]) > float(prev["price"])
        )
        pullback_depths: list[float] = []
        for high_point in highs[-6:]:
            later_lows = [low for low in lows if int(low.get("idx") or 0) > int(high_point.get("idx") or 0)]
            if not later_lows:
                continue
            low_point = later_lows[0]
            high_price = _float(high_point.get("price"))
            low_price = _float(low_point.get("price"))
            if high_price and low_price is not None:
                pullback_depths.append(round((high_price - low_price) / high_price * 100, 4))
        volume_ma20 = work["volume"].rolling(20).mean()
        last_volume = _float(work.iloc[-1].get("volume"))
        last_volume_ma = _float(volume_ma20.iloc[-1])
        volume_attack_expand = bool(last_volume is not None and last_volume_ma is not None and last_volume_ma > 0 and last_volume / last_volume_ma >= 1.2)
        recent = work.tail(8)
        prior = work.iloc[max(0, len(work) - 28) : max(0, len(work) - 8)]
        volume_pullback_contract = bool(
            not recent.empty
            and not prior.empty
            and _float(recent["volume"].mean()) is not None
            and _float(prior["volume"].mean()) is not None
            and float(recent["volume"].mean()) < float(prior["volume"].mean())
        )
        return {
            "swing_points": [{key: value for key, value in point.items() if key != "idx"} for point in compact[-14:]],
            "higher_lows_count": higher_lows_count,
            "attack_count": len(highs),
            "pullback_depths_pct": pullback_depths[-6:],
            "volume_attack_expand": volume_attack_expand,
            "volume_pullback_contract": volume_pullback_contract,
        }

    def _platform(self, bars: pd.DataFrame) -> JsonDict:
        min_days = int(self.config.get("platform_window_min", 20))
        max_days = int(self.config.get("platform_window_max", 60))
        breakout_buffer = float(self.config.get("breakout_close_buffer_pct", 1.0)) / 100
        retest_tolerance = float(self.config.get("retest_tolerance_pct", 3.0)) / 100
        best: JsonDict | None = None
        for days in range(min_days, min(max_days, len(bars)) + 1, 5):
            lookahead = min(15, max(0, len(bars) - days))
            part = bars.tail(days + lookahead)
            base = part.head(days)
            after_base = part.iloc[days:]
            high = _float(base["high"].max())
            low = _float(base["low"].min())
            if high is None or low is None or low <= 0:
                continue
            width = (high - low) / low * 100
            if best is None or width < best["platform_width_pct"]:
                breakout_rows = after_base[after_base["close"] >= high * (1 + breakout_buffer)] if not after_base.empty else pd.DataFrame()
                first_breakout = breakout_rows.iloc[0] if not breakout_rows.empty else None
                after_first = pd.DataFrame()
                retest_row = None
                second_breakout = None
                if first_breakout is not None:
                    first_pos = list(part.index).index(first_breakout.name)
                    after_first = part.iloc[first_pos + 1 :]
                    retest_rows = after_first[
                        (after_first["low"] <= high * (1 + retest_tolerance))
                        & (after_first["close"] >= high * (1 - retest_tolerance))
                    ]
                    retest_row = retest_rows.iloc[0] if not retest_rows.empty else None
                    if retest_row is not None:
                        retest_pos = list(part.index).index(retest_row.name)
                        after_retest = part.iloc[retest_pos + 1 :]
                        second_rows = after_retest[after_retest["close"] >= high * (1 + breakout_buffer)]
                        second_breakout = second_rows.iloc[0] if not second_rows.empty else None
                best = {
                    "platform_high": high,
                    "platform_low": low,
                    "platform_width_pct": round(width, 4),
                    "platform_days": days,
                    "platform_start_date": str(base.iloc[0]["trade_date"]),
                    "platform_end_date": str(base.iloc[-1]["trade_date"]),
                    "breakout_level": high,
                    "breakout_date": str(first_breakout["trade_date"]) if first_breakout is not None else None,
                    "first_breakout_date": str(first_breakout["trade_date"]) if first_breakout is not None else None,
                    "first_breakout_close": _float(first_breakout["close"]) if first_breakout is not None else None,
                    "first_breakout_volume_ratio": _ratio(
                        _float(first_breakout["volume"]) if first_breakout is not None else None,
                        _float(base["volume"].tail(20).mean()),
                    ),
                    "retest_date": str(retest_row["trade_date"]) if retest_row is not None else None,
                    "retest_low": _float(retest_row["low"]) if retest_row is not None else None,
                    "second_breakout_date": str(second_breakout["trade_date"]) if second_breakout is not None else None,
                    "second_breakout_close": _float(second_breakout["close"]) if second_breakout is not None else None,
                }
        return best or {
            "platform_high": None,
            "platform_low": None,
            "platform_width_pct": None,
            "platform_days": 0,
            "platform_start_date": None,
            "platform_end_date": None,
            "breakout_level": None,
            "breakout_date": None,
            "first_breakout_date": None,
            "first_breakout_close": None,
            "first_breakout_volume_ratio": None,
            "retest_date": None,
            "retest_low": None,
            "second_breakout_date": None,
            "second_breakout_close": None,
        }

    def _wave_features(self, bars: pd.DataFrame) -> JsonDict:
        if bars is None or bars.empty or len(bars) < 40:
            return {
                "wave1_start_date": None,
                "wave1_high_date": None,
                "wave1_low": None,
                "wave1_high": None,
                "wave1_gain_pct": None,
                "wave2_low": None,
                "wave2_low_date": None,
                "wave2_retracement_ratio": None,
                "days_since_wave1_high": 0,
                "current_break_wave1_high": False,
                "consolidation_start_date": None,
                "consolidation_end_date": None,
                "consolidation_days": 0,
                "consolidation_high": None,
                "consolidation_low": None,
                "consolidation_width_pct": None,
                "consolidation_volume_ratio": None,
            }
        work = bars.tail(min(len(bars), int(self.config.get("wave_window_max", 120)))).copy().reset_index(drop=True)
        first_half = work.iloc[: max(20, len(work) // 2)]
        low_idx = int(first_half["low"].idxmin())
        after_low = work.iloc[low_idx + 1 :]
        if after_low.empty:
            return self._wave_features(pd.DataFrame())
        high_idx = int(after_low["high"].idxmax())
        wave1_low = _float(work.loc[low_idx, "low"])
        wave1_high = _float(work.loc[high_idx, "high"])
        current_close = _float(work.iloc[-1]["close"])
        after_high = work.iloc[high_idx + 1 :]
        if after_high.empty or wave1_low is None or wave1_high is None or current_close is None:
            return self._wave_features(pd.DataFrame())
        wave2_idx = int(after_high["low"].idxmin())
        wave2_low = _float(work.loc[wave2_idx, "low"])
        gain = (wave1_high - wave1_low) / wave1_low * 100 if wave1_low and wave1_low > 0 else None
        retracement = (
            (wave1_high - wave2_low) / (wave1_high - wave1_low)
            if wave2_low is not None and wave1_high > wave1_low
            else None
        )
        cons_high = _float(after_high["high"].max())
        cons_low = _float(after_high["low"].min())
        cons_width = (cons_high - cons_low) / cons_low * 100 if cons_high is not None and cons_low and cons_low > 0 else None
        before_vol = _float(work.iloc[max(0, high_idx - 20) : high_idx + 1]["volume"].mean())
        cons_vol = _float(after_high["volume"].mean())
        return {
            "wave1_start_date": str(work.loc[low_idx, "trade_date"]),
            "wave1_high_date": str(work.loc[high_idx, "trade_date"]),
            "wave1_low": round(wave1_low, 4) if wave1_low is not None else None,
            "wave1_high": round(wave1_high, 4) if wave1_high is not None else None,
            "wave1_gain_pct": round(gain, 4) if gain is not None else None,
            "wave2_low": round(wave2_low, 4) if wave2_low is not None else None,
            "wave2_low_date": str(work.loc[wave2_idx, "trade_date"]),
            "wave2_retracement_ratio": round(retracement, 4) if retracement is not None else None,
            "days_since_wave1_high": int(len(work) - high_idx - 1),
            "current_break_wave1_high": bool(current_close > wave1_high),
            "consolidation_start_date": str(work.loc[high_idx + 1, "trade_date"]) if high_idx + 1 < len(work) else None,
            "consolidation_end_date": str(work.iloc[-1]["trade_date"]),
            "consolidation_days": int(len(work) - high_idx - 1),
            "consolidation_high": round(cons_high, 4) if cons_high is not None else None,
            "consolidation_low": round(cons_low, 4) if cons_low is not None else None,
            "consolidation_width_pct": round(cons_width, 4) if cons_width is not None else None,
            "consolidation_volume_ratio": _ratio(cons_vol, before_vol),
        }

    def _retracement(self, feature: JsonDict) -> float | None:
        high = feature.get("swing_high")
        low = feature.get("swing_low")
        last = feature.get("last_close")
        if high is None or low is None or last is None or high <= low:
            return None
        return round((high - last) / (high - low), 4)

    def _range_compression(self, bars: pd.DataFrame) -> float | None:
        if len(bars) < 40:
            return None
        recent = _range_pct(bars.tail(20))
        prior = _range_pct(bars.tail(40).head(20))
        if prior is None or recent is None:
            return None
        return round(prior - recent, 4)

    def _trial_counts(self, bars: pd.DataFrame, platform: JsonDict) -> JsonDict:
        high = platform.get("platform_high")
        low = platform.get("platform_low")
        if high is None or low is None:
            return {"trial_count": 0, "fake_breakout_count": 0, "fake_breakdown_count": 0, "recover_count": 0}
        part = bars.tail(int(platform.get("platform_days") or 40))
        near_top = part[(part["high"] >= high * 0.985) | (part["close"] >= high * 0.98)]
        fake_breakout = part[(part["high"] > high * 1.01) & (part["close"] <= high)]
        fake_breakdown = part[(part["low"] < low * 0.99) & (part["close"] >= low)]
        recover = 0
        for idx in fake_breakdown.index:
            pos = list(part.index).index(idx)
            next_rows = part.iloc[pos + 1 : pos + 4]
            if not next_rows.empty and (next_rows["close"] >= low).any():
                recover += 1
        return {
            "trial_count": int(len(near_top)),
            "fake_breakout_count": int(len(fake_breakout)),
            "fake_breakdown_count": int(len(fake_breakdown)),
            "recover_count": int(recover + len(fake_breakout)),
        }

    def _sidu_chishui_features(self, bars: pd.DataFrame) -> JsonDict:
        return {
            **_empty_sidu_chishui_features(),
            "sidu_structure_status": "deprecated_legacy_feature_removed",
            "sidu_model_version": "sidu_chishui_main_river_reference_active_mature_v2026_06_16",
            "sidu_output_scope": "main_river_layer_only",
        }

    def _slope(self, series: pd.Series, window: int) -> float | None:
        if len(series) < window:
            return None
        part = series.tail(window).dropna()
        if len(part) < window or part.iloc[0] == 0:
            return None
        return round((part.iloc[-1] - part.iloc[0]) / part.iloc[0] * 100 / window, 4)

    def _ma_slope(self, series: pd.Series, window: int) -> float | None:
        if len(series) < window + 5:
            return None
        ma = series.rolling(window).mean().dropna()
        if len(ma) < 6 or ma.iloc[-6] == 0:
            return None
        return round((ma.iloc[-1] - ma.iloc[-6]) / ma.iloc[-6] * 100 / 5, 4)

    def _ma_alignment(self, feature: JsonDict) -> str:
        ma5, ma10, ma20, ma60 = (feature.get(f"ma{x}") for x in (5, 10, 20, 60))
        if any(value is None for value in (ma5, ma10, ma20, ma60)):
            return "unavailable"
        if ma5 >= ma10 >= ma20 >= ma60:
            return "bullish"
        if ma5 < ma10 < ma20 < ma60:
            return "bearish"
        return "mixed"

    def _rsi_features(self, close: pd.Series, missing_fields: list[str]) -> JsonDict:
        values = {
            "rsi6": _last(_rsi(close, 6)),
            "rsi12": _last(_rsi(close, 12)),
            "rsi14": _last(_rsi(close, 14)),
            "rsi24": _last(_rsi(close, 24)),
        }
        if values["rsi12"] is None:
            missing_fields.append("rsi")
            return {**values, "rsi_state": "unavailable"}
        rsi6 = values["rsi6"] or values["rsi12"]
        rsi12 = values["rsi12"]
        if rsi6 >= 80 or rsi12 >= 75:
            state = "overheated"
        elif rsi6 <= 25 or rsi12 <= 30:
            state = "oversold"
        elif rsi6 >= 60 and rsi12 >= 55:
            state = "strong"
        elif rsi6 <= 40 and rsi12 <= 45:
            state = "weak"
        else:
            state = "neutral"
        return {**values, "rsi_state": state}

    def _macd_features(self, close: pd.Series, missing_fields: list[str]) -> JsonDict:
        macd = _macd(close)
        dif = _last(macd["dif"])
        dea = _last(macd["dea"])
        hist = _last(macd["hist"])
        hist_prev = _float(macd["hist"].dropna().iloc[-2]) if len(macd["hist"].dropna()) >= 2 else None
        if dif is None or dea is None or hist is None:
            missing_fields.append("macd")
            return {
                "macd_dif": dif,
                "macd_dea": dea,
                "macd_hist": hist,
                "macd_hist_prev": hist_prev,
                "macd_cross_state": "unavailable",
                "macd_zero_axis_state": "unavailable",
                "macd_hist_trend": "unavailable",
            }
        dif_series = macd["dif"].dropna()
        dea_series = macd["dea"].dropna()
        cross_state = "dif_above_dea" if dif >= dea else "dif_below_dea"
        if len(dif_series) >= 2 and len(dea_series) >= 2:
            prev_dif = _float(dif_series.iloc[-2])
            prev_dea = _float(dea_series.iloc[-2])
            if prev_dif is not None and prev_dea is not None:
                if prev_dif <= prev_dea and dif > dea:
                    cross_state = "golden_cross"
                elif prev_dif >= prev_dea and dif < dea:
                    cross_state = "dead_cross"
        hist_values = [_float(value) for value in macd["hist"].dropna().tail(3).tolist()]
        hist_values = [value for value in hist_values if value is not None]
        if len(hist_values) >= 3 and hist_values[-1] > hist_values[-2] > hist_values[-3]:
            hist_trend = "expanding"
        elif len(hist_values) >= 3 and hist_values[-1] < hist_values[-2] < hist_values[-3]:
            hist_trend = "contracting"
        else:
            hist_trend = "mixed"
        return {
            "macd_dif": dif,
            "macd_dea": dea,
            "macd_hist": hist,
            "macd_hist_prev": hist_prev,
            "macd_cross_state": cross_state,
            "macd_zero_axis_state": "above_zero" if dif >= 0 and dea >= 0 else "below_zero" if dif < 0 and dea < 0 else "near_zero_cross",
            "macd_hist_trend": hist_trend,
        }

    def _ma_system_features(self, feature: JsonDict) -> JsonDict:
        last = _float(feature.get("last_close"))
        ma10 = _float(feature.get("ma10"))
        ma20 = _float(feature.get("ma20"))
        ma60 = _float(feature.get("ma60"))
        ma_values = [_float(feature.get(f"ma{window}")) for window in (5, 10, 20, 60)]
        present_ma = [value for value in ma_values if value is not None]
        compression = None
        if last and last > 0 and len(present_ma) >= 2:
            compression = round((max(present_ma) - min(present_ma)) / last * 100, 4)
        above_count = sum(1 for value in present_ma if last is not None and last >= value)
        if not present_ma or last is None:
            support_state = "unavailable"
        elif above_count == len(present_ma) and feature.get("ma_alignment") == "bullish":
            support_state = "bullish_support"
        elif above_count >= max(1, len(present_ma) - 1):
            support_state = "mostly_above_ma"
        elif above_count == 0:
            support_state = "below_ma_system"
        else:
            support_state = "mixed"
        slope20 = _float(feature.get("trend_slope_20"))
        slope60 = _float(feature.get("trend_slope_60"))
        if slope20 is None and slope60 is None:
            slope_state = "unavailable"
        elif (slope20 or 0) > 0 and (slope60 or 0) >= 0:
            slope_state = "upward"
        elif (slope20 or 0) < 0 and (slope60 or 0) <= 0:
            slope_state = "downward"
        else:
            slope_state = "mixed"
        return {
            "price_vs_ma10_pct": _pct_gap(last, ma10),
            "price_vs_ma20_pct": _pct_gap(last, ma20),
            "price_vs_ma60_pct": _pct_gap(last, ma60),
            "ma_support_state": support_state,
            "ma_compression_pct": compression,
            "ma_slope_state": slope_state,
        }

    def _volume_price_features(self, bars: pd.DataFrame, feature: JsonDict) -> JsonDict:
        last_row = bars.iloc[-1] if not bars.empty else {}
        pct_chg = _float(last_row.get("pct_chg")) if hasattr(last_row, "get") else None
        volume_ratio = _float(feature.get("volume_ratio"))
        amount_ratio = _float(feature.get("amount_ratio"))
        last_close = _float(feature.get("last_close"))
        breakout_level = _float(feature.get("breakout_level"))
        platform_high = _float(feature.get("platform_high"))
        if pct_chg is None or volume_ratio is None:
            state = "unavailable"
        elif pct_chg > 2 and volume_ratio >= 1.3:
            state = "price_up_volume_expansion"
        elif pct_chg > 0 and volume_ratio < 0.9:
            state = "price_up_volume_weak"
        elif pct_chg < -2 and volume_ratio >= 1.3:
            state = "price_down_volume_expansion"
        elif abs(pct_chg) <= 1 and volume_ratio < 0.85:
            state = "range_contraction"
        else:
            state = "mixed"
        breakout_ref = breakout_level or platform_high
        retest_volume_contraction = False
        if last_close is not None and breakout_ref and breakout_ref > 0 and volume_ratio is not None:
            near_level = abs(last_close - breakout_ref) / breakout_ref <= 0.035
            retest_volume_contraction = bool(near_level and volume_ratio <= 0.9)
        return {
            "volume_price_state": state,
            "breakout_volume_confirmed": bool(
                last_close is not None
                and breakout_ref is not None
                and last_close >= breakout_ref
                and volume_ratio is not None
                and volume_ratio >= 1.3
            ),
            "volume_divergence_risk": bool(pct_chg is not None and pct_chg > 2 and volume_ratio is not None and volume_ratio < 0.85),
            "amount_expansion_state": _expansion_state(amount_ratio),
            "retest_volume_contraction": retest_volume_contraction,
        }

    def _chip_profile_approx(self, bars: pd.DataFrame, missing_fields: list[str]) -> JsonDict:
        window = int(self.config.get("chip_profile_window", 120))
        bins = max(8, int(self.config.get("chip_profile_bins", 24)))
        part = bars.tail(min(len(bars), window)).copy()
        if part.empty or len(part) < 30:
            missing_fields.append("chip_profile_approx_history")
            return _empty_chip_profile("insufficient_history")
        part["typical_price"] = (part["high"] + part["low"] + part["close"]) / 3
        part["volume"] = pd.to_numeric(part["volume"], errors="coerce")
        part = part.dropna(subset=["typical_price", "volume"])
        part = part[part["volume"] > 0]
        if part.empty or part["typical_price"].max() <= part["typical_price"].min():
            missing_fields.append("chip_profile_approx_price_volume")
            return _empty_chip_profile("missing_price_or_volume")
        low = float(part["typical_price"].min())
        high = float(part["typical_price"].max())
        width = (high - low) / bins
        buckets = []
        for idx in range(bins):
            left = low + idx * width
            right = high if idx == bins - 1 else left + width
            if idx == bins - 1:
                rows = part[(part["typical_price"] >= left) & (part["typical_price"] <= right)]
            else:
                rows = part[(part["typical_price"] >= left) & (part["typical_price"] < right)]
            volume_sum = float(rows["volume"].sum()) if not rows.empty else 0.0
            buckets.append({"low": left, "high": right, "center": (left + right) / 2, "volume": volume_sum})
        total_volume = sum(item["volume"] for item in buckets)
        if total_volume <= 0:
            missing_fields.append("chip_profile_approx_volume")
            return _empty_chip_profile("missing_volume")
        peak = max(buckets, key=lambda item: item["volume"])
        last_close = _float(part.iloc[-1]["close"]) or _float(part.iloc[-1]["typical_price"])
        below = [item for item in buckets if last_close is not None and item["center"] <= last_close]
        above = [item for item in buckets if last_close is not None and item["center"] > last_close]
        support = max(below, key=lambda item: item["volume"]) if below else None
        pressure = max(above, key=lambda item: item["volume"]) if above else None
        top3_volume = sum(item["volume"] for item in sorted(buckets, key=lambda item: item["volume"], reverse=True)[:3])
        return {
            "chip_peak_price_approx": round(peak["center"], 4),
            "chip_peak_volume_share_approx": round(peak["volume"] / total_volume, 4),
            "chip_concentration_pct_approx": round(top3_volume / total_volume * 100, 4),
            "chip_pressure_price_approx": round(pressure["center"], 4) if pressure else None,
            "chip_support_price_approx": round(support["center"], 4) if support else None,
            "chip_profile_status": "derived_approx",
            "chip_profile_method": "qfq_typical_price_volume_bucket_approx",
        }


def _clean_bars(bars: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    work = bars.copy()
    work["trade_date"] = pd.to_datetime(work["trade_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    work = work.dropna(subset=["trade_date"])
    work = work[work["trade_date"] <= as_of_date].sort_values("trade_date")
    for col in ["open", "high", "low", "close", "volume", "amount", "pct_chg", "turnover"]:
        if col not in work.columns:
            work[col] = None
        work[col] = pd.to_numeric(work[col], errors="coerce")
    return work


def _normalize_feature_config(config: JsonDict) -> JsonDict:
    if not isinstance(config, dict):
        return {}
    normalized: JsonDict = dict(config.get("features", {}) if isinstance(config.get("features"), dict) else config)
    platform = config.get("platform") if isinstance(config.get("platform"), dict) else {}
    if platform:
        normalized["platform_window_min"] = platform.get("min_days", normalized.get("platform_window_min"))
        normalized["platform_window_max"] = platform.get("max_days", normalized.get("platform_window_max"))
        normalized["breakout_close_buffer_pct"] = platform.get("breakout_close_buffer_pct", normalized.get("breakout_close_buffer_pct"))
        normalized["retest_tolerance_pct"] = platform.get("retest_tolerance_pct", normalized.get("retest_tolerance_pct"))
    normalized["enable_legacy_sidu_features"] = False
    normalized["allow_deprecated_legacy_sidu_features"] = False
    return normalized


def _empty_sidu_chishui_features() -> JsonDict:
    return {
        "sidu_model_version": "sidu_chishui_main_river_reference_active_mature_v2026_06_16",
        "sidu_output_scope": "main_river_layer_only",
        "sidu_structure_status": "unavailable",
        "sidu_reference_zone_range": None,
        "sidu_active_zone_range": None,
        "sidu_confirmation_zone_used_as_final_attack": False,
        "sidu_transition_noise_replaced_ranges": [],
        "sidu_final_attack_to_confirmation_weeks": None,
        "sidu_prior_top": None,
        "sidu_prior_top_date": None,
        "sidu_decline_low": None,
        "sidu_decline_low_date": None,
        "sidu_decline_pct": None,
        "sidu_pressure_highs": [],
        "sidu_pressure_high_dates": [],
        "sidu_pressure_attack_count": 0,
        "sidu_pressure_band_low": None,
        "sidu_pressure_band_high": None,
        "sidu_pressure_band_width_pct": None,
        "sidu_breakout_line": None,
        "sidu_pullback_lows": [],
        "sidu_pullback_low_dates": [],
        "sidu_lows_rising": False,
        "sidu_lows_rising_mode": "unavailable",
        "sidu_breakout_date": None,
        "sidu_breakout_close": None,
        "sidu_breakout_volume_ratio": None,
        "sidu_breakout_hold": False,
        "sidu_current_close": None,
        "sidu_days_since_confirmation": None,
        "sidu_current_distance_from_river_pct": None,
        "sidu_extension_from_confirmation_pct": None,
        "sidu_near_validation_state": "near_validation_unavailable",
        "sidu_soft_invalidation_level": None,
        "sidu_structure_invalidation_level": None,
        "sidu_hard_invalidation_level": None,
    }


def _pivot_indices(work: pd.DataFrame, col: str, *, start: int = 0, radius: int = 3, kind: str = "high") -> list[int]:
    if work is None or work.empty or col not in work.columns:
        return []
    result: list[int] = []
    start = max(start, radius)
    end = len(work) - radius
    if end <= start:
        return []
    values = pd.to_numeric(work[col], errors="coerce")
    for idx in range(start, end):
        value = values.iloc[idx]
        if pd.isna(value):
            continue
        left = values.iloc[idx - radius : idx]
        right = values.iloc[idx + 1 : idx + radius + 1]
        window = pd.concat([left, right]).dropna()
        if window.empty:
            continue
        if kind == "low":
            if value <= window.min():
                result.append(idx)
        elif value >= window.max():
            result.append(idx)
    return result


def _range_pct(bars: pd.DataFrame) -> float | None:
    if bars.empty:
        return None
    low = bars["low"].min()
    high = bars["high"].max()
    if pd.isna(low) or pd.isna(high) or low <= 0:
        return None
    return float((high - low) / low * 100)


def _ratio(value: Any, base: Any) -> float | None:
    value = _float(value)
    base = _float(base)
    if value is None or base is None or base == 0:
        return None
    return round(value / base, 4)


def _pct_gap(value: Any, base: Any) -> float | None:
    value = _float(value)
    base = _float(base)
    if value is None or base is None or base == 0:
        return None
    return round((value - base) / base * 100, 4)


def _rsi(close: pd.Series, window: int) -> pd.Series:
    if close is None or len(close) <= window:
        return pd.Series(dtype=float)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window).mean()
    avg_loss = loss.rolling(window).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.where(avg_loss != 0, 100)
    return rsi.round(4)


def _macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, pd.Series]:
    if close is None or len(close) < slow + signal:
        empty = pd.Series(dtype=float)
        return {"dif": empty, "dea": empty, "hist": empty}
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False).mean()
    hist = (dif - dea) * 2
    return {"dif": dif.round(4), "dea": dea.round(4), "hist": hist.round(4)}


def _atr(bars: pd.DataFrame, window: int) -> pd.Series:
    if bars is None or bars.empty or len(bars) <= window:
        return pd.Series(dtype=float)
    high = pd.to_numeric(bars["high"], errors="coerce")
    low = pd.to_numeric(bars["low"], errors="coerce")
    close = pd.to_numeric(bars["close"], errors="coerce")
    prev_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.rolling(window).mean().round(4)


def _recent_extremes(bars: pd.DataFrame, windows: list[int]) -> JsonDict:
    result: JsonDict = {}
    for window in windows:
        part = bars.tail(min(len(bars), window))
        if part.empty:
            result[f"recent_high_{window}"] = None
            result[f"recent_low_{window}"] = None
            result[f"recent_high_{window}_date"] = None
            result[f"recent_low_{window}_date"] = None
            continue
        high_idx = part["high"].idxmax()
        low_idx = part["low"].idxmin()
        result[f"recent_high_{window}"] = _float(part.loc[high_idx, "high"])
        result[f"recent_low_{window}"] = _float(part.loc[low_idx, "low"])
        result[f"recent_high_{window}_date"] = str(part.loc[high_idx, "trade_date"])
        result[f"recent_low_{window}_date"] = str(part.loc[low_idx, "trade_date"])
    return result


def _expansion_state(ratio: Any) -> str:
    ratio = _float(ratio)
    if ratio is None:
        return "unavailable"
    if ratio >= 1.3:
        return "expansion"
    if ratio >= 1.1:
        return "mild_expansion"
    if ratio <= 0.8:
        return "contraction"
    return "neutral"


def _empty_chip_profile(reason: str) -> JsonDict:
    return {
        "chip_peak_price_approx": None,
        "chip_peak_volume_share_approx": None,
        "chip_concentration_pct_approx": None,
        "chip_pressure_price_approx": None,
        "chip_support_price_approx": None,
        "chip_profile_status": "unavailable",
        "chip_profile_method": reason,
    }


def _last(series: pd.Series) -> float | None:
    if series is None or series.empty:
        return None
    return _float(series.iloc[-1])


def _float(value: Any) -> float | None:
    try:
        if pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None
