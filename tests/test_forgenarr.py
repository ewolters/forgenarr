"""Tests for forgenarr narrative engine."""

from forgenarr import narrate, register_template


class TestPBS:
    def test_belief_stable(self):
        r = narrate("pbs", "pbs_belief", {"shift_probability": 0.03, "status": "STABLE", "n_observations": 100}, {"column": "weight"})
        assert "stable" in r["verdict"].lower()
        assert r["body"]
        assert r["chart_guidance"]

    def test_belief_alarm(self):
        r = narrate("pbs", "pbs_belief", {"shift_probability": 0.97, "status": "ALARM", "n_observations": 50}, {"column": "weight"})
        assert "alarm" in r["verdict"].lower()
        assert "assignable cause" in r["next_steps"].lower()

    def test_belief_caution(self):
        r = narrate("pbs", "pbs_belief", {"shift_probability": 0.65, "status": "CAUTION", "n_observations": 80}, {"column": "temp"})
        assert "caution" in r["verdict"].lower()

    def test_edetector_no_alarm(self):
        r = narrate("pbs", "pbs_edetector", {"alarm_detected": False, "peak_log_E": 1.5, "peak_observation": 30, "threshold": 3.0, "n_alarms": 0})
        assert "no changepoint" in r["verdict"].lower()

    def test_edetector_alarm(self):
        r = narrate("pbs", "pbs_edetector", {"alarm_detected": True, "peak_log_E": 4.2, "peak_observation": 45, "threshold": 3.0, "n_alarms": 2})
        assert "changepoint detected" in r["verdict"].lower()

    def test_cpk_capable(self):
        r = narrate("pbs", "pbs_cpk", {"cpk_mean": 1.8, "cpk_ci_lower": 1.5, "cpk_ci_upper": 2.1, "p_above_133": 0.99, "p_above_1": 1.0})
        assert "capable" in r["verdict"].lower()
        assert not r["next_steps"]  # no action needed

    def test_cpk_not_capable(self):
        r = narrate("pbs", "pbs_cpk", {"cpk_mean": 0.6, "cpk_ci_lower": 0.3, "cpk_ci_upper": 0.9, "p_above_133": 0.02, "p_above_1": 0.15})
        assert "not capable" in r["verdict"].lower()
        assert r["next_steps"]

    def test_adaptive_in_control(self):
        r = narrate("pbs", "pbs_adaptive", {"n_ooc": 0, "final_cl": 10, "final_ucl": 11, "final_lcl": 9, "ooc_rate": 0})
        assert "in control" in r["verdict"].lower()

    def test_adaptive_ooc(self):
        r = narrate("pbs", "pbs_adaptive", {"n_ooc": 3, "final_cl": 10, "final_ucl": 11, "final_lcl": 9, "ooc_rate": 0.03})
        assert "3" in r["verdict"]
        assert "ooc" in r["verdict"].lower() or "out-of-control" in r["verdict"].lower()

    def test_health_good(self):
        r = narrate("pbs", "pbs_health", {"overall_health": 0.92, "spc_health": 0.95, "edetector_health": 0.9, "cpk_health": 0.88})
        assert "healthy" in r["verdict"].lower()

    def test_health_degraded(self):
        r = narrate("pbs", "pbs_health", {"overall_health": 0.55, "spc_health": 0.9, "edetector_health": 0.3, "cpk_health": 0.7})
        assert "degraded" in r["verdict"].lower() or "unhealthy" in r["verdict"].lower()

    def test_full(self):
        r = narrate("pbs", "pbs_full", {"belief_shift_probability": 0.02, "belief_status": "STABLE", "belief_n_observations": 200}, {"column": "width"})
        assert "stable" in r["verdict"].lower()
        assert "width" in r["verdict"]

    def test_predictive_within_spec(self):
        r = narrate("pbs", "pbs_predictive", {"prediction_exceeds_spec": False})
        assert "within" in r["verdict"].lower()

    def test_predictive_exceeds(self):
        r = narrate("pbs", "pbs_predictive", {"prediction_exceeds_spec": True})
        assert "exceed" in r["verdict"].lower()

    def test_evidence_strong(self):
        r = narrate("pbs", "pbs_evidence", {"evidence_level": "strong", "peak_e_value": 45.2})
        assert "strong" in r["verdict"].lower()

    def test_cpk_traj(self):
        r = narrate("pbs", "pbs_cpk_traj", {"final_cpk": 1.5, "ci_width_initial": 1.2, "ci_width_final": 0.3})
        assert "1.500" in r["verdict"]


class TestStats:
    def test_significant(self):
        r = narrate("stats", "ttest", {"p_value": 0.003, "cohens_d": 0.8, "n": 50})
        assert "significant" in r["verdict"].lower()

    def test_not_significant(self):
        r = narrate("stats", "ttest", {"p_value": 0.42})
        assert "no significant" in r["verdict"].lower()

    def test_no_p_value(self):
        r = narrate("stats", "descriptive", {"mean": 10, "std": 2})
        assert r["verdict"]  # should have some verdict


class TestSPC:
    def test_in_control(self):
        r = narrate("spc", "imr", {"n_ooc": 0, "cpk": 1.45})
        assert "control" in r["verdict"].lower()

    def test_ooc(self):
        r = narrate("spc", "xbar_r", {"n_ooc": 5, "out_of_control_count": 5})
        assert "5" in r["verdict"]


class TestFallback:
    def test_unknown_type(self):
        r = narrate("unknown_type", "unknown_id", {"foo": "bar"}, summary="Something happened.")
        assert r["verdict"]
        assert "happened" in r["verdict"]

    def test_custom_template(self):
        @register_template("custom", "test_analysis")
        def custom_tmpl(stats, config):
            return {"verdict": f"Custom: {stats.get('x')}", "body": "", "next_steps": "", "chart_guidance": ""}

        r = narrate("custom", "test_analysis", {"x": 42})
        assert r["verdict"] == "Custom: 42"

    def test_all_keys_present(self):
        r = narrate("pbs", "pbs_belief", {"shift_probability": 0.5, "status": "CAUTION", "n_observations": 10}, {})
        assert "verdict" in r
        assert "body" in r
        assert "next_steps" in r
        assert "chart_guidance" in r
