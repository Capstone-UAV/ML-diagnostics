# -*- coding: utf-8 -*-
"""
Supervised Logistic Regression baseline, replicating the round-based
experiment described in MECC_Powertrain_Anomaly_Detection.pdf (Section 5.1-5.3).

Uses round_data_loader.py to build the same paper-style split as
Autoencoder_Paper_Replication.py:
  - Train: all remaining healthy rounds (not held out for test) + 5 of the
    9 faulty rounds (the paper: faulty data "evenly divided" 5 train / 4 test).
  - Test: the SAME 4 healthy + 4 faulty rounds used to evaluate the
    autoencoder, for a fair, identical-test-set comparison (paper Section 4.5).
"""
import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import MinMaxScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, precision_recall_curve, auc
import joblib

import round_data_loader as rdl
import audio_features as af

SEED = 42
np.random.seed(SEED)

plt.rc('font', size=14)
plt.rc('axes', titlesize=18)
plt.rc('axes', labelsize=16)
plt.rc('xtick', labelsize=14)
plt.rc('ytick', labelsize=14)
plt.rc('legend', fontsize=14)
plt.rc('figure', titlesize=22)

OUTPUT_DIR = os.path.join(rdl.BASE_DIR, "Outputs", "LR_Paper")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# %% Build the paper's round-based split (identical seed/logic as the Autoencoder script,
# so the test set matches exactly)
rounds = rdl.build_round_table(verbose=True)
split, rounds = rdl.get_paper_split(rounds, seed=SEED)

train_healthy_files = rdl.rounds_to_files(split["lr_train_healthy"], rounds)
train_faulty_files = rdl.rounds_to_files(split["lr_train_faulty"], rounds)
test_healthy_files = rdl.rounds_to_files(split["test_healthy"], rounds)
test_faulty_files = rdl.rounds_to_files(split["test_faulty"], rounds)

print(f"\nLR training pool: {len(train_healthy_files)} healthy files "
      f"({len(split['lr_train_healthy'])} rounds) + "
      f"{len(train_faulty_files)} faulty files ({len(split['lr_train_faulty'])} rounds)")
print(f"Test set: {len(test_healthy_files)} healthy files + {len(test_faulty_files)} faulty files "
      "(shared with Autoencoder_Paper_Replication.py)")

# %% Load audio
def load_files(file_ids):
    data = []
    for fid in file_ids:
        audio, sr = af.load_audio_file(rdl.file_audio_path(fid))
        data.append((audio, sr))
    return data

print("Loading training audio...")
train_healthy_data = load_files(train_healthy_files)
train_faulty_data = load_files(train_faulty_files)
print("Loading test audio...")
test_healthy_data = load_files(test_healthy_files)
test_faulty_data = load_files(test_faulty_files)

# %% Synthetic augmentation (training pool only, per-class, per paper Section 4.1)
synthetic_healthy_audio = af.generate_augmented_pool(train_healthy_data, target_pool_size=1000)
synthetic_faulty_audio = af.generate_augmented_pool(train_faulty_data, target_pool_size=1000)

final_train_healthy_audio = train_healthy_data + synthetic_healthy_audio
final_train_faulty_audio = train_faulty_data + synthetic_faulty_audio

print(f"Augmented training pool: {len(final_train_healthy_audio)} healthy, "
      f"{len(final_train_faulty_audio)} faulty")

# %% Spectrograms + windowing (flattened for Logistic Regression)
def window_and_flatten_pool(audio_pool, label_value):
    X_windows, y_windows = [], []
    for audio, sr in audio_pool:
        spec = af.get_mel_spectrogram_image(audio, sr)
        for i in range(0, spec.shape[1] - af.WINDOW_LENGTH + 1, af.STRIDE):
            window = spec[:, i:i + af.WINDOW_LENGTH]
            if window.shape == (af.N_MELS, af.WINDOW_LENGTH):
                X_windows.append(window.T.flatten())
                y_windows.append(label_value)
    return np.array(X_windows), np.array(y_windows)

X_train_h, y_train_h = window_and_flatten_pool(final_train_healthy_audio, 0)
X_train_f, y_train_f = window_and_flatten_pool(final_train_faulty_audio, 1)

