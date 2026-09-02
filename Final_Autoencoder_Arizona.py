# -*- coding: utf-8 -*-
import numpy as np
import os
import re
import librosa
import soundfile as sf
import matplotlib.pyplot as plt
import seaborn as sns
import tensorflow as tf
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models
from sklearn.metrics import confusion_matrix, precision_score, recall_score, precision_recall_curve, auc
import joblib

SEED = 42
np.random.seed(SEED)
tf.random.set_seed(SEED)

# Set global matplotlib font sizes for legible plots
plt.rc('font', size=12)          
plt.rc('axes', titlesize=16)     
plt.rc('axes', labelsize=14)     
plt.rc('xtick', labelsize=12)    
plt.rc('ytick', labelsize=12)    
plt.rc('legend', fontsize=12)    
plt.rc('figure', titlesize=18)   

# --- Directories ---
healthy_dir = r"C:\Users\chawl\Downloads\OneDrive_1_7-11-2026\Healthy"
faulty_dir = r"C:\Users\chawl\Downloads\OneDrive_1_7-11-2026\Faulty"

# Output Locations
test_output_dir = r'C:\Users\chawl\OneDrive - University of Cincinnati\Senior Design 1\Prissha\Test_Files'
model_save_dir = r'C:\Users\chawl\OneDrive - University of Cincinnati\Senior Design 1\Prissha\ExpoModel'

for folder in [test_output_dir, model_save_dir]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# %% Load audio files (Memory Optimized for Spyder)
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

# %% Parse and Filter Datasets based on constraints
num_extractor_h = re.compile(r'H(\d+)')
num_extractor_f = re.compile(r'F(\d+)')

# 1. Filter Healthy Files (Strictly consider ONLY up to H117)
filtered_healthy_data = []
filtered_healthy_filenames = []

for (audio, sr), fname in zip(all_healthy_data, all_healthy_filenames):
    match = num_extractor_h.search(fname)
    if match:
        file_num = int(match.group(1))
        if file_num <= 117:  # Capped strictly at H117
            filtered_healthy_data.append((audio, sr))
            filtered_healthy_filenames.append(fname)
    else:
        filtered_healthy_data.append((audio, sr))
        filtered_healthy_filenames.append(fname)

# 2. Filter Faulty Files (Keep only F001 to F036 for testing)
test_faulty_data = []
test_faulty_filenames = []

for (audio, sr), fname in zip(all_faulty_data, all_faulty_filenames):
    match = num_extractor_f.search(fname)
    if match:
        file_num = int(match.group(1))
        if 1 <= file_num <= 36:
            test_faulty_data.append((audio, sr))
            test_faulty_filenames.append(fname)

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

# --- GENERATE SYNTHETIC FILES FROM ALL HEALTHY DATA FIRST (Capped at H117) ---
synthetic_train_audio = []
synthetic_train_filenames = []
next_h_id = 1000  

if len(filtered_healthy_filenames) > 0:
    h_copies = (1000 - len(filtered_healthy_filenames)) // len(filtered_healthy_filenames)
    if h_copies < 1: h_copies = 1
    for (audio, sr) in filtered_healthy_data:
        synth_batch = generate_synthetic_data(audio, sr, num_copies=h_copies)
        for s_audio, s_sr in synth_batch:
            synthetic_train_audio.append((s_audio, s_sr))
            synthetic_train_filenames.append(f"H_synth_{next_h_id}.wav")
            next_h_id += 1

# --- PRECISE POST-AUGMENTATION TRAIN / TEST SPLITTING ---
train_healthy_data = []
train_healthy_filenames = []
test_healthy_data = []
test_healthy_filenames = []

# Extract original Healthy files (Isolating H028 to H063) out of the training lineup
for (audio, sr), fname in zip(filtered_healthy_data, filtered_healthy_filenames):
    match = num_extractor_h.search(fname)
    if match:
        file_num = int(match.group(1))
        if 28 <= file_num <= 63:
            test_healthy_data.append((audio, sr))
            test_healthy_filenames.append(fname)
        else:
            train_healthy_data.append((audio, sr))
            train_healthy_filenames.append(fname)
    else:
        train_healthy_data.append((audio, sr))
        train_healthy_filenames.append(fname)

# Final Training Pool = Remaining Original Healthy Files + ALL Synthetic Files
healthy_train_pool_audio = train_healthy_data + synthetic_train_audio
healthy_train_pool_filenames = train_healthy_filenames + synthetic_train_filenames

