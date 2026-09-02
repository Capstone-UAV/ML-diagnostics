# -*- coding: utf-8 -*-
"""
Created on Sat Jul 11 22:42:35 2026

@author: chawl
"""

# -*- coding: utf-8 -*-
import numpy as np
import os
import re
import librosa
import soundfile as sf
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import MinMaxScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, precision_recall_curve, auc
import joblib

SEED = 42
np.random.seed(SEED)

# Set global matplotlib font sizes to be extra large and legible
plt.rc('font', size=14)          
plt.rc('axes', titlesize=18)     
plt.rc('axes', labelsize=16)     
plt.rc('xtick', labelsize=14)    
plt.rc('ytick', labelsize=14)    
plt.rc('legend', fontsize=14)    
plt.rc('figure', titlesize=22)   

# --- Directories ---
healthy_dir = r"C:\Users\chawl\Downloads\OneDrive_1_7-11-2026\Healthy"
faulty_dir = r"C:\Users\chawl\Downloads\OneDrive_1_7-11-2026\Faulty"

# Output Locations
test_output_dir = r'C:\Users\chawl\OneDrive - University of Cincinnati\Senior Design 1\Prissha\Test_Files'
model_save_dir = r'C:\Users\chawl\OneDrive - University of Cincinnati\Senior Design 1\Prissha\ExpoModel'

for folder in [test_output_dir, model_save_dir]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# %% Load audio files (Memory Optimized)
def load_data(directory, trim_duration=8):
    data, filenames = [], []
    if not os.path.exists(directory):
        print(f"Directory not found: {directory}")
        return data, filenames
    for filename in os.listdir(directory):
        if filename.endswith('.wav') or filename.endswith('.way'):
            file_path = os.path.join(directory, filename)
            audio, sr = librosa.load(file_path, sr=16000, duration=trim_duration)
            data.append((audio, sr))
            filenames.append(filename)
    return data, filenames

print("Loading data...")
all_healthy_data, all_healthy_filenames = load_data(healthy_dir)
all_faulty_data, all_faulty_filenames = load_data(faulty_dir)

# %% Parse and Filter Datasets (Capped up to 072)
num_extractor_h = re.compile(r'H(\d+)')
num_extractor_f = re.compile(r'F(\d+)')

filtered_healthy_data = []
filtered_healthy_filenames = []
for (audio, sr), fname in zip(all_healthy_data, all_healthy_filenames):
    match = num_extractor_h.search(fname)
    if match and int(match.group(1)) <= 72:  # Up to H072
        filtered_healthy_data.append((audio, sr))
        filtered_healthy_filenames.append(fname)

filtered_faulty_data = []
filtered_faulty_filenames = []
for (audio, sr), fname in zip(all_faulty_data, all_faulty_filenames):
    match = num_extractor_f.search(fname)
    if match and int(match.group(1)) <= 72:  # Up to F072
        filtered_faulty_data.append((audio, sr))
        filtered_faulty_filenames.append(fname)

# %% Synthetic Data Generation Logic
def generate_synthetic_data(audio, sr, num_copies=5):
    synthetic_results = []
    for i in range(num_copies):
        augmented_audio = audio.copy()
        if np.random.rand() > 0.5:
            augmented_audio = librosa.effects.time_stretch(augmented_audio, rate=np.random.uniform(0.99, 1.02))
        if np.random.rand() > 0.5:
            n_steps = np.random.uniform(-0.1, 0.1)
            augmented_audio = librosa.effects.pitch_shift(augmented_audio, sr=sr, n_steps=n_steps)
        if np.random.rand() > 0.5:
            noise = np.random.randn(len(augmented_audio)) * np.random.uniform(0.001, 0.002)
            augmented_audio += noise
        synthetic_results.append((augmented_audio, sr))
    return synthetic_results

# --- AUGMENT ALL INITIAL FILES BEFORE ISOLATION ---
synthetic_healthy_audio, synthetic_healthy_filenames = [], []
if len(filtered_healthy_filenames) > 0:
    h_copies = (1000 - len(filtered_healthy_filenames)) // len(filtered_healthy_filenames)
    if h_copies < 1: h_copies = 1
    next_id = 1000
    for audio, sr in filtered_healthy_data:
        for s_audio, s_sr in generate_synthetic_data(audio, sr, num_copies=h_copies):
            synthetic_healthy_audio.append((s_audio, s_sr))
            synthetic_healthy_filenames.append(f"H_synth_{next_id}.wav")
            next_id += 1

