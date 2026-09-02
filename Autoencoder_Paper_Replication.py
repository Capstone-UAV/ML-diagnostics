# -*- coding: utf-8 -*-
"""
Semi-supervised 1D Convolutional Autoencoder, replicating the round-based
experiment described in MECC_Powertrain_Anomaly_Detection.pdf (Sections 4.3-4.5).

Unlike Final_Autoencoder_Arizona.py (which used a flat H/F file-number cutoff
on a different, unstructured dataset), this script uses round_data_loader.py
to build the train/test split the paper actually describes:
  - Train (+val): 13 healthy ROUNDS (117 files), matching the paper's test of
    whether a healthy manifold can be learned from limited nominal data.
  - Test: 4 healthy rounds + 4 faulty rounds (36 + 36 = 72 files), held out
    from training entirely and shared with the LR baseline for fair comparison.
Threshold is the 95th percentile of the training reconstruction error, per
paper Section 4.4 (the earlier Arizona script used an 89th/91st percentile
tuned for a different dataset -- 95th is what this paper reports).
"""
import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import tensorflow as tf
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models
from sklearn.metrics import confusion_matrix, precision_score, recall_score, precision_recall_curve, auc
import joblib

import round_data_loader as rdl
import audio_features as af

SEED = 42
np.random.seed(SEED)
tf.random.set_seed(SEED)

plt.rc('font', size=14)
plt.rc('axes', titlesize=18)
plt.rc('axes', labelsize=16)
plt.rc('xtick', labelsize=14)
plt.rc('ytick', labelsize=14)
plt.rc('legend', fontsize=14)
plt.rc('figure', titlesize=22)

OUTPUT_DIR = os.path.join(rdl.BASE_DIR, "Outputs", "Autoencoder_Paper")
os.makedirs(OUTPUT_DIR, exist_ok=True)

THRESHOLD_PERCENTILE = 95  # per paper Section 4.4

# %% Build the paper's round-based split
rounds = rdl.build_round_table(verbose=True)
split, rounds = rdl.get_paper_split(rounds, seed=SEED)

train_healthy_files = rdl.rounds_to_files(split["ae_train_healthy"], rounds)
test_healthy_files = rdl.rounds_to_files(split["test_healthy"], rounds)
test_faulty_files = rdl.rounds_to_files(split["test_faulty"], rounds)

print(f"\nAE training pool: {len(train_healthy_files)} original healthy files "
      f"({len(split['ae_train_healthy'])} rounds)")
print(f"Test set: {len(test_healthy_files)} healthy files + {len(test_faulty_files)} faulty files")

# %% Load audio
def load_files(file_ids):
    data = []
    for fid in file_ids:
        audio, sr = af.load_audio_file(rdl.file_audio_path(fid))
        data.append((audio, sr))
    return data

print("Loading training audio...")
train_healthy_data = load_files(train_healthy_files)
print("Loading test audio...")
test_healthy_data = load_files(test_healthy_files)
test_faulty_data = load_files(test_faulty_files)

# %% Synthetic augmentation (training pool only, per paper Section 4.1)
synthetic_train_audio = af.generate_augmented_pool(train_healthy_data, target_pool_size=1000)
print(f"Generated {len(synthetic_train_audio)} synthetic augmented healthy samples")

healthy_train_pool_audio = train_healthy_data + synthetic_train_audio

# %% Spectrograms + 80/20 train/val split (file level, matching original pipeline)
healthy_x_img = np.array([af.get_mel_spectrogram_image(a, s) for a, s in healthy_train_pool_audio])
scaler = MinMaxScaler()
healthy_x_img_norm = scaler.fit_transform(
    healthy_x_img.reshape(-1, af.N_MELS * af.MAX_TIME_FRAMES)
).reshape(-1, af.N_MELS, af.MAX_TIME_FRAMES)

X_train, X_val = train_test_split(healthy_x_img_norm, test_size=0.2, random_state=SEED)

# %% Test features
X_test_h_raw = np.array([af.get_mel_spectrogram_image(a, s) for a, s in test_healthy_data])
X_test_h = scaler.transform(X_test_h_raw.reshape(-1, af.N_MELS * af.MAX_TIME_FRAMES)).reshape(-1, af.N_MELS, af.MAX_TIME_FRAMES)

X_test_f_raw = np.array([af.get_mel_spectrogram_image(a, s) for a, s in test_faulty_data])
X_test_f = scaler.transform(X_test_f_raw.reshape(-1, af.N_MELS * af.MAX_TIME_FRAMES)).reshape(-1, af.N_MELS, af.MAX_TIME_FRAMES)

X_test = np.concatenate((X_test_h, X_test_f), axis=0)
y_test = np.concatenate((np.zeros(len(test_healthy_data)), np.ones(len(test_faulty_data))), axis=0)
test_track_filenames = test_healthy_files + test_faulty_files

