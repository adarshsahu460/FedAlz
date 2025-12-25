"""
QuantumFed - Hospital Service Application
==========================================

This is the LOCAL hospital service that handles all sensitive medical
imaging processing. This service runs INSIDE the hospital network.

CRITICAL PRIVACY ARCHITECTURE:
-----------------------------
This service is responsible for:
1. Receiving raw MRI uploads from hospital users
2. Preprocessing MRI images
3. Extracting features using a TensorFlow autoencoder (32D latent)
4. Reducing dimensionality using PCA (32D → 8D)
5. Sending ONLY the 8D latent vectors to the federated server

RAW MRI DATA NEVER LEAVES THIS SERVICE.

Author: QuantumFed Team
License: Research Use Only
"""
