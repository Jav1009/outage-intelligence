# tests/show_priority.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from config import SEED_STORM1, EPS_KM, MIN_SAMPLES
from modules.simulate import generate_storm
from modules.cluster import cluster_reports
from modules.priority import build_priority_list

storm1 = generate_storm(SEED_STORM1)
clustered = cluster_reports(storm1, EPS_KM, MIN_SAMPLES)
print(build_priority_list(clustered).to_string(index=False))