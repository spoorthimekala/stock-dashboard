"""
run_all.py  —  One-shot pipeline runner
Runs Phase 1 → 2 → 3 in sequence, then tells you how to launch the dashboard.
"""
import subprocess, sys

steps = [
    ("Phase 1  Data collection", ["python", "data_collection.py"]),
    ("Phase 2  Database setup & SQL", ["python", "database_setup.py"]),
    ("Phase 3  EDA & charts",   ["python", "eda_analysis.py"]),
]

for label, cmd in steps:
    print(f"\n{'='*55}")
    print(f"  {label}")
    print('='*55)
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"\nERROR in {label}. Fix the issue and re-run.")
        sys.exit(1)

print("\n" + "="*55)
print("  All phases complete!")
print("="*55)
print("\nTo launch the dashboard, run:")
print("  streamlit run app.py")
print("\nTo deploy for free:")
print("  1. Push this folder to GitHub")
print("  2. Go to share.streamlit.io")
print("  3. Connect your repo — done! You get a live URL.")
