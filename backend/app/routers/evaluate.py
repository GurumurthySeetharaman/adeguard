"""
ADEGuard - Evaluation Router
API endpoints for model evaluation and metrics
"""

from fastapi import APIRouter, Query
from loguru import logger
from typing import Optional, List, Dict
import random

router = APIRouter()

# Evaluation dataset
EVALUATION_DATASET = [
    # Severe cases
    {"text": "Patient died 3 days after vaccination", "label": "severe"},
    {"text": "Required emergency hospitalization due to anaphylactic shock", "label": "severe"},
    {"text": "Life-threatening allergic reaction requiring ICU admission", "label": "severe"},
    {"text": "Patient experienced cardiac arrest and was resuscitated", "label": "severe"},
    {"text": "Severe respiratory failure requiring intubation", "label": "severe"},
    {"text": "Patient had a stroke 24 hours post vaccination", "label": "severe"},
    {"text": "Anaphylaxis with throat swelling requiring epinephrine", "label": "severe"},
    {"text": "Seizures and loss of consciousness requiring hospitalization", "label": "severe"},
    {"text": "Patient went into coma after receiving vaccine", "label": "severe"},
    {"text": "Permanent disability resulting from Guillain-Barre syndrome", "label": "severe"},
    {"text": "Fatal cardiac event following immunization", "label": "severe"},
    {"text": "Emergency room visit for severe allergic reaction with anaphylaxis", "label": "severe"},
    {"text": "Patient hospitalized for 5 days with organ failure", "label": "severe"},
    {"text": "Life threatening breathing difficulties requiring ventilator", "label": "severe"},
    {"text": "Death occurred within 48 hours of vaccination", "label": "severe"},
    
    # Moderate cases
    {"text": "High fever of 103F lasting 3 days requiring medical attention", "label": "moderate"},
    {"text": "Persistent vomiting and nausea for 48 hours", "label": "moderate"},
    {"text": "Chest pain and shortness of breath, saw doctor", "label": "moderate"},
    {"text": "Severe allergic reaction with hives all over body", "label": "moderate"},
    {"text": "Significant swelling at injection site extending to entire arm", "label": "moderate"},
    {"text": "Dizziness and fainting episodes for several days", "label": "moderate"},
    {"text": "Infection at injection site requiring antibiotics", "label": "moderate"},
    {"text": "Severe headache lasting a week with vision changes", "label": "moderate"},
    {"text": "Joint pain and swelling requiring prescription medication", "label": "moderate"},
    {"text": "Difficulty breathing and wheezing treated with steroids", "label": "moderate"},
    {"text": "High fever with body aches requiring doctor visit", "label": "moderate"},
    {"text": "Significant lymph node swelling lasting over a week", "label": "moderate"},
    {"text": "Moderate allergic reaction treated with antihistamines", "label": "moderate"},
    {"text": "Persistent diarrhea and vomiting requiring IV fluids", "label": "moderate"},
    {"text": "Bell's palsy developed after vaccination", "label": "moderate"},
    
    # Mild cases
    {"text": "Mild headache that resolved within 24 hours", "label": "mild"},
    {"text": "Slight soreness at injection site for 2 days", "label": "mild"},
    {"text": "Minor fatigue and tiredness after vaccination", "label": "mild"},
    {"text": "Low grade fever of 99F that went away next day", "label": "mild"},
    {"text": "Small rash near injection site that faded quickly", "label": "mild"},
    {"text": "Mild muscle aches for a day", "label": "mild"},
    {"text": "Slight chills the evening after vaccination", "label": "mild"},
    {"text": "Minor redness and warmth at injection site", "label": "mild"},
    {"text": "Felt tired for a day but recovered fully", "label": "mild"},
    {"text": "Sore arm for 48 hours, nothing else", "label": "mild"},
    {"text": "Mild nausea that passed within hours", "label": "mild"},
    {"text": "Temporary arm pain at injection site", "label": "mild"},
    {"text": "Slight drowsiness after vaccination", "label": "mild"},
    {"text": "Minor body aches that resolved overnight", "label": "mild"},
    {"text": "Brief headache and fatigue, fully recovered", "label": "mild"},
]


def calculate_metrics(y_true: List[str], y_pred: List[str], labels: List[str]) -> Dict:
    """Calculate classification metrics manually."""
    
    # Accuracy
    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    accuracy = correct / len(y_true) if y_true else 0
    
    # Per-class metrics
    per_class = {}
    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == label and p == label)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != label and p == label)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == label and p != label)
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        support = sum(1 for t in y_true if t == label)
        
        per_class[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": support
        }
    
    # Macro averages
    macro_precision = sum(pc["precision"] for pc in per_class.values()) / len(labels)
    macro_recall = sum(pc["recall"] for pc in per_class.values()) / len(labels)
    macro_f1 = sum(pc["f1"] for pc in per_class.values()) / len(labels)
    
    # Weighted averages
    total_support = sum(pc["support"] for pc in per_class.values())
    weighted_f1 = sum(pc["f1"] * pc["support"] for pc in per_class.values()) / total_support if total_support > 0 else 0
    
    # Confusion matrix
    confusion_matrix = [[0 for _ in labels] for _ in labels]
    label_to_idx = {label: idx for idx, label in enumerate(labels)}
    for t, p in zip(y_true, y_pred):
        if t in label_to_idx and p in label_to_idx:
            confusion_matrix[label_to_idx[t]][label_to_idx[p]] += 1
    
    return {
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "per_class": per_class,
        "confusion_matrix": {
            "labels": labels,
            "matrix": confusion_matrix
        }
    }


