"""Tests for all narrative templates — every type should produce real verdicts."""

from forgenarr import narrate


def _check(result):
    """Verify all 4 keys present and verdict is non-empty."""
    assert "verdict" in result
    assert "body" in result
    assert "next_steps" in result
    assert "chart_guidance" in result
    assert result["verdict"], f"Empty verdict: {result}"


class TestBayesian:
    def test_default_strong(self):
        r = narrate("bayesian", "bayes_unknown", {"bf10": 25.0, "bf_label": "strong"})
        _check(r)
        assert "25" in r["verdict"]

    def test_ttest(self):
        r = narrate("bayesian", "bayes_ttest", {"bf10": 0.2, "bf_label": "weak"})
        _check(r)
        assert "no difference" in r["verdict"].lower() or "inconclusive" in r["verdict"].lower()

    def test_ab_b_wins(self):
        r = narrate("bayesian", "bayes_ab", {"bf10": 50, "p_b_better": 0.97})
        _check(r)
        assert "b wins" in r["verdict"].lower()

    def test_ab_inconclusive(self):
        r = narrate("bayesian", "bayes_ab", {"p_b_better": 0.55})
        _check(r)
        assert "no clear" in r["verdict"].lower()


class TestViz:
    def test_default(self):
        r = narrate("viz", "histogram", {"n": 100})
        _check(r)
        assert "100" in r["verdict"]


class TestReliability:
    def test_weibull_wearout(self):
        r = narrate("reliability", "weibull", {"shape": 2.5, "scale": 1000, "mttf": 886})
        _check(r)
        assert "wear-out" in r["verdict"].lower() or "wear" in r["body"].lower()

    def test_weibull_infant(self):
        r = narrate("reliability", "weibull", {"shape": 0.5, "scale": 500})
        _check(r)
        assert "infant" in r["verdict"].lower()

    def test_kaplan_meier(self):
        r = narrate("reliability", "kaplan_meier", {"median_survival": 365.0})
        _check(r)
        assert "365" in r["verdict"]


class TestCausal:
    def test_edges_found(self):
        r = narrate("causal", "causal_pc", {"n_edges": 5, "n_variables": 4, "algorithm": "PC"})
        _check(r)
        assert "5" in r["verdict"]

    def test_no_edges(self):
        r = narrate("causal", "causal_lingam", {"n_edges": 0, "n_variables": 3, "algorithm": "LiNGAM"})
        _check(r)
        assert "no causal" in r["verdict"].lower()


class TestQualityEcon:
    def test_taguchi(self):
        r = narrate("quality_econ", "taguchi_loss", {"expected_loss": 12.5, "bias_component": 8.0, "variance_component": 4.5})
        _check(r)
        assert "12.50" in r["verdict"]

    def test_coq_high(self):
        r = narrate("quality_econ", "cost_of_quality", {"total_coq": 50000, "coq_pct_revenue": 30, "prevention": 5000, "internal_failure": 20000, "external_failure": 15000})
        _check(r)
        assert "30" in r["verdict"]
        assert "high" in r["verdict"].lower()

    def test_process_decision(self):
        r = narrate("quality_econ", "process_decision", {"decision": "investigate", "expected_cost_investigate": 100, "expected_cost_ignore": 300})
        _check(r)
        assert "investigate" in r["verdict"].lower()


class TestSimulation:
    def test_stackup(self):
        r = narrate("simulation", "tolerance_stackup", {"rss_sigma": 0.5, "mc_std": 0.48, "pct_out_of_spec": 2.1})
        _check(r)
        assert "0.500" in r["verdict"]

    def test_no_data(self):
        r = narrate("simulation", "variance_propagation", {"total_variance": 0.25})
        _check(r)


class TestDrift:
    def test_no_drift(self):
        r = narrate("drift", "drift_report", {"n_drifted": 0, "n_features": 5})
        _check(r)
        assert "no drift" in r["verdict"].lower()

    def test_drift(self):
        r = narrate("drift", "drift_report", {"n_drifted": 3, "n_features": 5})
        _check(r)
        assert "3/5" in r["verdict"] or "3" in r["verdict"]


class TestAnytime:
    def test_reject(self):
        r = narrate("anytime", "anytime_onesample", {"e_value": 45.0, "reject": True})
        _check(r)
        assert "reject" in r["verdict"].lower()

    def test_no_reject(self):
        r = narrate("anytime", "anytime_ab", {"e_value": 1.5, "reject": False})
        _check(r)
        assert "do not reject" in r["verdict"].lower()


class TestISHAP:
    def test_effects(self):
        r = narrate("ishap", "ishap", {"causal_effects": {"temp": 0.8, "pressure": -0.3, "speed": 0.1}})
        _check(r)
        assert "3" in r["verdict"]
        assert "temp" in r["verdict"]


class TestMSA:
    def test_acceptable(self):
        r = narrate("bayes_msa", "bayes_msa", {"grr_percent": 8.5, "ndc": 7, "assessment": "Acceptable"})
        _check(r)
        assert "acceptable" in r["verdict"].lower()

    def test_unacceptable(self):
        r = narrate("bayes_msa", "bayes_msa", {"grr_percent": 45, "ndc": 2, "assessment": "Unacceptable"})
        _check(r)
        assert "unacceptable" in r["verdict"].lower()


class TestDType:
    def test_cpk(self):
        r = narrate("d_type", "d_cpk", {"cpk": 1.45})
        _check(r)
        assert "1.450" in r["verdict"]

    def test_sig(self):
        r = narrate("d_type", "d_sig", {"p_value": 0.03, "significant": True})
        _check(r)
        assert "significant" in r["verdict"].lower()


class TestSIOP:
    def test_abc(self):
        r = narrate("siop", "abc_analysis", {"A": 20, "B": 30, "C": 150})
        _check(r)
        assert "20" in r["verdict"]
        assert "a-item" in r["verdict"].lower() or "A" in r["verdict"]