synthetic_faulty_audio, synthetic_faulty_filenames = [], []
if len(filtered_faulty_filenames) > 0:
    f_copies = (1000 - len(filtered_faulty_filenames)) // len(filtered_faulty_filenames)
    if f_copies < 1: f_copies = 1
    next_id = 1000
    for audio, sr in filtered_faulty_data:
        for s_audio, s_sr in generate_synthetic_data(audio, sr, num_copies=f_copies):
            synthetic_faulty_audio.append((s_audio, s_sr))
            synthetic_faulty_filenames.append(f"F_synth_{next_id}.wav")
            next_id += 1

# --- POST-AUGMENTATION DATA ISOLATION (Isolating Test Sets) ---
train_healthy_data, train_healthy_filenames = [], []
test_healthy_data, test_healthy_filenames = [], []

for (audio, sr), fname in zip(filtered_healthy_data, filtered_healthy_filenames):
    match = num_extractor_h.search(fname)
    if match and 28 <= int(match.group(1)) <= 63:
        test_healthy_data.append((audio, sr))
        test_healthy_filenames.append(fname)
    else:
        train_healthy_data.append((audio, sr))
        train_healthy_filenames.append(fname)

train_faulty_data, train_faulty_filenames = [], []
test_faulty_data, test_faulty_filenames = [], []

for (audio, sr), fname in zip(filtered_faulty_data, filtered_faulty_filenames):
    match = num_extractor_f.search(fname)
    if match and 1 <= int(match.group(1)) <= 36:
        test_faulty_data.append((audio, sr))
        test_faulty_filenames.append(fname)
    else:
        train_faulty_data.append((audio, sr))
        train_faulty_filenames.append(fname)

# Final Training Pools (Remaining Originals + All Synthetics)
final_train_healthy_audio = train_healthy_data + synthetic_healthy_audio
final_train_faulty_audio = train_faulty_data + synthetic_faulty_audio

print(f"Isolated Test Set: {len(test_healthy_filenames)} Healthy (H028-H063) & {len(test_faulty_filenames)} Faulty (F001-F036)")
print(f"Training Pool Size: {len(final_train_healthy_audio)} Healthy, {len(final_train_faulty_audio)} Faulty")

# %% EXPORT TEST FILES TO DISK
print(f"Exporting isolated test files to: {test_output_dir}")
for (audio, sr), fname in zip(test_healthy_data, test_healthy_filenames):
    sf.write(os.path.join(test_output_dir, fname), audio, sr)
for (audio, sr), fname in zip(test_faulty_data, test_faulty_filenames):
    sf.write(os.path.join(test_output_dir, fname), audio, sr)

# %% Process Spectrograms & Windowing Functions
def get_mel_spectrogram_image(audio, sr, max_time_frames=44, n_mels=128):
    mel_spectrogram = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=n_mels, fmax=8000)
    mel_spectrogram_db = librosa.power_to_db(mel_spectrogram, ref=np.max)
    mel_spectrogram_db = (mel_spectrogram_db - mel_spectrogram_db.min()) / (mel_spectrogram_db.max() - mel_spectrogram_db.min() + 1e-6)
    if mel_spectrogram_db.shape[1] < max_time_frames:
        padding = np.zeros((n_mels, max_time_frames))
        padding[:, :mel_spectrogram_db.shape[1]] = mel_spectrogram_db
        return padding
    return mel_spectrogram_db[:, :max_time_frames]

WINDOW_LENGTH, STRIDE = 44, 5
def window_and_flatten_pool(audio_pool, label_value):
    X_windows, y_windows = [], []
    for audio, sr in audio_pool:
        spec = get_mel_spectrogram_image(audio, sr)
        for i in range(0, spec.shape[1] - WINDOW_LENGTH + 1, STRIDE):
            window = spec[:, i:i+WINDOW_LENGTH]
            if window.shape == (128, WINDOW_LENGTH):
                X_windows.append(window.T.flatten()) # Flattened to 1D for Logistic Regression (5632 dimensions)
                y_windows.append(label_value)
    return np.array(X_windows), np.array(y_windows)

