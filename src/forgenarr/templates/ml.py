"""ML narrative templates — classification, regression, clustering, dimensionality reduction."""

from ..engine import register_template


def _fmt(val, decimals=3):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


def _pct(val):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.1%}"
    except (ValueError, TypeError):
        return str(val)


# ── Type-level default ──────────────────────────────────────────────────


@register_template("ml")
def ml_default(stats, config):
    """Type-level default for ML analyses."""
    accuracy = stats.get("accuracy")
    r2 = stats.get("r_squared") or stats.get("r2")
    n_features = stats.get("n_features")
    model = stats.get("model_type", "model")

    if accuracy is not None:
        verdict = f"Model accuracy = {_pct(accuracy)} ({model})."
        body = f"Classification model trained. Accuracy = {_pct(accuracy)}."
        if stats.get("precision") and stats.get("recall"):
            body += f" Precision = {_pct(stats['precision'])}, Recall = {_pct(stats['recall'])}."
    elif r2 is not None:
        verdict = f"Model R² = {_fmt(r2)} ({model})."
        body = f"Regression model trained. R² = {_fmt(r2)} — explains {_pct(r2)} of variance."
        if stats.get("rmse"):
            body += f" RMSE = {_fmt(stats['rmse'])}."
    else:
        verdict = f"ML analysis complete ({model})."
        body = ""

    if n_features:
        body += f" {n_features} features used."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Check for overfitting (compare train vs test scores). Run SHAP to understand feature importance.",
        "chart_guidance": "Performance metrics are shown for train and test sets. Large gaps between them indicate overfitting.",
    }


# ── Specific templates ──────────────────────────────────────────────────


@register_template("ml", "classification")
def classification(stats, config):
    accuracy = stats.get("accuracy")
    precision = stats.get("precision")
    recall = stats.get("recall")
    f1 = stats.get("f1")
    n_classes = stats.get("n_classes", 2)
    model = stats.get("model_type", "classifier")

    verdict = f"Classification accuracy = {_pct(accuracy)} ({model}, {n_classes} classes)." if accuracy else "Classification complete."

    body_parts = []
    if precision is not None:
        body_parts.append(f"Precision = {_pct(precision)}")
    if recall is not None:
        body_parts.append(f"Recall = {_pct(recall)}")
    if f1 is not None:
        body_parts.append(f"F1 = {_pct(f1)}")
    body = ", ".join(body_parts) + "." if body_parts else ""
    if stats.get("class_imbalance"):
        body += " Warning: class imbalance detected — accuracy alone is misleading."

    if recall is not None and recall < 0.7:
        next_steps = "Low recall — the model misses too many positives. Consider adjusting the decision threshold or using class weights."
    elif precision is not None and precision < 0.7:
        next_steps = "Low precision — too many false positives. Tighten the decision boundary or gather more discriminative features."
    else:
        next_steps = "Run SHAP or feature importance to understand what drives predictions. Validate on held-out data."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": next_steps,
        "chart_guidance": "Confusion matrix shows true vs predicted labels. Diagonal = correct. Off-diagonal = errors. "
                         "ROC curve shows the tradeoff between true positive rate and false positive rate at different thresholds.",
    }


@register_template("ml", "clustering")
def clustering(stats, config):
    n_clusters = stats.get("n_clusters")
    silhouette = stats.get("silhouette_score")
    inertia = stats.get("inertia")
    algorithm = stats.get("algorithm", "K-Means")

    if silhouette is not None:
        if silhouette > 0.7:
            quality = "strong"
        elif silhouette > 0.5:
            quality = "reasonable"
        elif silhouette > 0.25:
            quality = "weak"
        else:
            quality = "no meaningful"
        verdict = f"{n_clusters} clusters found — {quality} structure (silhouette = {_fmt(silhouette, 2)})."
    else:
        verdict = f"{n_clusters} clusters identified ({algorithm})."

    body = f"{algorithm} with {n_clusters} clusters."
    if silhouette is not None:
        body += f" Silhouette score = {_fmt(silhouette, 3)} (range: -1 to 1, higher = better-separated clusters)."
    if inertia is not None:
        body += f" Within-cluster sum of squares = {_fmt(inertia, 0)}."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Examine cluster centroids to interpret what each cluster represents. Run the elbow plot to verify the number of clusters is appropriate.",
        "chart_guidance": "Scatter plot shows data colored by cluster assignment. Well-separated clusters indicate meaningful groupings. "
                         "Overlapping clusters may indicate k is too high or the structure is not well-suited to this algorithm.",
    }


@register_template("ml", "pca")
def pca(stats, config):
    n_components = stats.get("n_components")
    explained_var = stats.get("explained_variance_ratio")
    total_var = stats.get("total_variance_explained")
    n_features_orig = stats.get("n_features_original")

    if total_var is not None:
        verdict = f"{n_components} components explain {_pct(total_var)} of variance."
    else:
        verdict = f"PCA reduced to {n_components} components."

    body = f"Principal Component Analysis reduced {n_features_orig or '?'} features to {n_components} components."
    if total_var is not None:
        body += f" Total variance retained: {_pct(total_var)}."
    if explained_var and isinstance(explained_var, (list, tuple)) and len(explained_var) >= 2:
        body += f" PC1 = {_pct(explained_var[0])}, PC2 = {_pct(explained_var[1])}."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Examine loadings to interpret what each component represents. Use the scree plot to verify component count.",
        "chart_guidance": "Scree plot shows variance explained by each component — look for the elbow. "
                         "Biplot shows observations in PC space with variable loadings as arrows — length = importance, angle = correlation.",
    }


@register_template("ml", "shap_explain")
def shap(stats, config):
    top_features = stats.get("top_features", [])
    n_features = stats.get("n_features", 0)
    model = stats.get("model_type", "model")

    if top_features:
        top_str = ", ".join(f[:20] for f in top_features[:3])
        verdict = f"Top drivers: {top_str} (SHAP, {model})."
    else:
        verdict = f"SHAP explanation generated for {model}."

    body = f"SHAP values show each feature's contribution to individual predictions. "
    if n_features:
        body += f"{n_features} features analyzed. "
    body += "Unlike permutation importance, SHAP handles feature interactions correctly."

    return {
        "verdict": verdict,
        "body": body,
        "next_steps": "Focus improvement efforts on the top SHAP features. Check for unexpected drivers that might indicate data leakage.",
        "chart_guidance": "Beeswarm plot: each dot = one observation. X-axis = SHAP value (impact on prediction). "
                         "Color = feature value (red = high, blue = low). Features sorted by overall importance.",
    }
