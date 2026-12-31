import pickle  # CWE-502: pickle

import yaml  # CWE-502: unsafe yaml.load


def unsafe_load(data):
    return yaml.load(data)  # CWE-502


def unsafe_pickle(data):
    return pickle.loads(data)  # CWE-502


def hardcoded():
    API_KEY = "sk_live_SUPERSECRET1234567890"  # CWE-798
    return API_KEY