# %% Windowing
def window_data(data):
    windows = []
    for spec in data:
        for i in range(0, spec.shape[1] - af.WINDOW_LENGTH + 1, af.STRIDE):
            window = spec[:, i:i + af.WINDOW_LENGTH]
            if window.shape == (af.N_MELS, af.WINDOW_LENGTH):
                windows.append(window.T)
    return np.array(windows)

x_windows_train = window_data(X_train)
x_windows_val = window_data(X_val)
x_windows_test = window_data(X_test)

# %% Model (identical architecture to paper Section 4.3)
def create_autoencoder(input_dim):
    inputs = layers.Input(shape=(input_dim, af.N_MELS))
    x = layers.Conv1D(128, 3, activation='relu', padding='same')(inputs)
    x = layers.Conv1D(64, 3, activation='relu', padding='same')(x)
    x = layers.Conv1D(32, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(32, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(64, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(128, 3, activation='relu', padding='same')(x)
    outputs = layers.Conv1D(af.N_MELS, 3, activation='sigmoid', padding='same')(x)
    return models.Model(inputs, outputs)

autoencoder = create_autoencoder(x_windows_train.shape[1])
autoencoder.compile(optimizer='adam', loss='mse')

history = autoencoder.fit(
    x_windows_train, x_windows_train,
    validation_data=(x_windows_val, x_windows_val),
    epochs=100, batch_size=10, verbose=1
)

# %% Save model assets
autoencoder.save(os.path.join(OUTPUT_DIR, 'Autoencoder_Paper.h5'))
joblib.dump(scaler, os.path.join(OUTPUT_DIR, 'scaler.pkl'))

train_recon = autoencoder.predict(x_windows_train)
train_error = np.mean(np.square(x_windows_train - train_recon), axis=(1, 2))
threshold_optimal = np.percentile(train_error, THRESHOLD_PERCENTILE)

with open(os.path.join(OUTPUT_DIR, 'threshold.txt'), 'w') as f:
    f.write(str(threshold_optimal))

print(f"Model, scaler, and {THRESHOLD_PERCENTILE}th-percentile threshold saved to {OUTPUT_DIR}")

# %% Evaluation
plt.figure(figsize=(11, 7))
plt.plot(history.history['loss'], label='Train Loss', color='blue', linewidth=2.5)
plt.plot(history.history['val_loss'], label='Validation Loss', color='orange', linewidth=2.5)
plt.xlabel('Epochs', labelpad=10)
plt.ylabel('Mean Squared Error (MSE)', labelpad=10)
plt.title('Model Training & Validation Loss Curves', pad=15)
plt.legend(loc='upper right')
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'loss_curves.png'))
plt.show()

X_test_recon = autoencoder.predict(x_windows_test)
num_windows_per_spec = x_windows_test.shape[0] // len(X_test)
recon_error = np.mean(np.square(x_windows_test - X_test_recon), axis=(1, 2))
sample_recon_error = np.array([
    np.mean(recon_error[i * num_windows_per_spec:(i + 1) * num_windows_per_spec])
    for i in range(len(X_test))
])

y_pred = (sample_recon_error > threshold_optimal).astype(int)
current_precision = precision_score(y_test, y_pred)
current_recall = recall_score(y_test, y_pred)

precision, recall, _ = precision_recall_curve(y_test, sample_recon_error)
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
plt.title('Precision-Recall Curve Evaluation', pad=15)
plt.legend(loc='lower left')
plt.grid(True, linestyle='--', alpha=0.7)
plt.xlim([-0.05, 1.05])
plt.ylim([0.45, 1.05])
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'pr_curve.png'))
plt.show()

cm = confusion_matrix(y_test, y_pred)
plt.figure(figsize=(9, 7))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Healthy', 'Faulty'],
            yticklabels=['Healthy', 'Faulty'],
            annot_kws={"size": 18, "weight": "bold"})
plt.title('Confusion Matrix Evaluation', pad=15)
plt.xlabel('Predicted Label', labelpad=10)
plt.ylabel('True Label', labelpad=10)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'confusion_matrix.png'))
plt.show()

false_positives, false_negatives = [], []
for idx in range(len(y_test)):
    if y_test[idx] == 0 and y_pred[idx] == 1:
        false_positives.append(test_track_filenames[idx])
    elif y_test[idx] == 1 and y_pred[idx] == 0:
        false_negatives.append(test_track_filenames[idx])

print("\n" + "=" * 40)
print("             FINAL METRICS             ")
print("=" * 40)
print(f"Precision Score: {current_precision:.4f}")
print(f"Recall Score:    {current_recall:.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print(f"Active Threshold ({THRESHOLD_PERCENTILE}th pct): {threshold_optimal:.6f}")
print("=" * 40)

print(f"\nFalse Positives (Healthy called Faulty): {len(false_positives)}")
print("Files:", sorted(false_positives) if false_positives else "None!")
print(f"\nFalse Negatives (Faulty called Healthy): {len(false_negatives)}")
print("Files:", sorted(false_negatives) if false_negatives else "None!")
print("=" * 40)
