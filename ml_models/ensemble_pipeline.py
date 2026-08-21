import json
import math
import os
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler

try:
    from xgboost import XGBClassifier  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    XGBClassifier = None

try:
    import tensorflow as tf  # type: ignore
    from tensorflow.keras import Sequential  # type: ignore
    from tensorflow.keras.layers import Dense, LSTM, InputLayer  # type: ignore
    from tensorflow.keras.callbacks import EarlyStopping  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    tf = None
    Sequential = None
    Dense = None
    LSTM = None
    InputLayer = None
    EarlyStopping = None


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")
ARTIFACT_DIR = os.path.join(BASE_DIR, "ml_models", "ensemble_artifacts")

LIVE_FEATURES = [
    "packet_rate",
    "byte_rate",
    "avg_pkt_size",
    "port_dst",
    "tcp_flags",
    "flow_duration",
    "protocol",
]

ATTACK_FAMILIES = [
    "Normal",
    "DDoS",
    "DoS",
    "PortScan",
    "Bot",
    "BruteForce",
    "WebAttack",
    "Infiltration",
    "Heartbleed",
    "Other",
]


@dataclass
class TrainingArtifacts:
    feature_columns: List[str]
    class_labels: List[str]
    report: Dict[str, object]
    best_classifier_name: str
    best_anomaly_name: str


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _normalize_cicids_label(value: object) -> str:
    label = str(value).strip().lower()

    if not label or label == "nan":
        return "Other"
    if label == "benign" or label == "normal":
        return "Normal"
    if "ddos" in label:
        return "DDoS"
    if "dos" in label:
        return "DoS"
    if "portscan" in label or "port scan" in label:
        return "PortScan"
    if "bot" in label:
        return "Bot"
    if "bruteforce" in label or "brute force" in label or "ssh" in label or "ftp" in label:
        return "BruteForce"
    if "webattack" in label or "web attack" in label:
        return "WebAttack"
    if "infiltration" in label or "infiltr" in label:
        return "Infiltration"
    if "heartbleed" in label:
        return "Heartbleed"
    return "Other"