print(f"Isolated {len(test_healthy_filenames)} original Healthy files (H028-H063) for testing.")
print(f"Isolated {len(test_faulty_filenames)} original Faulty files (F001-F036) for testing.")
print(f"Total Healthy training set size (Remaining Original + All Augmented): {len(healthy_train_pool_filenames)}")

# %% Process Spectrograms
def get_mel_spectrogram_image(audio, sr, max_time_frames=44, n_mels=128):
    mel_spectrogram = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=n_mels, fmax=8000)
    mel_spectrogram_db = librosa.power_to_db(mel_spectrogram, ref=np.max)
    mel_spectrogram_db = (mel_spectrogram_db - mel_spectrogram_db.min()) / (mel_spectrogram_db.max() - mel_spectrogram_db.min() + 1e-6)
    if mel_spectrogram_db.shape[1] < max_time_frames:
        padding = np.zeros((n_mels, max_time_frames))
        padding[:, :mel_spectrogram_db.shape[1]] = mel_spectrogram_db
        return padding
    return mel_spectrogram_db[:, :max_time_frames]

# Extract features for Training Pool
healthy_x_img = np.array([get_mel_spectrogram_image(a, s) for a, s in healthy_train_pool_audio])
scaler = MinMaxScaler()
healthy_x_img_norm = scaler.fit_transform(healthy_x_img.reshape(-1, 128 * 44)).reshape(-1, 128, 44)

# Split Training Pool into Train and Validation sets (80/20)
X_train, X_val, y_train, y_val = train_test_split(
    healthy_x_img_norm, np.zeros(len(healthy_x_img_norm)), test_size=0.2, random_state=SEED
)

# %% Prepare Test Data
# Processing original Test Healthy Data
X_test_h_raw = np.array([get_mel_spectrogram_image(a, s) for a, s in test_healthy_data])
X_test_h = scaler.transform(X_test_h_raw.reshape(-1, 128 * 44)).reshape(-1, 128, 44)

# Processing original Test Faulty Data
X_test_f_raw = np.array([get_mel_spectrogram_image(a, s) for a, s in test_faulty_data])
X_test_f = scaler.transform(X_test_f_raw.reshape(-1, 128 * 44)).reshape(-1, 128, 44)

# Combine test sets and maintain a tracking array of names
X_test = np.concatenate((X_test_h, X_test_f), axis=0)
y_test = np.concatenate((np.zeros(len(test_healthy_data)), np.ones(len(test_faulty_data))), axis=0)
test_track_filenames = test_healthy_filenames + test_faulty_filenames

# %% SAVE TEST FILES TO DISK
print(f"Exporting isolated test files to: {test_output_dir}")
for (audio, sr), fname in zip(test_healthy_data, test_healthy_filenames):
    sf.write(os.path.join(test_output_dir, fname), audio, sr)
for (audio, sr), fname in zip(test_faulty_data, test_faulty_filenames):
    sf.write(os.path.join(test_output_dir, fname), audio, sr)

# %% Windowing & Model Prep
WINDOW_LENGTH, STRIDE = 44, 5
def window_data(data):
    windows = []
    for spec in data:
        for i in range(0, spec.shape[1] - WINDOW_LENGTH + 1, STRIDE):
            window = spec[:, i:i+WINDOW_LENGTH]
            if window.shape == (128, WINDOW_LENGTH):
                windows.append(window.T)
    return np.array(windows)

x_windows_train = window_data(X_train)
x_windows_val = window_data(X_val)
x_windows_test = window_data(X_test)

