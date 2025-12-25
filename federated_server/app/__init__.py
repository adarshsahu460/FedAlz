"""
QuantumFed - Federated Server Application
==========================================

This is the CENTRAL SERVER that manages hospital registration and receives
ONLY privacy-preserving latent vectors. 

CRITICAL PRIVACY GUARANTEE:
---------------------------
This server NEVER receives, processes, or stores raw MRI images.
All data received is 8-dimensional latent vectors after local hospital-side
processing through Autoencoder + PCA.

Author: QuantumFed Team
License: Research Use Only
"""