@router.get("/evaluate")
async def evaluate_model(
    use_transformer: bool = Query(default=True, description="Use transformer model"),
    sample_size: Optional[int] = Query(default=None, description="Limit evaluation samples")
):
    """
    Evaluate the severity classifier and return metrics.
    """
    from app.models.severity import severity_classifier
    
    logger.info(f"Running evaluation (transformer={use_transformer}, samples={sample_size})")
    
    dataset = EVALUATION_DATASET.copy()
    if sample_size and sample_size < len(dataset):
        dataset = random.sample(dataset, sample_size)
    
    y_true = []
    y_pred = []
    predictions = []
    
    for item in dataset:
        text = item["text"]
        true_label = item["label"]
        
        pred_label, confidence, scores = severity_classifier.classify(text, use_transformer=use_transformer)
        
        y_true.append(true_label)
        y_pred.append(pred_label)
        predictions.append({
            "text": text[:80] + "..." if len(text) > 80 else text,
            "true_label": true_label,
            "predicted_label": pred_label,
            "confidence": round(confidence, 3),
            "correct": true_label == pred_label
        })
    
    labels = ["mild", "moderate", "severe"]
    metrics = calculate_metrics(y_true, y_pred, labels)
    
    correct = sum(1 for p in predictions if p["correct"])
    metrics["summary"] = {
        "total_samples": len(dataset),
        "correct_predictions": correct,
        "incorrect_predictions": len(dataset) - correct,
        "model_type": severity_classifier.get_model_info()["method"]
    }
    
    # Generate text report
    report = generate_report(metrics)
    
    logger.info(f"Evaluation complete: Macro F1 = {metrics['macro_f1']}, Weighted F1 = {metrics['weighted_f1']}")
    
    return {
        "status": "success",
        "metrics": metrics,
        "report": report,
        "predictions": predictions[:10]  # Return first 10 for preview
    }


def generate_report(metrics: Dict) -> str:
    """Generate a formatted text report."""
    lines = [
        "=" * 60,
        "ADEGUARD SEVERITY CLASSIFICATION REPORT",
        "=" * 60,
        f"\nModel: {metrics['summary']['model_type']}",
        f"Total Samples: {metrics['summary']['total_samples']}",
        f"Correct: {metrics['summary']['correct_predictions']}",
        f"Incorrect: {metrics['summary']['incorrect_predictions']}",
        "\n" + "-" * 60,
        "OVERALL METRICS",
        "-" * 60,
        f"Accuracy:         {metrics['accuracy']:.2%}",
        f"Macro F1-Score:   {metrics['macro_f1']:.2%}",
        f"Weighted F1:      {metrics['weighted_f1']:.2%}",
        f"Macro Precision:  {metrics['macro_precision']:.2%}",
        f"Macro Recall:     {metrics['macro_recall']:.2%}",
        "\n" + "-" * 60,
        "PER-CLASS METRICS",
        "-" * 60,
        f"{'Class':<12} {'Precision':<12} {'Recall':<12} {'F1':<12} {'Support':<10}",
        "-" * 60,
    ]
    
    for label in ["mild", "moderate", "severe"]:
        pc = metrics["per_class"][label]
        lines.append(f"{label:<12} {pc['precision']:<12.2%} {pc['recall']:<12.2%} {pc['f1']:<12.2%} {pc['support']:<10}")
    
    lines.extend([
        "\n" + "-" * 60,
        "CONFUSION MATRIX",
        "-" * 60,
        f"{'':12} {'mild':>10} {'moderate':>10} {'severe':>10}  (predicted)",
    ])
    
    cm = metrics["confusion_matrix"]["matrix"]
    for i, label in enumerate(["mild", "moderate", "severe"]):
        lines.append(f"{label:<12} {cm[i][0]:>10} {cm[i][1]:>10} {cm[i][2]:>10}")
    
    lines.extend(["(actual)", "=" * 60])
    
    return "\n".join(lines)


@router.get("/evaluate/dataset")
async def get_evaluation_dataset():
    """Get the evaluation dataset."""
    return {
        "dataset": EVALUATION_DATASET,
        "total_samples": len(EVALUATION_DATASET),
        "distribution": {
            "mild": sum(1 for d in EVALUATION_DATASET if d["label"] == "mild"),
            "moderate": sum(1 for d in EVALUATION_DATASET if d["label"] == "moderate"),
            "severe": sum(1 for d in EVALUATION_DATASET if d["label"] == "severe"),
        }
    }