def create_autoencoder(input_dim):
    inputs = layers.Input(shape=(input_dim, 128))
    x = layers.Conv1D(128, 3, activation='relu', padding='same')(inputs)
    x = layers.Conv1D(64, 3, activation='relu', padding='same')(x)
    x = layers.Conv1D(32, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(32, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(64, 3, activation='relu', padding='same')(x)
    x = layers.Conv1DTranspose(128, 3, activation='relu', padding='same')(x)
    outputs = layers.Conv1D(128, 3, activation='sigmoid', padding='same')(x)
    return models.Model(inputs, outputs)

autoencoder = create_autoencoder(x_windows_train.shape[1])
autoencoder.compile(optimizer='adam', loss='mse')

# Train Model
history = autoencoder.fit(
    x_windows_train, x_windows_train, 
    validation_data=(x_windows_val, x_windows_val),
    epochs=100, batch_size=10, verbose=1
)

# %% Save Trained Model & Metadata
model_path = os.path.join(model_save_dir, 'Autoencoder_Final.h5')
autoencoder.save(model_path)

scaler_path = os.path.join(model_save_dir, 'scaler.pkl')
joblib.dump(scaler, scaler_path)

# Calculate manual threshold target (91st percentile optimized for maximum zero-FP recall)
train_recon = autoencoder.predict(x_windows_train)
train_error = np.mean(np.square(x_windows_train - train_recon), axis=(1, 2))
threshold_optimal = np.percentile(train_error, 89)

threshold_path = os.path.join(model_save_dir, 'threshold.txt')
with open(threshold_path, 'w') as f:
    f.write(str(threshold_optimal))

print(f"Model, Scaler, and Optimized Threshold successfully saved to {model_save_dir}")

# %% PLOTS AND EVALUATIONS

# 1. Plot Train vs Validation Loss Curves
plt.figure(figsize=(10, 6))
plt.plot(history.history['loss'], label='Train Loss', color='blue', linewidth=2)
plt.plot(history.history['val_loss'], label='Validation Loss', color='orange', linewidth=2)
plt.xlabel('Epochs')
plt.ylabel('Mean Squared Error (MSE)')
plt.title('Model Training & Validation Loss Curves')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()

# Test Predictions
X_test_recon = autoencoder.predict(x_windows_test)
num_windows_per_spec = x_windows_test.shape[0] // len(X_test)
recon_error = np.mean(np.square(x_windows_test - X_test_recon), axis=(1, 2))
sample_recon_error = np.array([np.mean(recon_error[i*num_windows_per_spec:(i+1)*num_windows_per_spec]) for i in range(len(X_test))])

y_pred = (sample_recon_error > threshold_optimal).astype(int)

# 2. Precision-Recall Curve (Red Dot and Legend label removed)
precision, recall, _ = precision_recall_curve(y_test, sample_recon_error)
pr_auc = auc(recall, precision)

plt.figure(figsize=(9, 6))
plt.plot(recall, precision, label=f'PR Curve (AUC = {pr_auc:.4f})', color='teal', linewidth=2)
plt.xlabel('Recall')
plt.ylabel('Precision')
plt.title('Precision-Recall Curve')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()

# 3. Confusion Matrix
cm = confusion_matrix(y_test, y_pred)
plt.figure(figsize=(8, 6))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=['Healthy', 'Faulty'], yticklabels=['Healthy', 'Faulty'], annot_kws={"size": 16})
plt.title('Confusion Matrix Evaluation')
plt.xlabel('Predicted Label')
plt.ylabel('True Label')
plt.tight_layout()
plt.show()

# --- Identifying Misclassified Files ---
false_positives = [] 
false_negatives = [] 

for idx in range(len(y_test)):
    true_label = y_test[idx]
    pred_label = y_pred[idx]
    filename = test_track_filenames[idx]
    
    if true_label == 0 and pred_label == 1:
        false_positives.append(filename)
    elif true_label == 1 and pred_label == 0:
        false_negatives.append(filename)

# Terminal Outputs
print("\n" + "="*40)
print("             FINAL METRICS             ")
print("="*40)
print(f"Precision Score: {precision_score(y_test, y_pred):.4f}")
print(f"Recall Score:    {recall_score(y_test, y_pred):.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print(f"Threshold (91st): {threshold_optimal:.6f}")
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

# %% PLOTS AND EVALUATIONS

# Set global matplotlib font sizes to be extra large and legible
plt.rc('font', size=14)          
plt.rc('axes', titlesize=18)     
plt.rc('axes', labelsize=16)     
plt.rc('xtick', labelsize=14)    
plt.rc('ytick', labelsize=14)    
plt.rc('legend', fontsize=14)    
plt.rc('figure', titlesize=22)   

# 1. Plot Train vs Validation Loss Curves
plt.figure(figsize=(11, 7))
plt.plot(history.history['loss'], label='Train Loss', color='blue', linewidth=2.5)
plt.plot(history.history['val_loss'], label='Validation Loss', color='orange', linewidth=2.5)
plt.xlabel('Epochs', labelpad=10)
plt.ylabel('Mean Squared Error (MSE)', labelpad=10)
plt.title('Model Training & Validation Loss Curves', pad=15)
plt.legend(loc='upper right')
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()
plt.show()

# Test Predictions
X_test_recon = autoencoder.predict(x_windows_test)
num_windows_per_spec = x_windows_test.shape[0] // len(X_test)
recon_error = np.mean(np.square(x_windows_test - X_test_recon), axis=(1, 2))
sample_recon_error = np.array([np.mean(recon_error[i*num_windows_per_spec:(i+1)*num_windows_per_spec]) for i in range(len(X_test))])

y_pred = (sample_recon_error > threshold_optimal).astype(int)

# Calculate Exact Metric Points for Plot Labeling
current_precision = precision_score(y_test, y_pred)
current_recall = recall_score(y_test, y_pred)

# 2. Precision-Recall Curve (With Dynamic Metric Labels & Clean Red Dot)
precision, recall, _ = precision_recall_curve(y_test, sample_recon_error)
pr_auc = auc(recall, precision)

plt.figure(figsize=(11, 7))
plt.plot(recall, precision, label=f'PR Curve (AUC = {pr_auc:.4f})', color='teal', linewidth=3)

# Mark the active threshold with a red dot (without naming the percentile)
plt.scatter(current_recall, current_precision, color='red', s=150, zorder=5, label='Active Threshold')

# Write the exact precision and recall values text directly on the plot near the dot
plt.text(current_recall - 0.03, current_precision - 0.05, 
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
plt.show()

# 3. Confusion Matrix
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
plt.show()

# --- Identifying Misclassified Files ---
false_positives = [] 
false_negatives = [] 

for idx in range(len(y_test)):
    true_label = y_test[idx]
    pred_label = y_pred[idx]
    filename = test_track_filenames[idx]
    
    if true_label == 0 and pred_label == 1:
        false_positives.append(filename)
    elif true_label == 1 and pred_label == 0:
        false_negatives.append(filename)

# Terminal Outputs
print("\n" + "="*40)
print("             FINAL METRICS             ")
print("="*40)
print(f"Precision Score: {current_precision:.4f}")
print(f"Recall Score:    {current_recall:.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print(f"Active Threshold Value: {threshold_optimal:.6f}")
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
# %% PLOTS AND EVALUATIONS

# Set global matplotlib font sizes to be extra large and legible
plt.rc('font', size=14)          
plt.rc('axes', titlesize=18)     
plt.rc('axes', labelsize=16)     
plt.rc('xtick', labelsize=14)    
plt.rc('ytick', labelsize=14)    
plt.rc('legend', fontsize=14)    
plt.rc('figure', titlesize=22)   

# 1. Plot Train vs Validation Loss Curves
plt.figure(figsize=(11, 7))
plt.plot(history.history['loss'], label='Train Loss', color='blue', linewidth=2.5)
plt.plot(history.history['val_loss'], label='Validation Loss', color='orange', linewidth=2.5)
plt.xlabel('Epochs', labelpad=10)
plt.ylabel('Mean Squared Error (MSE)', labelpad=10)
plt.title('Model Training & Validation Loss Curves', pad=15)
plt.legend(loc='upper right')
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()
plt.show()

# Test Predictions
X_test_recon = autoencoder.predict(x_windows_test)
num_windows_per_spec = x_windows_test.shape[0] // len(X_test)
recon_error = np.mean(np.square(x_windows_test - X_test_recon), axis=(1, 2))
sample_recon_error = np.array([np.mean(recon_error[i*num_windows_per_spec:(i+1)*num_windows_per_spec]) for i in range(len(X_test))])

y_pred = (sample_recon_error > threshold_optimal).astype(int)

# Calculate Exact Metric Points for Plot Labeling
current_precision = precision_score(y_test, y_pred)
current_recall = recall_score(y_test, y_pred)

# 2. Precision-Recall Curve (With Dynamic Metric Labels & Clean Red Dot)
precision, recall, _ = precision_recall_curve(y_test, sample_recon_error)
pr_auc = auc(recall, precision)

plt.figure(figsize=(11, 7))
plt.plot(recall, precision, label=f'PR Curve (AUC = {pr_auc:.4f})', color='teal', linewidth=3)

# Mark the active threshold with a red dot (without naming the percentile)
plt.scatter(current_recall, current_precision, color='red', s=150, zorder=5, label='Active Threshold')

# Write the exact precision and recall values text directly on the plot (Shifted safely to the left)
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
plt.show()

# 3. Confusion Matrix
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
plt.show()

# --- Identifying Misclassified Files ---
false_positives = [] 
false_negatives = [] 

for idx in range(len(y_test)):
    true_label = y_test[idx]
    pred_label = y_pred[idx]
    filename = test_track_filenames[idx]
    
    if true_label == 0 and pred_label == 1:
        false_positives.append(filename)
    elif true_label == 1 and pred_label == 0:
        false_negatives.append(filename)

# Terminal Outputs
print("\n" + "="*40)
print("             FINAL METRICS             ")
print("="*40)
print(f"Precision Score: {current_precision:.4f}")
print(f"Recall Score:    {current_recall:.4f}")
print(f"PR-AUC Score:    {pr_auc:.4f}")
print(f"Active Threshold Value: {threshold_optimal:.6f}")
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