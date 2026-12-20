"""
predict_cards
    - chapter 34-R: the first program of a blind test. It is given the
      conditions of each pass and the positions of the cards, and writes a
      sealed prediction for each pass. It never reads a card reading.

    usage: python tools/predict_cards.py passes.csv stations.csv out_dir shift_half_m scatter
           prints the seals as JSON; keep them apart from the predictions
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT))
from water_release import job_report_r as JRR

if __name__ == '__main__':
    passes, stations, out_dir, shift, scatter = sys.argv[1:6]
    print(json.dumps(JRR.predict_and_seal(passes, stations, ROOT / 'water_release' / 'chap33_surrogate.json', out_dir, float(shift), float(scatter))))