# Extract and Window Train Components
X_train_h, y_train_h = window_and_flatten_pool(final_train_healthy_audio, 0)
X_train_f, y_train_f = window_and_flatten_pool(final_train_faulty_audio, 1)

X_train = np.concatenate((X_train_h, X_train_f), axis=0)
y_train = np.concatenate((y_train_h, y_train_f), axis=0)

# Extract and Window Test Components
X_test_h, y_test_h = window_and_flatten_pool(test_healthy_data, 0)
X_test_f, y_test_f = window_and_flatten_pool(test_faulty_data, 1)

X_test = np.concatenate((X_test_h, X_test_f), axis=0)
y_test = np.concatenate((y_test_h, y_test_f), axis=0)

# Build a mapping array to scale back patch window votes to original full file predictions
num_windows_per_file = X_test_h.shape[0] // len(test_healthy_data) if len(test_healthy_data) > 0 else 1
y_test_files = np.concatenate((np.zeros(len(test_healthy_data)), np.ones(len(test_faulty_data))), axis=0)
test_track_filenames = test_healthy_filenames + test_faulty_filenames

# Scale Features
scaler = MinMaxScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# %% Train Logistic Regression Model
print("Training Logistic Regression Model...")
lr_model = LogisticRegression(max_iter=1000, random_state=SEED, solver='lbfgs')
lr_model.fit(X_train_scaled, y_train)

# %% Save Model Assets
joblib.dump(lr_model, os.path.join(model_save_dir, 'LogisticRegression_Final.pkl'))
joblib.dump(scaler, os.path.join(model_save_dir, 'scaler.pkl'))
print(f"Model and Scaler successfully saved to {model_save_dir}")

# %% EVALUATIONS & PLOTS

# Get raw positive-class anomaly prediction probabilities per window
window_probs = lr_model.predict_proba(X_test_scaled)[:, 1]

# Average window probabilities up to structural file-level scores
file_scores = np.array([np.mean(window_probs[i*num_windows_per_file:(i+1)*num_windows_per_file]) for i in range(len(y_test_files))])

# Apply decision boundary assignment
y_pred_files = (file_scores > 0.5).astype(int)

current_precision = precision_score(y_test_files, y_pred_files)
current_recall = recall_score(y_test_files, y_pred_files)

# 1. Precision-Recall Curve (Clean Line + Dynamic Label Metrics)
precision, recall, _ = precision_recall_curve(y_test_files, file_scores)
pr_auc = auc(recall, precision)

plt.figure(figsize=(11, 7))
plt.plot(recall, precision, label=f'PR Curve (AUC = {pr_auc:.4f})', color='teal', linewidth=3)
plt.scatter(current_recall, current_precision, color='red', s=150, zorder=5, label='Active Threshold')

# Placement offset to avoid hiding the precision line paths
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
plt.show()

# 2. Confusion Matrix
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
plt.show()

# --- Identifying Misclassified Files ---
false_positives = [] 
false_negatives = [] 

for idx in range(len(y_test_files)):
    true_label = y_test_files[idx]
    pred_label = y_pred_files[idx]
    filename = test_track_filenames[idx]
    
    if true_label == 0 and pred_label == 1:
        false_positives.append(filename)
    elif true_label == 1 and pred_label == 0:
        false_negatives.append(filename)

# Terminal Outputs
print("\n" + "="*40)
print("       LOGISTIC REGRESSION METRICS     ")
print("="*40)
print(f"Precision Score: {current_precision:.4f}")
print(f"Recall Score:    {current_recall:.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print("="*40)

print("\n" + "="*40)
print("          MISCLASSIFIED FILES          ")
print("="*40)
print(f"False Positives (Healthy items called Faulty) count: {len(false_positives)}")
if false_positives:
    print("Files:", sorted(false_positives))
else:
    print("None!")

print(f"\nFalse Negatives (Faulty items called Healthy) count: {len(false_negatives)}")
if false_negatives:
    print("Files:", sorted(false_negatives))
else:
    print("None!")
print("="*40)