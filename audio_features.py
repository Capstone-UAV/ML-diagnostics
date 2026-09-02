# -*- coding: utf-8 -*-
"""
Shared audio loading, augmentation, and spectrogram feature extraction for
the paper-replication scripts. Kept identical between the Autoencoder and
Logistic Regression pipelines so the two models are trained/evaluated on
directly comparable features, per the paper's Section 4.1 preprocessing
pipeline.
"""
import numpy as np
import librosa

SAMPLE_RATE = 16000
TRIM_DURATION = 8      # seconds, per paper Section 2.1
N_MELS = 128
MAX_TIME_FRAMES = 44
WINDOW_LENGTH = 44
STRIDE = 5


def load_audio_file(path):
    audio, sr = librosa.load(path, sr=SAMPLE_RATE, duration=TRIM_DURATION)
    return audio, sr


def generate_synthetic_data(audio, sr, num_copies=5):
    """Paper Section 4.1: time-stretch, pitch-shift, additive noise, applied to training data only."""
    synthetic_results = []
    for _ in range(num_copies):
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


def get_mel_spectrogram_image(audio, sr, max_time_frames=MAX_TIME_FRAMES, n_mels=N_MELS):
    mel_spectrogram = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=n_mels, fmax=8000)
    mel_spectrogram_db = librosa.power_to_db(mel_spectrogram, ref=np.max)
    mel_spectrogram_db = (mel_spectrogram_db - mel_spectrogram_db.min()) / (
        mel_spectrogram_db.max() - mel_spectrogram_db.min() + 1e-6
    )
    if mel_spectrogram_db.shape[1] < max_time_frames:
        padding = np.zeros((n_mels, max_time_frames))
        padding[:, :mel_spectrogram_db.shape[1]] = mel_spectrogram_db
        return padding
    return mel_spectrogram_db[:, :max_time_frames]


def generate_augmented_pool(audio_list, target_pool_size=1000):
    """Given a list of (audio, sr) originals, generate enough synthetic copies of each
    to bring the combined pool up to roughly target_pool_size, mirroring the original
    Arizona scripts' augmentation-sizing logic."""
    if len(audio_list) == 0:
        return []
    copies = (target_pool_size - len(audio_list)) // len(audio_list)
    if copies < 1:
        copies = 1
    synthetic = []
    for audio, sr in audio_list:
        synthetic.extend(generate_synthetic_data(audio, sr, num_copies=copies))
    return synthetic