X_train = np.concatenate((X_train_h, X_train_f), axis=0)
y_train = np.concatenate((y_train_h, y_train_f), axis=0)

X_test_h, y_test_h = window_and_flatten_pool(test_healthy_data, 0)
X_test_f, y_test_f = window_and_flatten_pool(test_faulty_data, 1)

X_test = np.concatenate((X_test_h, X_test_f), axis=0)
y_test = np.concatenate((y_test_h, y_test_f), axis=0)

num_windows_per_file = X_test_h.shape[0] // len(test_healthy_data) if len(test_healthy_data) > 0 else 1
y_test_files = np.concatenate((np.zeros(len(test_healthy_data)), np.ones(len(test_faulty_data))), axis=0)
test_track_filenames = test_healthy_files + test_faulty_files

scaler = MinMaxScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# %% Train Logistic Regression
print("Training Logistic Regression Model...")
lr_model = LogisticRegression(max_iter=1000, random_state=SEED, solver='lbfgs')
lr_model.fit(X_train_scaled, y_train)

joblib.dump(lr_model, os.path.join(OUTPUT_DIR, 'LogisticRegression_Paper.pkl'))
joblib.dump(scaler, os.path.join(OUTPUT_DIR, 'scaler.pkl'))
print(f"Model and scaler saved to {OUTPUT_DIR}")

# %% Evaluation
window_probs = lr_model.predict_proba(X_test_scaled)[:, 1]
file_scores = np.array([
    np.mean(window_probs[i * num_windows_per_file:(i + 1) * num_windows_per_file])
    for i in range(len(y_test_files))
])
y_pred_files = (file_scores > 0.5).astype(int)

current_precision = precision_score(y_test_files, y_pred_files)
current_recall = recall_score(y_test_files, y_pred_files)

precision, recall, _ = precision_recall_curve(y_test_files, file_scores)
pr_auc = auc(recall, precision)

plt.figure(figsize=(11, 7))
plt.plot(recall, precision, label=f'PR Curve (AUC = {pr_auc:.4f})', color='teal', linewidth=3)
plt.scatter(current_recall, current_precision, color='red', s=150, zorder=5, label='Active Threshold')
plt.text(current_recall - 0.28, current_precision - 0.08,
         f'Precision: {current_precision:.4f}\nRecall: {current_recall:.4f}',
         color='black', weight='bold', fontsize=13,
         bbox=dict(facecolor='white', alpha=0.8, boxstyle='round,pad=0.5'))
plt.xlabel('Recall', labelpad=10)
plt.ylabel('Precision', labelpad=10)
plt.title('Logistic Regression Precision-Recall Curve', pad=15)
plt.legend(loc='lower left')
plt.grid(True, linestyle='--', alpha=0.7)
plt.xlim([-0.05, 1.05])
plt.ylim([0.45, 1.05])
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'pr_curve.png'))
plt.show()

cm = confusion_matrix(y_test_files, y_pred_files)
plt.figure(figsize=(9, 7))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Healthy', 'Faulty'],
            yticklabels=['Healthy', 'Faulty'],
            annot_kws={"size": 18, "weight": "bold"})
plt.title('Logistic Regression Confusion Matrix', pad=15)
plt.xlabel('Predicted Label', labelpad=10)
plt.ylabel('True Label', labelpad=10)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'confusion_matrix.png'))
plt.show()

false_positives, false_negatives = [], []
for idx in range(len(y_test_files)):
    if y_test_files[idx] == 0 and y_pred_files[idx] == 1:
        false_positives.append(test_track_filenames[idx])
    elif y_test_files[idx] == 1 and y_pred_files[idx] == 0:
        false_negatives.append(test_track_filenames[idx])

print("\n" + "=" * 40)
print("       LOGISTIC REGRESSION METRICS     ")
print("=" * 40)
print(f"Precision Score: {current_precision:.4f}")
print(f"Recall Score:    {current_recall:.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print("=" * 40)

print(f"\nFalse Positives (Healthy called Faulty): {len(false_positives)}")
print("Files:", sorted(false_positives) if false_positives else "None!")
print(f"\nFalse Negatives (Faulty called Healthy): {len(false_negatives)}")
print("Files:", sorted(false_negatives) if false_negatives else "None!")
print("=" * 40)