def _safe_float(value: object, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        if isinstance(value, str) and not value.strip():
            return default
        return float(value)
    except Exception:
        return default


def _protocol_to_number(value: object) -> float:
    text = str(value).strip().upper()
    if text in {"6", "TCP"}:
        return 0.0
    if text in {"17", "UDP"}:
        return 1.0
    return 2.0


def _feature_engineer_df(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    column_map = {
        "packet_rate": ["Flow.Packets.s", "flow_packets_s", "packet_rate"],
        "byte_rate": ["Flow.Bytes.s", "flow_bytes_s", "byte_rate"],
        "avg_pkt_size": ["Packet.Length.Mean", "packet_size", "avg_pkt_size"],
        "port_dst": ["Destination.Port", "dst_port", "port_dst"],
        "flow_duration": ["Flow.Duration", "flow_duration", "transmission_time"],
        "protocol": ["Protocol", "protocol", "protocol_type", "ProtocolName"],
    }

    for feature_name, candidates in column_map.items():
        source = None
        for candidate in candidates:
            if candidate in df.columns:
                source = candidate
                break

        if source is None:
            if feature_name == "protocol":
                out[feature_name] = 2.0
            else:
                out[feature_name] = 0.0
            continue

        if feature_name == "protocol":
            out[feature_name] = df[source].map(_protocol_to_number)
        else:
            out[feature_name] = pd.to_numeric(df[source], errors="coerce").fillna(0.0)

    if "tcp_flags" in df.columns:
        out["tcp_flags"] = pd.to_numeric(df["tcp_flags"], errors="coerce").fillna(0.0)
    else:
        flag_cols = [c for c in df.columns if c.endswith(".Flag.Count")]
        if flag_cols:
            out["tcp_flags"] = df[flag_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).sum(axis=1)
        else:
            out["tcp_flags"] = 0.0

    return out[LIVE_FEATURES]


def _load_cicids_sample(csv_path: str, max_rows: int = 120_000, chunk_size: int = 50_000) -> pd.DataFrame:
    chunks = []
    rows_collected = 0
    reader = pd.read_csv(csv_path, chunksize=chunk_size, low_memory=False)

    for chunk in reader:
        if "Label" not in chunk.columns:
            continue

        chunk = chunk.copy()
        chunk["Label"] = chunk["Label"].map(_normalize_cicids_label)
        chunk = chunk[chunk["Label"] != "Other"]

        if chunk.empty:
            continue

        engineered = _feature_engineer_df(chunk)
        engineered["Label"] = chunk["Label"].values

        remaining = max_rows - rows_collected
        if remaining <= 0:
            break

        if len(engineered) > remaining:
            engineered = engineered.sample(n=remaining, random_state=42)

        chunks.append(engineered)
        rows_collected += len(engineered)

        if rows_collected >= max_rows:
            break

    if not chunks:
        raise ValueError(f"No CICIDS-compatible rows found in {csv_path}")

    return pd.concat(chunks, ignore_index=True)


def _load_generic_csv(csv_path: str, target_columns: Optional[List[str]] = None) -> Tuple[pd.DataFrame, str]:
    df = pd.read_csv(csv_path, low_memory=False)

    candidates = target_columns or ["device_type", "User Behavior Class", "Label"]
    target_col = next((col for col in candidates if col in df.columns), None)
    if target_col is None:
        raise ValueError(f"No supported target column found in {csv_path}")

    df = df.copy()
    if target_col == "Label":
        df[target_col] = df[target_col].map(_normalize_cicids_label)
        df = df[df[target_col] != "Other"]
        engineered = _feature_engineer_df(df)
        engineered[target_col] = df[target_col].values
        return engineered, target_col

    if target_col == "User Behavior Class":
        df[target_col] = df[target_col].astype(str)

    numeric_df = df.select_dtypes(include=[np.number]).copy()
    if target_col in numeric_df.columns:
        numeric_df = numeric_df.drop(columns=[target_col])
    numeric_df[target_col] = df[target_col].astype(str).values
    return numeric_df, target_col


def discover_training_data(dataset_dir: str = DATASETS_DIR) -> Tuple[pd.DataFrame, str, str]:
    csv_files = [
        os.path.join(dataset_dir, name)
        for name in sorted(os.listdir(dataset_dir))
        if name.lower().endswith(".csv")
    ]

    if not csv_files:
        raise FileNotFoundError(f"No CSV datasets found in {dataset_dir}")

    cicids_candidate = None
    for path in csv_files:
        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
            header = handle.readline()
        if "Label" in header and "Flow.Packets.s" in header and "Flow.Bytes.s" in header:
            cicids_candidate = path
            break

    if cicids_candidate:
        return _load_cicids_sample(cicids_candidate), "Label", cicids_candidate

    for path in csv_files:
        try:
            df, target_col = _load_generic_csv(path)
            if target_col:
                return df, target_col, path
        except Exception:
            continue

    raise ValueError("No compatible dataset schema was found in the datasets folder.")


def _build_lstm_sequences(X: np.ndarray, y: np.ndarray, sequence_length: int = 5) -> Tuple[np.ndarray, np.ndarray]:
    if len(X) <= sequence_length:
        raise ValueError("Not enough rows to build LSTM sequences.")

    xs = []
    ys = []
    for idx in range(sequence_length, len(X)):
        xs.append(X[idx - sequence_length : idx])
        ys.append(y[idx])
    return np.asarray(xs), np.asarray(ys)


class EnsemblePipeline:
    def __init__(self):
        self.feature_columns = LIVE_FEATURES.copy()
        self.class_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        self.imputer = SimpleImputer(strategy="median")
        self.rf_model = RandomForestClassifier(
            n_estimators=200,
            random_state=42,
            class_weight="balanced_subsample",
            n_jobs=1,
        )
        self.xgb_model = None
        self.lstm_model = None
        self.isolation_model = IsolationForest(
            contamination=0.08,
            random_state=42,
            n_estimators=200,
        )
        self.autoencoder = MLPRegressor(
            hidden_layer_sizes=(64, 32, 64),
            activation="relu",
            solver="adam",
            max_iter=80,
            random_state=42,
        )
        self.autoencoder_threshold = 0.0
        self.best_classifier_name = "RandomForest"
        self.best_anomaly_name = "IsolationForest"

    def _prepare_xy(self, df: pd.DataFrame, target_col: str) -> Tuple[pd.DataFrame, np.ndarray]:
        X = df[self.feature_columns].copy()
        X = X.apply(pd.to_numeric, errors="coerce")
        X = X.replace([np.inf, -np.inf], np.nan)
        y = df[target_col].astype(str).values
        return X, y

    def _fit_preprocessor(self, X_train: pd.DataFrame) -> np.ndarray:
        imputed = self.imputer.fit_transform(X_train)
        scaled = self.scaler.fit_transform(imputed)
        return scaled

    def _transform(self, X: pd.DataFrame) -> np.ndarray:
        imputed = self.imputer.transform(X)
        return self.scaler.transform(imputed)

    def _train_xgb(self, X_train: np.ndarray, y_train: np.ndarray):
        if XGBClassifier is None:
            return None

        model = XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=1,
        )
        model.fit(X_train, y_train)
        return model

    def _train_lstm(self, X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray, y_test: np.ndarray):
        if tf is None:
            return None

        seq_len = 5
        try:
            train_x, train_y = _build_lstm_sequences(X_train, y_train, seq_len)
            test_x, test_y = _build_lstm_sequences(X_test, y_test, seq_len)
        except ValueError:
            return None

        num_classes = len(self.class_encoder.classes_)
        y_train_oh = tf.keras.utils.to_categorical(train_y, num_classes=num_classes)
        y_test_oh = tf.keras.utils.to_categorical(test_y, num_classes=num_classes)

        model = Sequential(
            [
                InputLayer(input_shape=(seq_len, X_train.shape[1])),
                LSTM(64, return_sequences=False),
                Dense(32, activation="relu"),
                Dense(num_classes, activation="softmax"),
            ]
        )
        model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
        callbacks = [EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)]
        model.fit(
            train_x,
            y_train_oh,
            validation_data=(test_x, y_test_oh),
            epochs=12,
            batch_size=256,
            verbose=0,
            callbacks=callbacks,
        )
        return model

    def _measure_latency(self, predict_fn, X: np.ndarray, batch_size: int = 128) -> float:
        if len(X) == 0:
            return 0.0

        sample = X[: min(len(X), batch_size)]
        start = time.perf_counter()
        _ = predict_fn(sample)
        elapsed = time.perf_counter() - start
        return float((elapsed / len(sample)) * 1000.0)

    def _classification_report(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_true, y_pred, average="weighted", zero_division=0
        )
        return {
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
        }

    def train(self, dataset_dir: str = DATASETS_DIR) -> TrainingArtifacts:
        df, target_col, dataset_path = discover_training_data(dataset_dir)
        X, y = self._prepare_xy(df, target_col)

        y_encoded = self.class_encoder.fit_transform(y)

        stratify = y_encoded if len(np.unique(y_encoded)) > 1 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y_encoded,
            test_size=0.2,
            random_state=42,
            stratify=stratify,
        )

        X_train_scaled = self._fit_preprocessor(X_train)
        X_test_scaled = self._transform(X_test)

        self.rf_model.fit(X_train_scaled, y_train)
        rf_pred = self.rf_model.predict(X_test_scaled)
        rf_report = self._classification_report(y_test, rf_pred)
        rf_latency = self._measure_latency(self.rf_model.predict, X_test_scaled)

        xgb_report = None
        xgb_latency = None
        self.xgb_model = self._train_xgb(X_train_scaled, y_train)
        if self.xgb_model is not None:
            xgb_pred = self.xgb_model.predict(X_test_scaled)
            xgb_report = self._classification_report(y_test, xgb_pred)
            xgb_latency = self._measure_latency(self.xgb_model.predict, X_test_scaled)

        lstm_report = None
        lstm_latency = None
        self.lstm_model = self._train_lstm(X_train_scaled, y_train, X_test_scaled, y_test)
        if self.lstm_model is not None:
            seq_len = 5
            test_x_seq, test_y_seq = _build_lstm_sequences(X_test_scaled, y_test, seq_len)
            lstm_pred = np.argmax(self.lstm_model.predict(test_x_seq, verbose=0), axis=1)
            lstm_report = self._classification_report(test_y_seq, lstm_pred)
            lstm_latency = self._measure_latency(
                lambda sample: self.lstm_model.predict(sample, verbose=0),
                test_x_seq,
            )

        benign_mask = y_train == self.class_encoder.transform(["Normal"])[0] if "Normal" in self.class_encoder.classes_ else np.zeros_like(y_train, dtype=bool)
        if benign_mask.any():
            benign_train = X_train_scaled[benign_mask]
        else:
            benign_train = X_train_scaled

        self.isolation_model.fit(benign_train)
        iso_scores = self.isolation_model.decision_function(X_test_scaled)
        iso_pred = (iso_scores < 0.0).astype(int)
        anomaly_true = (y_test != self.class_encoder.transform(["Normal"])[0]).astype(int) if "Normal" in self.class_encoder.classes_ else np.ones_like(y_test)
        iso_report = self._classification_report(anomaly_true, iso_pred)
        iso_latency = self._measure_latency(self.isolation_model.decision_function, X_test_scaled)

        self.autoencoder.fit(benign_train, benign_train)
        auto_reconstruction = self.autoencoder.predict(X_test_scaled)
        auto_error = np.mean(np.square(X_test_scaled - auto_reconstruction), axis=1)
        train_reconstruction = self.autoencoder.predict(benign_train)
        train_error = np.mean(np.square(benign_train - train_reconstruction), axis=1)
        self.autoencoder_threshold = float(np.percentile(train_error, 95))
        auto_pred = (auto_error > self.autoencoder_threshold).astype(int)
        auto_report = self._classification_report(anomaly_true, auto_pred)
        auto_latency = self._measure_latency(self.autoencoder.predict, X_test_scaled)

        classifier_candidates = {"RandomForest": rf_report["f1"]}
        if xgb_report is not None:
            classifier_candidates["XGBoost"] = xgb_report["f1"]
        self.best_classifier_name = max(classifier_candidates, key=classifier_candidates.get)

        anomaly_candidates = {"IsolationForest": iso_report["f1"], "Autoencoder": auto_report["f1"]}
        self.best_anomaly_name = max(anomaly_candidates, key=anomaly_candidates.get)

        reports = {
            "dataset_path": dataset_path,
            "feature_columns": self.feature_columns,
            "class_labels": list(self.class_encoder.classes_),
            "classification": {
                "random_forest": {
                    **rf_report,
                    "latency_ms": rf_latency,
                },
                "xgboost": (
                    {
                        **xgb_report,
                        "latency_ms": xgb_latency,
                    }
                    if xgb_report is not None
                    else {"available": False}
                ),
                "lstm": (
                    {
                        **lstm_report,
                        "latency_ms": lstm_latency,
                    }
                    if lstm_report is not None
                    else {"available": False}
                ),
            },
            "anomaly_detection": {
                "isolation_forest": {
                    **iso_report,
                    "latency_ms": iso_latency,
                },
                "autoencoder": {
                    **auto_report,
                    "latency_ms": auto_latency,
                    "threshold": self.autoencoder_threshold,
                },
            },
            "best_classifier_name": self.best_classifier_name,
            "best_anomaly_name": self.best_anomaly_name,
        }

        self._save_artifacts(reports)
        return TrainingArtifacts(
            feature_columns=self.feature_columns,
            class_labels=list(self.class_encoder.classes_),
            report=reports,
            best_classifier_name=self.best_classifier_name,
            best_anomaly_name=self.best_anomaly_name,
        )

    def _save_artifacts(self, reports: Dict[str, object]) -> None:
        _ensure_dir(ARTIFACT_DIR)

        joblib.dump(self.imputer, os.path.join(ARTIFACT_DIR, "imputer.pkl"))
        joblib.dump(self.scaler, os.path.join(ARTIFACT_DIR, "scaler.pkl"))
        joblib.dump(self.class_encoder, os.path.join(ARTIFACT_DIR, "label_encoder.pkl"))
        joblib.dump(self.rf_model, os.path.join(ARTIFACT_DIR, "random_forest.pkl"))
        joblib.dump(self.isolation_model, os.path.join(ARTIFACT_DIR, "isolation_forest.pkl"))
        joblib.dump(self.autoencoder, os.path.join(ARTIFACT_DIR, "autoencoder.pkl"))

        if self.xgb_model is not None:
            joblib.dump(self.xgb_model, os.path.join(ARTIFACT_DIR, "xgboost.pkl"))

        if self.lstm_model is not None:
            lstm_path = os.path.join(ARTIFACT_DIR, "lstm_model.keras")
            self.lstm_model.save(lstm_path)

        metadata = {
            "feature_columns": self.feature_columns,
            "class_labels": list(self.class_encoder.classes_),
            "autoencoder_threshold": self.autoencoder_threshold,
            "best_classifier_name": self.best_classifier_name,
            "best_anomaly_name": self.best_anomaly_name,
            "reports": reports,
        }
        with open(os.path.join(ARTIFACT_DIR, "metadata.json"), "w", encoding="utf-8") as handle:
            json.dump(metadata, handle, indent=2)

    @classmethod
    def load(cls) -> "EnsemblePipeline":
        pipeline = cls()
        if not os.path.exists(ARTIFACT_DIR):
            return pipeline

        imputer_path = os.path.join(ARTIFACT_DIR, "imputer.pkl")
        scaler_path = os.path.join(ARTIFACT_DIR, "scaler.pkl")
        label_path = os.path.join(ARTIFACT_DIR, "label_encoder.pkl")
        rf_path = os.path.join(ARTIFACT_DIR, "random_forest.pkl")
        iso_path = os.path.join(ARTIFACT_DIR, "isolation_forest.pkl")
        ae_path = os.path.join(ARTIFACT_DIR, "autoencoder.pkl")
        meta_path = os.path.join(ARTIFACT_DIR, "metadata.json")

        if os.path.exists(imputer_path):
            pipeline.imputer = joblib.load(imputer_path)
        if os.path.exists(scaler_path):
            pipeline.scaler = joblib.load(scaler_path)
        if os.path.exists(label_path):
            pipeline.class_encoder = joblib.load(label_path)
        if os.path.exists(rf_path):
            pipeline.rf_model = joblib.load(rf_path)
        if os.path.exists(iso_path):
            pipeline.isolation_model = joblib.load(iso_path)
        if os.path.exists(ae_path):
            pipeline.autoencoder = joblib.load(ae_path)

        if os.path.exists(os.path.join(ARTIFACT_DIR, "xgboost.pkl")):
            pipeline.xgb_model = joblib.load(os.path.join(ARTIFACT_DIR, "xgboost.pkl"))

        lstm_path = os.path.join(ARTIFACT_DIR, "lstm_model.keras")
        if tf is not None and os.path.exists(lstm_path):
            pipeline.lstm_model = tf.keras.models.load_model(lstm_path)

        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as handle:
                metadata = json.load(handle)
            pipeline.feature_columns = metadata.get("feature_columns", LIVE_FEATURES.copy())
            pipeline.autoencoder_threshold = float(metadata.get("autoencoder_threshold", 0.0))
            pipeline.best_classifier_name = metadata.get("best_classifier_name", "RandomForest")
            pipeline.best_anomaly_name = metadata.get("best_anomaly_name", "IsolationForest")

        return pipeline

    def _select_classifier(self):
        if self.best_classifier_name == "XGBoost" and self.xgb_model is not None:
            return self.xgb_model
        return self.rf_model

    def predict(self, flow: Dict[str, object]) -> Dict[str, object]:
        row = {feature: _safe_float(flow.get(feature, 0.0)) for feature in self.feature_columns}
        X = pd.DataFrame([row], columns=self.feature_columns)
        X_scaled = self.scaler.transform(self.imputer.transform(X))

        classifier = self._select_classifier()
        if classifier is self.lstm_model and self.lstm_model is not None:
            proba = self.lstm_model.predict(X_scaled.reshape(1, 1, -1), verbose=0)[0]
            class_index = int(np.argmax(proba))
            threat_type = self.class_encoder.inverse_transform([class_index])[0]
            confidence = float(np.max(proba))
        else:
            predicted = classifier.predict(X_scaled)[0]
            threat_type = self.class_encoder.inverse_transform([int(predicted)])[0]
            proba = classifier.predict_proba(X_scaled)[0] if hasattr(classifier, "predict_proba") else np.array([1.0])
            confidence = float(np.max(proba))

        anomaly_score = float(self.isolation_model.decision_function(X_scaled)[0])
        auto_error = float(np.mean(np.square(X_scaled - self.autoencoder.predict(X_scaled)), axis=1)[0])
        auto_suspicious = auto_error > self.autoencoder_threshold
        is_anomaly = anomaly_score < 0.0 or auto_suspicious

        if anomaly_score < -0.3:
            severity = "Critical"
        elif is_anomaly:
            severity = "Suspicious"
        else:
            severity = "Normal"

        return {
            "anomaly_score": anomaly_score,
            "autoencoder_error": auto_error,
            "threat_type": threat_type,
            "confidence": confidence,
            "severity": severity,
            "is_anomaly": bool(is_anomaly),
        }


def train_ensemble(dataset_dir: str = DATASETS_DIR) -> TrainingArtifacts:
    pipeline = EnsemblePipeline()
    return pipeline.train(dataset_dir=dataset_dir)


def load_ensemble() -> EnsemblePipeline:
    return EnsemblePipeline.load()
