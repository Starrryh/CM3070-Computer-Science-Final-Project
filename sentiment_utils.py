# sentiment_utils.py
"""
Multilingual (Japanese supported) 3-class sentiment analysis.
CardiffNLP twitter-xlm-roberta-base-sentiment:
  LABEL_0 = negative, LABEL_1 = neutral, LABEL_2 = positive
"""
from typing import Dict
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline

_MODEL_ID = "cardiffnlp/twitter-xlm-roberta-base-sentiment"

# Load once at startup
_tokenizer = AutoTokenizer.from_pretrained(_MODEL_ID)
_model = AutoModelForSequenceClassification.from_pretrained(_MODEL_ID)
_pipe = pipeline("sentiment-analysis", model=_model, tokenizer=_tokenizer)

_LABEL_MAP = {"LABEL_0": "negative", "LABEL_1": "neutral", "LABEL_2": "positive"}

def analyze_sentiment(text: str) -> Dict[str, float]:
    """Return the sentiment of the input text as {label, score}"""
    if not text or not text.strip():
        return {"label": "neutral", "score": 0.0}
    truncated = text[:512]
    pred = _pipe(truncated)[0]      # Example: {'label': 'LABEL_2', 'score': 0.98}
    label = _LABEL_MAP.get(pred["label"], pred["label"])
    score = float(pred["score"])
    return {"label": label, "score": score}
